from __future__ import annotations

from typing import Any, Dict


def estimate_battery_health(make: str, model: str, year: int, reported_range_miles: float, vin: str | None = None) -> Dict[str, Any]:
    """Estimate battery health from the reported usable range versus a model-specific baseline."""
    baseline_range = 260 if "Model" in model else 240
    health_pct = (reported_range_miles / baseline_range) * 100
    tier = "A" if health_pct > 90 else "B" if health_pct > 80 else "C"
    replace_flag = health_pct < 80
    return {
        "battery_health_pct": round(health_pct, 1),
        "tier": tier,
        "replace_flag": replace_flag,
        "estimated_true_range": round(reported_range_miles, 1),
    }
