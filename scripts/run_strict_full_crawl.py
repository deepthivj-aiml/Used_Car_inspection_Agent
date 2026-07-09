from __future__ import annotations

import argparse
import json
import multiprocessing as mp
from pathlib import Path
import sys
from typing import Any, Dict, Iterable, List
from urllib.parse import quote_plus

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.battery_agent import run_battery_agent
from agents.comparator_agent import run_comparator_agent
from agents.oem_agent import run_oem_agent
from agents.price_agent import run_price_agent
from agents.vision_agent import run_vision_agent
from data_pipeline.scrapers.multi_site_car_scraper import scrape_site_url, to_dataframe


def _default_site_urls(make: str, model: str, year: int, region: str) -> List[str]:
    query = quote_plus(f"{year} {make} {model} {region} used")
    return [
        f"https://www.cars.com/shopping/results/?stock_type=used&keyword={query}",
        f"https://www.cargurus.com/Cars/inventorylisting/viewDetailsFilterViewInventoryListing.action?query={query}",
        f"https://www.autotrader.com/cars-for-sale/all-cars?keywordPhrases={query}",
        f"https://www.carmax.com/cars?search={query}",
    ]


def _unique_by_url(rows: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen: set[str] = set()
    result: List[Dict[str, Any]] = []
    for row in rows:
        url = (row.get("url") or "").strip()
        if not url or url in seen:
            continue
        seen.add(url)
        result.append(row)
    return result


def _site_worker(
    url: str,
    max_pages: int,
    headless: bool,
    fetch_details: bool,
    out_queue: mp.Queue,
) -> None:
    try:
        rows = scrape_site_url(url, max_pages=max_pages, headless=headless, fetch_details=fetch_details)
    except Exception:
        rows = []
    out_queue.put(rows)


def _run_site_with_timeout(
    url: str,
    max_pages: int,
    headless: bool,
    fetch_details: bool,
    timeout_sec: int,
) -> tuple[List[Dict[str, Any]], str]:
    out_queue: mp.Queue = mp.Queue()
    proc = mp.Process(
        target=_site_worker,
        args=(url, max_pages, headless, fetch_details, out_queue),
        daemon=True,
    )
    proc.start()
    proc.join(timeout=timeout_sec)

    if proc.is_alive():
        proc.terminate()
        proc.join(3)
        return [], "timeout"

    if not out_queue.empty():
        return out_queue.get(), "ok"
    return [], "empty"


def _deal_rating(bargain_score: float, confidence: float) -> str:
    if bargain_score >= 8.0 and confidence >= 0.75:
        return "A+"
    if bargain_score >= 7.0 and confidence >= 0.65:
        return "A"
    if bargain_score >= 6.0 and confidence >= 0.55:
        return "B"
    if bargain_score >= 5.0:
        return "C"
    return "D"


def _top5(report: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    ranked = sorted(
        report,
        key=lambda row: (
            float(row.get("bargain_score", 0.0) or 0.0),
            float(row.get("confidence", 0.0) or 0.0),
            float(row.get("rating", 0.0) or 0.0),
        ),
        reverse=True,
    )
    top = []
    for idx, row in enumerate(ranked[:5], start=1):
        item = dict(row)
        item["rank"] = idx
        item["deal_rating"] = _deal_rating(
            float(item.get("bargain_score", 0.0) or 0.0),
            float(item.get("confidence", 0.0) or 0.0),
        )
        top.append(item)
    return top


def main() -> None:
    parser = argparse.ArgumentParser(description="Strict full-site crawl with per-site timeouts, then agent scoring")
    parser.add_argument("--make", default="Tesla")
    parser.add_argument("--model", default="Model Y")
    parser.add_argument("--year", type=int, default=2022)
    parser.add_argument("--mileage-max", type=int, default=60000)
    parser.add_argument("--region", default="California")
    parser.add_argument("--budget", type=float, default=32000)
    parser.add_argument("--max-pages", type=int, default=1)
    parser.add_argument("--fetch-details", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--headless", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--timeout-sec-per-site", type=int, default=120)
    parser.add_argument("--output-dir", default="outputs/strict_pagecrawl")
    args = parser.parse_args()

    urls = _default_site_urls(args.make, args.model, args.year, args.region)

    all_rows: List[Dict[str, Any]] = []
    site_status: List[Dict[str, Any]] = []

    for url in urls:
        rows, status = _run_site_with_timeout(
            url=url,
            max_pages=max(1, args.max_pages),
            headless=args.headless,
            fetch_details=args.fetch_details,
            timeout_sec=max(10, args.timeout_sec_per_site),
        )
        all_rows.extend(rows)
        site_status.append({"url": url, "status": status, "rows": len(rows)})

    deduped_rows = _unique_by_url(all_rows)

    state: Dict[str, Any] = {
        "make": args.make,
        "model": args.model,
        "year": args.year,
        "mileage_max": args.mileage_max,
        "region": args.region,
        "budget": float(args.budget),
        "raw_listings": deduped_rows,
        "vision_scores": {},
        "battery_scores": {},
        "oem_cpo": {},
        "fair_values": {},
        "final_report": [],
        "best_pick": {},
    }

    state = run_vision_agent(state)
    state = run_battery_agent(state)
    state = run_oem_agent(state)
    state = run_price_agent(state)
    state = run_comparator_agent(state)

    final_report = state.get("final_report", [])
    top5 = _top5(final_report)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_df = to_dataframe(deduped_rows)
    scored_df = pd.DataFrame(final_report)
    top5_df = pd.DataFrame(top5)

    raw_path = out_dir / "raw_vehicles_dataframe.csv"
    scored_path = out_dir / "scored_vehicles_dataframe.csv"
    top5_csv_path = out_dir / "top5_deals.csv"
    top5_json_path = out_dir / "top5_deals.json"
    status_json_path = out_dir / "site_status.json"

    raw_df.to_csv(raw_path, index=False)
    scored_df.to_csv(scored_path, index=False)
    top5_df.to_csv(top5_csv_path, index=False)
    top5_json_path.write_text(json.dumps(top5, indent=2), encoding="utf-8")
    status_json_path.write_text(json.dumps(site_status, indent=2), encoding="utf-8")

    print(f"Rows scraped (deduped): {len(deduped_rows)}")
    print(f"Rows scored: {len(final_report)}")
    print(f"Raw dataframe: {raw_path}")
    print(f"Scored dataframe: {scored_path}")
    print(f"Top 5 CSV: {top5_csv_path}")
    print(f"Top 5 JSON: {top5_json_path}")
    print(f"Site status: {status_json_path}")

    for s in site_status:
        print(f"- {s['status']:>7} | {s['rows']:>4} rows | {s['url']}")


if __name__ == "__main__":
    mp.freeze_support()
    main()
