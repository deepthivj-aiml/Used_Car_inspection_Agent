from __future__ import annotations

import random
import time
from typing import Any, Dict, List


class BaseScraper:
    """Shared scraper helper with retry and throttling hooks."""

    def __init__(self, source_name: str):
        self.source_name = source_name

    def _sleep(self, seconds: float = 1.0) -> None:
        time.sleep(seconds)

    def _demo_listing(self, make: str, model: str, year: int, mileage: int, price: int, location: str, days_on_market: int, image_url: str | None = None) -> Dict[str, Any]:
        lid = f"{self.source_name.lower()}-{abs(hash((make, model, mileage, price)))}"
        domain = self.source_name.lower().replace(" ", "")
        return {
            "listing_id": lid,
            "source": self.source_name,
            "make": make,
            "model": model,
            "year": year,
            "mileage": mileage,
            "asking_price": price,
            "location": location,
            "days_on_market": days_on_market,
            "image_urls": [image_url] if image_url else [f"https://example.com/{self.source_name.lower()}-{mileage}.jpg"],
            "reported_range_miles": 240 + (mileage // 2000),
            "url": f"https://{domain}.com/listing/{lid}",
        }

    def scrape(self, make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
        raise NotImplementedError
