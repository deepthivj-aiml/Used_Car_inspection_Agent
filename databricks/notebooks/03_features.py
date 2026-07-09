from __future__ import annotations

from typing import Any, Dict, List

from data_pipeline.preprocess import normalize_listings
from data_pipeline.feature_engineering import add_features


def build_features(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized = normalize_listings(rows)
    return add_features(normalized)
