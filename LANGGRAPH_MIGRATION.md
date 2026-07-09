# LangGraph Migration Guide - VeriCheck

## Overview

You now have **three ways** to orchestrate the VeriCheck workflow:

1. **Sequential** (Original) - `agents/graph.py`
2. **LangGraph** (State Machine) - `agents/graph_langgraph.py`
3. **Hybrid** (LangGraph + Claude) - `agents/graph_hybrid.py`

## Quick Start

### Original (Sequential)
```python
from agents.graph import run_vericheck_workflow

result = run_vericheck_workflow({
    "make": "Tesla",
    "model": "Model Y",
    "year": 2022,
    "mileage_max": 60000,
    "region": "California",
    "budget": 32000.0,
})
```

### NEW: LangGraph
```python
from agents.graph_langgraph import run_vericheck_workflow

result = run_vericheck_workflow({
    "make": "Tesla",
    "model": "Model Y",
    "year": 2022,
    "mileage_max": 60000,
    "region": "California",
    "budget": 32000.0,
})
```

### NEW: LangGraph + Claude Tool Calling
```python
from agents.graph_hybrid import run_hybrid_workflow

result = run_hybrid_workflow({
    "make": "Tesla",
    "model": "Model Y",
    "year": 2022,
    "mileage_max": 60000,
    "region": "California",
    "budget": 32000.0,
})
```

---

## Architecture

### LangGraph State Machine (`agents/graph_langgraph.py`)

```
VeriCheckState (TypedDict)
├─ User Inputs
│  ├─ make, model, year
│  ├─ mileage_max, region, budget
│  └─ input_urls, web_search_enabled
│
├─ Agent Outputs
│  ├─ raw_listings
│  ├─ vision_scores
│  ├─ battery_scores
│  ├─ oem_cpo
│  ├─ fair_values
│  ├─ final_report
│  └─ best_pick
│
└─ Metadata
   ├─ step, error, messages


StateGraph Nodes:
  scraper → vision → battery → oem → price → comparator
```

### Hybrid Architecture (`agents/graph_hybrid.py`)

```
LangGraph Nodes with Claude Tool Calling:

[SCRAPER NODE]
  ├─ Claude Prompt: Analyze search criteria
  ├─ Tool Call: web_scraper(make, model, year, ...)
  └─ Claude Decision: Filter results by confidence

[VISION NODE]
  ├─ Claude Prompt: Analyze vehicle images
  ├─ Tool Calls: vision_analyzer(image_url) × N
  └─ Claude Decision: Prioritize high-quality images

[BATTERY NODE]
  ├─ Claude Prompt: Assess battery health
  ├─ Tool Calls: battery_estimator(...) × N
  └─ Claude Decision: Classify tiers (A/B/C)

[PRICING NODE]
  ├─ Claude Prompt: Calculate fair values
  ├─ Tool Calls: price_calculator(...) × N
  └─ Claude Decision: Identify exceptional deals

[COMPARATOR NODE]
  ├─ Deterministic ranking
  └─ Top 5 recommendations
```

---

## Tool Calling Implementation

### How Claude Calls Tools

Each tool has a **schema** that Claude understands:

```python
SCRAPER_TOOL_SCHEMA = {
    "name": "web_scraper",
    "description": "Scrapes used EV listings from multiple marketplaces",
    "input_schema": {
        "type": "object",
        "properties": {
            "make": {"type": "string"},
            "model": {"type": "string"},
            "year": {"type": "integer"},
            # ... more properties
        },
        "required": ["make", "model", "year", ...]
    }
}
```

### Prompting Claude to Call Tools

```python
def scraper_agent_with_claude(make, model, year, ...):
    """Claude agent that calls web_scraper tool."""
    
    system_prompt = """
    You are VeriCheck, an intelligent used EV inspection agent.
    Use the web_scraper tool to find relevant listings.
    """
    
    user_message = f"""
    Please search for used EV listings:
    - Vehicle: {year} {make} {model}
    - Region: {region}
    - Max Mileage: {mileage_max:,} miles
    - Max Budget: ${budget:,.0f}
    """
    
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=4096,
        system=system_prompt,
        tools=[SCRAPER_TOOL_SCHEMA],  # ← Tool definitions
        messages=[{"role": "user", "content": user_message}]
    )
    
    # Process tool calls from Claude's response
    for content_block in response.content:
        if isinstance(content_block, ToolUseBlock):
            if content_block.name == "web_scraper":
                # Execute the tool
                listings = scrape_listings(**content_block.input)
    
    return listings
```

---

## Key Files

### New Files Created

| File | Purpose |
|------|---------|
| `agents/graph_langgraph.py` | LangGraph state machine (no AI) |
| `agents/graph_hybrid.py` | LangGraph + Claude tool calling |
| `agents/tool_calling_agents.py` | Claude agents for each workflow stage |
| `examples_langgraph.py` | Usage examples & comparison |
| `LANGGRAPH_MIGRATION.md` | This guide |

### Updated Files

| File | Changes |
|------|---------|
| `agents/graph.py` | Unchanged (original sequential) |
| `requirements.txt` | Already has `langgraph>=0.2.0` |

---

## State Type Definition

### LangGraph State
```python
class VeriCheckState(TypedDict):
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
```

### Hybrid State (with AI metadata)
```python
class VeriCheckStateWithAI(TypedDict):
    # ... all above fields ...
    
    # AI Agent Decisions
    claude_decisions: Dict[str, Any]
    confidence_scores: Dict[str, float]
```

---

## Node Implementation Pattern

### LangGraph Node
```python
def scraper_node(state: VeriCheckState) -> VeriCheckState:
    """Web scraper node in LangGraph."""
    
    # Call agent (uses MCP tools internally)
    state = run_scraper_agent(state)
    
    # Update metadata
    state["step"] = "scraper_complete"
    state["messages"].append(
        f"Found {len(state['raw_listings'])} listings"
    )
    
    return state
```

### Hybrid Node with Claude
```python
def scraper_node_ai(state: VeriCheckStateWithAI) -> VeriCheckStateWithAI:
    """Web scraper node with Claude intelligence."""
    
    state["messages"].append("Claude analyzing search requirements...")
    
    # Claude calls web_scraper tool intelligently
    listings = scraper_agent_with_claude(
        make=state["make"],
        model=state["model"],
        year=state["year"],
        # ...
    )
    
    state["raw_listings"] = listings
    state["step"] = "scraper_complete"
    
    return state
```

---

## Connecting Nodes

### Sequential Edges
```python
workflow.add_edge("scraper", "vision")
workflow.add_edge("vision", "battery")
workflow.add_edge("battery", "oem")
workflow.add_edge("oem", "price")
workflow.add_edge("price", "comparator")
workflow.add_edge("comparator", END)
```

### Conditional Routing (Advanced)
```python
def should_verify_battery(state):
    return len(state["raw_listings"]) > 10

workflow.add_conditional_edges(
    "battery",
    should_verify_battery,
    {
        True: "verification",
        False: "price"
    }
)
```

---

## Running & Testing

### Test LangGraph
```bash
python -c "
from agents.graph_langgraph import run_vericheck_workflow
result = run_vericheck_workflow({'make': 'Tesla', 'model': 'Model Y', 'year': 2022, 'mileage_max': 60000, 'region': 'California', 'budget': 32000.0})
print(f'Found {len(result[\"final_report\"])} recommendations')
"
```

### Test Hybrid (requires ANTHROPIC_API_KEY)
```bash
export ANTHROPIC_API_KEY="your-key-here"
python -c "
from agents.graph_hybrid import run_hybrid_workflow
result = run_hybrid_workflow({'make': 'Tesla', 'model': 'Model Y', 'year': 2022, 'mileage_max': 60000, 'region': 'California', 'budget': 32000.0})
print(f'Found {len(result[\"final_report\"])} recommendations')
"
```

### View Examples
```bash
python examples_langgraph.py
```

---

## Comparison

### Performance

| Metric | Sequential | LangGraph | Hybrid |
|--------|-----------|-----------|--------|
| Latency | 10-30s | 10-30s | 30-60s |
| API Calls | 1-2 | 1-2 | Many (Claude) |
| Deterministic | ✓ | ✓ | ✗ |
| Cost | Free | Free | ~$0.05-0.20 |

### Features

| Feature | Sequential | LangGraph | Hybrid |
|---------|-----------|-----------|--------|
| State Management | Manual dict | TypedDict | TypedDict |
| Graph Visualization | None | Native | Native |
| Conditional Routing | No | Yes | Yes |
| Parallel Execution | No | Yes | Yes |
| Error Handling | Manual | Built-in | Built-in |
| Monitoring | Ad-hoc | Built-in | Built-in + Claude |
| AI Decisions | No | No | Yes |

---

## Migration Path

### Phase 1: Adopt LangGraph (Recommended)
```python
# Replace in dashboard/streamlit_app.py:
from agents.graph import run_vericheck_workflow
# ↓
from agents.graph_langgraph import run_vericheck_workflow
```

**Benefits:**
- Better observability
- Graph visualization
- Easier to extend
- No performance penalty
- No additional costs

### Phase 2: Enable Claude (Optional)
```python
# Replace in dashboard/streamlit_app.py:
from agents.graph_langgraph import run_vericheck_workflow
# ↓
from agents.graph_hybrid import run_hybrid_workflow
```

**Requirements:**
- Set `ANTHROPIC_API_KEY` environment variable
- Expect 2-3x latency increase
- Budget for Claude API calls (~$0.05-0.20 per search)

**Benefits:**
- Intelligent tool orchestration
- Adaptive behavior
- Explainable decisions
- Self-correcting via multi-turn

---

## Streaming & Real-time Updates

### LangGraph with Streaming
```python
from agents.graph_langgraph import get_workflow_graph

graph = get_workflow_graph()

# Stream events
for event in graph.stream(initial_state):
    node_name = list(event.keys())[0]
    node_output = event[node_name]
    
    print(f"Node: {node_name}")
    print(f"Listings: {len(node_output.get('raw_listings', []))}")
    # Update UI in real-time
```

### Streamlit Integration Example
```python
import streamlit as st
from agents.graph_langgraph import get_workflow_graph

graph = get_workflow_graph()
placeholder = st.empty()

for event in graph.stream(state):
    with placeholder.container():
        st.write(f"Step: {event}")
        st.progress(0.5)
```

---

## Debugging

### View Workflow Graph
```python
from agents.graph_langgraph import create_vericheck_graph

workflow = create_vericheck_graph()
graph = workflow.compile()

# ASCII representation
print(graph.get_graph().to_mermaid())

# PNG (requires graphviz)
graph.get_graph().draw_mermaid_png()
```

### Trace Node Execution
```python
from agents.graph_langgraph import run_vericheck_workflow

result = run_vericheck_workflow(input_data)

# Check execution path
for msg in result["messages"]:
    print(msg)

# Check state at each step
print(f"Step: {result['step']}")
print(f"Listings: {len(result['raw_listings'])}")
print(f"Error: {result['error']}")
```

### Inspect Tool Calls (Hybrid)
```python
# Enable logging
import logging
logging.basicConfig(level=logging.DEBUG)

from agents.graph_hybrid import run_hybrid_workflow

result = run_hybrid_workflow(input_data)

# Watch logs for:
# [TOOL CALL] web_scraper with input: {...}
# [TOOL RESULT] Found 50 listings
```

---

## Next Steps

1. **Review** `examples_langgraph.py` for usage patterns
2. **Test** the LangGraph implementation with sample data
3. **Integrate** into Streamlit dashboard
4. **Monitor** performance in production
5. **Consider** hybrid approach for enhanced observability

---

## References

- **LangGraph Docs**: https://langchain-ai.github.io/langgraph/
- **LangGraph State**: https://langchain-ai.github.io/langgraph/concepts/agentic_concepts/
- **Claude Tool Use**: https://docs.anthropic.com/claude/reference/tool-use
- **Prompt Engineering**: https://docs.anthropic.com/claude/reference/prompts

---

## Support

For issues or questions:
1. Check `examples_langgraph.py` for usage patterns
2. Review LangGraph documentation
3. Test with `python examples_langgraph.py`
4. Check logs for `[TOOL CALL]` and `[TOOL RESULT]` messages

