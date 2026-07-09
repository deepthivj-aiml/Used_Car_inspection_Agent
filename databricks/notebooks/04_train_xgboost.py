from __future__ import annotations

from typing import Any, Dict, List

from models.price_model import train_price_model


def train_model(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return train_price_model(rows)
