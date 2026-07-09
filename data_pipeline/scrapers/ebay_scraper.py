from __future__ import annotations

from typing import Any, Dict, List

from data_pipeline.scrapers.base_scraper import BaseScraper


class EbayScraper(BaseScraper):
    def __init__(self):
        super().__init__("eBay Motors")

    def scrape(self, make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
        self._sleep(0.2)
        return [
            self._demo_listing(make, model, year, 56000, 31800, "Miami, FL", 75, "https://example.com/ebay-1.jpg"),
        ]


def scrape_ebay_listings(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
    return EbayScraper().scrape(make, model, year, mileage_max, region, budget)
