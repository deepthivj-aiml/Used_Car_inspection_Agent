# MCP (Model Context Protocol) Tools - Summary Guide

## What is MCP in VeriCheck?

MCP Tools are **reusable Python functions** in `mcp_server/tools/` that encapsulate specific business logic and are imported directly by agents.

**Not an RPC protocol** - Just clean, importable functions.

---

## The 4 Main MCP Tools

### 1. **Scraper Tool** (`mcp_server/tools/scraper_tool.py`)
```python
scrape_listings(make, model, year, mileage_max, region, budget, input_urls)
→ Returns: List[50-100 vehicle dictionaries]
```
- Calls Tesla API, Carvana scraper, CarMax API, AutoTrader, Facebook, eBay, Google Search
- Normalizes all results to standard format
- Filters by confidence & budget
- **Called by**: `agents/scraper_agent.py`

### 2. **Vision Tool** (`mcp_server/tools/vision_tool.py`)
```python
analyze_listing_images(image_url, listing_id)
→ Returns: {condition_score, damage_flags, interior_wear, ...}
```
- Uses Claude Vision API (optional) or MD5-based scoring
- Returns condition score 0-100
- **Called by**: `agents/vision_agent.py` (50x, once per listing)

### 3. **Battery Tool** (`mcp_server/tools/battery_tool.py`)
```python
estimate_battery_health(make, model, year, reported_range_miles)
→ Returns: {battery_health_pct, tier, replace_flag}
```
- Calculates health % = (range / baseline) × 100
- Classifies into tiers: A (>90%), B (>80%), C (<80%)
- **Called by**: `agents/battery_agent.py` (50x, once per listing)

### 4. **Pricing Tool** (`mcp_server/tools/pricing_tool.py`)
```python
price_listing(vehicle_age, mileage, condition_score, battery_health_pct, days_on_market, price_per_mile)
→ Returns: {fair_value, low, high, source}
```
- Calls XGBoost price prediction model
- Uses vision + battery scores as inputs
- Returns fair value with 93%-107% range
- **Called by**: `agents/price_agent.py` (50x, once per listing)

---

## How Agents Use MCP Tools

### Pattern 1: Simple Import + Call
```python
# agents/battery_agent.py
from mcp_server.tools.battery_tool import estimate_battery_health

def run_battery_agent(state):
    for listing in state["raw_listings"]:
        scores[listing_id] = estimate_battery_health(
            make=state["make"],
            model=state["model"],
            year=state["year"],
            reported_range_miles=listing.get("reported_range_miles", 240),
        )
    state["battery_scores"] = scores
    return state
```

### Pattern 2: Tool Output → Next Tool Input
```python
# agents/price_agent.py
from mcp_server.tools.pricing_tool import price_listing

def run_price_agent(state):
    fair_values = {}
    for listing in state["raw_listings"]:
        # Use results from previous tools
        fair_values[listing_id] = price_listing(
            condition_score=state["vision_scores"].get(listing_id, {}).get("condition_score", 70),  # ← From vision tool
            battery_health_pct=state["battery_scores"].get(listing_id, {}).get("battery_health_pct", 85),  # ← From battery tool
            # ... other inputs
        )
    state["fair_values"] = fair_values
    return state
```

---

## Tool Call Flow Diagram

```
User Input
   ↓
[ORCHESTRATOR: agents/graph.py]
   ├─ run_scraper_agent()
   │  └─ calls: scrape_listings()
   │     └─ returns: raw_listings
   │
   ├─ run_vision_agent()
   │  └─ calls: analyze_listing_images() × 50
   │     └─ returns: vision_scores
   │
   ├─ run_battery_agent()
   │  └─ calls: estimate_battery_health() × 50
   │     └─ returns: battery_scores
   │
   ├─ run_price_agent()
   │  └─ calls: price_listing() × 50
   │     (uses vision_scores + battery_scores)
   │     └─ returns: fair_values
   │
   └─ run_comparator_agent()
      └─ no tool calls (deterministic ranking)
         └─ returns: final_report (Top 5)
   ↓
Output: Top 5 Recommendations
```

---

## File Structure

```
VeriCheck/
├─ agents/
│  ├─ graph.py                    # Orchestrator (import agents)
│  ├─ graph_langgraph.py          # LangGraph version
│  ├─ graph_hybrid.py             # LangGraph + Claude
│  ├─ scraper_agent.py            # Calls scraper_tool.scrape_listings()
│  ├─ vision_agent.py             # Calls vision_tool.analyze_listing_images()
│  ├─ battery_agent.py            # Calls battery_tool.estimate_battery_health()
│  ├─ price_agent.py              # Calls pricing_tool.price_listing()
│  ├─ oem_agent.py                # No tool calls
│  └─ comparator_agent.py         # No tool calls
│
├─ mcp_server/                    # ← MCP TOOLS HERE
│  ├─ __init__.py
│  └─ tools/
│     ├─ scraper_tool.py          # def scrape_listings()
│     ├─ vision_tool.py           # def analyze_listing_images()
│     ├─ battery_tool.py          # def estimate_battery_health()
│     ├─ pricing_tool.py          # def price_listing()
│     ├─ competitor_tool.py       # (unused)
│     ├─ compliance_tool.py       # (unused)
│     └─ __init__.py
│
├─ data_pipeline/                 # Called by scraper_tool
│  └─ scrapers/
│     ├─ tesla_scraper.py
│     ├─ carvana_scraper.py
│     ├─ carmax_scraper.py
│     ├─ autotrader_scraper.py
│     ├─ facebook_scraper.py
│     ├─ ebay_scraper.py
│     └─ google_search_scraper.py
│
├─ models/                        # Called by pricing_tool
│  ├─ price_model.py              # XGBoost predictions
│  └─ bargain_scorer.py
│
└─ services/                      # Called by tools
   ├─ ai_clients.py               # Claude Vision API
   └─ url_utils.py                # URL validation
```

---

## Key Characteristics of MCP Tools in VeriCheck

✅ **Pure Functions**: No side effects, same input = same output  
✅ **Importable**: Simple `from mcp_server.tools.X import func_name`  
✅ **Testable**: Can test each tool independently  
✅ **Stateless**: Don't modify shared state  
✅ **Observable**: Full visibility into inputs/outputs  
✅ **No RPC Overhead**: Direct Python function calls  
✅ **Composable**: Output of one tool feeds into next  

---

## Example: End-to-End Tool Usage

```python
# 1. User searches for cars
user_input = {
    "make": "Tesla",
    "model": "Model Y",
    "year": 2022,
    "mileage_max": 60000,
    "region": "California",
    "budget": 32000.0,
}

# 2. Orchestrator runs workflow
from agents.graph import run_vericheck_workflow
result = run_vericheck_workflow(user_input)

# 3. Behind the scenes:
#    → scraper_agent calls scraper_tool.scrape_listings()
#        returns 50 listings
#    → vision_agent calls vision_tool.analyze_listing_images() 50×
#        returns condition scores
#    → battery_agent calls battery_tool.estimate_battery_health() 50×
#        returns battery health %
#    → price_agent calls pricing_tool.price_listing() 50×
#        returns fair values
#    → comparator_agent (no tool call)
#        returns top 5

# 4. Results
print(result["final_report"][0])
# {
#   "rank": 1,
#   "title": "2022 Tesla Model Y",
#   "asking_price": 31500,
#   "fair_value": 32150,
#   "condition_score": 85,
#   "battery_health_pct": 92.3,
#   "bargain_score": 8.5,
#   "recommended_offer": 30545,
#   "url": "https://...",
# }
```

---

## Testing MCP Tools Individually

### Test Scraper Tool
```bash
python -c "
from mcp_server.tools.scraper_tool import scrape_listings
listings = scrape_listings('Tesla', 'Model Y', 2022, 60000, 'California', 32000.0)
print(f'Found {len(listings)} listings')
"
```

### Test Vision Tool
```bash
python -c "
from mcp_server.tools.vision_tool import analyze_listing_images
score = analyze_listing_images('https://example.com/car.jpg', 'test-1')
print(f'Condition score: {score[\"condition_score\"]}/100')
"
```

### Test Battery Tool
```bash
python -c "
from mcp_server.tools.battery_tool import estimate_battery_health
health = estimate_battery_health('Tesla', 'Model Y', 2022, 240)
print(f'Battery health: {health[\"battery_health_pct\"]}%')
"
```

### Test Price Tool
```bash
python -c "
from mcp_server.tools.pricing_tool import price_listing
price = price_listing(2, 28000, 85, 92.3, 15, 63.0)
print(f'Fair value: \${price[\"fair_value\"]:,.0f}')
"
```

---

## Environment Variables Affecting MCP Tools

```bash
# Scraper Tool
ENABLE_WEB_SEARCH=true                 # Enable web search (default: true)
SERPAPI_KEY=...                        # Use SerpAPI (else DuckDuckGo)
ENABLE_DEMO_LISTINGS=false             # Use demo data (default: false)
ENABLE_LIVE_SCRAPING=false             # Use Selenium (default: false)

# Vision Tool
ENABLE_VISION_AI=false                 # Use Claude Vision (default: false)
ANTHROPIC_VISION_MODEL=...             # Vision model name
ANTHROPIC_VISION_TEMPERATURE=0.2       # Temperature

# Price Tool
(No specific env vars)
```

---

## Summary

| Aspect | Detail |
|--------|--------|
| **What** | Reusable Python functions encapsulating business logic |
| **Where** | `mcp_server/tools/*.py` |
| **How** | Agents import and call them directly |
| **Why** | Clean separation, testability, observability |
| **Tools** | 4 main tools (scraper, vision, battery, pricing) |
| **Flow** | Tool outputs → State → Next agent → Next tool |
| **Testing** | Each tool can be tested independently |

---

## Documentation Files

- **MCP_TOOLS_USAGE.md** - Deep dive into how each tool works
- **MCP_CODE_REFERENCE.md** - Exact code examples for all tools
- **MCP_ARCHITECTURE.md** - Visual architecture & call stack diagrams
- **This file** - Quick summary reference

