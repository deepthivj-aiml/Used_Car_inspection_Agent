from __future__ import annotations

from typing import Any, Dict, List

from data_pipeline.scrapers.base_scraper import BaseScraper


class CarvanaScraper(BaseScraper):
    def __init__(self):
        super().__init__("Carvana")

    def scrape(self, make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
        self._sleep(0.2)
        return [
            self._demo_listing(make, model, year, 31000, 34500, "Phoenix, AZ", 61, "https://example.com/carvana-1.jpg"),
            self._demo_listing(make, model, year, 52000, 32200, "Las Vegas, NV", 24, "https://example.com/carvana-2.jpg"),
        ]


def scrape_carvana_listings(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
    return CarvanaScraper().scrape(make, model, year, mileage_max, region, budget)
