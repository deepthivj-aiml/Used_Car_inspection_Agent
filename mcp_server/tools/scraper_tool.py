from __future__ import annotations

import os
import re
from urllib.parse import urlparse
from typing import Any, Dict, List

from data_pipeline.scrapers.tesla_scraper import scrape_tesla_listings
from data_pipeline.scrapers.carvana_scraper import scrape_carvana_listings
try:
    from data_pipeline.scrapers.carvana_live_scraper import scrape_carvana_live_listings
except Exception:
    scrape_carvana_live_listings = None
from data_pipeline.scrapers.carmax_scraper import scrape_carmax_listings
from data_pipeline.scrapers.autotrader_scraper import scrape_autotrader_listings
from data_pipeline.scrapers.facebook_scraper import scrape_facebook_listings
from data_pipeline.scrapers.ebay_scraper import scrape_ebay_listings
from data_pipeline.scrapers.google_search_scraper import search_web_for_used_cars
from data_pipeline.scrapers.multi_site_car_scraper import scrape_multi_site_from_urls
from data_pipeline.scrapers.web_search_scraper import resolve_product_preview
from services.ai_clients import summarize_listing_context
from services.url_utils import check_url_head


def _is_placeholder_image(url: str) -> bool:
    candidate = (url or "").lower()
    return any(token in candidate for token in ("placehold.co", "placeholder", "no-image", "no_image", "default"))


def _domain_of(url: str) -> str:
    try:
        return (urlparse(url).netloc or "").lower().replace("www.", "")
    except Exception:
        return ""


def _is_single_vehicle_url(url: str) -> bool:
    try:
        parsed = urlparse(url or "")
        host = (parsed.netloc or "").lower()
        path = (parsed.path or "").lower()
        query = (parsed.query or "").lower()
    except Exception:
        return False

    if not host or not path:
        return False

    # Common detail-page signatures by marketplace.
    if "autotrader.com" in host and "/vehicle/" in path:
        return True
    if "cars.com" in host and "/vehicledetail/" in path:
        return True
    if "cargurus.com" in host and ("listingid=" in query or "/inventorylisting/" in path and "vdp" in path):
        return True
    if "carmax.com" in host and "/car/" in path:
        return True
    if "carvana.com" in host and "/vehicle/" in path:
        return True

    # Generic fallback for other sources with clear listing detail paths.
    detail_tokens = ("/vehicle/", "/vehicledetail/", "/car/")
    return any(token in path for token in detail_tokens)


def _to_int(value: Any, default: int = 0) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        match = re.search(r"([0-9][0-9,]*)", value)
        if match:
            return int(match.group(1).replace(",", ""))
    return default


def _to_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        match = re.search(r"([0-9]+(?:\.[0-9]+)?)", value)
        if match:
            return float(match.group(1))
    return default


def _normalize_listing(
    listing: Dict[str, Any],
    make: str,
    model: str,
    year: int,
    region: str,
    budget: float,
    serpapi_key: str | None,
) -> Dict[str, Any]:
    normalized = dict(listing)
    url = normalized.get("url", "")
    preview: Dict[str, Any] = {}

    # Resolve missing details from search/shopping metadata for better grounding.
    if url and (
        not normalized.get("title")
        or not normalized.get("image_urls")
        or not normalized.get("rating")
        or not normalized.get("mileage")
        or not normalized.get("asking_price")
    ):
        preview = resolve_product_preview(url, api_key=serpapi_key)

    title = normalized.get("title") or preview.get("title") or ""
    summary = normalized.get("summary") or normalized.get("snippet") or preview.get("summary") or ""
    image_urls = normalized.get("image_urls") or preview.get("image_urls") or []
    has_real_image = bool(image_urls) and not _is_placeholder_image(image_urls[0])

    # Web search results often use `price` instead of `asking_price`.
    asking_price = _to_int(normalized.get("asking_price"), 0)
    if asking_price <= 0:
        asking_price = _to_int(normalized.get("price"), 0)
    if asking_price <= 0:
        asking_price = _to_int(preview.get("price"), 0)

    mileage = _to_int(normalized.get("mileage"), 0)
    if mileage <= 0:
        mileage = _to_int(preview.get("mileage"), 0)

    rating = _to_float(normalized.get("rating"), 0.0)
    if rating <= 0:
        rating = _to_float(preview.get("rating"), 0.0)

    review_count = _to_int(normalized.get("review_count"), 0)
    if review_count <= 0:
        review_count = _to_int(preview.get("review_count"), 0)

    url_status, content_type = (0, "")
    if url and os.getenv("ENABLE_URL_HEAD_CHECK", "false").lower() in ("1", "true", "yes"):
        url_status, content_type = check_url_head(url, timeout=4)
    domain = _domain_of(url)
    is_single_vehicle_url = _is_single_vehicle_url(url)

    # Confidence is grounded in verifiable signals only.
    confidence_reasons: List[str] = []
    confidence = 0.0
    if 200 <= url_status < 400:
        confidence += 0.35
        confidence_reasons.append("url_reachable")
    elif url_status >= 400:
        confidence -= 0.20
        confidence_reasons.append("url_blocked")
    else:
        confidence_reasons.append("url_unknown")

    if title:
        confidence += 0.20
        confidence_reasons.append("title_present")
    if has_real_image:
        confidence += 0.15
        confidence_reasons.append("real_image_present")
    elif image_urls:
        confidence -= 0.10
        confidence_reasons.append("placeholder_image")

    if asking_price > 0:
        confidence += 0.10
        confidence_reasons.append("price_present")
    if mileage > 0:
        confidence += 0.10
        confidence_reasons.append("mileage_present")
    if rating > 0:
        confidence += 0.10
        confidence_reasons.append("rating_present")
    if review_count > 0:
        confidence += 0.05
        confidence_reasons.append("reviews_present")

    if rating > 0 and review_count == 0:
        confidence -= 0.05
        confidence_reasons.append("rating_without_review_count")

    if content_type and "text/html" not in content_type.lower() and "json" not in content_type.lower():
        confidence -= 0.05
        confidence_reasons.append("unexpected_content_type")

    trusted_domains = {
        "carvana.com",
        "autotrader.com",
        "truecar.com",
        "cars.com",
        "cargurus.com",
        "carmax.com",
        "edmunds.com",
    }
    if domain:
        if any(domain.endswith(td) for td in trusted_domains):
            confidence += 0.05
            confidence_reasons.append("trusted_domain")
        else:
            confidence_reasons.append("untrusted_or_unknown_domain")

    evidence_fields_present = {
        "url_reachable": 200 <= url_status < 400,
        "title": bool(title),
        "summary": bool(summary),
        "real_image": has_real_image,
        "price": asking_price > 0,
        "mileage": mileage > 0,
        "rating": rating > 0,
        "review_count": review_count > 0,
    }

    listing_id = normalized.get("listing_id") or f"{normalized.get('source', 'web')}-{abs(hash(url or title or summary))}"

    return {
        **normalized,
        "listing_id": listing_id,
        "source": normalized.get("source", "web"),
        "make": normalized.get("make", make),
        "model": normalized.get("model", model),
        "year": normalized.get("year", year),
        "location": normalized.get("location", region),
        "title": title,
        "summary": summary,
        "image_urls": image_urls,
        "url": url,
        "asking_price": asking_price,
        "mileage": mileage,
        "rating": round(rating, 2) if rating > 0 else 0.0,
        "review_count": review_count,
        "url_status": url_status,
        "url_content_type": content_type,
        "domain": domain,
        "is_single_vehicle_url": is_single_vehicle_url,
        "confidence": round(max(0.0, min(1.0, confidence)), 2),
        "confidence_reasons": confidence_reasons,
        "evidence_fields_present": evidence_fields_present,
    }


def _enrich_listing(listing: Dict[str, Any], region: str) -> Dict[str, Any]:
    if listing.get("summary"):
        return listing
    if os.getenv("ENABLE_LISTING_SUMMARY", "false").lower() not in ("1", "true", "yes"):
        listing["summary"] = (
            f"{listing.get('year', 'Used')} {listing.get('make', 'EV')} {listing.get('model', 'vehicle')} in {region}, "
            f"{listing.get('mileage', 0)} miles, listed at ${listing.get('asking_price', 0)}."
        )
        return listing
    summary_text = (
        f"Summarize this used EV listing for a buyer: {listing.get('source', 'unknown')} offers a "
        f"{listing.get('year', 2022)} {listing.get('make', 'EV')} {listing.get('model', 'vehicle')} "
        f"with {listing.get('mileage', 0)} miles listed for ${listing.get('asking_price', 0)} in {region}."
    )
    summary = summarize_listing_context(summary_text)
    if summary:
        listing["summary"] = summary
    return listing


def scrape_listings(
    make: str,
    model: str,
    year: int,
    mileage_max: int,
    region: str,
    budget: float,
    input_urls: List[str] | None = None,
) -> List[Dict[str, Any]]:
    """Collect a demo-ready list of used EV listings from public sources."""
    use_live = os.getenv("ENABLE_LIVE_SCRAPING", "false").lower() in ("1", "true", "yes")
    use_demo = os.getenv("ENABLE_DEMO_LISTINGS", "false").lower() in ("1", "true", "yes")
    use_multi_site = os.getenv("ENABLE_MULTI_SITE_SCRAPER", "true").lower() in ("1", "true", "yes")
    multi_site_pages = int(os.getenv("MULTI_SITE_MAX_PAGES", "2"))
    multi_site_headless = os.getenv("MULTI_SITE_HEADLESS", "true").lower() in ("1", "true", "yes")
    multi_site_fetch_details = os.getenv("MULTI_SITE_FETCH_DETAILS", "true").lower() in ("1", "true", "yes")

    sources = []
    if os.getenv("ENABLE_WEB_SEARCH", "true").lower() in ("1", "true", "yes"):
        # Prefer non-browser search by default to keep dashboard runs responsive.
        web_engine = "serpapi" if os.getenv("SERPAPI_KEY") else "duckduckgo"
        web_results = search_web_for_used_cars(make, model, year, mileage_max, region, budget, engine=web_engine, result_limit=10)
        sources.append(lambda *_args, **_kwargs: web_results)

    if use_demo:
        sources.extend([
            scrape_tesla_listings,
            scrape_carvana_listings,
            scrape_carmax_listings,
            scrape_autotrader_listings,
            scrape_facebook_listings,
            scrape_ebay_listings,
        ])

    if use_live:
        # try selenium-based scraper first
        try:
            from data_pipeline.scrapers.carvana_selenium_scraper import scrape_carvana_selenium_listings
        except Exception:
            scrape_carvana_selenium_listings = None

        if scrape_carvana_selenium_listings:
            sources.append(scrape_carvana_selenium_listings)
        elif scrape_carvana_live_listings:
            sources.append(scrape_carvana_live_listings)
        else:
            sources.append(scrape_carvana_listings)

    listings: List[Dict[str, Any]] = []

    if use_multi_site and input_urls:
        listings.extend(
            scrape_multi_site_from_urls(
                input_urls,
                max_pages=multi_site_pages,
                headless=multi_site_headless,
                fetch_details=multi_site_fetch_details,
            )
        )

    for scraper in sources:
        listings.extend(scraper(make, model, year, mileage_max, region, budget))

    serpapi_key = os.getenv("SERPAPI_KEY")
    normalized = [
        _normalize_listing(listing, make, model, year, region, budget, serpapi_key)
        for listing in listings
    ]
    enriched = [_enrich_listing(listing, region) for listing in normalized]
    budget_ceiling = budget * 1.10
    strict_rows = [
        listing
        for listing in enriched
        if listing.get("is_single_vehicle_url")
        and listing.get("asking_price", 0) > 0
        and listing.get("asking_price", 0) <= budget_ceiling
    ]
    return strict_rows
