#!/usr/bin/env python
import os
import sys

# Set environment variables
os.environ['ENABLE_DEMO_LISTINGS'] = 'true'
os.environ['ENABLE_WEB_SEARCH'] = 'false'
os.environ['ENABLE_MULTI_SITE_SCRAPER'] = 'false'

from mcp_server.tools.scraper_tool import scrape_listings

# Test with demo listings
listings = scrape_listings(
    make='Tesla',
    model='Model Y', 
    year=2022,
    mileage_max=60000,
    region='California',
    budget=32000
)

print(f"Total listings: {len(listings)}")
for i, listing in enumerate(listings[:5]):
    print(f"\n#{i+1}")
    print(f"  Source: {listing.get('source')}")
    print(f"  URL: {listing.get('url')}")
    print(f"  Make: {listing.get('make')}")
    print(f"  Model: {listing.get('model')}")
    print(f"  Price: ${listing.get('asking_price')}")
