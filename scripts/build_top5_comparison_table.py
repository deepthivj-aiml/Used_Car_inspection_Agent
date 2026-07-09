from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data_pipeline.scrapers.multi_site_car_scraper import _make_driver, fetch_listing_detail


def _parse_list_like(value: Any) -> List[str]:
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


def _download_one_image(image_url: str, out_dir: Path, file_stem: str) -> str:
    if not image_url:
        return ""
    out_dir.mkdir(parents=True, exist_ok=True)
    ext = "jpg"
    tail = image_url.split("/")[-1]
    if "." in tail:
        ext = tail.split(".")[-1].split("?")[0][:4] or "jpg"
    out_path = out_dir / f"{file_stem}.{ext}"
    try:
        resp = requests.get(image_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        out_path.write_bytes(resp.content)
        return str(out_path)
    except Exception:
        return ""


def build_table(top5_csv: Path, output_dir: Path, headless: bool = True) -> Dict[str, Any]:
    df = pd.read_csv(top5_csv)
    if df.empty:
        return {"rows": [], "message": "top5 csv is empty"}

    # Keep only top 5 ranked rows.
    if "rank" in df.columns:
        df = df.sort_values("rank").head(5)
    else:
        df = df.head(5)

    driver = _make_driver(headless=headless)
    rows: List[Dict[str, Any]] = []
    photos_dir = output_dir / "photos"

    try:
        for _, row in df.iterrows():
            row_dict = row.to_dict()
            url = str(row_dict.get("url", "")).strip()
            detail = fetch_listing_detail(driver, url, timeout=15) if url else {}

            detail_images = _parse_list_like(detail.get("image_urls"))
            top_images = _parse_list_like(row_dict.get("image_urls"))
            thumbnail = str(row_dict.get("thumbnail_url", "") or "").strip()

            photo_url = ""
            if detail_images:
                photo_url = detail_images[0]
            elif top_images:
                photo_url = top_images[0]
            elif thumbnail:
                photo_url = thumbnail

            rank_val = int(float(row_dict.get("rank", 0) or 0))
            listing_path = urlparse(url).path if url else ""
            file_stem = f"rank{rank_val}_{listing_path.strip('/').split('/')[-1] or 'listing'}"
            local_photo_path = _download_one_image(photo_url, photos_dir, file_stem)

            merged = {
                "rank": rank_val,
                "source": row_dict.get("source", ""),
                "title": detail.get("title") or row_dict.get("title", ""),
                "asking_price": detail.get("asking_price") or row_dict.get("asking_price", 0),
                "mileage": detail.get("mileage") or row_dict.get("mileage", 0),
                "fair_value": row_dict.get("fair_value", 0),
                "bargain_score": row_dict.get("bargain_score", 0),
                "budget_status": row_dict.get("budget_status", ""),
                "recommended_offer": row_dict.get("recommended_offer", 0),
                "walk_away_price": row_dict.get("walk_away_price", 0),
                "condition_score": row_dict.get("condition_score", 0),
                "damage_flags": row_dict.get("damage_flags", ""),
                "battery_health_pct": row_dict.get("battery_health_pct", 0),
                "battery_tier": row_dict.get("battery_tier", ""),
                "vin": detail.get("vin") or row_dict.get("vin", ""),
                "exterior_color": detail.get("exterior_color") or row_dict.get("exterior_color", ""),
                "interior_color": detail.get("interior_color") or row_dict.get("interior_color", ""),
                "engine": detail.get("engine") or row_dict.get("engine", ""),
                "transmission": detail.get("transmission") or row_dict.get("transmission", ""),
                "drivetrain": detail.get("drivetrain") or row_dict.get("drivetrain", ""),
                "fuel_type": detail.get("fuel_type") or row_dict.get("fuel_type", ""),
                "mpg": detail.get("mpg") or row_dict.get("mpg", ""),
                "seller_name": detail.get("seller_name") or row_dict.get("seller_name", ""),
                "seller_address": detail.get("seller_address") or row_dict.get("seller_address", ""),
                "phone_number": detail.get("phone_number") or row_dict.get("phone_number", ""),
                "features": detail.get("features") or row_dict.get("features", ""),
                "listing_url": url,
                "listing_path": listing_path,
                "car_photo_url": photo_url,
                "local_photo_path": local_photo_path,
            }
            rows.append(merged)
    finally:
        try:
            driver.quit()
        except Exception:
            pass

    output_dir.mkdir(parents=True, exist_ok=True)
    table_csv = output_dir / "top5_comparison_table.csv"
    table_json = output_dir / "top5_comparison_table.json"

    out_df = pd.DataFrame(rows)
    out_df.to_csv(table_csv, index=False)
    table_json.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    return {
        "rows": rows,
        "table_csv": str(table_csv),
        "table_json": str(table_json),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build top5 comparison table with exact selenium details and photos")
    parser.add_argument("--top5-csv", default="outputs/strict_pagecrawl/top5_deals.csv")
    parser.add_argument("--output-dir", default="outputs/top5_exact")
    parser.add_argument("--headless", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args()

    result = build_table(Path(args.top5_csv), Path(args.output_dir), headless=args.headless)
    if "message" in result:
        print(result["message"])
        return

    print(f"table_csv={result['table_csv']}")
    print(f"table_json={result['table_json']}")
    print(f"rows={len(result['rows'])}")


if __name__ == "__main__":
    main()
