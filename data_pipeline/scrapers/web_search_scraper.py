"""
Multi-source web scraper for used car listings.
Supports: Autotrader (direct HTTP), DuckDuckGo (fallback), Google (fallback with Selenium).
"""
from __future__ import annotations

from html import unescape
import re
from typing import Any, Dict, List
from urllib.parse import quote_plus, urljoin
from urllib.request import Request, urlopen

from data_pipeline.scrapers.serpapi_client import search_serpapi


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _extract_numeric_signals(text: str) -> Dict[str, str]:
    normalized = _clean_text(text)
    price = ""
    mileage = ""
    rating = ""
    review_count = ""

    price_match = re.search(r"\$\s*([0-9,]+)", normalized)
    if price_match:
        price = f"${price_match.group(1)}"

    mileage_match = re.search(r"([0-9,]+)\s*(?:miles|mi)\b", normalized, flags=re.I)
    if mileage_match:
        mileage = f"{mileage_match.group(1)} mi"

    rating_match = re.search(
        r"(?:rated|rating|stars?)\s*[:\-]?\s*([0-5](?:\.[0-9])?)|([0-5](?:\.[0-9])?)\s*(?:/\s*5|stars?)",
        normalized,
        flags=re.I,
    )
    if rating_match:
        rating = rating_match.group(1) or rating_match.group(2) or ""

    review_match = re.search(r"\(?([0-9,]{2,})\)?\s*(?:reviews?|ratings?)", normalized, flags=re.I)
    if review_match:
        review_count = review_match.group(1)

    return {
        "price": price,
        "mileage": mileage,
        "rating": rating,
        "review_count": review_count,
    }


def _fetch_page_preview(url: str, timeout: int = 15) -> Dict[str, Any]:
    """Fetch page metadata for real listing previews.

    Returns og:title, og:image, and description when available.
    """
    try:
        request = Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urlopen(request, timeout=timeout) as response:
            html = response.read().decode("utf-8", errors="ignore")
            final_url = response.geturl()
    except Exception:
        return {"title": "", "image_urls": [], "summary": ""}

    def _meta(pattern: str) -> str:
        match = re.search(pattern, html, flags=re.I | re.S)
        return _clean_text(unescape(match.group(1))) if match else ""

    title = _meta(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']')
    description = _meta(r'<meta[^>]+(?:property=["\']og:description["\']|name=["\']description["\'])["\'][^>]+content=["\']([^"\']+)["\']')
    image = _meta(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']')

    if image:
        image = urljoin(final_url, image)

    return {
        "title": title,
        "summary": description,
        "image_urls": [image] if image else [],
    }


def resolve_product_preview(product_url: str, api_key: str | None = None) -> Dict[str, Any]:
    """Resolve a blocked product URL into a displayable preview.

    Uses SerpAPI search and shopping results so we can recover the product
    title, price, seller, and a thumbnail even when the source page is blocked.
    """
    if not product_url:
        return {}

    preview: Dict[str, Any] = {
        "url": product_url,
        "title": "",
        "summary": "",
        "image_urls": [],
        "seller": "",
        "price": "",
        "mileage": "",
        "rating": "",
        "review_count": "",
    }

    query_candidates = [
        f'"{product_url}"',
        product_url,
    ]

    title_hint = ""
    summary_hint = ""
    for query in query_candidates:
        results = search_serpapi(query, api_key=api_key, num=3, engine="google")
        if not results:
            continue
        first = results[0]
        title_hint = first.get("title") or title_hint
        summary_hint = first.get("snippet") or summary_hint
        preview["title"] = title_hint
        preview["summary"] = summary_hint
        break

    shopping_query = preview["title"] or title_hint or product_url
    shopping_results = search_serpapi(shopping_query, api_key=api_key, num=3, engine="google_shopping")
    if shopping_results:
        shopping = shopping_results[0]
        if shopping.get("title"):
            preview["title"] = shopping["title"]
        if shopping.get("snippet"):
            preview["seller"] = shopping["snippet"]
        if shopping.get("image_urls"):
            preview["image_urls"] = shopping["image_urls"]

        # Try to pull a price from the shopping title/snippet if it exists.
        shopping_signals = _extract_numeric_signals(" ".join([shopping.get("title", ""), shopping.get("snippet", "")]))
        if shopping_signals.get("price"):
            preview["price"] = shopping_signals["price"]
        if shopping_signals.get("mileage"):
            preview["mileage"] = shopping_signals["mileage"]
        if shopping_signals.get("rating"):
            preview["rating"] = shopping_signals["rating"]
        if shopping_signals.get("review_count"):
            preview["review_count"] = shopping_signals["review_count"]

    # Fallback extraction from summary text (e.g., "for $20990 with 23338 miles").
    fallback_text = " ".join([preview.get("summary", ""), preview.get("title", "")])
    fallback_signals = _extract_numeric_signals(fallback_text)
    if not preview.get("price") and fallback_signals.get("price"):
        preview["price"] = fallback_signals["price"]
    if not preview.get("mileage") and fallback_signals.get("mileage"):
        preview["mileage"] = fallback_signals["mileage"]
    if not preview.get("rating") and fallback_signals.get("rating"):
        preview["rating"] = fallback_signals["rating"]
    if not preview.get("review_count") and fallback_signals.get("review_count"):
        preview["review_count"] = fallback_signals["review_count"]

    if not preview.get("seller"):
        if "carvana.com" in product_url:
            preview["seller"] = "Carvana"

    if not preview["image_urls"]:
        fallback_image = "https://placehold.co/1200x800?text=Car+photo+unavailable"
        preview["image_urls"] = [fallback_image]

    return preview


def scrape_autotrader_listings(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
    """Scrape Autotrader listings using direct HTTP (no browser, no CAPTCHA)."""
    try:
        url = f"https://www.autotrader.com/cars-for-sale/{year}/{make.lower()}/{model.lower().replace(' ', '-')}"
        request = Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urlopen(request, timeout=15) as response:
            html = response.read().decode("utf-8", errors="ignore")

        listings: List[Dict[str, Any]] = []
        for match in re.finditer(r'href="([^"]*?/cars/[^"]+)"[^>]*title="([^"]+)"', html, flags=re.I):
            url_fragment, title = match.groups()
            if not url_fragment.startswith("http"):
                url_fragment = f"https://www.autotrader.com{url_fragment}"

            price_match = re.search(r"\$([0-9,]+)", title)
            price = int(price_match.group(1).replace(",", "")) if price_match else 0

            location_match = re.search(rf"{region}", title, flags=re.I)
            location = region if location_match else ""

            listings.append({
                "source": "Autotrader",
                "make": make,
                "model": model,
                "year": year,
                "asking_price": price,
                "mileage": 0,
                "location": location,
                "url": url_fragment,
                "title": title,
                "image_urls": [],
            })
            if len(listings) >= 10:
                break

        return listings
    except Exception:
        return []


def _enrich_real_listing(result: Dict[str, Any]) -> Dict[str, Any]:
    preview = _fetch_page_preview(result.get("url", ""))
    if preview.get("title"):
        result["title"] = preview["title"]
    if preview.get("summary") and not result.get("snippet"):
        result["snippet"] = preview["summary"]
    if preview.get("image_urls"):
        result["image_urls"] = preview["image_urls"]
    elif not result.get("image_urls"):
        result["image_urls"] = []
    return result


def search_best_source(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> List[Dict[str, Any]]:
    """Try Autotrader first (fastest, no browser), then DuckDuckGo (most reliable)."""
    from data_pipeline.scrapers.google_search_scraper import search_duckduckgo_for_used_cars

    autotrader_results = scrape_autotrader_listings(make, model, year, mileage_max, region, budget)
    if autotrader_results and len(autotrader_results) >= 3:
        return [_enrich_real_listing(result) for result in autotrader_results]

    duckduckgo_results = search_duckduckgo_for_used_cars(make, model, year, mileage_max, region, budget, result_limit=10)
    enriched: List[Dict[str, Any]] = []
    for result in duckduckgo_results:
        url = result.get("url")
        if not url:
            continue
        listing = {
            "source": result.get("source", "Web Search"),
            "make": make,
            "model": model,
            "year": year,
            "asking_price": int(budget),
            "mileage": 0,
            "location": region,
            "url": url,
            "title": result.get("title"),
            "image_urls": [],
        }
        preview = _fetch_page_preview(url)
        if preview.get("title"):
            listing["title"] = preview["title"]
        if preview.get("summary"):
            listing["summary"] = preview["summary"]
        if preview.get("image_urls"):
            listing["image_urls"] = preview["image_urls"]
        enriched.append(listing)

    return enriched or [
        {
            "source": result.get("source", "Web Search"),
            "make": make,
            "model": model,
            "year": year,
            "asking_price": int(budget),
            "mileage": 0,
            "location": region,
            "url": result.get("url"),
            "title": result.get("title"),
            "image_urls": [],
        }
        for result in duckduckgo_results
        if result.get("url")
    ]
