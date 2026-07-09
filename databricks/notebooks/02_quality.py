from __future__ import annotations

from typing import Any, Dict, List

from data_pipeline.data_quality import validate_listings, deduplicate_rows


def quality_check(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    clean_rows, invalid_rows = validate_listings(rows)
    if invalid_rows:
        print(f"Dropped {len(invalid_rows)} invalid rows")
    return deduplicate_rows(clean_rows)
