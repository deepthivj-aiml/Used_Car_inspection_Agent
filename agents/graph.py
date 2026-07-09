from __future__ import annotations

from typing import Any, Dict, List

from agents.scraper_agent import run_scraper_agent
from agents.vision_agent import run_vision_agent
from agents.battery_agent import run_battery_agent
from agents.oem_agent import run_oem_agent
from agents.price_agent import run_price_agent
from agents.comparator_agent import run_comparator_agent


DEFAULT_STATE: Dict[str, Any] = {
    "make": "Tesla",
    "model": "Model Y",
    "year": 2022,
    "mileage_max": 60000,
    "region": "California",
    "budget": 32000.0,
    "raw_listings": [],
    "vision_scores": {},
    "battery_scores": {},
    "oem_cpo": {},
    "fair_values": {},
    "final_report": [],
    "best_pick": {},
}


def run_vericheck_workflow(user_inputs: Dict[str, Any]) -> Dict[str, Any]:
    """Run the VeriCheck workflow as a simple deterministic pipeline."""
    state = {**DEFAULT_STATE, **user_inputs}
    state = run_scraper_agent(state)
    state = run_vision_agent(state)
    state = run_battery_agent(state)
    state = run_oem_agent(state)
    state = run_price_agent(state)
    state = run_comparator_agent(state)
    return state
