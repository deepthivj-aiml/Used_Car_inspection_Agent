from __future__ import annotations

from functools import lru_cache
from typing import Tuple
import requests


@lru_cache(maxsize=1024)
def check_url_head(url: str, timeout: int = 5) -> Tuple[int, str]:
    """Perform a HEAD request and return (status_code, content_type).

    This is a lightweight helper used by the dashboard to validate whether a
    listing URL resolves to an HTML page. It caches results to reduce repeat
    network requests during a session.
    """
    try:
        r = requests.head(url, allow_redirects=True, timeout=timeout)
        return r.status_code, r.headers.get("content-type", "")
    except Exception:
        return 0, ""
