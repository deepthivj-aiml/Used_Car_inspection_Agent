from __future__ import annotations

from typing import Any, Dict, List

from mcp_server.tools.vision_tool import analyze_listing_images


def batch_vision_scores(rows: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    scores: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        listing_id = row.get("listing_id", "listing")
        scores[listing_id] = analyze_listing_images(row.get("image_urls", [None])[0], listing_id)
    return scores
