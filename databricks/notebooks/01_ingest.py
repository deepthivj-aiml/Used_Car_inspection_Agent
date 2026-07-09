from __future__ import annotations

from typing import Any, Dict, List


def ingest_raw_listings(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Simulate bronze ingestion into Delta by returning rows unchanged."""
    return rows
