from __future__ import annotations

from typing import Any, Dict, List


def build_dlt_pipeline() -> Dict[str, Any]:
    return {
        "bronze": ["raw_listings", "raw_images"],
        "silver": ["clean_listings", "vision_scores"],
        "gold": ["ev_listings_gold", "pricing_predictions", "oem_cpo_prices"],
    }
