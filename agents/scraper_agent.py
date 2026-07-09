from __future__ import annotations

from typing import Any, Dict

from mcp_server.tools.scraper_tool import scrape_listings


def run_scraper_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    listings = scrape_listings(
        make=state["make"],
        model=state["model"],
        year=state["year"],
        mileage_max=state["mileage_max"],
        region=state["region"],
        budget=state["budget"],
        input_urls=state.get("input_urls", []),
    )
    state["raw_listings"] = listings
    return state
