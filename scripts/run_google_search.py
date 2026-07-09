from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data_pipeline.scrapers.google_search_scraper import search_web_for_used_cars


def main() -> None:
    parser = argparse.ArgumentParser(description="Search the web for used-car listings")
    parser.add_argument("--make", default="Tesla")
    parser.add_argument("--model", default="Model Y")
    parser.add_argument("--year", type=int, default=2022)
    parser.add_argument("--mileage-max", type=int, default=60000)
    parser.add_argument("--region", default="California")
    parser.add_argument("--budget", type=float, default=32000)
    parser.add_argument("--engine", default="auto", choices=["auto", "google", "duckduckgo", "serpapi"])
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()

    results = search_web_for_used_cars(
        make=args.make,
        model=args.model,
        year=args.year,
        mileage_max=args.mileage_max,
        region=args.region,
        budget=args.budget,
        engine=args.engine,
        result_limit=args.limit,
    )
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
