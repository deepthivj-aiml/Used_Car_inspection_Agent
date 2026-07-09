from __future__ import annotations

from typing import Any, Dict, List

from data_pipeline.scrapers.base_scraper import BaseScraper


class CarMaxScraper(BaseScraper):
    def __init__(self):
        super().__init__("CarMax")

    def scrape(self, make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
        self._sleep(0.2)
        return [
            self._demo_listing(make, model, year, 38000, 33900, "Charlotte, NC", 34, "https://example.com/carmax-1.jpg"),
        ]


def scrape_carmax_listings(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
    return CarMaxScraper().scrape(make, model, year, mileage_max, region, budget)
