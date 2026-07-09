#!/usr/bin/env python
"""Quick test of the scraper tool integration."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mcp_server.tools.scraper_tool import scrape_listings

def main() -> None:
    results = scrape_listings("Tesla", "Model Y", 2022, 60000, "California", 32000)
    print(f"Total listings: {len(results)}\n")

    sources = {}
    for r in results:
        src = r.get("source", "unknown")
        if src not in sources:
            sources[src] = []
        sources[src].append(r)

    for source in sorted(sources.keys()):
        print(f"{source}: {len(sources[source])} listings")
        for i, listing in enumerate(sources[source][:3], 1):
            url = listing.get("url", "")[:80]
            price = listing.get("asking_price", 0)
            print(f"  {i}. ${price} | {url}")
        print()


if __name__ == "__main__":
    main()
