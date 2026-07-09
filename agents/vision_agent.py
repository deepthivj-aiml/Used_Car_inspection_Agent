from __future__ import annotations

from typing import Any, Dict

from mcp_server.tools.vision_tool import analyze_listing_images


def run_vision_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    scores: Dict[str, Dict[str, Any]] = {}
    for listing in state.get("raw_listings", []):
        listing_id = listing.get("listing_id", listing.get("source", "listing"))
        image_url = listing.get("image_urls", [None])[0] if listing.get("image_urls") else None
        scores[listing_id] = analyze_listing_images(image_url=image_url, listing_id=listing_id)
    state["vision_scores"] = scores
    return state
