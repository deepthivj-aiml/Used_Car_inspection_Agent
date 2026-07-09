from __future__ import annotations

from typing import Any, Dict, List

from data_pipeline.scrapers.base_scraper import BaseScraper


class AutoTraderScraper(BaseScraper):
    def __init__(self):
        super().__init__("AutoTrader")

    def scrape(self, make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
        self._sleep(0.2)
        return [
            self._demo_listing(make, model, year, 24000, 32900, "Boise, ID", 12, "https://example.com/autotrader-1.jpg"),
        ]


def scrape_autotrader_listings(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
    return AutoTraderScraper().scrape(make, model, year, mileage_max, region, budget)
