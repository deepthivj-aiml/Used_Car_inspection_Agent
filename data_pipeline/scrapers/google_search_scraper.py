from __future__ import annotations

import os
import re
from html import unescape
from typing import Any, Dict, List

from data_pipeline.scrapers.serpapi_client import search_serpapi
from urllib.parse import parse_qs, quote_plus, unquote, urlparse
from urllib.request import Request, urlopen


def _extract_listing_details(text: str) -> Dict[str, str]:
    """Extract basic listing fields from a visible Google result card text."""
    normalized = re.sub(r"\s+", " ", text or "").strip()
    price = None
    mileage = None
    source = None
    location = None

    price_match = re.search(r"\$([0-9,]+)", normalized)
    if price_match:
        price = f"${price_match.group(1)}"

    mileage_match = re.search(r"([0-9,]+)\s*(k|k\s*mi|mi|miles)", normalized, flags=re.I)
    if mileage_match:
        suffix = mileage_match.group(2).lower().replace("miles", "mi").strip()
        if suffix == "k":
            suffix = "k mi"
        elif suffix == "kmi":
            suffix = "k mi"
        elif suffix == "mi":
            suffix = " mi"
        mileage = f"{mileage_match.group(1)}{suffix}"

    if " from " in normalized.lower():
        source_match = re.search(r"from\s+(.+?)(?:\s+[•·\-|–]|$)", normalized, flags=re.I)
        if source_match:
            source = source_match.group(1).strip(" •·-|–")

    # Try to infer a location from the tail of the string if it is a place name
    fragments = [frag.strip() for frag in re.split(r"\s+from\s+", normalized, flags=re.I) if frag.strip()]
    if fragments:
        tail = fragments[-1]
        if re.search(r"[A-Za-z]", tail):
            location = tail.split(" ")[-1].strip(".,")

    return {
        "price": price or "",
        "mileage": mileage or "",
        "source": source or "",
        "location": location or "",
    }


def build_google_search_query(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> str:
    """Build a targeted Google query for used-car listings."""
    return (
        f'"used {make} {model}" {year} '
        f'"{region}" mileage under {mileage_max} budget under ${int(budget)} '
        f'"for sale" site:carvana.com OR site:autotrader.com OR site:cars.com OR site:cargurus.com'
    )


def build_web_search_query(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> str:
    """Build a generic web search query for used-car listings."""
    return (
        f"used {make} {model} {year} {region} mileage under {mileage_max} "
        f"budget under {int(budget)} for sale"
    )


def _decode_duckduckgo_redirect(href: str) -> str:
    href = unescape(href or "")
    if href.startswith("//"):
        href = f"https:{href}"
    parsed = urlparse(href)
    query_params = parse_qs(parsed.query)
    target = query_params.get("uddg") or query_params.get("u")
    if target:
        return unquote(target[0])
    return href


def parse_duckduckgo_search_results(html: str) -> List[Dict[str, str]]:
    """Parse DuckDuckGo HTML search results for used car listing links."""
    results: List[Dict[str, str]] = []
    for match in re.finditer(
        r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
        html,
        flags=re.I | re.S,
    ):
        href, title_html = match.groups()
        title = _clean_text(unescape(re.sub(r"<[^>]+>", "", title_html)))
        url = _decode_duckduckgo_redirect(href)
        if not title or not url:
            continue

        snippet = ""
        tail = html[match.end() : match.end() + 800]
        snippet_match = re.search(
            r'<div[^>]*class="result__snippet"[^>]*>(.*?)</div>',
            tail,
            flags=re.I | re.S,
        )
        if snippet_match:
            snippet = _clean_text(unescape(re.sub(r"<[^>]+>", "", snippet_match.group(1))))

        results.append({"title": title, "url": url, "snippet": snippet or title, "source": "duckduckgo"})
        if len(results) >= 8:
            break

    return results


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def parse_google_search_results(html: str) -> List[Dict[str, str]]:
    """Parse a limited subset of Google search result cards from HTML."""
    results: List[Dict[str, str]] = []
    for block in re.finditer(r"<div class=\"g\"[^>]*>(.*?)</div>\s*</div>", html, flags=re.S):
        chunk = block.group(1)
        anchor_match = re.search(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', chunk, flags=re.S)
        title_match = re.search(r'<h3[^>]*>(.*?)</h3>', chunk, flags=re.S)
        if not (anchor_match and title_match):
            continue
        title = _clean_text(re.sub(r'<[^>]+>', '', title_match.group(1)))
        snippet = _clean_text(re.sub(r'<[^>]+>', '', re.sub(r'.*?<span[^>]*>(.*?)</span>', r'\1', chunk, flags=re.S)))
        href = anchor_match.group(1)
        if href.startswith('/url?q='):
            parsed = urlparse(href)
            query_params = parse_qs(parsed.query)
            href = query_params.get('q', [href])[0]
        if title and href:
            results.append({"title": title, "url": href, "snippet": snippet or "No snippet available"})
            if len(results) >= 8:
                break
    return results


def search_google_for_used_cars(make: str, model: str, year: int, mileage_max: int, region: str, budget: float, result_limit: int = 5) -> List[Dict[str, Any]]:
    """Use Selenium to search Google and return visible result cards for used car listings."""
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    query = build_google_search_query(make, model, year, mileage_max, region, budget)
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1440,1200")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-software-rasterizer")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")

    driver: webdriver.Chrome | None = None
    try:
        driver = webdriver.Chrome(options=options)
        driver.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
                          "window.navigator.chrome = { runtime: {} };"
                          "Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3,4,5]});"
                          "Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});"
            },
        )
        driver.get("https://www.google.com")
        search_box = WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.NAME, "q")))
        search_box.clear()
        search_box.send_keys(query)
        search_box.submit()
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.g, a[href], [role='heading']")))
        driver.execute_script("window.scrollTo(0, 800);")
        page_source = driver.page_source
        if re.search(r"recaptcha|unusual traffic|sorry.*your computer|detected.*traffic", page_source, flags=re.I):
            return [{
                "title": "Google search blocked",
                "url": "",
                "snippet": "Google returned a CAPTCHA page and blocked automated Selenium access.",
                "price": "",
                "mileage": "",
                "source": "google",
                "location": "",
            }]

        result_blocks = driver.find_elements(By.CSS_SELECTOR, "div.g")
        seen: set[str] = set()
        results: List[Dict[str, Any]] = []
        for block in result_blocks:
            try:
                anchor = block.find_element(By.CSS_SELECTOR, "a[href]")
                href = anchor.get_attribute("href") or ""
                if href.startswith("/url?q="):
                    parsed = urlparse(href)
                    query_params = parse_qs(parsed.query)
                    href = query_params.get('q', [href])[0]
                if not href or href.startswith("https://www.google.com") or href.startswith("javascript:"):
                    continue
                title = anchor.text.strip()
                if not title:
                    title = block.find_element(By.CSS_SELECTOR, "h3").text.strip()
                snippet = ""
                try:
                    snippet = block.find_element(By.CSS_SELECTOR, ".IsZvec, .VwiC3b, .s3v9rd").text.strip()
                except Exception:
                    snippet = block.text.strip()
            except Exception:
                continue

            text = " ".join((title + " " + snippet).split())
            if not title or not href:
                continue
            if not re.search(r"Tesla|Model|used|mi|\$|from|CarGurus|Autotrader|Cars.com|CarMax|TrueCar|Ever|Lexus|AutoNation", text, flags=re.I):
                continue
            if href in seen:
                continue
            seen.add(href)
            details = _extract_listing_details(text)
            results.append({
                "title": title[:180],
                "url": href,
                "snippet": snippet or text,
                "price": details["price"],
                "mileage": details["mileage"],
                "source": "google",
                "location": details["location"],
            })
            if len(results) >= result_limit:
                break

        if results:
            return results

        html = driver.page_source
        results = parse_google_search_results(html)
        for result in results:
            result["source"] = "google"
        return results[:result_limit]
    except Exception as exc:  # pragma: no cover - runtime dependent
        return [{"title": "Google search failed", "url": "", "snippet": str(exc), "source": "google"}]
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass


def search_duckduckgo_for_used_cars(make: str, model: str, year: int, mileage_max: int, region: str, budget: float, result_limit: int = 5) -> List[Dict[str, Any]]:
    """Use DuckDuckGo HTML search to return visible result links for used car listings."""
    try:
        query = build_web_search_query(make, model, year, mileage_max, region, budget)
        encoded_query = quote_plus(query)
        url = f"https://html.duckduckgo.com/html?q={encoded_query}"
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=20) as response:
            html = response.read().decode("utf-8", errors="ignore")

        return parse_duckduckgo_search_results(html)[:result_limit]
    except Exception as exc:  # pragma: no cover - runtime dependent
        return [{"title": "DuckDuckGo search failed", "url": "", "snippet": str(exc), "source": "duckduckgo"}]


def search_web_for_used_cars(make: str, model: str, year: int, mileage_max: int, region: str, budget: float, engine: str = "auto", result_limit: int = 5) -> List[Dict[str, Any]]:
    """Search the web for used-car listings using the preferred search engine and fall back when needed."""
    engine_choice = (engine or "auto").lower()
    if engine_choice in ("duckduckgo", "ddg"):
        return search_duckduckgo_for_used_cars(make, model, year, mileage_max, region, budget, result_limit=result_limit)

    if engine_choice in ("serpapi", "serp", "s"):
        # Try SerpAPI first (requires SERPAPI_KEY env var)
        query = build_web_search_query(make, model, year, mileage_max, region, budget)
        serp_key = os.getenv("SERPAPI_KEY")
        serp_results = []
        if serp_key:
            serp_results = search_serpapi(query, serp_key, num=result_limit, engine="google_shopping")
            if not serp_results:
                serp_results = search_serpapi(query, serp_key, num=result_limit, engine="google")
        if serp_results:
            return serp_results[:result_limit]
        # fallback to DuckDuckGo
        return search_duckduckgo_for_used_cars(make, model, year, mileage_max, region, budget, result_limit=result_limit)

    if engine_choice in ("google", "g", "auto", "web", "default"):
        # Prefer SerpAPI when available to avoid CAPTCHA; otherwise try Selenium Google then DuckDuckGo
        query = build_web_search_query(make, model, year, mileage_max, region, budget)
        serp_key = os.getenv("SERPAPI_KEY")
        if serp_key:
            serp_results = search_serpapi(query, serp_key, num=result_limit, engine="google_shopping")
            if not serp_results:
                serp_results = search_serpapi(query, serp_key, num=result_limit, engine="google")
            if serp_results:
                return serp_results[:result_limit]

        google_results = search_google_for_used_cars(make, model, year, mileage_max, region, budget, result_limit=result_limit)
        if google_results and google_results[0].get("title") != "Google search blocked" and any(result.get("url") for result in google_results):
            return google_results
        return search_duckduckgo_for_used_cars(make, model, year, mileage_max, region, budget, result_limit=result_limit)

    return search_duckduckgo_for_used_cars(make, model, year, mileage_max, region, budget, result_limit=result_limit)
