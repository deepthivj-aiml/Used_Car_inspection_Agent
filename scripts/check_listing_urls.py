#!/usr/bin/env python
"""Scrape listings and report URL HEAD status for each listing."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mcp_server.tools.scraper_tool import scrape_listings
from services.url_utils import check_url_head

listings = scrape_listings('Tesla', 'Model Y', 2022, 60000, 'California', 32000)
print(f'Total listings: {len(listings)}\n')

for i, l in enumerate(listings, 1):
    url = l.get('url') or ''
    status, ctype = (0, '')
    if url:
        status, ctype = check_url_head(url, timeout=5)
    print(f"{i}. {l.get('source','unknown')} | ${l.get('asking_price',0)} | {status} | {ctype} | {url}")
