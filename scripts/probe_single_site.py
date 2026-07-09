from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data_pipeline.scrapers.multi_site_car_scraper import scrape_site_url


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--max-pages", type=int, default=1)
    parser.add_argument("--fetch-details", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--headless", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    rows = scrape_site_url(
        url=args.url,
        max_pages=max(1, args.max_pages),
        headless=args.headless,
        fetch_details=args.fetch_details,
    )

    print(f"rows={len(rows)}")
    if rows:
        print(f"first_url={rows[0].get('url', '')}")

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
