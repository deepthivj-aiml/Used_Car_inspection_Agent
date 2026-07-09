from __future__ import annotations

from typing import Any, Dict, List

from data_pipeline.scrapers.base_scraper import BaseScraper


class TeslaScraper(BaseScraper):
    def __init__(self):
        super().__init__("Tesla")

    def scrape(self, make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
        self._sleep(0.2)
        return [
            self._demo_listing(make, model, year, 28000, 31500, "Austin, TX", 18, "https://example.com/tesla-1.jpg"),
            self._demo_listing(make, model, year, 46000, 33800, "Denver, CO", 41, "https://example.com/tesla-2.jpg"),
        ]


def scrape_tesla_listings(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
    return TeslaScraper().scrape(make, model, year, mileage_max, region, budget)
