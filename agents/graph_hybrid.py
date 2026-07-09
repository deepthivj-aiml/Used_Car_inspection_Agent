"""
Hybrid Orchestrator: LangGraph + Claude Tool Calling

This module demonstrates how to use LangGraph with Claude's tool-calling capability
to orchestrate the VeriCheck workflow. Each node in the graph can use Claude to
intelligently invoke MCP tools.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict

from langgraph.graph import StateGraph, END
from typing_extensions import TypedDict

from agents.tool_calling_agents import (
    scraper_agent_with_claude,
    vision_agent_with_claude,
    battery_agent_with_claude,
    pricing_agent_with_claude,
)
from agents.comparator_agent import run_comparator_agent

logger = logging.getLogger(__name__)


class VeriCheckStateWithAI(TypedDict):
    """Extended state schema including Claude decision metadata."""
    
    # User inputs
    make: str
    model: str
    year: int
    mileage_max: int
    region: str
    budget: float
    input_urls: list[str]
    web_search_enabled: bool
    
    # Agent outputs
    raw_listings: list[dict[str, Any]]
    vision_scores: dict[str, dict[str, Any]]
    battery_scores: dict[str, dict[str, Any]]
    oem_cpo: dict[str, Any]
    fair_values: dict[str, dict[str, Any]]
    final_report: list[dict[str, Any]]
    best_pick: dict[str, Any]
    
    # AI Agent Decisions
    claude_decisions: dict[str, Any]
    confidence_scores: dict[str, float]
    
    # Workflow metadata
    step: str
    error: str | None
    messages: list[str]


def create_hybrid_workflow() -> StateGraph:
    """
    Create LangGraph workflow with Claude tool-calling agents.
    
    Architecture:
    
    START
      ↓
    [SCRAPER NODE]
      ├─ Claude analyzes search requirements
      ├─ Claude calls web_scraper tool
      └─ Returns raw listings (50-100 vehicles)
      ↓
    [VISION NODE]
      ├─ Claude selects top listings
      ├─ Claude calls vision_analyzer tool for each
      └─ Returns condition scores
      ↓
    [BATTERY NODE]
      ├─ Claude prioritizes battery-critical vehicles
      ├─ Claude calls battery_estimator tool
      └─ Returns health tiers & replacement flags
      ↓
    [PRICING NODE]
      ├─ Claude synthesizes vehicle data
      ├─ Claude calls price_calculator tool
      └─ Returns fair values & deal flags
      ↓
    [COMPARATOR NODE]
      ├─ Final ranking (non-AI)
      └─ Top 5 recommendations
      ↓
    END
    """
    workflow = StateGraph(VeriCheckStateWithAI)
    
    def scraper_node_ai(state: VeriCheckStateWithAI) -> VeriCheckStateWithAI:
        """
        Web Scraper Node with Claude Intelligence
        
        Claude's role:
        1. Understands search intent
        2. Decides which marketplaces to prioritize
        3. Calls web_scraper tool with optimized parameters
        4. Filters results by confidence score
        """
        logger.info("[SCRAPER] Starting Claude-enhanced web scraping")
        logger.info(f"[SCRAPER] Query: {state['year']} {state['make']} {state['model']} in {state['region']}")
        
        state["messages"].append(
            f"[SCRAPER] Claude analyzing {state['year']} {state['make']} {state['model']} requirements..."
        )
        
        # Claude calls web_scraper tool
        listings = scraper_agent_with_claude(
            make=state["make"],
            model=state["model"],
            year=state["year"],
            mileage_max=state["mileage_max"],
            region=state["region"],
            budget=state["budget"],
        )
        
        state["raw_listings"] = listings
        state["step"] = "scraper_complete"
        
        # Confidence analysis
        high_confidence = sum(1 for l in listings if l.get("confidence", 0) > 0.75)
        state["messages"].append(
            f"[SCRAPER] Found {len(listings)} listings ({high_confidence} high-confidence)"
        )
        
        logger.info(f"[SCRAPER] Scraped {len(listings)} listings")
        return state
    
    def vision_node_ai(state: VeriCheckStateWithAI) -> VeriCheckStateWithAI:
        """
        Vision Analysis Node with Claude Intelligence
        
        Claude's role:
        1. Prioritizes images by quality/relevance
        2. Batches vision analysis for efficiency
        3. Interprets condition findings
        4. Flags vehicles with damage concerns
        """
        logger.info(f"[VISION] Analyzing condition of {len(state['raw_listings'])} vehicles")
        
        state["messages"].append(
            f"[VISION] Claude analyzing condition from {len(state['raw_listings'])} vehicle images..."
        )
        
        # Claude calls vision_analyzer tool for each listing
        vision_scores = vision_agent_with_claude(listings=state["raw_listings"])
        
        state["vision_scores"] = vision_scores
        state["step"] = "vision_complete"
        
        avg_score = (
            sum(v.get("condition_score", 0) for v in vision_scores.values()) / len(vision_scores)
            if vision_scores
            else 0
        )
        
        state["messages"].append(
            f"[VISION] Analyzed {len(vision_scores)} vehicles (avg condition: {avg_score:.0f}/100)"
        )
        
        logger.info(f"[VISION] Completed condition analysis")
        return state
    
    def battery_node_ai(state: VeriCheckStateWithAI) -> VeriCheckStateWithAI:
        """
        Battery Health Node with Claude Intelligence
        
        Claude's role:
        1. Selects vehicles for battery testing
        2. Calls battery_estimator tool
        3. Identifies Tier A/B/C classifications
        4. Alerts on imminent replacement needs
        """
        logger.info("[BATTERY] Estimating battery health with Claude analysis")
        
        state["messages"].append("[BATTERY] Claude assessing battery health for all vehicles...")
        
        # Claude calls battery_estimator tool
        battery_scores = battery_agent_with_claude(
            make=state["make"],
            model=state["model"],
            year=state["year"],
            listings=state["raw_listings"],
        )
        
        state["battery_scores"] = battery_scores
        state["step"] = "battery_complete"
        
        tier_a = sum(1 for b in battery_scores.values() if b.get("tier") == "A")
        tier_b = sum(1 for b in battery_scores.values() if b.get("tier") == "B")
        tier_c = sum(1 for b in battery_scores.values() if b.get("tier") == "C")
        
        state["messages"].append(
            f"[BATTERY] Classified: Tier A ({tier_a}) | Tier B ({tier_b}) | Tier C ({tier_c})"
        )
        
        logger.info("[BATTERY] Battery assessment complete")
        return state
    
    def pricing_node_ai(state: VeriCheckStateWithAI) -> VeriCheckStateWithAI:
        """
        Fair Value Pricing Node with Claude Intelligence
        
        Claude's role:
        1. Synthesizes all vehicle data (condition, battery, mileage)
        2. Calls price_calculator tool with optimized inputs
        3. Identifies market anomalies
        4. Flags exceptional deals
        """
        logger.info("[PRICING] Calculating fair values with Claude synthesis")
        
        state["messages"].append(
            "[PRICING] Claude synthesizing data for price calculations..."
        )
        
        # Claude calls price_calculator tool
        fair_values = pricing_agent_with_claude(
            listings=state["raw_listings"],
            vision_scores=state["vision_scores"],
            battery_scores=state["battery_scores"],
            year=state["year"],
        )
        
        state["fair_values"] = fair_values
        state["step"] = "pricing_complete"
        
        state["messages"].append(
            f"[PRICING] Calculated fair values for {len(fair_values)} vehicles"
        )
        
        logger.info("[PRICING] Fair value calculation complete")
        return state
    
    def comparator_node(state: VeriCheckStateWithAI) -> VeriCheckStateWithAI:
        """
        Final Ranking Node (deterministic, no LLM)
        
        Synthesizes all scores into final Top 5 ranking.
        """
        logger.info("[COMPARATOR] Building final rankings")
        
        # Convert state to dict format expected by run_comparator_agent
        state_dict = dict(state)
        state_dict = run_comparator_agent(state_dict)
        
        # Update state
        state["final_report"] = state_dict.get("final_report", [])
        state["best_pick"] = state_dict.get("best_pick", {})
        state["step"] = "comparator_complete"
        
        if state.get("best_pick"):
            best_title = (
                f"{state['best_pick'].get('year')} {state['best_pick'].get('make')} "
                f"{state['best_pick'].get('model')}"
            )
            bargain = state["best_pick"].get("bargain_score", 0)
            state["messages"].append(f"[COMPARATOR] Top pick: {best_title} (Bargain: {bargain}/10)")
        
        logger.info("[COMPARATOR] Final rankings complete")
        return state
    
    # Add nodes
    workflow.add_node("scraper_ai", scraper_node_ai)
    workflow.add_node("vision_ai", vision_node_ai)
    workflow.add_node("battery_ai", battery_node_ai)
    workflow.add_node("pricing_ai", pricing_node_ai)
    workflow.add_node("comparator", comparator_node)
    
    # Connect edges
    workflow.add_edge("scraper_ai", "vision_ai")
    workflow.add_edge("vision_ai", "battery_ai")
    workflow.add_edge("battery_ai", "pricing_ai")
    workflow.add_edge("pricing_ai", "comparator")
    workflow.add_edge("comparator", END)
    
    # Set entry point
    workflow.set_entry_point("scraper_ai")
    
    return workflow


def run_hybrid_workflow(user_inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run VeriCheck workflow using LangGraph + Claude Tool Calling.
    
    This combines:
    - LangGraph's state management & orchestration
    - Claude's intelligent decision-making via tool use
    - MCP tools for actual data processing
    
    Args:
        user_inputs: Search criteria dictionary
    
    Returns:
        Final state with rankings and recommendations
    
    Example:
        >>> result = run_hybrid_workflow({
        ...     "make": "Tesla",
        ...     "model": "Model Y",
        ...     "year": 2022,
        ...     "mileage_max": 60000,
        ...     "region": "California",
        ...     "budget": 32000.0
        ... })
    """
    # Create and compile workflow
    workflow = create_hybrid_workflow()
    app = workflow.compile()
    
    # Initialize state
    initial_state: VeriCheckStateWithAI = {
        # User inputs
        "make": user_inputs.get("make", "Tesla"),
        "model": user_inputs.get("model", "Model Y"),
        "year": user_inputs.get("year", 2022),
        "mileage_max": user_inputs.get("mileage_max", 60000),
        "region": user_inputs.get("region", "California"),
        "budget": user_inputs.get("budget", 32000.0),
        "input_urls": user_inputs.get("input_urls", []),
        "web_search_enabled": user_inputs.get("web_search_enabled", True),
        
        # Agent outputs
        "raw_listings": [],
        "vision_scores": {},
        "battery_scores": {},
        "oem_cpo": {},
        "fair_values": {},
        "final_report": [],
        "best_pick": {},
        
        # AI metadata
        "claude_decisions": {},
        "confidence_scores": {},
        
        # Workflow metadata
        "step": "initializing",
        "error": None,
        "messages": [
            f"Starting VeriCheck Hybrid Workflow (LangGraph + Claude)",
            f"Searching for {user_inputs.get('year')} {user_inputs.get('make')} "
            f"{user_inputs.get('model')} in {user_inputs.get('region')}",
        ],
    }
    
    logger.info("=" * 70)
    logger.info("VeriCheck Hybrid Workflow (LangGraph + Claude Tool Calling)")
    logger.info("=" * 70)
    
    try:
        # Execute workflow
        result = app.invoke(initial_state)
        result["error"] = None
        
        logger.info("=" * 70)
        logger.info("VeriCheck Workflow Complete")
        logger.info("=" * 70)
        
    except Exception as e:
        logger.error(f"Workflow error: {e}", exc_info=True)
        result = initial_state
        result["error"] = str(e)
    
    return result


def get_hybrid_workflow_graph():
    """Get the compiled hybrid workflow graph."""
    workflow = create_hybrid_workflow()
    return workflow.compile()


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
    
    result = run_hybrid_workflow(test_input)
    
    print("\n" + "=" * 70)
    print("WORKFLOW EXECUTION LOG")
    print("=" * 70)
    for msg in result.get("messages", []):
        print(f"  {msg}")
    
    print("\n" + "=" * 70)
    print("FINAL REPORT - TOP PICK")
    print("=" * 70)
    if result.get("best_pick"):
        print(json.dumps(result["best_pick"], indent=2, default=str))
    else:
        print("No recommendations generated")
