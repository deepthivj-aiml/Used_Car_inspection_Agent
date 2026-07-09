from __future__ import annotations

import json
import os
from typing import Any, Dict, List
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def search_serpapi(query: str, api_key: str | None = None, num: int = 10, timeout: int = 10, engine: str = "google") -> List[Dict[str, Any]]:
    """Query SerpAPI and return a list of organic results.

    Returns empty list on error or missing API key.
    """
    if not api_key:
        api_key = os.getenv("SERPAPI_KEY")
    if not api_key:
        return []

    params = {
        "engine": engine,
        "q": query,
        "num": num,
        "api_key": api_key,
    }
    try:
        url = "https://serpapi.com/search.json?" + urlencode(params)
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8", errors="ignore"))
        shopping = data.get("shopping_results") or []
        organic = data.get("organic_results") or data.get("organic") or []
        results: List[Dict[str, Any]] = []
        for item in shopping + organic:
            title = item.get("title") or item.get("product_title") or ""
            link = item.get("link") or item.get("product_link") or item.get("url") or item.get("destination") or ""
            snippet = item.get("snippet") or item.get("snippet_highlighted") or item.get("description") or item.get("source") or ""
            thumbnail = item.get("thumbnail") or item.get("image") or item.get("thumbnail_image") or ""
            result: Dict[str, Any] = {
                "title": title,
                "url": link,
                "snippet": snippet,
                "source": "serpapi",
                "image_urls": [thumbnail] if thumbnail else [],
            }
            if link:
                results.append(result)
            if len(results) >= num:
                break
        return results
    except Exception:
        return []
