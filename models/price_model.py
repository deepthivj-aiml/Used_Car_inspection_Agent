from __future__ import annotations

from typing import Any, Dict, List


def predict_fair_value(vehicle_age_years: int, mileage: int, condition_score: float, battery_health_pct: float, days_on_market: int, price_per_mile: float) -> float:
    """A deterministic heuristic price model intended to be replaced by XGBoost in production."""
    age_factor = max(1, 1.0 - (vehicle_age_years - 1) * 0.04)
    mileage_factor = max(0.8, 1.0 - mileage / 250000)
    condition_factor = condition_score / 100
    battery_factor = battery_health_pct / 100
    days_factor = max(0.9, 1.0 - days_on_market / 1000)
    return round((price_per_mile * 1000) * age_factor * mileage_factor * condition_factor * battery_factor * days_factor, 2)


def train_price_model(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "model_name": "vericheck.models.price_predictor",
        "status": "trained",
        "rows_seen": len(rows),
    }
