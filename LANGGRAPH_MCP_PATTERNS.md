# LangGraph + MCP Integration Patterns

## Pattern Overview

There are three ways to integrate LangGraph and MCP tools:

1. **Direct Pattern** - Agent calls tool directly
2. **Claude Tool-Calling Pattern** - Claude decides which tool to call
3. **Hybrid Pattern** - LangGraph + Claude for intelligent routing

---

## Pattern 1: Direct Pattern (Simple & Fast)

### Architecture
```
LangGraph Node → Agent → MCP Tool → Service
```

### Code Structure

```python
# agents/graph_langgraph.py
from langgraph.graph import StateGraph

def scraper_node(state):
    """LangGraph node that calls agent"""
    listings = run_scraper_agent(state)  # Agent
    state["raw_listings"] = listings
    return state

# agents/scraper_agent.py
from mcp_server.tools.scraper_tool import scrape_listings

def run_scraper_agent(state: dict) -> list:
    """Agent that calls MCP tool"""
    listings = scrape_listings(
        make=state["make"],
        model=state["model"],
        year=state["year"],
    )
    return listings

# mcp_server/tools/scraper_tool.py
def scrape_listings(make, model, year, ...):
    """MCP tool - reusable function"""
    # Actual implementation
    return [50 listings]
```

### Flow Example
```
User Input: {make: "Tesla", model: "Model Y"}
    ↓
LangGraph.invoke(state)
    ↓
scraper_node(state)
    ↓
run_scraper_agent(state)
    ↓
scrape_listings(make="Tesla", model="Model Y", ...)
    ↓
[50 vehicles]
    ↓
state["raw_listings"] = [50 vehicles]
```

### Advantages
✅ Simple and straightforward  
✅ Fast execution  
✅ Easy to understand  
✅ No LLM overhead  

### When to Use
- Simple, deterministic workflows
- Sequential processing required
- No need for intelligent routing

---

## Pattern 2: Claude Tool-Calling Pattern

### Architecture
```
LangGraph Node → Claude Agent (with tools) → MCP Tool → Service
```

### Code Structure

```python
# agents/graph_langgraph.py
from langgraph.graph import StateGraph
from agents.tool_calling_agents import scraper_agent_with_claude

def scraper_node(state):
    """LangGraph node with Claude tool-calling"""
    listings = scraper_agent_with_claude(state)  # Claude decides
    state["raw_listings"] = listings
    return state

# agents/tool_calling_agents.py
from anthropic import Anthropic
from mcp_server.tools.scraper_tool import scrape_listings

SCRAPER_TOOL_SCHEMA = {
    "name": "web_scraper",
    "description": "Scrapes used car listings from multiple sources",
    "input_schema": {
        "type": "object",
        "properties": {
            "make": {"type": "string"},
            "model": {"type": "string"},
            "year": {"type": "integer"},
            "mileage_max": {"type": "integer"},
            "budget": {"type": "number"},
            "region": {"type": "string"},
        },
        "required": ["make", "model"]
    }
}

def scraper_agent_with_claude(state):
    """Claude decides to call scraper tool"""
    
    client = Anthropic()
    
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        tools=[SCRAPER_TOOL_SCHEMA],
        messages=[{
            "role": "user",
            "content": f"Search for {state['make']} {state['model']} under ${state['budget']}"
        }]
    )
    
    # Process Claude's response
    for block in response.content:
        if block.type == "tool_use":
            # Claude called the web_scraper tool
            tool_input = block.input
            
            # Call actual MCP tool
            listings = scrape_listings(**tool_input)
            
            # Return to Claude for processing
            response = client.messages.create(
                model="claude-3-5-sonnet-20241022",
                tools=[SCRAPER_TOOL_SCHEMA],
                messages=[
                    {"role": "user", "content": ...},
                    {"role": "assistant", "content": response.content},
                    {
                        "role": "user",
                        "content": [{
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(listings)
                        }]
                    }
                ]
            )
    
    return listings
```

### Flow Example
```
User: "Find Tesla Model Y under $32K"
    ↓
Claude Agent receives prompt
    ↓
Claude decides: "I should call web_scraper tool"
    ↓
Claude calls: web_scraper({
    make: "Tesla",
    model: "Model Y",
    mileage_max: 60000,
    budget: 32000
})
    ↓
MCP Tool: scrape_listings(...)
    ↓
[50 vehicles returned to Claude]
    ↓
Claude processes results
    ↓
Returns structured response
```

### Advantages
✅ Claude can reason about parameters  
✅ Intelligent tool usage  
✅ Natural language understanding  
✅ Claude can decide *if* to call tool  

### When to Use
- Complex parameter inference needed
- Claude should decide *when* to use tool
- Natural language interface preferred
- Cost is not critical

---

## Pattern 3: Hybrid Pattern (LangGraph + Claude)

### Architecture
```
LangGraph Node → Claude Tool-Calling Agent → MCP Tool → Service
    ↓
All within LangGraph state machine
```

### Code Structure

```python
# agents/graph_hybrid.py
from langgraph.graph import StateGraph
from agents.tool_calling_agents import scraper_agent_with_claude
from agents.comparator_agent import run_comparator_agent

class VeriCheckStateWithAI(TypedDict):
    """Extended state with Claude decisions"""
    make: str
    raw_listings: list
    vision_scores: dict
    battery_scores: dict
    fair_values: dict
    final_report: list
    
    # New fields for tracking Claude decisions
    claude_decisions: dict
    confidence_scores: dict


def scraper_node_ai(state):
    """LangGraph node with Claude tool-calling"""
    result = scraper_agent_with_claude(state)  # Returns listings
    state["raw_listings"] = result
    state["claude_decisions"]["scraper"] = "called web_scraper"
    return state


def vision_node_ai(state):
    """LangGraph node with Claude vision analysis"""
    scores = {}
    for listing in state["raw_listings"]:
        score = vision_agent_with_claude(state, listing)
        scores[listing["listing_id"]] = score
    state["vision_scores"] = scores
    state["claude_decisions"]["vision"] = f"analyzed {len(scores)} images"
    return state


def comparator_node(state):
    """Deterministic ranking (no Claude)"""
    top_5 = run_comparator_agent(state)
    state["final_report"] = top_5
    return state


def create_hybrid_workflow():
    """Hybrid: LangGraph + Claude at each node"""
    
    graph = StateGraph(VeriCheckStateWithAI)
    
    # Mix of AI nodes (Claude) and deterministic nodes
    graph.add_node("scraper", scraper_node_ai)
    graph.add_node("vision", vision_node_ai)
    graph.add_node("battery", battery_node)  # No Claude
    graph.add_node("price", price_node_ai)   # Claude-assisted
    graph.add_node("comparator", comparator_node)
    
    graph.add_edge("scraper", "vision")
    graph.add_edge("vision", "battery")
    graph.add_edge("battery", "price")
    graph.add_edge("price", "comparator")
    
    graph.set_entry_point("scraper")
    graph.set_finish_point("comparator")
    
    return graph.compile()


def run_hybrid_workflow(user_inputs):
    """Execute hybrid workflow"""
    
    graph = create_hybrid_workflow()
    
    initial_state = VeriCheckStateWithAI(
        make=user_inputs.get("make"),
        model=user_inputs.get("model"),
        raw_listings=[],
        vision_scores={},
        battery_scores={},
        fair_values={},
        final_report=[],
        claude_decisions={},
        confidence_scores={}
    )
    
    result = graph.invoke(initial_state)
    
    print(f"Claude decisions: {result['claude_decisions']}")
    return result
```

### Flow Example
```
LangGraph orchestrates:
├─ Scraper Node (Claude AI)
│  └─ Claude calls web_scraper tool
│     └─ Returns 50 listings
│
├─ Vision Node (Claude AI)
│  └─ Claude analyzes images
│     └─ Returns condition scores
│
├─ Battery Node (Deterministic)
│  └─ Calculates health %
│     └─ Returns battery scores
│
├─ Price Node (Claude AI)
│  └─ Claude estimates fair values
│     └─ Returns pricing
│
└─ Comparator Node (Deterministic)
   └─ Ranks by bargain score
      └─ Returns top 5
```

### Advantages
✅ Mix of AI and deterministic logic  
✅ Best of both patterns  
✅ Observable state machine  
✅ Claude helps with complex decisions  
✅ Deterministic ranking ensures consistency  

### When to Use
- Need intelligent routing + state management
- Want Claude assistance in some steps
- Need full observability of decisions
- Cost is acceptable

---

## Comparison

| Aspect | Direct | Claude Tool-Calling | Hybrid |
|--------|--------|-------------------|--------|
| **Speed** | ⚡ Fast | 🐢 Slow (API calls) | 🐢 Slow |
| **Complexity** | Simple | Medium | Medium |
| **Observability** | Medium | Low | High |
| **Cost** | 💰 Low | 💰💰💰 High | 💰💰💰 High |
| **Intelligence** | None | High | Medium (mixed) |
| **Use Direct Calls** | Yes | Only for tool execution | Yes |
| **Best For** | Sequential workflows | Reasoning workflows | Balanced workflows |

---

## Integration Best Practices

### 1. Keep State Immutable

```python
# ❌ BAD - Modifying shared state
def vision_node(state):
    state["vision_scores"]["tesla-1"] = score  # Modifying!
    return state

# ✅ GOOD - Creating new dict
def vision_node(state):
    new_scores = state["vision_scores"].copy()  # or {}
    new_scores["tesla-1"] = score
    state["vision_scores"] = new_scores
    return state
```

### 2. Extract Input Early

```python
# ✅ GOOD - Extract once
def scraper_node(state):
    inputs = {
        "make": state["make"],
        "model": state["model"],
        "year": state["year"],
    }
    listings = run_scraper_agent(inputs)
    state["raw_listings"] = listings
    return state
```

### 3. Type the State

```python
# ✅ GOOD - TypedDict prevents mistakes
class VeriCheckState(TypedDict):
    make: str
    raw_listings: list
    vision_scores: dict
```

### 4. Handle Errors in Nodes

```python
# ✅ GOOD - Graceful error handling
def vision_node(state):
    try:
        scores = run_vision_agent(state)
    except Exception as e:
        print(f"Vision failed: {e}")
        scores = {}  # Fallback
    state["vision_scores"] = scores
    return state
```

### 5. Log at Node Level

```python
# ✅ GOOD - Understand flow
def scraper_node(state):
    print(f"[Scraper] Input: {state['make']} {state['model']}")
    listings = run_scraper_agent(state)
    print(f"[Scraper] Output: {len(listings)} listings")
    state["raw_listings"] = listings
    return state
```

---

## Testing Patterns

### Test Single Node

```python
# Test scraper_node in isolation
def test_scraper_node():
    mock_state = {
        "make": "Tesla",
        "model": "Model Y",
        "year": 2022,
        "mileage_max": 60000,
        "region": "California",
        "budget": 32000,
        "raw_listings": [],
    }
    
    result = scraper_node(mock_state)
    
    assert "raw_listings" in result
    assert len(result["raw_listings"]) > 0
```

### Test Node Chain

```python
# Test multiple nodes together
def test_scraper_to_vision():
    mock_state = {
        "make": "Tesla",
        "model": "Model Y",
        "raw_listings": [],
        "vision_scores": {},
    }
    
    state = scraper_node(mock_state)
    state = vision_node(state)
    
    assert len(state["vision_scores"]) > 0
```

### Test Full Graph

```python
# Test entire workflow
def test_full_workflow():
    user_inputs = {
        "make": "Tesla",
        "model": "Model Y",
        "year": 2022,
        "budget": 32000,
    }
    
    result = run_vericheck_workflow(user_inputs)
    
    assert "final_report" in result
    assert len(result["final_report"]) > 0
```

---

## Common Integration Issues

### Issue 1: State Not Updated

```python
# ❌ WRONG - Returns without updating state
def scraper_node(state):
    listings = run_scraper_agent(state)
    # Missing: state["raw_listings"] = listings
    return state

# ✅ CORRECT
def scraper_node(state):
    listings = run_scraper_agent(state)
    state["raw_listings"] = listings  # ← Update state
    return state
```

### Issue 2: MCP Tool Returns Wrong Format

```python
# ❌ Tool returns wrong format
def analyze_listing_images(image_url):
    return 85  # Just a number, should be dict!

# ✅ Tool returns correct format
def analyze_listing_images(image_url):
    return {
        "condition_score": 85,
        "damage_flags": [],
        ...
    }
```

### Issue 3: Claude Tool Schema Mismatch

```python
# ❌ Schema doesn't match tool signature
SCHEMA = {
    "properties": {
        "make": {"type": "string"},
        "year": {"type": "integer"},  # ← int type
    }
}

def scrape_listings(make, year):  # ← expects string + int
    ...

# But Claude calls with: {make: "Tesla", year: "2022"}  # ← string!

# ✅ Fix: Correct schema
SCHEMA = {
    "properties": {
        "make": {"type": "string"},
        "year": {"type": "integer"},
    }
}
```

---

## Example: Adding a New Node

### Step 1: Define Node Function

```python
def new_feature_node(state):
    """New LangGraph node"""
    result = run_new_feature_agent(state)
    state["new_feature_results"] = result
    return state
```

### Step 2: Create Agent

```python
def run_new_feature_agent(state):
    """Agent that calls new MCP tool"""
    from mcp_server.tools.new_tool import new_function
    
    result = new_function(
        param1=state["param1"],
        param2=state["param2"]
    )
    return result
```

### Step 3: Create MCP Tool

```python
# mcp_server/tools/new_tool.py
def new_function(param1, param2):
    """Reusable MCP tool"""
    # Implementation
    return result
```

### Step 4: Add to Graph

```python
def create_vericheck_graph():
    graph = StateGraph(VeriCheckState)
    
    # ... existing nodes ...
    
    graph.add_node("new_feature", new_feature_node)
    graph.add_edge("price", "new_feature")  # Insert after price node
    graph.add_edge("new_feature", "comparator")
    
    # ... rest of graph ...
```

---

## Summary

**Three integration patterns:**

1. **Direct** - Simple, fast, no AI
   - Use when workflow is deterministic
   - Node → Agent → Tool

2. **Claude Tool-Calling** - Intelligent, but complex
   - Use when Claude should decide
   - Node → Claude → Tool

3. **Hybrid** - Best of both
   - Use when you want observability + intelligence
   - LangGraph orchestrates Mix of Claude & deterministic

**Best Practice:**
- Start with Direct pattern (simplest)
- Add Claude tool-calling where needed
- Keep state immutable
- Test each node independently
- Log at node boundaries for debugging

