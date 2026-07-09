from __future__ import annotations

from typing import Any, Dict


def fetch_oem_ceiling(make: str, model: str, year: int, trim: str | None = None) -> Dict[str, Any]:
    """Return a rough CPO ceiling benchmark for an EV."""
    base = 36000 if make.lower() == "tesla" else 33000
    return {
        "oem_cpo_price": base,
        "warranty_months": 36,
        "certified_condition_score": 88,
        "price_gap_pct": 8.0,
    }
