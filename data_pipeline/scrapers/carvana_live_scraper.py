from __future__ import annotations

from typing import Any, Dict, List
import os


def scrape_carvana_live_listings(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
    """Stub for a live Carvana scraper.

    This stub intentionally does not perform scraping. It documents how a live
    implementation should be wired and returns an empty list when `ENABLE_LIVE_SCRAPING`
    is enabled but no implementation is present.

    To implement:
    - Use Selenium + a real browser driver or a headless browser provider.
    - Respect `robots.txt`, rate limits, and site terms of service.
    - Add retries, backoff, and optional proxy/CAPTCHA handling.
    - Return the same listing dict shape used by the demo scrapers.
    """
    # Placeholder behavior: indicate no live results available
    return []
