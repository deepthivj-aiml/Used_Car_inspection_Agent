from __future__ import annotations

from data_pipeline.scrapers.multi_site_car_scraper import detect_site_key, scrape_multi_site_from_urls


def test_detect_site_key_supported_domains() -> None:
    assert detect_site_key("https://www.cars.com/shopping/results/?stock_type=used") == "carscom"
    assert detect_site_key("https://www.cargurus.com/Cars/inventorylisting/viewDetailsFilterViewInventoryListing.action") == "cargurus"
    assert detect_site_key("https://www.autotrader.com/cars-for-sale/all-cars") == "autotrader"
    assert detect_site_key("https://www.carmax.com/cars") == "carmax"


def test_detect_site_key_unsupported_domain() -> None:
    assert detect_site_key("https://www.carvana.com/vehicle/4494160") is None


def test_scrape_multi_site_from_urls_ignores_unsupported_urls() -> None:
    results = scrape_multi_site_from_urls(["https://www.example.com/cars", "https://www.carvana.com/vehicle/123"], max_pages=1, headless=True)
    assert results == []
