from __future__ import annotations

from typing import Any, Dict

from mcp_server.tools.pricing_tool import price_listing


def run_price_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    fair_values: Dict[str, Dict[str, Any]] = {}
    fallback_mileage = max(10000, int(state.get("mileage_max", 60000)) // 2)

    for listing in state.get("raw_listings", []):
        listing_id = listing.get("listing_id", listing.get("source", "listing"))
        asking_price = float(listing.get("asking_price", 0) or 0)
        mileage = int(listing.get("mileage", 0) or 0)
        if mileage <= 0:
            mileage = fallback_mileage

        # Keep model input in a stable range when source mileage data is sparse.
        price_per_mile = asking_price / 500.0 if asking_price > 0 else 0.0

        fair_values[listing_id] = price_listing(
            vehicle_age_years=max(1, state["year"] - 2020),
            mileage=mileage,
            condition_score=state["vision_scores"].get(listing_id, {}).get("condition_score", 70),
            battery_health_pct=state["battery_scores"].get(listing_id, {}).get("battery_health_pct", 85),
            days_on_market=listing.get("days_on_market", 30),
            price_per_mile=price_per_mile,
        )
    state["fair_values"] = fair_values
    return state
