from __future__ import annotations

import argparse
import ast
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.battery_agent import run_battery_agent
from agents.comparator_agent import run_comparator_agent
from agents.oem_agent import run_oem_agent
from agents.price_agent import run_price_agent
from agents.vision_agent import run_vision_agent
from data_pipeline.scrapers.multi_site_car_scraper import to_dataframe
from mcp_server.tools.scraper_tool import scrape_listings


def _parse_image_urls(value: Any) -> List[str]:
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()]
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        if text.startswith("[") and text.endswith("]"):
            try:
                parsed = ast.literal_eval(text)
                if isinstance(parsed, list):
                    return [str(v) for v in parsed if str(v).strip()]
            except Exception:
                pass
        return [text]
    return []


def _rows_from_csv(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    df = pd.read_csv(path)
    rows: List[Dict[str, Any]] = []
    for row in df.to_dict(orient="records"):
        record = dict(row)
        record["image_urls"] = _parse_image_urls(record.get("image_urls"))
        if not record.get("image_urls") and record.get("thumbnail_url"):
            record["image_urls"] = [str(record.get("thumbnail_url"))]
        rows.append(record)
    return rows


def _normalize_numbers(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for r in rows:
        row = dict(r)
        for field in ("asking_price", "mileage", "year"):
            val = row.get(field, 0)
            try:
                row[field] = int(float(val))
            except Exception:
                row[field] = 0
        out.append(row)
    return out


def _merge_by_url(*parts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    merged: Dict[str, Dict[str, Any]] = {}
    for rows in parts:
        for row in rows:
            key = str(row.get("url", "")).strip()
            if not key:
                continue
            if key not in merged:
                merged[key] = row
                continue
            # Keep whichever row has richer fields.
            existing = merged[key]
            if len([v for v in row.values() if v not in (None, "", [], 0)]) > len(
                [v for v in existing.values() if v not in (None, "", [], 0)]
            ):
                merged[key] = row
    return list(merged.values())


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


def _build_top5(report: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    ranked = sorted(
        report,
        key=lambda row: (
            float(row.get("bargain_score", 0.0) or 0.0),
            float(row.get("confidence", 0.0) or 0.0),
            float(row.get("rating", 0.0) or 0.0),
        ),
        reverse=True,
    )
    top: List[Dict[str, Any]] = []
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
    parser = argparse.ArgumentParser(description="Merge strict crawl rows with web-search rows and rescore deals")
    parser.add_argument("--make", default="Tesla")
    parser.add_argument("--model", default="Model Y")
    parser.add_argument("--year", type=int, default=2022)
    parser.add_argument("--mileage-max", type=int, default=60000)
    parser.add_argument("--region", default="California")
    parser.add_argument("--budget", type=float, default=32000)
    parser.add_argument("--strict-csv", default="outputs/strict_pagecrawl/raw_vehicles_dataframe.csv")
    parser.add_argument("--output-dir", default="outputs/hybrid_merge")
    args = parser.parse_args()

    strict_rows = _rows_from_csv(ROOT / args.strict_csv)

    os.environ["ENABLE_MULTI_SITE_SCRAPER"] = "false"
    os.environ["ENABLE_WEB_SEARCH"] = "true"
    os.environ["ENABLE_DEMO_LISTINGS"] = "false"

    web_rows = scrape_listings(
        make=args.make,
        model=args.model,
        year=args.year,
        mileage_max=args.mileage_max,
        region=args.region,
        budget=float(args.budget),
        input_urls=[],
    )

    merged_rows = _normalize_numbers(_merge_by_url(strict_rows, web_rows))

    state: Dict[str, Any] = {
        "make": args.make,
        "model": args.model,
        "year": args.year,
        "mileage_max": args.mileage_max,
        "region": args.region,
        "budget": float(args.budget),
        "raw_listings": merged_rows,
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
    top5 = _build_top5(final_report)

    out_dir = ROOT / args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_df = to_dataframe(merged_rows)
    scored_df = pd.DataFrame(final_report)
    top5_df = pd.DataFrame(top5)

    raw_path = out_dir / "raw_vehicles_dataframe.csv"
    scored_path = out_dir / "scored_vehicles_dataframe.csv"
    top5_csv_path = out_dir / "top5_deals.csv"
    top5_json_path = out_dir / "top5_deals.json"
    stats_path = out_dir / "merge_stats.json"

    raw_df.to_csv(raw_path, index=False)
    scored_df.to_csv(scored_path, index=False)
    top5_df.to_csv(top5_csv_path, index=False)
    top5_json_path.write_text(json.dumps(top5, indent=2), encoding="utf-8")

    source_counts: Dict[str, int] = {}
    for row in merged_rows:
        src = str(row.get("source", "unknown"))
        source_counts[src] = source_counts.get(src, 0) + 1

    stats_path.write_text(
        json.dumps(
            {
                "strict_rows": len(strict_rows),
                "web_rows": len(web_rows),
                "merged_rows": len(merged_rows),
                "scored_rows": len(final_report),
                "source_counts": source_counts,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"strict_rows={len(strict_rows)}")
    print(f"web_rows={len(web_rows)}")
    print(f"merged_rows={len(merged_rows)}")
    print(f"scored_rows={len(final_report)}")
    print(f"raw_path={raw_path}")
    print(f"scored_path={scored_path}")
    print(f"top5_csv_path={top5_csv_path}")
    print(f"top5_json_path={top5_json_path}")
    print(f"stats_path={stats_path}")


if __name__ == "__main__":
    main()
