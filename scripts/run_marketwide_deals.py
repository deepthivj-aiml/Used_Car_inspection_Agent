from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, Iterable, List
from urllib.parse import quote_plus

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.graph import run_vericheck_workflow
from data_pipeline.scrapers.multi_site_car_scraper import to_dataframe


def _read_urls_file(path: Path) -> List[str]:
    raw = path.read_bytes()
    for encoding in ("utf-8", "utf-8-sig", "utf-16", "utf-16-le", "utf-16-be"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            text = ""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    urls: List[str] = []
    for line in lines:
        if "http://" in line or "https://" in line:
            start = line.find("http")
            candidate = line[start:].strip().split()[0]
            urls.append(candidate)
    return urls


def _default_site_urls(make: str, model: str, year: int, region: str) -> List[str]:
    query = quote_plus(f"{year} {make} {model} {region} used")
    return [
        f"https://www.cars.com/shopping/results/?stock_type=used&keyword={query}",
        f"https://www.cargurus.com/Cars/inventorylisting/viewDetailsFilterViewInventoryListing.action?query={query}",
        f"https://www.autotrader.com/cars-for-sale/all-cars?keywordPhrases={query}",
        f"https://www.carmax.com/cars?search={query}",
    ]


def _unique_urls(urls: Iterable[str]) -> List[str]:
    seen = set()
    result: List[str] = []
    for raw in urls:
        url = (raw or "").strip()
        if not url or url in seen:
            continue
        seen.add(url)
        result.append(url)
    return result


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


def _build_top5(final_report: List[Dict]) -> List[Dict]:
    ranked = sorted(
        final_report,
        key=lambda row: (
            float(row.get("bargain_score", 0.0) or 0.0),
            float(row.get("confidence", 0.0) or 0.0),
            float(row.get("rating", 0.0) or 0.0),
            -float(row.get("asking_price", 0.0) or 0.0),
        ),
        reverse=True,
    )

    top5: List[Dict] = []
    for idx, row in enumerate(ranked[:5], start=1):
        deal = dict(row)
        deal["rank"] = idx
        deal["deal_rating"] = _deal_rating(
            float(deal.get("bargain_score", 0.0) or 0.0),
            float(deal.get("confidence", 0.0) or 0.0),
        )
        top5.append(deal)
    return top5


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Scrape listings from multiple used-car websites into a dataframe, "
            "run all agents, and output top 5 rated deals."
        )
    )
    parser.add_argument("--make", default="Tesla")
    parser.add_argument("--model", default="Model Y")
    parser.add_argument("--year", type=int, default=2022)
    parser.add_argument("--mileage-max", type=int, default=60000)
    parser.add_argument("--region", default="California")
    parser.add_argument("--budget", type=float, default=32000)
    parser.add_argument("--max-pages", type=int, default=2)
    parser.add_argument("--fetch-details", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--headless", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--input-url", action="append", default=[])
    parser.add_argument("--input-urls-file", default="")
    parser.add_argument("--use-default-site-urls", action="store_true")
    parser.add_argument("--enable-web-search", action="store_true")
    parser.add_argument("--output-dir", default="outputs")
    args = parser.parse_args()

    input_urls: List[str] = list(args.input_url)
    if args.input_urls_file:
        input_urls.extend(_read_urls_file(Path(args.input_urls_file)))
    if args.use_default_site_urls:
        input_urls.extend(_default_site_urls(args.make, args.model, args.year, args.region))
    input_urls = _unique_urls(input_urls)

    os.environ["ENABLE_MULTI_SITE_SCRAPER"] = "true" if input_urls else "false"
    os.environ["MULTI_SITE_MAX_PAGES"] = str(max(1, int(args.max_pages)))
    os.environ["MULTI_SITE_HEADLESS"] = "true" if args.headless else "false"
    os.environ["MULTI_SITE_FETCH_DETAILS"] = "true" if args.fetch_details else "false"
    os.environ["ENABLE_WEB_SEARCH"] = "true" if args.enable_web_search else "false"

    state = run_vericheck_workflow(
        {
            "make": args.make,
            "model": args.model,
            "year": args.year,
            "mileage_max": args.mileage_max,
            "region": args.region,
            "budget": float(args.budget),
            "input_urls": input_urls,
        }
    )

    raw_rows = state.get("raw_listings", [])
    final_report = state.get("final_report", [])
    top5 = _build_top5(final_report)

    out_dir = ROOT / args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_df = to_dataframe(raw_rows)

    import pandas as pd

    final_df = pd.DataFrame(final_report)

    raw_path = out_dir / "raw_vehicles_dataframe.csv"
    scored_path = out_dir / "scored_vehicles_dataframe.csv"
    top5_csv_path = out_dir / "top5_deals.csv"
    top5_json_path = out_dir / "top5_deals.json"

    raw_df.to_csv(raw_path, index=False)
    final_df.to_csv(scored_path, index=False)

    pd.DataFrame(top5).to_csv(top5_csv_path, index=False)
    top5_json_path.write_text(json.dumps(top5, indent=2), encoding="utf-8")

    print(f"Input URLs used: {len(input_urls)}")
    for url in input_urls:
        print(f"  - {url}")

    print(f"\nTotal vehicles scraped: {len(raw_rows)}")
    print(f"Scored vehicles: {len(final_report)}")
    print(f"Raw dataframe: {raw_path}")
    print(f"Scored dataframe: {scored_path}")
    print(f"Top 5 CSV: {top5_csv_path}")
    print(f"Top 5 JSON: {top5_json_path}")

    if top5:
        print("\nTop 5 deals:")
        for row in top5:
            print(
                f"{row['rank']}. {row.get('source', 'Unknown')} | "
                f"{row.get('title', 'N/A')} | ${row.get('asking_price', 0)} | "
                f"bargain={row.get('bargain_score', 0)} | rating={row.get('deal_rating', 'N/A')}"
            )
    else:
        print("\nNo deals found. Try increasing --max-pages or passing explicit --input-url values.")


if __name__ == "__main__":
    main()
