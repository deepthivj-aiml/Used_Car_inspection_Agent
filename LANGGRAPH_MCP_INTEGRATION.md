# LangGraph + MCP Integration Architecture

## Overview

**LangGraph** is a state machine orchestrator that coordinates workflow execution, while **MCP Tools** are reusable functions that encapsulate business logic. Together, they create a powerful, observable pipeline.

```
┌──────────────────────────────────────────────────────────────────┐
│                    USER INPUT                                    │
│            (make, model, year, budget, region)                   │
└───────────────────────┬──────────────────────────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────────────────────────┐
│              LANGGRAPH STATE MACHINE                             │
│                                                                  │
│   ┌─────────────┐     ┌─────────────┐     ┌─────────────┐      │
│   │   Scraper   │────▶│   Vision    │────▶│  Battery    │      │
│   │    Node     │     │    Node     │     │    Node     │      │
│   └─────────────┘     └─────────────┘     └─────────────┘      │
│          │                   │                    │              │
│          ▼                   ▼                    ▼              │
│   ┌─────────────────────────────────────────────────────┐       │
│   │         Calls MCP Tools ↓↓↓                        │       │
│   └─────────────────────────────────────────────────────┘       │
│          │                   │                    │              │
│          ▼                   ▼                    ▼              │
│   ┌─────────────┐     ┌─────────────┐     ┌─────────────┐      │
│   │   Price     │────▶│ Comparator  │────▶│   Output    │      │
│   │    Node     │     │    Node     │     │    Node     │      │
│   └─────────────┘     └─────────────┘     └─────────────┘      │
│          │                   │                    │              │
│          ▼                   ▼                    ▼              │
│   ┌─────────────────────────────────────────────────────┐       │
│   │         Uses State to Pass Data                     │       │
│   │    (raw_listings, vision_scores, fair_values)      │       │
│   └─────────────────────────────────────────────────────┘       │
└──────────────────────────────────────────────────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────────────────────────┐
│                    MCP TOOLS LAYER                               │
│                                                                  │
│  scraper_tool.py │ vision_tool.py │ battery_tool.py │           │
│  price_listing() │ analyze_imgs() │ estimate_health │           │
│                                                                  │
│  ↓ Each tool calls services (APIs, ML models, scrapers)          │
└──────────────────────────────────────────────────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────────────────────────┐
│                   SERVICES & MODELS                              │
│                                                                  │
│  data_pipeline/scrapers/ │ services/ai_clients/ │                │
│  models/price_model.py   │ services/url_utils.py│                │
│                                                                  │
│  ↓ Call external APIs, ML models, web scrapers                   │
└──────────────────────────────────────────────────────────────────┘
                        │
                        ▼
┌──────────────────────────────────────────────────────────────────┐
│                    TOP 5 RESULTS                                 │
└──────────────────────────────────────────────────────────────────┘
```

---

## How LangGraph & MCP Work Together

### 1. LangGraph Defines the Workflow Structure

**File:** `agents/graph_langgraph.py`

```python
from langgraph.graph import StateGraph
from typing_extensions import TypedDict

class VeriCheckState(TypedDict):
    """State shared across all nodes"""
    make: str
    model: str
    year: int
    mileage_max: int
    region: str
    budget: float
    
    # Data accumulated by nodes
    raw_listings: list              # ← Populated by scraper_node
    vision_scores: dict             # ← Populated by vision_node
    battery_scores: dict            # ← Populated by battery_node
    fair_values: dict               # ← Populated by price_node
    final_report: list              # ← Populated by comparator_node


def create_vericheck_graph():
    """Define the workflow as a graph"""
    
    graph = StateGraph(VeriCheckState)
    
    # Add 6 nodes (one per agent)
    graph.add_node("scraper", scraper_node)
    graph.add_node("vision", vision_node)
    graph.add_node("battery", battery_node)
    graph.add_node("price", price_node)
    graph.add_node("oem", oem_node)
    graph.add_node("comparator", comparator_node)
    
    # Connect nodes sequentially
    graph.add_edge("scraper", "vision")
    graph.add_edge("vision", "battery")
    graph.add_edge("battery", "price")
    graph.add_edge("price", "oem")
    graph.add_edge("oem", "comparator")
    
    # Set entry and exit
    graph.set_entry_point("scraper")
    graph.set_finish_point("comparator")
    
    return graph.compile()
```

**Key Points:**
- **State** is the central data structure (TypedDict)
- **Nodes** are functions that read state, do work, update state
- **Edges** define the flow (scraper → vision → battery → price → oem → comparator)
- Each node receives `state` and returns updated `state`

---

### 2. Each Node Calls MCP Tools

**File:** `agents/graph_langgraph.py`

```python
def scraper_node(state: VeriCheckState) -> VeriCheckState:
    """Node that calls MCP scraper tool"""
    
    # Extract input from state
    listings = run_scraper_agent(state)
    
    # scraper_agent internally calls:
    # from mcp_server.tools.scraper_tool import scrape_listings
    # scrape_listings(make, model, year, mileage_max, region, budget)
    
    # Add result to state
    state["raw_listings"] = listings
    return state


def vision_node(state: VeriCheckState) -> VeriCheckState:
    """Node that calls MCP vision tool (for each listing)"""
    
    scores = {}
    for listing in state["raw_listings"]:
        listing_id = listing["listing_id"]
        image_url = listing["image_urls"][0] if listing.get("image_urls") else None
        
        # Call MCP tool via agent
        score = run_vision_agent(state, listing)
        # vision_agent internally calls:
        # from mcp_server.tools.vision_tool import analyze_listing_images
        # analyze_listing_images(image_url, listing_id)
        
        scores[listing_id] = score
    
    state["vision_scores"] = scores
    return state


def battery_node(state: VeriCheckState) -> VeriCheckState:
    """Node that calls MCP battery tool (for each listing)"""
    
    scores = {}
    for listing in state["raw_listings"]:
        listing_id = listing["listing_id"]
        
        # Call MCP tool via agent
        score = run_battery_agent(state, listing)
        # battery_agent internally calls:
        # from mcp_server.tools.battery_tool import estimate_battery_health
        # estimate_battery_health(make, model, year, reported_range_miles)
        
        scores[listing_id] = score
    
    state["battery_scores"] = scores
    return state


def price_node(state: VeriCheckState) -> VeriCheckState:
    """Node that calls MCP price tool (for each listing)"""
    
    fair_values = {}
    for listing in state["raw_listings"]:
        listing_id = listing["listing_id"]
        
        # Call MCP tool via agent
        # NOTE: Uses results from previous nodes (vision_scores, battery_scores)
        price = run_price_agent(state, listing)
        # price_agent internally calls:
        # from mcp_server.tools.pricing_tool import price_listing
        # price_listing(age, mileage, condition_score, battery_health, ...)
        
        fair_values[listing_id] = price
    
    state["fair_values"] = fair_values
    return state


def comparator_node(state: VeriCheckState) -> VeriCheckState:
    """Node that does deterministic ranking (no MCP tool call)"""
    
    # No MCP tool - deterministic logic
    top_5 = run_comparator_agent(state)
    
    state["final_report"] = top_5
    return state
```

---

### 3. MCP Tools are Called by Agents

**File:** `agents/scraper_agent.py`

```python
from mcp_server.tools.scraper_tool import scrape_listings

def run_scraper_agent(state: dict) -> list:
    """Extract inputs from state, call MCP tool, return results"""
    
    # Step 1: Extract input parameters from state
    inputs = {
        "make": state.get("make"),
        "model": state.get("model"),
        "year": state.get("year"),
        "mileage_max": state.get("mileage_max"),
        "region": state.get("region"),
        "budget": state.get("budget"),
        "input_urls": state.get("input_urls", []),
    }
    
    # Step 2: Call MCP tool
    listings = scrape_listings(**inputs)
    
    # Step 3: Return results
    return listings
```

**File:** `agents/vision_agent.py`

```python
from mcp_server.tools.vision_tool import analyze_listing_images

def run_vision_agent(state: dict, listing: dict) -> dict:
    """Call MCP vision tool for a single listing"""
    
    # Step 1: Extract input from listing
    listing_id = listing.get("listing_id")
    image_url = listing.get("image_urls", [None])[0]
    
    # Step 2: Call MCP tool
    score = analyze_listing_images(
        image_url=image_url,
        listing_id=listing_id
    )
    
    # Step 3: Return result
    return score
```

---

## Integration Pattern: LangGraph + MCP

### The Flow

```
┌─────────────────────────────────────────────────────────┐
│ 1. User Input                                           │
│    {make: "Tesla", model: "Y", year: 2022, ...}        │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 2. LangGraph.invoke(state)                              │
│    ↓ Starts state machine                               │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 3. Execute Scraper Node                                 │
│    ├─ Extract: make, model, year, budget, region       │
│    ├─ Call MCP: scrape_listings(...)                    │
│    └─ Store: state["raw_listings"] = [50 vehicles]     │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 4. Execute Vision Node                                  │
│    ├─ Read: state["raw_listings"]                       │
│    ├─ For each listing:                                 │
│    │  ├─ Extract: image_url, listing_id                 │
│    │  ├─ Call MCP: analyze_listing_images(...)          │
│    │  └─ Store: scores[listing_id] = condition_score   │
│    └─ Store: state["vision_scores"] = scores            │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 5. Execute Battery Node (same pattern as Vision)        │
│    └─ Store: state["battery_scores"] = health_scores   │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 6. Execute Price Node                                   │
│    ├─ Read: state["raw_listings"]                       │
│    ├─ Read: state["vision_scores"]  ← from previous     │
│    ├─ Read: state["battery_scores"] ← from previous     │
│    ├─ For each listing:                                 │
│    │  ├─ Extract: mileage, age, condition, battery     │
│    │  ├─ Call MCP: price_listing(...)                   │
│    │  └─ Store: fair_values[listing_id] = price        │
│    └─ Store: state["fair_values"] = fair_values        │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 7. Execute Comparator Node                              │
│    ├─ Read: state["raw_listings"]                       │
│    ├─ Read: state["vision_scores"]                      │
│    ├─ Read: state["battery_scores"]                     │
│    ├─ Read: state["fair_values"]                        │
│    ├─ Rank by bargain score (no MCP call)               │
│    └─ Store: state["final_report"] = top 5              │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│ 8. Return Results                                       │
│    {                                                    │
│      final_report: [                                    │
│        {rank: 1, title: "...", price: $31500, ...},    │
│        {rank: 2, title: "...", price: $29900, ...},    │
│        ...                                              │
│      ]                                                  │
│    }                                                    │
└─────────────────────────────────────────────────────────┘
```

---

## Architecture Layers

```
┌───────────────────────────────────────────────────────────────┐
│ LAYER 1: USER INTERFACE                                       │
│ dashboard/streamlit_app.py                                    │
│   - Takes user input (make, model, year, budget, region)      │
│   - Calls orchestrator                                        │
│   - Displays results (top 5 rankings)                         │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────┴─────────────────────────────────────┐
│ LAYER 2: ORCHESTRATION (LANGGRAPH)                           │
│ agents/graph_langgraph.py                                    │
│   - Defines: VeriCheckState (TypedDict)                      │
│   - Creates: StateGraph with 6 nodes                         │
│   - Manages: Node sequencing and state passing               │
│   - Pattern: node → (call MCP tool) → update state → next    │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────┴─────────────────────────────────────┐
│ LAYER 3: AGENTS (Call MCP Tools)                            │
│ agents/scraper_agent.py                                     │
│ agents/vision_agent.py                                      │
│ agents/battery_agent.py                                     │
│ agents/price_agent.py                                       │
│ agents/comparator_agent.py                                  │
│                                                             │
│ Pattern: Extract input → Call MCP tool → Return result      │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────┴─────────────────────────────────────┐
│ LAYER 4: MCP TOOLS (Reusable Functions)                     │
│ mcp_server/tools/scraper_tool.py → scrape_listings()       │
│ mcp_server/tools/vision_tool.py → analyze_listing_images() │
│ mcp_server/tools/battery_tool.py → estimate_battery_health()
│ mcp_server/tools/pricing_tool.py → price_listing()         │
│                                                             │
│ Pattern: Pure functions with inputs/outputs                │
└───────────────────────┬─────────────────────────────────────┘
                        │
┌───────────────────────┴─────────────────────────────────────┐
│ LAYER 5: SERVICES & MODELS (Called by MCP Tools)           │
│ data_pipeline/scrapers/ (web scrapers, APIs)               │
│ services/ai_clients.py (Claude Vision API)                 │
│ models/price_model.py (XGBoost ML model)                   │
│ services/url_utils.py (URL validation)                     │
└───────────────────────────────────────────────────────────┘
```

---

## Code Example: Full Integration

### Step 1: Create LangGraph with MCP-calling Nodes

```python
# agents/graph_langgraph.py
from langgraph.graph import StateGraph
from agents.scraper_agent import run_scraper_agent
from agents.vision_agent import run_vision_agent
from agents.battery_agent import run_battery_agent
from agents.price_agent import run_price_agent
from agents.comparator_agent import run_comparator_agent

def scraper_node(state):
    listings = run_scraper_agent(state)
    state["raw_listings"] = listings
    return state

def vision_node(state):
    scores = {}
    for listing in state["raw_listings"]:
        score = run_vision_agent(state, listing)
        scores[listing["listing_id"]] = score
    state["vision_scores"] = scores
    return state

def battery_node(state):
    scores = {}
    for listing in state["raw_listings"]:
        score = run_battery_agent(state, listing)
        scores[listing["listing_id"]] = score
    state["battery_scores"] = scores
    return state

def price_node(state):
    fair_values = {}
    for listing in state["raw_listings"]:
        price = run_price_agent(state, listing)
        fair_values[listing["listing_id"]] = price
    state["fair_values"] = fair_values
    return state

def comparator_node(state):
    top_5 = run_comparator_agent(state)
    state["final_report"] = top_5
    return state

def create_vericheck_graph():
    graph = StateGraph(VeriCheckState)
    
    graph.add_node("scraper", scraper_node)
    graph.add_node("vision", vision_node)
    graph.add_node("battery", battery_node)
    graph.add_node("price", price_node)
    graph.add_node("comparator", comparator_node)
    
    graph.add_edge("scraper", "vision")
    graph.add_edge("vision", "battery")
    graph.add_edge("battery", "price")
    graph.add_edge("price", "comparator")
    
    graph.set_entry_point("scraper")
    graph.set_finish_point("comparator")
    
    return graph.compile()

def run_vericheck_workflow(user_inputs):
    graph = create_vericheck_graph()
    
    initial_state = VeriCheckState(
        make=user_inputs.get("make"),
        model=user_inputs.get("model"),
        year=user_inputs.get("year"),
        mileage_max=user_inputs.get("mileage_max"),
        region=user_inputs.get("region"),
        budget=user_inputs.get("budget"),
        raw_listings=[],
        vision_scores={},
        battery_scores={},
        fair_values={},
        final_report=[]
    )
    
    result = graph.invoke(initial_state)
    return result
```

### Step 2: Agent Calls MCP Tool

```python
# agents/vision_agent.py
from mcp_server.tools.vision_tool import analyze_listing_images

def run_vision_agent(state: dict, listing: dict) -> dict:
    """Agent that calls vision MCP tool"""
    
    listing_id = listing.get("listing_id")
    image_url = listing.get("image_urls", [None])[0]
    
    # Call MCP tool
    score = analyze_listing_images(
        image_url=image_url,
        listing_id=listing_id
    )
    
    return score
```

### Step 3: MCP Tool Does Work

```python
# mcp_server/tools/vision_tool.py
from services.ai_clients import analyze_with_anthropic

def analyze_listing_images(image_url: str, listing_id: str) -> dict:
    """Reusable MCP tool for image analysis"""
    
    if os.getenv("ENABLE_VISION_AI"):
        # Call Claude Vision API via service
        result = analyze_with_anthropic(image_url)
    else:
        # Deterministic scoring based on hash
        result = hash_based_scoring(image_url)
    
    return {
        "condition_score": result["condition_score"],
        "damage_flags": result.get("damage_flags", []),
        "interior_wear": result.get("interior_wear"),
        "listing_id": listing_id,
    }
```

---

## State Management Pattern

```
┌─────────────────────────────────────────────────────────┐
│ Initial State                                           │
│ {                                                       │
│   make: "Tesla",                                        │
│   model: "Model Y",                                     │
│   year: 2022,                                           │
│   budget: 32000,                                        │
│   raw_listings: [],                                     │
│   vision_scores: {},                                    │
│   battery_scores: {},                                  │
│   fair_values: {},                                     │
│   final_report: []                                     │
│ }                                                       │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼ scraper_node adds raw_listings
┌──────────────────────────────────────────────────────────┐
│ After Scraper Node                                       │
│ {                                                        │
│   ...,                                                   │
│   raw_listings: [                                        │
│     {listing_id: "tesla-1", mileage: 28000, ...},       │
│     {listing_id: "carvana-5", mileage: 35000, ...},     │
│     ...  (50 more)                                       │
│   ],                                                     │
│   vision_scores: {},                                     │
│ }                                                        │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼ vision_node adds vision_scores
┌──────────────────────────────────────────────────────────┐
│ After Vision Node                                        │
│ {                                                        │
│   ...,                                                   │
│   raw_listings: [...],                                   │
│   vision_scores: {                                       │
│     "tesla-1": {condition_score: 85, damage_flags: []}, │
│     "carvana-5": {condition_score: 78, ...},            │
│     ...                                                  │
│   },                                                     │
│   battery_scores: {},                                    │
│ }                                                        │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼ battery_node adds battery_scores
┌──────────────────────────────────────────────────────────┐
│ After Battery Node                                       │
│ {                                                        │
│   ...,                                                   │
│   raw_listings: [...],                                   │
│   vision_scores: {...},                                  │
│   battery_scores: {                                      │
│     "tesla-1": {battery_health_pct: 92.3, tier: "A"},  │
│     "carvana-5": {battery_health_pct: 85.1, tier: "B"}, │
│     ...                                                  │
│   },                                                     │
│   fair_values: {}                                        │
│ }                                                        │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼ price_node adds fair_values
┌──────────────────────────────────────────────────────────┐
│ After Price Node                                         │
│ {                                                        │
│   ...,                                                   │
│   raw_listings: [...],                                   │
│   vision_scores: {...},                                  │
│   battery_scores: {...},                                 │
│   fair_values: {                                         │
│     "tesla-1": {fair_value: 32150, low: 30263, high:...},
│     "carvana-5": {fair_value: 30800, ...},               │
│     ...                                                  │
│   }                                                      │
│ }                                                        │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼ comparator_node adds final_report
┌──────────────────────────────────────────────────────────┐
│ After Comparator Node (Final State)                      │
│ {                                                        │
│   ...,                                                   │
│   final_report: [                                        │
│     {rank: 1, title: "2022 Tesla Model Y", ...},        │
│     {rank: 2, title: "2022 Carvana Model Y", ...},      │
│     ...  (top 5)                                         │
│   ]                                                      │
│ }                                                        │
└──────────────────────────────────────────────────────────┘
```

---

## Advantages of LangGraph + MCP Integration

| Aspect | Benefit |
|--------|---------|
| **Observability** | See exactly which node calls which tool at what time |
| **State Management** | All data flows through immutable state dict |
| **Testability** | Test each node independently with mock state |
| **Composability** | Tools are reusable from any node or agent |
| **Debugging** | Print state before/after each node to debug |
| **Visualization** | LangGraph can generate workflow diagrams |
| **Scalability** | Easy to add new nodes or tools |
| **Determinism** | Same input always produces same output (if tools are pure) |

---

## Key Integration Points

### 1. **State Typing**
```python
class VeriCheckState(TypedDict):
    make: str
    raw_listings: list        # ← Populated by scraper node
    vision_scores: dict       # ← Populated by vision node
    fair_values: dict         # ← Populated by price node
```

### 2. **Node Definition**
```python
def scraper_node(state: VeriCheckState) -> VeriCheckState:
    state["raw_listings"] = run_scraper_agent(state)
    return state
```

### 3. **Agent Calls Tool**
```python
def run_scraper_agent(state):
    from mcp_server.tools.scraper_tool import scrape_listings
    return scrape_listings(state["make"], state["model"], ...)
```

### 4. **Graph Assembly**
```python
graph.add_node("scraper", scraper_node)
graph.add_edge("scraper", "vision")
```

### 5. **Workflow Execution**
```python
result = graph.invoke(initial_state)
print(result["final_report"])  # Top 5 recommendations
```

---

## Files Involved

| File | Role |
|------|------|
| `agents/graph_langgraph.py` | LangGraph orchestrator + nodes |
| `agents/scraper_agent.py` | Calls scraper_tool |
| `agents/vision_agent.py` | Calls vision_tool |
| `agents/battery_agent.py` | Calls battery_tool |
| `agents/price_agent.py` | Calls pricing_tool |
| `agents/comparator_agent.py` | Deterministic ranking (no tool) |
| `mcp_server/tools/scraper_tool.py` | MCP tool implementation |
| `mcp_server/tools/vision_tool.py` | MCP tool implementation |
| `mcp_server/tools/battery_tool.py` | MCP tool implementation |
| `mcp_server/tools/pricing_tool.py` | MCP tool implementation |

---

## Summary

**LangGraph** provides the **orchestration framework**:
- State machine structure
- Node sequencing
- State management
- Error handling

**MCP Tools** provide the **business logic**:
- Reusable functions
- Pure inputs/outputs
- Testable in isolation
- Callable from any agent

**Together** they create a **powerful, observable, maintainable pipeline** that:
- Shows exactly what happens at each step
- Enables easy debugging
- Allows tool reuse
- Supports easy testing
- Makes system behavior transparent

