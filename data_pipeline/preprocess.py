from __future__ import annotations

from typing import Any, Dict, List


def normalize_vehicle_name(make: str, model: str) -> Dict[str, str]:
    return {
        "make": make.strip().title(),
        "model": model.strip().replace("-", " ").title(),
    }


def normalize_listings(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        normalized_row = dict(row)
        normalized_row["make"] = normalized_row.get("make", "Unknown").strip().title()
        normalized_row["model"] = normalized_row.get("model", "Unknown").strip().replace("-", " ").title()
        normalized_row["location"] = normalized_row.get("location", "Unknown").strip()
        normalized.append(normalized_row)
    return normalized
