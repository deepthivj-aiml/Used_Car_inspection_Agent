from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse, urlunparse

from bs4 import BeautifulSoup as bs


@dataclass(frozen=True)
class SiteConfig:
    key: str
    display_name: str

    # search results page
    listing_selector: str
    wait_selector: str
    page_param: str
    page_size_param: str | None = None
    page_size_value: str | None = None
    items_per_page: int = 25

    # detail page
    detail_wait_selector: str = ""
    detail_title_selector: str = ""
    detail_price_selector: str = ""
    detail_mileage_selector: str = ""
    detail_vin_selector: str = ""
    detail_ext_color_selector: str = ""
    detail_int_color_selector: str = ""
    detail_engine_selector: str = ""
    detail_transmission_selector: str = ""
    detail_drivetrain_selector: str = ""
    detail_fuel_type_selector: str = ""
    detail_mpg_selector: str = ""
    detail_stock_type_selector: str = ""
    detail_seller_name_selector: str = ""
    detail_seller_address_selector: str = ""
    detail_phone_selector: str = ""
    detail_feature_selector: str = ""
    detail_gallery_selector: str = ""
    detail_gallery_attrs: tuple[str, ...] = ("src", "data-src", "data-lazy-src")


SITE_CONFIG: Dict[str, SiteConfig] = {
    "carscom": SiteConfig(
        key="carscom",
        display_name="Cars.com",
        listing_selector="article.vehicle-card, div.vehicle-card",
        wait_selector="article.vehicle-card, div.vehicle-card",
        page_param="page",
        page_size_param="page_size",
        page_size_value="100",
        items_per_page=100,
        detail_wait_selector="h1.listing-title",
        detail_title_selector="h1.listing-title",
        detail_price_selector="span.primary-price",
        detail_mileage_selector="div.listing-mileage",
        detail_vin_selector="[data-qa='vin-value']",
        detail_ext_color_selector="[data-qa='ext-color-value']",
        detail_int_color_selector="[data-qa='int-color-value']",
        detail_engine_selector="[data-qa='engine-value']",
        detail_transmission_selector="[data-qa='transmission-value']",
        detail_drivetrain_selector="[data-qa='drivetrain-value']",
        detail_fuel_type_selector="[data-qa='fuel-type-value']",
        detail_mpg_selector="[data-qa='mpg-value']",
        detail_stock_type_selector="p.stock-type",
        detail_seller_name_selector="[data-qa='seller-name'], div.dealer-name",
        detail_seller_address_selector="[data-qa='seller-address']",
        detail_phone_selector="a.contact-by-phone, a[href^='tel:']",
        detail_feature_selector="li.feature-list-item",
        detail_gallery_selector="div.gallery img, div.image-gallery img, ul.gallery-thumbnails img",
    ),
    "cargurus": SiteConfig(
        key="cargurus",
        display_name="CarGurus",
        listing_selector="div[data-testid='srp-listing-tile']",
        wait_selector="div[data-testid='srp-listing-tile']",
        page_param="page",
        detail_wait_selector="h1[data-testid='vdp-title']",
        detail_title_selector="h1[data-testid='vdp-title']",
        detail_price_selector="[data-testid='vdp-price']",
        detail_mileage_selector="[data-testid='vdp-mileage']",
        detail_vin_selector="[data-testid='vdp-vin']",
        detail_ext_color_selector="[data-testid='vdp-ext-color']",
        detail_int_color_selector="[data-testid='vdp-int-color']",
        detail_engine_selector="[data-testid='vdp-engine']",
        detail_transmission_selector="[data-testid='vdp-transmission']",
        detail_drivetrain_selector="[data-testid='vdp-drivetrain']",
        detail_fuel_type_selector="[data-testid='vdp-fuel-type']",
        detail_mpg_selector="[data-testid='vdp-mpg']",
        detail_stock_type_selector="[data-testid='vdp-condition']",
        detail_seller_name_selector="[data-testid='vdp-dealer-name']",
        detail_seller_address_selector="[data-testid='vdp-dealer-address']",
        detail_phone_selector="[data-testid='vdp-dealer-phone']",
        detail_feature_selector="[data-testid='vdp-feature-item']",
        detail_gallery_selector="div[data-testid='vdp-gallery'] img, div[data-testid='photo-carousel'] img",
    ),
    "autotrader": SiteConfig(
        key="autotrader",
        display_name="Autotrader",
        listing_selector="div[data-cmp='inventoryListing']",
        wait_selector="div[data-cmp='inventoryListing']",
        page_param="firstRecord",
        items_per_page=25,
        detail_wait_selector="h1[data-cmp='heading']",
        detail_title_selector="h1[data-cmp='heading']",
        detail_price_selector="[data-cmp='firstPrice']",
        detail_mileage_selector="[data-cmp='mileageSpecification']",
        detail_vin_selector="[data-cmp='vinValue']",
        detail_ext_color_selector="[data-cmp='exteriorColorValue']",
        detail_int_color_selector="[data-cmp='interiorColorValue']",
        detail_engine_selector="[data-cmp='engineValue']",
        detail_transmission_selector="[data-cmp='transmissionValue']",
        detail_drivetrain_selector="[data-cmp='drivetrainValue']",
        detail_fuel_type_selector="[data-cmp='fuelTypeValue']",
        detail_mpg_selector="[data-cmp='mpgValue']",
        detail_stock_type_selector="[data-cmp='badge']",
        detail_seller_name_selector="[data-cmp='dealerName']",
        detail_seller_address_selector="[data-cmp='dealerAddress']",
        detail_phone_selector="[data-cmp='phone']",
        detail_feature_selector="[data-cmp='featureListItem']",
        detail_gallery_selector="div[data-cmp='gallery'] img, div[data-cmp='photoViewer'] img",
    ),
    "carmax": SiteConfig(
        key="carmax",
        display_name="CarMax",
        listing_selector="div.car-tile",
        wait_selector="div.car-tile",
        page_param="page",
        items_per_page=24,
        detail_wait_selector="h1.year-make-model",
        detail_title_selector="h1.year-make-model",
        detail_price_selector="span.price",
        detail_mileage_selector="div.mileage",
        detail_vin_selector="[data-qa='vin']",
        detail_ext_color_selector="[data-qa='exterior-color']",
        detail_int_color_selector="[data-qa='interior-color']",
        detail_engine_selector="[data-qa='engine']",
        detail_transmission_selector="[data-qa='transmission']",
        detail_drivetrain_selector="[data-qa='drivetrain']",
        detail_fuel_type_selector="[data-qa='fuel-type']",
        detail_mpg_selector="[data-qa='mpg']",
        detail_stock_type_selector="",
        detail_seller_name_selector="",
        detail_seller_address_selector="[data-qa='store-address']",
        detail_phone_selector="[data-qa='store-phone']",
        detail_feature_selector="[data-qa='feature-item']",
        detail_gallery_selector="div.photo-gallery img, div.vehicle-images img",
    ),
}


def _safe_text(node: Any, selector: str) -> str:
    if node is None or not selector:
        return ""
    try:
        el = node.select_one(selector)
        return el.get_text(" ", strip=True) if el else ""
    except Exception:
        return ""


def _safe_attr(node: Any, selector: str, attr: str) -> str:
    if node is None or not selector:
        return ""
    try:
        el = node.select_one(selector)
        if not el:
            return ""
        return (el.get(attr) or "").strip()
    except Exception:
        return ""


def _safe_texts(node: Any, selector: str) -> List[str]:
    if node is None or not selector:
        return []
    try:
        els = node.select(selector)
        return [e.get_text(" ", strip=True) for e in els if e.get_text(strip=True)]
    except Exception:
        return []


def _to_int(value: str) -> int:
    match = re.search(r"([0-9][0-9,]*)", value or "")
    if not match:
        return 0
    return int(match.group(1).replace(",", ""))


def _parse_year_make_model(title: str) -> Dict[str, Any]:
    parts = (title or "").split()
    if not parts or not parts[0].isdigit():
        return {"year": 0, "make": "", "model": "", "trim": ""}
    year = int(parts[0])
    make = parts[1] if len(parts) > 1 else ""
    model = parts[2] if len(parts) > 2 else ""
    trim = " ".join(parts[3:]) if len(parts) > 3 else ""
    return {"year": year, "make": make, "model": model, "trim": trim}


def _normalize_url(base_url: str, href: str) -> str:
    href = (href or "").strip()
    if not href:
        return ""
    if href.startswith("http://") or href.startswith("https://"):
        return href
    parsed = urlparse(base_url)
    root = f"{parsed.scheme}://{parsed.netloc}"
    if href.startswith("/"):
        return f"{root}{href}"
    return f"{root}/{href}"


def _extract_gallery_urls(soup: Any, base_url: str, config: SiteConfig) -> List[str]:
    if not config.detail_gallery_selector:
        return []
    urls: List[str] = []
    seen: set[str] = set()
    try:
        for img in soup.select(config.detail_gallery_selector):
            raw = ""
            for attr in config.detail_gallery_attrs:
                raw = img.get(attr) or ""
                if raw:
                    break
            if not raw:
                srcset = img.get("srcset") or ""
                if srcset:
                    candidates = [c.strip().split(" ")[0] for c in srcset.split(",") if c.strip()]
                    raw = candidates[-1] if candidates else ""
            full_url = _normalize_url(base_url, raw)
            if full_url and full_url not in seen:
                seen.add(full_url)
                urls.append(full_url)
    except Exception:
        pass
    return urls


def detect_site_key(url: str) -> Optional[str]:
    host = (urlparse(url).netloc or "").lower()
    if "cars.com" in host:
        return "carscom"
    if "cargurus.com" in host:
        return "cargurus"
    if "autotrader.com" in host:
        return "autotrader"
    if "carmax.com" in host:
        return "carmax"
    return None


def _build_page_url(base_url: str, config: SiteConfig, page: int) -> str:
    parsed = urlparse(base_url)
    query = parse_qs(parsed.query, keep_blank_values=True)

    query.pop("page", None)
    query.pop("page_size", None)
    query.pop("firstRecord", None)

    if config.page_param == "firstRecord":
        query[config.page_param] = [str((page - 1) * config.items_per_page)]
    else:
        query[config.page_param] = [str(page)]

    if config.page_size_param and config.page_size_value:
        query[config.page_size_param] = [config.page_size_value]

    pairs = [f"{k}={v}" for k, values in query.items() for v in values]
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, "&".join(pairs), parsed.fragment))


def _make_driver(headless: bool):
    from selenium import webdriver

    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1440,1200")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
    )
    driver = webdriver.Chrome(options=options)
    # Avoid indefinite hangs on blocked/slow listing pages.
    driver.set_page_load_timeout(25)
    return driver


def _extract_listing(tag: Any, site_key: str, base_url: str) -> Optional[Dict[str, Any]]:
    if site_key == "carscom":
        link = _safe_attr(tag, "a[href*='/vehicledetail/']", "href")
        title = _safe_text(tag, "h2, .title")
        price_text = _safe_text(tag, ".primary-price, [data-test='vehicleCardPricingBlockPrice'], .price")
        mileage_text = _safe_text(tag, ".mileage")
        seller = _safe_text(tag, ".dealer-name")
        image = _safe_attr(tag, "img", "src") or _safe_attr(tag, "img", "data-src")
    elif site_key == "cargurus":
        link = _safe_attr(tag, "a[href*='/Cars/']", "href")
        title = _safe_text(tag, "[data-testid='srp-tile-title'], h4")
        price_text = _safe_text(tag, "[data-testid='srp-tile-price']")
        mileage_text = _safe_text(tag, "[data-testid='srp-tile-mileage']")
        seller = _safe_text(tag, "[data-testid='srp-tile-dealer-name']")
        image = _safe_attr(tag, "img", "src") or _safe_attr(tag, "img", "data-src")
    elif site_key == "autotrader":
        link = _safe_attr(tag, "a[data-cmp='link'], a[href*='/cars-for-sale/vehicle/']", "href")
        title = _safe_text(tag, "[data-cmp='subheading'], h2")
        price_text = _safe_text(tag, "[data-cmp='firstPrice']")
        mileage_text = _safe_text(tag, "[data-cmp='mileageSpecification']")
        seller = _safe_text(tag, "[data-cmp='dealerName']")
        image = _safe_attr(tag, "img", "src") or _safe_attr(tag, "img", "data-src")
    elif site_key == "carmax":
        link = _safe_attr(tag, "a.car-tile-link, a[href*='/car/']", "href")
        title = _safe_text(tag, ".year-make-model, h2")
        price_text = _safe_text(tag, ".car-tile-price")
        mileage_text = _safe_text(tag, ".car-tile-mileage")
        seller = "CarMax"
        image = _safe_attr(tag, "img", "src") or _safe_attr(tag, "img", "data-src")
    else:
        return None

    product_url = _normalize_url(base_url, link)
    if not product_url:
        return None

    title = title.strip()
    parsed = _parse_year_make_model(title)
    return {
        "source": SITE_CONFIG[site_key].display_name,
        "url": product_url,
        "title": title,
        "make": parsed["make"],
        "model": parsed["model"],
        "trim": parsed["trim"],
        "year": parsed["year"],
        "asking_price": _to_int(price_text),
        "mileage": _to_int(mileage_text),
        "seller_name": seller,
        "thumbnail_url": image,
    }


def _extract_detail(soup: Any, site_key: str, detail_url: str) -> Dict[str, Any]:
    config = SITE_CONFIG[site_key]

    title = _safe_text(soup, config.detail_title_selector)
    parsed = _parse_year_make_model(title)

    phone_raw = _safe_text(soup, config.detail_phone_selector) or _safe_attr(
        soup, config.detail_phone_selector, "href"
    )
    phone_digits = re.sub(r"\D", "", phone_raw or "")
    phone = phone_digits[-10:] if len(phone_digits) >= 10 else (phone_digits or "")

    return {
        "url": detail_url,
        "source": config.display_name,
        "title": title,
        "year": parsed["year"],
        "make": parsed["make"],
        "model": parsed["model"],
        "trim": parsed["trim"],
        "asking_price": _to_int(_safe_text(soup, config.detail_price_selector)),
        "mileage": _to_int(_safe_text(soup, config.detail_mileage_selector)),
        "vin": _safe_text(soup, config.detail_vin_selector),
        "exterior_color": _safe_text(soup, config.detail_ext_color_selector),
        "interior_color": _safe_text(soup, config.detail_int_color_selector),
        "engine": _safe_text(soup, config.detail_engine_selector),
        "transmission": _safe_text(soup, config.detail_transmission_selector),
        "drivetrain": _safe_text(soup, config.detail_drivetrain_selector),
        "fuel_type": _safe_text(soup, config.detail_fuel_type_selector),
        "mpg": _safe_text(soup, config.detail_mpg_selector),
        "stock_type": _safe_text(soup, config.detail_stock_type_selector) or (
            "Used" if site_key == "carmax" else ""
        ),
        "seller_name": _safe_text(soup, config.detail_seller_name_selector) or (
            "CarMax" if site_key == "carmax" else ""
        ),
        "seller_address": _safe_text(soup, config.detail_seller_address_selector),
        "phone_number": phone,
        "features": _safe_texts(soup, config.detail_feature_selector),
        "image_urls": _extract_gallery_urls(soup, detail_url, config),
    }


def fetch_listing_detail(driver, url: str, timeout: int = 10) -> Dict[str, Any]:
    site_key = detect_site_key(url)
    if not site_key:
        return {"url": url, "source": "unknown"}

    config = SITE_CONFIG[site_key]
    try:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.support.ui import WebDriverWait

        driver.get(url)
        if config.detail_wait_selector:
            try:
                WebDriverWait(driver, timeout).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, config.detail_wait_selector))
                )
            except Exception:
                pass
        else:
            time.sleep(3)
    except Exception:
        return {"url": url, "source": config.display_name}

    soup = bs(driver.page_source, "html.parser")
    try:
        return _extract_detail(soup, site_key, url)
    except Exception:
        return {"url": url, "source": config.display_name}


def scrape_site_url(
    url: str,
    max_pages: int = 2,
    headless: bool = True,
    fetch_details: bool = True,
    detail_pause: float = 0.1,
) -> List[Dict[str, Any]]:
    site_key = detect_site_key(url)
    if not site_key:
        return []

    try:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.support.ui import WebDriverWait
    except Exception:
        return []

    config = SITE_CONFIG[site_key]
    driver = None
    try:
        driver = _make_driver(headless=headless)
        listings: List[Dict[str, Any]] = []
        seen_urls: set[str] = set()

        for page in range(1, max_pages + 1):
            page_url = _build_page_url(url, config, page)
            driver.get(page_url)
            try:
                WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, config.wait_selector)))
            except Exception:
                time.sleep(2)

            soup = bs(driver.page_source, "html.parser")
            tags = soup.select(config.listing_selector)
            if not tags and page == 1:
                break
            if not tags:
                continue

            for tag in tags:
                record = _extract_listing(tag, site_key, page_url)
                if not record:
                    continue
                listing_url = record.get("url")
                if listing_url in seen_urls:
                    continue
                seen_urls.add(listing_url)
                listings.append(record)

        if not fetch_details:
            return listings

        enriched: List[Dict[str, Any]] = []
        for record in listings:
            detail = fetch_listing_detail(driver, record["url"])
            merged = {**record, **{k: v for k, v in detail.items() if v not in (None, "", [], 0)}}
            if not merged.get("image_urls") and record.get("thumbnail_url"):
                merged["image_urls"] = [record["thumbnail_url"]]
            enriched.append(merged)
            time.sleep(detail_pause)

        return enriched
    except Exception:
        return []
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass


def scrape_multi_site_from_urls(
    urls: List[str],
    max_pages: int = 2,
    headless: bool = True,
    fetch_details: bool = True,
) -> List[Dict[str, Any]]:
    all_rows: List[Dict[str, Any]] = []
    for raw_url in urls:
        url = (raw_url or "").strip()
        if not url:
            continue
        all_rows.extend(
            scrape_site_url(url, max_pages=max_pages, headless=headless, fetch_details=fetch_details)
        )
    return all_rows


def to_dataframe(rows: List[Dict[str, Any]]):
    import pandas as pd

    columns = [
        "source", "url", "title", "year", "make", "model", "trim",
        "asking_price", "mileage", "vin", "exterior_color", "interior_color",
        "engine", "transmission", "drivetrain", "fuel_type", "mpg",
        "stock_type", "seller_name", "seller_address", "phone_number",
        "features", "image_urls", "thumbnail_url",
    ]
    df = pd.DataFrame(rows)
    for col in columns:
        if col not in df.columns:
            df[col] = None
    return df[columns]


def download_images(rows: List[Dict[str, Any]], out_dir: str = "data/images", max_per_listing: int | None = None):
    import os
    import requests

    os.makedirs(out_dir, exist_ok=True)
    saved: Dict[str, List[str]] = {}

    for record in rows:
        url = record.get("url", "")
        images = record.get("image_urls") or []
        if max_per_listing:
            images = images[:max_per_listing]

        listing_id = re.sub(r"[^a-zA-Z0-9]+", "_", url).strip("_")[-60:] or "listing"
        listing_dir = os.path.join(out_dir, listing_id)
        os.makedirs(listing_dir, exist_ok=True)

        saved_paths = []
        for i, img_url in enumerate(images, start=1):
            try:
                resp = requests.get(img_url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                resp.raise_for_status()
                ext = "jpg"
                if "." in img_url.split("/")[-1]:
                    ext = img_url.split("/")[-1].split(".")[-1].split("?")[0][:4] or "jpg"
                path = os.path.join(listing_dir, f"{i}.{ext}")
                with open(path, "wb") as f:
                    f.write(resp.content)
                saved_paths.append(path)
            except Exception:
                pass

        saved[listing_id] = saved_paths

    return saved
