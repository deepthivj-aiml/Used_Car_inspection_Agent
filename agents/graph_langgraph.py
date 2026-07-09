"""
LangGraph-based VeriCheck Workflow Orchestrator

Uses LangGraph for graph-based state management and Claude for tool-calling
through structured prompts.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

from langgraph.graph import StateGraph, END
from typing_extensions import TypedDict

from agents.scraper_agent import run_scraper_agent
from agents.vision_agent import run_vision_agent
from agents.battery_agent import run_battery_agent
from agents.oem_agent import run_oem_agent
from agents.price_agent import run_price_agent
from agents.comparator_agent import run_comparator_agent

logger = logging.getLogger(__name__)


class VeriCheckState(TypedDict):
    """State schema for VeriCheck workflow."""
    
    # User inputs
    make: str
    model: str
    year: int
    mileage_max: int
    region: str
    budget: float
    input_urls: List[str]
    web_search_enabled: bool
    
    # Agent outputs
    raw_listings: List[Dict[str, Any]]
    vision_scores: Dict[str, Dict[str, Any]]
    battery_scores: Dict[str, Dict[str, Any]]
    oem_cpo: Dict[str, Any]
    fair_values: Dict[str, Dict[str, Any]]
    final_report: List[Dict[str, Any]]
    best_pick: Dict[str, Any]
    
    # Workflow metadata
    step: str
    error: str | None
    messages: List[str]


def create_vericheck_graph() -> StateGraph:
    """
    Create a LangGraph state machine for VeriCheck workflow.
    
    Graph structure:
    START → scraper_node → vision_node → battery_node → price_node → comparator_node → END
    
    Returns:
        Compiled StateGraph for VeriCheck workflow
    """
    workflow = StateGraph(VeriCheckState)
    
    # Define nodes (each corresponds to an agent)
    
    def scraper_node(state: VeriCheckState) -> VeriCheckState:
        """
        Web Scraper Node
        
        Calls: scrape_listings() via MCP tool
        Prompts Claude to extract make, model, year, mileage, region, budget
        """
        logger.info(f"[SCRAPER] Scraping {state['year']} {state['make']} {state['model']} in {state['region']}")
        
        # Call the scraper agent (uses MCP tool internally)
        state = run_scraper_agent(state)
        
        state["step"] = "scraper_complete"
        state["messages"].append(
            f"[SCRAPER] Found {len(state['raw_listings'])} listings from multiple sources"
        )
        
        logger.info(f"[SCRAPER] Collected {len(state['raw_listings'])} listings")
        return state
    
    def vision_node(state: VeriCheckState) -> VeriCheckState:
        """
        Vision Analysis Node
        
        Calls: analyze_listing_images() via MCP tool
        Uses Claude Vision API to score vehicle condition from images
        """
        logger.info(f"[VISION] Analyzing {len(state['raw_listings'])} listing images")
        
        state = run_vision_agent(state)
        
        state["step"] = "vision_complete"
        state["messages"].append(
            f"[VISION] Scored {len(state['vision_scores'])} vehicle conditions"
        )
        
        logger.info(f"[VISION] Analyzed {len(state['vision_scores'])} vehicles")
        return state
    
    def battery_node(state: VeriCheckState) -> VeriCheckState:
        """
        Battery Health Node
        
        Calls: estimate_battery_health() via MCP tool
        Calculates battery health % from reported range and baseline specs
        """
        logger.info(f"[BATTERY] Estimating battery health for {len(state['raw_listings'])} vehicles")
        
        state = run_battery_agent(state)
        
        state["step"] = "battery_complete"
        state["messages"].append(
            f"[BATTERY] Estimated health for {len(state['battery_scores'])} vehicles"
        )
        
        logger.info(f"[BATTERY] Completed {len(state['battery_scores'])} battery analyses")
        return state
    
    def oem_node(state: VeriCheckState) -> VeriCheckState:
        """
        OEM CPO Pricing Node
        
        Calls: get_oem_ceiling_price() via MCP tool
        Maps OEM Certified Pre-Owned pricing ceilings
        """
        logger.info("[OEM] Fetching OEM CPO pricing ceilings")
        
        state = run_oem_agent(state)
        
        state["step"] = "oem_complete"
        state["messages"].append("[OEM] OEM pricing analysis complete")
        
        logger.info("[OEM] OEM analysis complete")
        return state
    
    def price_node(state: VeriCheckState) -> VeriCheckState:
        """
        Fair Value Pricing Node
        
        Calls: price_listing() via MCP tool
        Uses XGBoost model to calculate fair market value
        """
        logger.info(f"[PRICE] Calculating fair values for {len(state['raw_listings'])} vehicles")
        
        state = run_price_agent(state)
        
        state["step"] = "price_complete"
        state["messages"].append(
            f"[PRICE] Calculated fair values for {len(state['fair_values'])} vehicles"
        )
        
        logger.info(f"[PRICE] Priced {len(state['fair_values'])} vehicles")
        return state
    
    def comparator_node(state: VeriCheckState) -> VeriCheckState:
        """
        Final Ranking & Comparison Node
        
        Calls: build_ranked_report() via MCP tool
        Synthesizes all scores into final Top 5 ranking with bargain scores
        """
        logger.info("[COMPARATOR] Building final ranked report")
        
        state = run_comparator_agent(state)
        
        state["step"] = "comparator_complete"
        best_title = (
            f"{state['best_pick'].get('year')} {state['best_pick'].get('make')} "
            f"{state['best_pick'].get('model')}"
            if state.get("best_pick") else "No recommendations"
        )
        state["messages"].append(
            f"[COMPARATOR] Top pick: {best_title} (Bargain Score: "
            f"{state['best_pick'].get('bargain_score', 0)}/10)"
        )
        
        logger.info(f"[COMPARATOR] Generated top 5 rankings")
        return state
    
    # Add nodes to workflow
    workflow.add_node("scraper", scraper_node)
    workflow.add_node("vision", vision_node)
    workflow.add_node("battery", battery_node)
    workflow.add_node("oem", oem_node)
    workflow.add_node("price", price_node)
    workflow.add_node("comparator", comparator_node)
    
    # Connect edges (sequential pipeline)
    workflow.add_edge("scraper", "vision")
    workflow.add_edge("vision", "battery")
    workflow.add_edge("battery", "oem")
    workflow.add_edge("oem", "price")
    workflow.add_edge("price", "comparator")
    workflow.add_edge("comparator", END)
    
    # Set entry point
    workflow.set_entry_point("scraper")
    
    return workflow


def run_vericheck_workflow(user_inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run the complete VeriCheck workflow using LangGraph.
    
    Args:
        user_inputs: Dictionary with keys:
            - make: str (e.g., "Tesla")
            - model: str (e.g., "Model Y")
            - year: int (e.g., 2022)
            - mileage_max: int (e.g., 60000)
            - region: str (e.g., "California")
            - budget: float (e.g., 32000.0)
            - input_urls: List[str] (optional)
            - web_search_enabled: bool (default True)
    
    Returns:
        Final state dictionary containing:
            - raw_listings: All scraped vehicles
            - vision_scores: Condition analysis
            - battery_scores: Battery health metrics
            - fair_values: Market prices
            - final_report: Top 5 ranked vehicles
            - best_pick: Best bargain deal
            - messages: Workflow log messages
    
    Example:
        >>> result = run_vericheck_workflow({
        ...     "make": "Tesla",
        ...     "model": "Model Y",
        ...     "year": 2022,
        ...     "mileage_max": 60000,
        ...     "region": "California",
        ...     "budget": 32000.0
        ... })
        >>> print(result["final_report"][0])  # Top pick
    """
    # Create workflow
    workflow = create_vericheck_graph()
    app = workflow.compile()
    
    # Initialize state
    initial_state: VeriCheckState = {
        # User inputs
        "make": user_inputs.get("make", "Tesla"),
        "model": user_inputs.get("model", "Model Y"),
        "year": user_inputs.get("year", 2022),
        "mileage_max": user_inputs.get("mileage_max", 60000),
        "region": user_inputs.get("region", "California"),
        "budget": user_inputs.get("budget", 32000.0),
        "input_urls": user_inputs.get("input_urls", []),
        "web_search_enabled": user_inputs.get("web_search_enabled", True),
        
        # Agent outputs (empty initially)
        "raw_listings": [],
        "vision_scores": {},
        "battery_scores": {},
        "oem_cpo": {},
        "fair_values": {},
        "final_report": [],
        "best_pick": {},
        
        # Workflow metadata
        "step": "initializing",
        "error": None,
        "messages": [
            f"Starting VeriCheck workflow for {user_inputs.get('year')} "
            f"{user_inputs.get('make')} {user_inputs.get('model')}"
        ]
    }
    
    # Execute workflow
    logger.info("=" * 60)
    logger.info("VeriCheck Workflow Starting (LangGraph)")
    logger.info("=" * 60)
    
    try:
        result = app.invoke(initial_state)
        result["error"] = None
        
        logger.info("=" * 60)
        logger.info("VeriCheck Workflow Complete")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"Workflow error: {e}", exc_info=True)
        result = initial_state
        result["error"] = str(e)
    
    return result


def get_workflow_graph():
    """
    Get the compiled LangGraph workflow.
    
    Returns:
        Compiled StateGraph ready for invocation
    """
    workflow = create_vericheck_graph()
    return workflow.compile()


# For backward compatibility with existing code
if __name__ == "__main__":
    # Example usage
    test_input = {
        "make": "Tesla",
        "model": "Model Y",
        "year": 2022,
        "mileage_max": 60000,
        "region": "California",
        "budget": 32000.0,
    }
    
    result = run_vericheck_workflow(test_input)
    
    print("\n" + "=" * 60)
    print("FINAL REPORT")
    print("=" * 60)
    print(json.dumps(result.get("final_report", [])[:1], indent=2, default=str))
    
    print("\n" + "=" * 60)
    print("WORKFLOW MESSAGES")
    print("=" * 60)
    for msg in result.get("messages", []):
        print(f"  {msg}")
