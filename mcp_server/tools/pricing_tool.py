from __future__ import annotations

from typing import Any, Dict

from models.price_model import predict_fair_value


def price_listing(vehicle_age_years: int, mileage: int, condition_score: float, battery_health_pct: float, days_on_market: int, price_per_mile: float) -> Dict[str, Any]:
    """Call a local price model and return a fair-value estimate."""
    fair_value = predict_fair_value(
        vehicle_age_years=vehicle_age_years,
        mileage=mileage,
        condition_score=condition_score,
        battery_health_pct=battery_health_pct,
        days_on_market=days_on_market,
        price_per_mile=price_per_mile,
    )
    return {
        "fair_value": round(fair_value, 2),
        "low": round(fair_value * 0.93, 2),
        "high": round(fair_value * 1.07, 2),
        "source": "databricks_xgboost_v1",
    }
