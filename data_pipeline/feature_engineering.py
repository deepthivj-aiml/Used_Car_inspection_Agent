from __future__ import annotations

from typing import Any, Dict, List


def add_features(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    enriched: List[Dict[str, Any]] = []
    for row in rows:
        mileage = int(row.get("mileage", 0))
        price = float(row.get("asking_price", 0))
        vehicle_age_years = max(1, int(row.get("year", 2020)) - 2020 + 1)
        price_per_mile = round(price / max(1, mileage), 2)
        enriched_row = dict(row)
        enriched_row["vehicle_age_years"] = vehicle_age_years
        enriched_row["price_per_mile"] = price_per_mile
        enriched_row["battery_tier"] = "A" if row.get("reported_range_miles", 0) > 250 else "B"
        enriched.append(enriched_row)
    return enriched
