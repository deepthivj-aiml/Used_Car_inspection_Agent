# VeriCheck LangGraph Quick Reference

## Three Implementations

### 1. Original Sequential (agents/graph.py)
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

top_pick = result["best_pick"]
```

---

### 2. LangGraph State Machine (agents/graph_langgraph.py)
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

print(f"Step: {result['step']}")
for msg in result["messages"]:
    print(f"  {msg}")

top_5 = result["final_report"]
```

---

### 3. LangGraph + Claude Tool Calling (agents/graph_hybrid.py)
```python
import os
os.environ["ANTHROPIC_API_KEY"] = "sk-ant-..."

from agents.graph_hybrid import run_hybrid_workflow

result = run_hybrid_workflow({
    "make": "Tesla",
    "model": "Model Y",
    "year": 2022,
    "mileage_max": 60000,
    "region": "California",
    "budget": 32000.0,
})

print("Claude-guided decisions:")
for msg in result["messages"]:
    print(f"  {msg}")

top_5 = result["final_report"]
```

---

## File Structure

```
agents/
├── graph.py                    # Original sequential
├── graph_langgraph.py         # LangGraph (new)
├── graph_hybrid.py            # LangGraph + Claude (new)
├── tool_calling_agents.py     # Claude agents for each node (new)
├── scraper_agent.py
├── vision_agent.py
├── battery_agent.py
├── oem_agent.py
├── price_agent.py
└── comparator_agent.py

examples_langgraph.py          # Usage examples & comparison (new)
LANGGRAPH_MIGRATION.md         # Full guide (new)
```

---

## How Web Scraper Tool Gets Called

### Sequential Flow
```
dashboard/streamlit_app.py
  ↓ user_input
agents/graph.py::run_vericheck_workflow()
  ↓
agents/scraper_agent.py::run_scraper_agent()
  ↓
mcp_server/tools/scraper_tool.py::scrape_listings()
  ├─ search_web_for_used_cars()  ← Web Scraper Tool
  ├─ scrape_tesla_listings()
  ├─ scrape_carvana_listings()
  └─ [other sources]
  ↓
return listings
```

### LangGraph Flow
```
dashboard/streamlit_app.py
  ↓ user_input
agents/graph_langgraph.py::run_vericheck_workflow()
  ↓
workflow.invoke(state)
  ├─ Node: scraper_node()
  │   └─ run_scraper_agent()
  │       └─ scrape_listings()
  │           └─ web_scraper_tool
  ├─ Node: vision_node()
  ├─ Node: battery_node()
  ├─ Node: price_node()
  └─ Node: comparator_node()
  ↓
return result
```

### Hybrid Flow (LangGraph + Claude)
```
dashboard/streamlit_app.py
  ↓ user_input
agents/graph_hybrid.py::run_hybrid_workflow()
  ↓
workflow.invoke(state)
  ├─ Node: scraper_node_ai()
  │   ├─ Claude Prompt:
  │   │   "Search for {year} {make} {model}"
  │   ├─ Claude calls tool: web_scraper()
  │   │   Input: {make, model, year, mileage_max, region, budget}
  │   └─ scraper_agent_with_claude()
  │       └─ mcp_server/tools/scraper_tool.py::scrape_listings()
  │           └─ web_scraper_tool
  │
  ├─ Node: vision_node_ai()
  │   ├─ Claude Prompt: "Analyze vehicle images"
  │   ├─ Claude calls tool: vision_analyzer() × N
  │   └─ vision_agent_with_claude()
  │
  ├─ Node: battery_node_ai()
  │   ├─ Claude Prompt: "Estimate battery health"
  │   ├─ Claude calls tool: battery_estimator() × N
  │   └─ battery_agent_with_claude()
  │
  ├─ Node: pricing_node_ai()
  │   ├─ Claude Prompt: "Calculate fair values"
  │   ├─ Claude calls tool: price_calculator() × N
  │   └─ pricing_agent_with_claude()
  │
  └─ Node: comparator_node() [deterministic]
  ↓
return result
```

---

## Tool Schemas (How Claude Knows What to Call)

### Web Scraper Tool
```python
{
    "name": "web_scraper",
    "description": "Scrapes used EV listings from multiple online marketplaces",
    "input_schema": {
        "type": "object",
        "properties": {
            "make": {"type": "string"},       # e.g., "Tesla"
            "model": {"type": "string"},      # e.g., "Model Y"
            "year": {"type": "integer"},      # e.g., 2022
            "mileage_max": {"type": "integer"},
            "region": {"type": "string"},
            "budget": {"type": "number"}
        },
        "required": ["make", "model", "year", "mileage_max", "region", "budget"]
    }
}
```

### Vision Analyzer Tool
```python
{
    "name": "vision_analyzer",
    "description": "Analyzes vehicle condition from images",
    "input_schema": {
        "properties": {
            "image_url": {"type": "string"},
            "listing_id": {"type": "string"}
        },
        "required": ["image_url", "listing_id"]
    }
}
```

### Battery Estimator Tool
```python
{
    "name": "battery_estimator",
    "description": "Estimates EV battery health percentage",
    "input_schema": {
        "properties": {
            "make": {"type": "string"},
            "model": {"type": "string"},
            "year": {"type": "integer"},
            "reported_range_miles": {"type": "number"}
        },
        "required": ["make", "model", "year", "reported_range_miles"]
    }
}
```

### Price Calculator Tool
```python
{
    "name": "price_calculator",
    "description": "Calculates fair market value for used EVs",
    "input_schema": {
        "properties": {
            "vehicle_age_years": {"type": "integer"},
            "mileage": {"type": "integer"},
            "condition_score": {"type": "integer"},
            "battery_health_pct": {"type": "number"},
            "days_on_market": {"type": "integer"},
            "price_per_mile": {"type": "number"}
        },
        "required": [
            "vehicle_age_years", "mileage", "condition_score",
            "battery_health_pct", "days_on_market", "price_per_mile"
        ]
    }
}
```

---

## Integrating into Streamlit Dashboard

### Current (Update dashboard/streamlit_app.py)

**Replace this:**
```python
from agents.graph import run_vericheck_workflow

result = run_vericheck_workflow(user_inputs)
```

**With this (LangGraph):**
```python
from agents.graph_langgraph import run_vericheck_workflow

result = run_vericheck_workflow(user_inputs)
```

**Or this (Hybrid with Claude):**
```python
import os
os.environ.setdefault("ANTHROPIC_API_KEY", st.secrets.get("ANTHROPIC_API_KEY"))

from agents.graph_hybrid import run_hybrid_workflow

result = run_hybrid_workflow(user_inputs)
```

### Display Workflow Messages
```python
# Show Claude's decision log
st.subheader("Analysis Steps")
with st.expander("View Claude decisions"):
    for msg in result.get("messages", []):
        st.write(f"- {msg}")
```

---

## Environment Setup

### Requirements Already in Place
```
langgraph>=0.2.0
anthropic>=0.34.0
```

### For Hybrid Approach
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### For Streamlit Secrets
```toml
# .streamlit/secrets.toml
ANTHROPIC_API_KEY = "sk-ant-..."
SERPAPI_KEY = "..." (if using)
```

---

## Testing

### Quick Test (Sequential)
```bash
python -c "
from agents.graph import run_vericheck_workflow
result = run_vericheck_workflow({
    'make': 'Tesla',
    'model': 'Model Y',
    'year': 2022,
    'mileage_max': 60000,
    'region': 'California',
    'budget': 32000.0,
})
print(f'Found {len(result[\"final_report\"])} recommendations')
"
```

### Test LangGraph
```bash
python -c "
from agents.graph_langgraph import run_vericheck_workflow
result = run_vericheck_workflow({
    'make': 'Tesla',
    'model': 'Model Y',
    'year': 2022,
    'mileage_max': 60000,
    'region': 'California',
    'budget': 32000.0,
})
print(f'Step: {result[\"step\"]}')
for msg in result['messages']:
    print(f'  {msg}')
"
```

### Test Hybrid (requires API key)
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
python -c "
from agents.graph_hybrid import run_hybrid_workflow
result = run_hybrid_workflow({
    'make': 'Tesla',
    'model': 'Model Y',
    'year': 2022,
    'mileage_max': 60000,
    'region': 'California',
    'budget': 32000.0,
})
print(f'Found {len(result[\"final_report\"])} recommendations')
for msg in result['messages']:
    print(f'  {msg}')
"
```

### Run Examples
```bash
python examples_langgraph.py
```

---

## Migration Checklist

- [ ] Review `LANGGRAPH_MIGRATION.md` for full guide
- [ ] Test `agents/graph_langgraph.py` with sample data
- [ ] Test `agents/graph_hybrid.py` (optional, requires API key)
- [ ] Update `dashboard/streamlit_app.py` import
- [ ] Update Streamlit secrets if using hybrid
- [ ] Test dashboard end-to-end
- [ ] Update documentation links
- [ ] Monitor performance in production

---

## Key Differences

| Feature | Sequential | LangGraph | Hybrid |
|---------|-----------|-----------|--------|
| **Entry Point** | `run_vericheck_workflow()` | `run_vericheck_workflow()` | `run_hybrid_workflow()` |
| **File** | `agents/graph.py` | `agents/graph_langgraph.py` | `agents/graph_hybrid.py` |
| **State Type** | `Dict[str, Any]` | `VeriCheckState` (TypedDict) | `VeriCheckStateWithAI` (TypedDict) |
| **Nodes** | N/A | 6 nodes | 6 nodes |
| **Claude** | None | None | In each node |
| **Tool Schemas** | N/A | N/A | Defined for Claude |
| **Messages** | None | List of log strings | List + Claude decisions |
| **API Calls** | 1-2 external | 1-2 external | Many (Claude per node) |

---

## Support Resources

1. **Examples**: `python examples_langgraph.py`
2. **Guide**: `LANGGRAPH_MIGRATION.md`
3. **LangGraph Docs**: https://langchain-ai.github.io/langgraph/
4. **Claude Docs**: https://docs.anthropic.com/claude/
5. **Source Code**: Review `agents/` directory

