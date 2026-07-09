from __future__ import annotations

from typing import Any, Dict, List

from data_pipeline.scrapers.base_scraper import BaseScraper


class FacebookScraper(BaseScraper):
    def __init__(self):
        super().__init__("Facebook Marketplace")

    def scrape(self, make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
        self._sleep(0.2)
        return [
            self._demo_listing(make, model, year, 44000, 29900, "Sacramento, CA", 8, "https://example.com/facebook-1.jpg"),
        ]


def scrape_facebook_listings(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
    return FacebookScraper().scrape(make, model, year, mileage_max, region, budget)
