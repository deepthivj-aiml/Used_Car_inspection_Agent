from __future__ import annotations

from typing import Any, Dict, List

from models.bargain_scorer import calculate_bargain_metrics, build_ranked_report


def run_comparator_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    ranked = build_ranked_report(
        listings=state.get("raw_listings", []),
        fair_values=state.get("fair_values", {}),
        vision_scores=state.get("vision_scores", {}),
        battery_scores=state.get("battery_scores", {}),
        oem_cpo=state.get("oem_cpo", {}),
        budget=state.get("budget", 0.0),
    )
    state["final_report"] = ranked
    state["best_pick"] = ranked[0] if ranked else {}
    return state
