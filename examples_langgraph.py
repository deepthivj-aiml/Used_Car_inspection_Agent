"""
VeriCheck Workflow Examples: Sequential vs LangGraph vs Hybrid

This module demonstrates three different ways to orchestrate the VeriCheck workflow:

1. SEQUENTIAL (original): Simple for-loop through agents
2. LANGGRAPH: State machine with explicit node connections
3. HYBRID: LangGraph + Claude tool-calling for intelligent orchestration
"""

import json
import logging
from typing import Any, Dict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# ============================================================================
# APPROACH 1: SEQUENTIAL (Original Implementation)
# ============================================================================

def example_sequential():
    """
    Original approach: Simple sequential pipeline.
    
    Pros:
    - Easy to understand
    - Minimal dependencies
    - Deterministic
    
    Cons:
    - No graph visualization
    - Hard-coded order
    - Difficult to add conditional logic
    """
    from agents.graph import run_vericheck_workflow
    
    logger.info("=" * 70)
    logger.info("APPROACH 1: Sequential Pipeline (Original)")
    logger.info("=" * 70)
    
    user_input = {
        "make": "Tesla",
        "model": "Model Y",
        "year": 2022,
        "mileage_max": 60000,
        "region": "California",
        "budget": 32000.0,
    }
    
    # Execute: scraper → vision → battery → oem → price → comparator
    result = run_vericheck_workflow(user_input)
    
    logger.info(f"Sequential: Found {len(result['final_report'])} recommendations")
    return result


# ============================================================================
# APPROACH 2: LANGGRAPH (State Machine)
# ============================================================================

def example_langgraph():
    """
    LangGraph approach: Explicit state machine with nodes and edges.
    
    Pros:
    - Visual graph representation
    - Clear state flow
    - Easy to add intermediate nodes
    - Built-in error handling
    
    Cons:
    - Requires TypedDict for state
    - More verbose setup
    - Still deterministic (no LLM decisions)
    """
    from agents.graph_langgraph import run_vericheck_workflow
    
    logger.info("=" * 70)
    logger.info("APPROACH 2: LangGraph State Machine")
    logger.info("=" * 70)
    
    user_input = {
        "make": "Tesla",
        "model": "Model Y",
        "year": 2022,
        "mileage_max": 60000,
        "region": "California",
        "budget": 32000.0,
    }
    
    # Execute LangGraph workflow
    result = run_vericheck_workflow(user_input)
    
    logger.info(f"LangGraph: Found {len(result['final_report'])} recommendations")
    logger.info("Workflow messages:")
    for msg in result.get("messages", []):
        logger.info(f"  {msg}")
    
    return result


# ============================================================================
# APPROACH 3: HYBRID (LangGraph + Claude Tool Calling)
# ============================================================================

def example_hybrid():
    """
    Hybrid approach: LangGraph + Claude for intelligent tool orchestration.
    
    This approach uses Claude to intelligently invoke tools via prompts.
    
    Pros:
    - Claude makes intelligent decisions about which tools to call
    - Adaptive behavior based on data
    - Can explain reasoning
    - Self-correcting through multi-turn conversation
    
    Cons:
    - Requires Anthropic API key
    - Slower (LLM latency)
    - Non-deterministic
    - More expensive (API calls)
    
    Claude's Role in Each Node:
    --------
    SCRAPER: 
    - Analyzes search criteria
    - Decides marketplace priority
    - Calls web_scraper tool
    - Filters by confidence
    
    VISION:
    - Prioritizes images by quality
    - Calls vision_analyzer tool
    - Interprets damage findings
    
    BATTERY:
    - Prioritizes battery-critical vehicles
    - Calls battery_estimator tool
    - Classifies tiers (A/B/C)
    
    PRICING:
    - Synthesizes all vehicle data
    - Calls price_calculator tool
    - Identifies exceptional deals
    
    COMPARATOR (deterministic):
    - Final ranking & scoring
    - No LLM involvement
    """
    from agents.graph_hybrid import run_hybrid_workflow
    
    logger.info("=" * 70)
    logger.info("APPROACH 3: Hybrid (LangGraph + Claude Tool Calling)")
    logger.info("=" * 70)
    
    user_input = {
        "make": "Tesla",
        "model": "Model Y",
        "year": 2022,
        "mileage_max": 60000,
        "region": "California",
        "budget": 32000.0,
    }
    
    # Execute hybrid workflow
    result = run_hybrid_workflow(user_input)
    
    logger.info(f"Hybrid: Found {len(result['final_report'])} recommendations")
    logger.info("Claude-guided workflow messages:")
    for msg in result.get("messages", []):
        logger.info(f"  {msg}")
    
    return result


# ============================================================================
# COMPARISON TABLE
# ============================================================================

def print_comparison():
    """Print comparison of all three approaches."""
    
    comparison = """
╔════════════════════════════════════════════════════════════════════════════╗
║                         VeriCheck Workflow Approaches                      ║
╠═════════════════╦═══════════════════╦═════════════════╦═══════════════════╣
║ Feature         ║ Sequential        ║ LangGraph       ║ Hybrid            ║
╠═════════════════╬═══════════════════╬═════════════════╬═══════════════════╣
║ Complexity      ║ Simple            ║ Moderate        ║ Complex           ║
║ State Mgmt      ║ Dict + returns    ║ TypedDict       ║ TypedDict + AI    ║
║ Visualization   ║ None              ║ Graph diagram   ║ Graph + decisions ║
║ Conditional     ║ Hard-coded        ║ add_conditional ║ Claude decides    ║
║ Parallelization ║ Sequential only   ║ Native support  ║ Native support    ║
║ API Calls       ║ 1-2 external      ║ 1-2 external    ║ Many (Claude)     ║
║ Latency         ║ ~10-30s           ║ ~10-30s         ║ ~30-60s           ║
║ Deterministic   ║ Yes               ║ Yes             ║ No (LLM-based)    ║
║ Error Handling  ║ Manual try/catch  ║ Built-in        ║ Built-in          ║
║ Monitoring      ║ Ad-hoc logging    ║ Graph introspect║ Full audit trail  ║
║ Observability   ║ Low               ║ High            ║ Very High         ║
╚═════════════════╩═══════════════════╩═════════════════╩═══════════════════╝

WHEN TO USE EACH:
─────────────────

SEQUENTIAL (agents/graph.py):
  ✓ MVP / Proof of Concept
  ✓ Simple linear pipelines
  ✓ Minimal dependencies
  ✓ Performance-critical scenarios
  ✗ Not for complex workflows
  ✗ Hard to test individual steps

LANGGRAPH (agents/graph_langgraph.py):
  ✓ Production-ready workflows
  ✓ Clear state management
  ✓ Easy to extend with new nodes
  ✓ Graph visualization & debugging
  ✓ Conditional routing support
  ✗ Still deterministic
  ✗ No intelligent decision-making

HYBRID (agents/graph_hybrid.py):
  ✓ Intelligent orchestration
  ✓ Claude makes adaptive decisions
  ✓ Self-correcting via multi-turn
  ✓ Explainable reasoning
  ✓ Maximum observability
  ✗ Slower (LLM latency)
  ✗ Non-deterministic
  ✗ Costs per API call
  ✗ Requires ANTHROPIC_API_KEY
"""
    
    print(comparison)


# ============================================================================
# TOOL CALLING FLOW DIAGRAM
# ============================================================================

def print_tool_calling_flow():
    """Show how Claude calls tools in the hybrid approach."""
    
    flow = """
╔════════════════════════════════════════════════════════════════════════════╗
║           Tool Calling Flow: LangGraph + Claude Prompts                    ║
╚════════════════════════════════════════════════════════════════════════════╝

USER INPUT
  │
  ├─ make: "Tesla"
  ├─ model: "Model Y"
  ├─ year: 2022
  ├─ region: "California"
  └─ budget: 32000.0
  │
  ▼
[LANGGRAPH: SCRAPER NODE]
  │
  ├─ Prompt Claude:
  │  "Search for {year} {make} {model} in {region} under ${budget}"
  │
  ├─ Claude analyzes:
  │  - Search marketplace priorities
  │  - Optimal parameter settings
  │  - Filtering criteria
  │
  ├─ Claude calls tool:
  │  TOOL: web_scraper
  │  INPUT: {make, model, year, mileage_max, region, budget}
  │
  ├─ MCP Tool executes:
  │  scrape_listings() → calls all scrapers
  │  - Tesla API
  │  - Carvana Selenium
  │  - CarMax REST
  │  - AutoTrader HTML
  │  - Facebook Marketplace
  │  - Google Search (DuckDuckGo)
  │  - eBay Motors
  │
  └─ OUTPUT: raw_listings (50-100 vehicles)
     ├─ listing_id
     ├─ source
     ├─ asking_price
     ├─ mileage
     ├─ image_urls
     ├─ confidence: 0.87
     └─ ...
  │
  ▼
[LANGGRAPH: VISION NODE]
  │
  ├─ Prompt Claude:
  │  "Analyze condition of vehicles from images"
  │
  ├─ Claude decides:
  │  - Top 5 listings to analyze
  │  - Image selection strategy
  │  - Quality thresholds
  │
  ├─ Claude calls tool (5x):
  │  TOOL: vision_analyzer
  │  INPUT: {image_url, listing_id}
  │
  ├─ MCP Tool executes:
  │  Claude Vision API analyzes image
  │
  └─ OUTPUT: vision_scores
     ├─ condition_score: 85/100
     ├─ damage_flags: []
     └─ interior_wear: "light"
  │
  ▼
[LANGGRAPH: BATTERY NODE]
  │
  ├─ Prompt Claude:
  │  "Estimate battery health for all vehicles"
  │
  ├─ Claude prioritizes:
  │  - High-mileage vehicles first
  │  - Early degradation signs
  │
  ├─ Claude calls tool (N times):
  │  TOOL: battery_estimator
  │  INPUT: {make, model, year, reported_range_miles}
  │
  ├─ MCP Tool calculates:
  │  battery_health_pct = (range / baseline) × 100
  │
  └─ OUTPUT: battery_scores
     ├─ battery_health_pct: 92.3%
     ├─ tier: "A" (>90%)
     └─ replace_flag: false
  │
  ▼
[LANGGRAPH: PRICING NODE]
  │
  ├─ Prompt Claude:
  │  "Calculate fair market values using all data"
  │
  ├─ Claude synthesizes:
  │  - Condition score × 0.4
  │  - Battery health × 0.3
  │  - Mileage × 0.2
  │  - Market signals × 0.1
  │
  ├─ Claude calls tool (N times):
  │  TOOL: price_calculator
  │  INPUT: {age, mileage, condition_score, battery_health, ...}
  │
  ├─ MCP Tool predicts:
  │  XGBoost model trained on historical data
  │
  └─ OUTPUT: fair_values
     ├─ fair_value: $32,150
     ├─ low: $29,900
     └─ high: $34,400
  │
  ▼
[LANGGRAPH: COMPARATOR NODE - DETERMINISTIC]
  │
  ├─ Build ranked report (no LLM)
  ├─ Calculate bargain scores
  ├─ Filter by budget
  └─ Sort by value
  │
  ▼
FINAL OUTPUT
  ├─ final_report (Top 5)
  │  ├─ [0] Tesla Model Y | $31,500 asking | $32,150 fair | Bargain: 8.5/10
  │  ├─ [1] Tesla Model Y | $32,000 asking | $31,800 fair | Bargain: 7.2/10
  │  └─ ...
  │
  └─ best_pick
     └─ Recommended offer: $30,545 | Walk-away: $31,500
"""
    
    print(flow)


# ============================================================================
# USAGE PATTERNS
# ============================================================================

def print_usage_patterns():
    """Show code usage patterns for each approach."""
    
    patterns = """
╔════════════════════════════════════════════════════════════════════════════╗
║                          Usage Patterns                                    ║
╚════════════════════════════════════════════════════════════════════════════╝

PATTERN 1: Sequential (Original)
─────────────────────────────────
from agents.graph import run_vericheck_workflow

result = run_vericheck_workflow({
    "make": "Tesla",
    "model": "Model Y",
    "year": 2022,
    "mileage_max": 60000,
    "region": "California",
    "budget": 32000.0,
})

print(result["final_report"])  # Top 5


PATTERN 2: LangGraph
────────────────────
from agents.graph_langgraph import run_vericheck_workflow

result = run_vericheck_workflow({
    "make": "Tesla",
    "model": "Model Y",
    "year": 2022,
    "mileage_max": 60000,
    "region": "California",
    "budget": 32000.0,
})

print(result["messages"])        # Workflow log
print(result["final_report"])    # Top 5


PATTERN 3: Hybrid (LangGraph + Claude)
───────────────────────────────────────
from agents.graph_hybrid import run_hybrid_workflow

result = run_hybrid_workflow({
    "make": "Tesla",
    "model": "Model Y",
    "year": 2022,
    "mileage_max": 60000,
    "region": "California",
    "budget": 32000.0,
})

print(result["messages"])        # Claude decisions
print(result["final_report"])    # Top 5
print(result["best_pick"])       # Recommended deal


PATTERN 4: Get Compiled Graph (for visualization)
──────────────────────────────────────────────────
from agents.graph_langgraph import get_workflow_graph

graph = get_workflow_graph()

# Visualize with:
# graph.get_graph().draw_mermaid_png()

# Or draw ASCII:
# print(graph.get_graph().to_mermaid())


PATTERN 5: Streamlit Integration
─────────────────────────────────
import streamlit as st
from agents.graph_hybrid import run_hybrid_workflow

# User input
make = st.selectbox("Make", ["Tesla", "Chevy", "Ford"])
model = st.selectbox("Model", ["Model Y", "Bolt EV", "Mach-E"])
budget = st.slider("Budget", 20000, 50000, 32000)

# Run workflow
if st.button("Search"):
    result = run_hybrid_workflow({
        "make": make,
        "model": model,
        "year": 2022,
        "mileage_max": 60000,
        "region": "California",
        "budget": budget,
    })
    
    # Display results
    st.subheader("Top 5 Deals")
    for i, car in enumerate(result["final_report"], 1):
        col1, col2, col3 = st.columns(3)
        col1.metric(f"#{i}", f"${car['asking_price']:,}")
        col2.metric("Fair Value", f"${car['fair_value']:,}")
        col3.metric("Bargain Score", f"{car['bargain_score']}/10")
    
    st.info("Claude-guided analysis:")
    for msg in result["messages"]:
        st.write(f"- {msg}")
"""
    
    print(patterns)


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Run examples and comparisons."""
    
    print_comparison()
    print("\n")
    print_tool_calling_flow()
    print("\n")
    print_usage_patterns()
    
    # Uncomment to run actual workflows:
    # result1 = example_sequential()
    # result2 = example_langgraph()
    # result3 = example_hybrid()


if __name__ == "__main__":
    main()
