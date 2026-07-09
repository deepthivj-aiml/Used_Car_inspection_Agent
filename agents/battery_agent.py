from __future__ import annotations

from typing import Any, Dict

from mcp_server.tools.battery_tool import estimate_battery_health


def run_battery_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    scores: Dict[str, Dict[str, Any]] = {}
    for listing in state.get("raw_listings", []):
        listing_id = listing.get("listing_id", listing.get("source", "listing"))
        scores[listing_id] = estimate_battery_health(
            make=state["make"],
            model=state["model"],
            year=state["year"],
            reported_range_miles=listing.get("reported_range_miles", 240),
            vin=listing.get("vin"),
        )
    state["battery_scores"] = scores
    return state
