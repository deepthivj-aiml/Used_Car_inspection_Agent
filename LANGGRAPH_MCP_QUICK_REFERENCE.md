# LangGraph + MCP Integration - Visual Quick Reference

## The Complete Picture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                             │
│                       USER INPUT                                            │
│         {make: "Tesla", model: "Model Y", budget: $32K}                    │
│                                                                             │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                             │
│                      LANGGRAPH STATE MACHINE                                │
│                                                                             │
│   from langgraph.graph import StateGraph                                    │
│   from typing_extensions import TypedDict                                   │
│                                                                             │
│   class VeriCheckState(TypedDict):                                          │
│       make: str                                                             │
│       raw_listings: list        # ← Scraper adds here                       │
│       vision_scores: dict       # ← Vision adds here                        │
│       battery_scores: dict      # ← Battery adds here                       │
│       fair_values: dict         # ← Price adds here                         │
│       final_report: list        # ← Comparator adds here                    │
│                                                                             │
│   graph = StateGraph(VeriCheckState)                                        │
│   graph.add_node("scraper", scraper_node)                                   │
│   graph.add_node("vision", vision_node)                                     │
│   graph.add_node("battery", battery_node)                                   │
│   graph.add_node("price", price_node)                                       │
│   graph.add_node("comparator", comparator_node)                             │
│   graph.add_edge("scraper", "vision")                                       │
│   graph.add_edge("vision", "battery")                                       │
│   graph.add_edge("battery", "price")                                        │
│   graph.add_edge("price", "comparator")                                     │
│                                                                             │
│                            │                                                │
│                            ▼                                                │
│       ┌───────────────────────────────────────┐                             │
│       │ SCRAPER NODE                          │                             │
│       │ def scraper_node(state):              │                             │
│       │     listings = run_scraper_agent()    │ ← Calls agent              │
│       │     state["raw_listings"] = listings  │                             │
│       │     return state                      │                             │
│       └───────────────────────────────────────┘                             │
│                            │                                                │
│                            ▼                                                │
│       ┌───────────────────────────────────────┐                             │
│       │ RUN_SCRAPER_AGENT                     │                             │
│       │ def run_scraper_agent(state):         │                             │
│       │     from mcp_server.tools import      │                             │
│       │         scrape_listings               │ ← Imports tool              │
│       │     return scrape_listings(make, ...) │                             │
│       └───────────────────────────────────────┘                             │
│                            │                                                │
│                            ▼                                                │
│       ┌───────────────────────────────────────┐                             │
│       │ MCP TOOL: scrape_listings()           │                             │
│       │ def scrape_listings(make, model):     │                             │
│       │     # Call scrapers                   │ ← Pure function              │
│       │     # Return 50 listings              │                             │
│       │     return [vehicle, vehicle, ...]    │                             │
│       └───────────────────────────────────────┘                             │
│                            │                                                │
│                            ▼                                                │
│       ┌───────────────────────────────────────┐                             │
│       │ [50 vehicle listings returned]        │                             │
│       │ state["raw_listings"] = [...]         │                             │
│       └───────────────────────────────────────┘                             │
│                            │                                                │
│                            ▼                                                │
│       ┌───────────────────────────────────────┐                             │
│       │ VISION NODE (repeat for 50 listings)  │                             │
│       │ def vision_node(state):               │                             │
│       │     scores = {}                       │                             │
│       │     for listing in state["raw_...]:   │                             │
│       │         score = analyze_imgs(img_url) │ ← Calls tool                │
│       │         scores[id] = score            │                             │
│       │     state["vision_scores"] = scores   │                             │
│       │     return state                      │                             │
│       └───────────────────────────────────────┘                             │
│                            │                                                │
│                            ▼                                                │
│       [Same pattern for Battery, Price nodes]                               │
│       battery_scores, fair_values accumulated                               │
│                            │                                                │
│                            ▼                                                │
│       ┌───────────────────────────────────────┐                             │
│       │ COMPARATOR NODE (deterministic)       │                             │
│       │ def comparator_node(state):           │                             │
│       │     # No MCP tool call                │                             │
│       │     # Uses all previous scores        │                             │
│       │     top_5 = rank_by_bargain_score()   │                             │
│       │     state["final_report"] = top_5     │                             │
│       │     return state                      │                             │
│       └───────────────────────────────────────┘                             │
│                                                                             │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                             │
│                    TOP 5 RECOMMENDATIONS                                    │
│                                                                             │
│  [                                                                          │
│    {                                                                        │
│      rank: 1,                                                               │
│      title: "2022 Tesla Model Y",                                           │
│      asking_price: $31,500,                                                 │
│      fair_value: $32,150,                                                   │
│      condition_score: 85,                                                   │
│      battery_health: 92.3%,                                                 │
│      bargain_score: 8.5%,                                                   │
│      url: "https://..."                                                     │
│    },                                                                       │
│    { rank: 2, ... },                                                        │
│    { rank: 3, ... },                                                        │
│    { rank: 4, ... },                                                        │
│    { rank: 5, ... }                                                         │
│  ]                                                                          │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Three Integration Patterns

### Pattern 1: Direct (Simple)
```
Node
 └─ Agent
    └─ MCP Tool
       └─ Service/API/ML Model
```
**Use:** Deterministic workflows  
**Speed:** ⚡ Fast  
**Cost:** 💰 Low

### Pattern 2: Claude Tool-Calling (Intelligent)
```
Node
 └─ Claude (with tools)
    └─ Calls MCP Tool
       └─ Service/API/ML Model
```
**Use:** Reasoning-heavy tasks  
**Speed:** 🐢 Slow (LLM latency)  
**Cost:** 💰💰💰 High

### Pattern 3: Hybrid (Best of Both)
```
LangGraph
 ├─ Scraper Node → Claude calls scraper_tool
 ├─ Vision Node → Claude calls vision_tool
 ├─ Battery Node → Direct call to battery_tool
 ├─ Price Node → Claude calls price_tool
 └─ Comparator Node → Deterministic ranking
```
**Use:** Balanced workflows  
**Speed:** 🐢 Medium  
**Cost:** 💰💰💰 Medium-High

---

## Data Flow Through State

```
Step 1: Initial State
{
  make: "Tesla",
  model: "Model Y",
  year: 2022,
  budget: 32000,
  region: "California",
  raw_listings: [],      ← Empty
  vision_scores: {},     ← Empty
  battery_scores: {},    ← Empty
  fair_values: {},       ← Empty
  final_report: []       ← Empty
}
      ↓

Step 2: After Scraper Node
{
  ...,
  raw_listings: [         ← Populated
    {id: "t1", mileage: 28000, ...},
    {id: "c5", mileage: 35000, ...},
    ... (50 more)
  ],
  vision_scores: {},      ← Still empty
}
      ↓

Step 3: After Vision Node
{
  ...,
  raw_listings: [...],    ← Unchanged
  vision_scores: {        ← Populated
    "t1": {score: 85, ...},
    "c5": {score: 78, ...},
    ... (50 entries)
  },
  battery_scores: {}      ← Still empty
}
      ↓

Step 4: After Battery Node
{
  ...,
  battery_scores: {       ← Populated
    "t1": {health: 92.3, ...},
    "c5": {health: 85.1, ...},
    ... (50 entries)
  },
  fair_values: {}         ← Still empty
}
      ↓

Step 5: After Price Node
{
  ...,
  fair_values: {          ← Populated
    "t1": {fair: 32150, ...},
    "c5": {fair: 30800, ...},
    ... (50 entries)
  },
  final_report: []        ← Still empty
}
      ↓

Step 6: After Comparator Node
{
  ...,
  final_report: [         ← Populated (top 5 only)
    {rank: 1, title: "T1", ...},
    {rank: 2, title: "C5", ...},
    {rank: 3, ...},
    {rank: 4, ...},
    {rank: 5, ...}
  ]
}
```

---

## Code Template: Adding MCP Tool to LangGraph

### 1. Create the Tool

```python
# mcp_server/tools/my_tool.py
def my_function(param1, param2):
    """Reusable MCP tool"""
    result = do_something(param1, param2)
    return result
```

### 2. Create the Agent

```python
# agents/my_agent.py
from mcp_server.tools.my_tool import my_function

def run_my_agent(state):
    """Agent that calls MCP tool"""
    result = my_function(
        param1=state["input1"],
        param2=state["input2"]
    )
    return result
```

### 3. Create the Node

```python
# agents/graph_langgraph.py
from agents.my_agent import run_my_agent

def my_node(state):
    """LangGraph node"""
    result = run_my_agent(state)
    state["my_result"] = result
    return state
```

### 4. Add to Graph

```python
# agents/graph_langgraph.py
def create_vericheck_graph():
    graph = StateGraph(VeriCheckState)
    
    # ... existing nodes ...
    graph.add_node("my_feature", my_node)
    graph.add_edge("previous_node", "my_feature")
    graph.add_edge("my_feature", "next_node")
    
    # ... rest ...
```

---

## MCP Tool Characteristics

| Aspect | Description |
|--------|-------------|
| **Location** | `mcp_server/tools/` |
| **Type** | Pure Python functions |
| **Input** | Parameters (typed) |
| **Output** | Return value (typed) |
| **Side Effects** | None (no state modification) |
| **Testing** | Can test independently |
| **Reusability** | Can be called from any node/agent |
| **Error Handling** | Should raise exceptions |
| **Async** | Can use async/await |

---

## Common MCP Tools in VeriCheck

```python
# 1. Scraper Tool
from mcp_server.tools.scraper_tool import scrape_listings
listings = scrape_listings(make, model, year, mileage_max, region, budget)
# Returns: List[50-100 vehicles]

# 2. Vision Tool
from mcp_server.tools.vision_tool import analyze_listing_images
score = analyze_listing_images(image_url, listing_id)
# Returns: {condition_score, damage_flags, ...}

# 3. Battery Tool
from mcp_server.tools.battery_tool import estimate_battery_health
health = estimate_battery_health(make, model, year, reported_range_miles)
# Returns: {battery_health_pct, tier, replace_flag}

# 4. Pricing Tool
from mcp_server.tools.pricing_tool import price_listing
price = price_listing(age, mileage, condition, battery, dom, price_per_mile)
# Returns: {fair_value, low, high}
```

---

## LangGraph Key Concepts

```python
# 1. TypedDict State
class VeriCheckState(TypedDict):
    make: str
    raw_listings: list

# 2. Node Function (receives state, returns state)
def my_node(state: VeriCheckState) -> VeriCheckState:
    state["key"] = process(state["input"])
    return state

# 3. StateGraph
graph = StateGraph(VeriCheckState)
graph.add_node("name", node_function)
graph.add_edge("source", "target")
graph.set_entry_point("first_node")
graph.set_finish_point("last_node")

# 4. Compilation
compiled_graph = graph.compile()

# 5. Execution
result = compiled_graph.invoke(initial_state)
```

---

## Execution Flow Diagram

```
┌─────────────┐
│ User Input  │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────┐
│ create_graph()                      │
│ graph.compile()                     │
│ Returns: compiled_graph             │
└──────┬──────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────┐
│ compiled_graph.invoke(state)        │
└──────┬──────────────────────────────┘
       │
       ├─ Node 1: scraper_node(state)
       │  └─ Returns: state (updated)
       │
       ├─ Node 2: vision_node(state)
       │  └─ Returns: state (updated)
       │
       ├─ Node 3: battery_node(state)
       │  └─ Returns: state (updated)
       │
       ├─ Node 4: price_node(state)
       │  └─ Returns: state (updated)
       │
       └─ Node 5: comparator_node(state)
          └─ Returns: state (final)
       │
       ▼
┌─────────────────────────────────────┐
│ Return: final_state                 │
│ {                                   │
│   raw_listings: [...],              │
│   vision_scores: {...},             │
│   battery_scores: {...},            │
│   fair_values: {...},               │
│   final_report: [top 5]             │
│ }                                   │
└─────────────────────────────────────┘
```

---

## Debugging Checklist

- ✅ State TypedDict defined correctly
- ✅ All nodes return updated state
- ✅ Graph edges connect nodes correctly
- ✅ Entry/exit points set properly
- ✅ MCP tools return correct format
- ✅ Agent extracts correct parameters
- ✅ Tool imports are correct
- ✅ No shared mutable state
- ✅ Errors caught and handled
- ✅ Logging at node boundaries

---

## Files Reference

| File | Purpose |
|------|---------|
| `agents/graph_langgraph.py` | LangGraph orchestrator |
| `agents/scraper_agent.py` | Calls scraper_tool |
| `agents/vision_agent.py` | Calls vision_tool |
| `agents/battery_agent.py` | Calls battery_tool |
| `agents/price_agent.py` | Calls pricing_tool |
| `agents/comparator_agent.py` | Ranking (no tool) |
| `mcp_server/tools/scraper_tool.py` | MCP tool |
| `mcp_server/tools/vision_tool.py` | MCP tool |
| `mcp_server/tools/battery_tool.py` | MCP tool |
| `mcp_server/tools/pricing_tool.py` | MCP tool |

---

## Summary

**LangGraph** = State machine orchestrator  
**MCP Tools** = Reusable business logic functions  
**Together** = Powerful, observable, testable pipeline

**Key Points:**
- LangGraph manages workflow and state
- Nodes call agents, agents call tools
- State passes data between nodes
- Tools are pure functions
- Each node returns updated state
- No shared mutable state
- Full observability of flow

