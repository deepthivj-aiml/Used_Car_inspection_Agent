from __future__ import annotations

from typing import Any, Dict, List, Tuple
import os
import requests


REQUIRED_FIELDS = {"listing_id", "source", "asking_price", "mileage", "location"}


def validate_listings(rows: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Validate records and return clean rows plus failed rows."""
    clean_rows: List[Dict[str, Any]] = []
    invalid_rows: List[Dict[str, Any]] = []
    for row in rows:
        if not REQUIRED_FIELDS.issubset(row.keys()):
            invalid_rows.append(row)
            continue
        if row.get("asking_price", 0) <= 0 or row.get("mileage", 0) < 0:
            invalid_rows.append(row)
            continue
        # Optionally validate that the listing URL resolves to an HTML page
        enable_url_check = os.getenv("ENABLE_URL_VALIDATION", "false").lower() in ("1", "true", "yes")
        if enable_url_check:
            url = row.get("url")
            if url:
                try:
                    r = requests.head(url, allow_redirects=True, timeout=5)
                    status = r.status_code
                    content_type = r.headers.get("content-type", "")
                    if status >= 400 or "html" not in content_type.lower():
                        invalid_rows.append(row)
                        continue
                except Exception:
                    invalid_rows.append(row)
                    continue
        clean_rows.append(row)

    if len(rows) > 0 and len(invalid_rows) / len(rows) > 0.15:
        raise ValueError("Validation threshold exceeded: more than 15% of rows failed")
    return clean_rows, invalid_rows


def deduplicate_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    deduped: List[Dict[str, Any]] = []
    for row in rows:
        key = (row.get("listing_id"), row.get("source"), row.get("asking_price"))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)
    return deduped
