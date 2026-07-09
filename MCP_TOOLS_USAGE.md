# How MCP (Model Context Protocol) Tools Are Used in VeriCheck Code

## Overview

MCP tools in VeriCheck are **reusable functions** that encapsulate specific functionality:

- **Scraper Tool**: Web scraping from multiple marketplaces
- **Vision Tool**: Vehicle condition analysis from images
- **Battery Tool**: Battery health estimation
- **Pricing Tool**: Fair value calculation
- **Compliance Tool**: Regulatory compliance checking
- **Competitor Tool**: OEM pricing comparison

Each tool is **importable and callable** from agents, making them modular and testable.

---

## Architecture: How MCP Tools Fit In

```
┌─────────────────────────────────┐
│     Agents Layer                │
│  (agents/*.py)                  │
│  ├─ scraper_agent               │
│  ├─ vision_agent                │ ← Calls MCP tools
│  ├─ battery_agent               │
│  ├─ price_agent                 │
│  └─ comparator_agent            │
└──────────────┬──────────────────┘
               │
        ┌──────▼──────────────────┐
        │   MCP Tools Layer       │
        │   (mcp_server/tools/)   │ ← Business logic
        │  ├─ scraper_tool.py     │
        │  ├─ vision_tool.py      │
        │  ├─ battery_tool.py     │
        │  ├─ pricing_tool.py     │
        │  ├─ compliance_tool.py  │
        │  └─ competitor_tool.py  │
        └──────┬──────────────────┘
               │
        ┌──────▼──────────────────┐
        │   Services Layer        │
        │   (services/,models/,   │ ← External APIs,
        │    data_pipeline/)      │    ML models, scrapers
        │  ├─ ai_clients.py       │
        │  ├─ price_model.py      │
        │  ├─ scrapers/*          │
        │  └─ url_utils.py        │
        └────────────────────────┘
```

---

## MCP Tool #1: Scraper Tool

### **File**: `mcp_server/tools/scraper_tool.py`

### **Main Function**:
```python
def scrape_listings(
    make: str,
    model: str,
    year: int,
    mileage_max: int,
    region: str,
    budget: float,
    input_urls: List[str] | None = None,
) -> List[Dict[str, Any]]:
    """Collect a demo-ready list of used EV listings from public sources."""
```

### **What It Does**:
1. Calls all marketplace scrapers (Tesla, Carvana, CarMax, AutoTrader, etc.)
2. Normalizes results to standard format
3. Filters by budget and mileage
4. Returns confidence scores

### **How Agent Calls It**:

**File**: `agents/scraper_agent.py`
```python
from mcp_server.tools.scraper_tool import scrape_listings

def run_scraper_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    # 1. Call MCP tool with parameters
    listings = scrape_listings(
        make=state["make"],              # e.g., "Tesla"
        model=state["model"],            # e.g., "Model Y"
        year=state["year"],              # e.g., 2022
        mileage_max=state["mileage_max"],  # e.g., 60000
        region=state["region"],          # e.g., "California"
        budget=state["budget"],          # e.g., 32000.0
        input_urls=state.get("input_urls", []),
    )
    
    # 2. Store result in state
    state["raw_listings"] = listings
    
    # 3. Return updated state
    return state
```

### **Output Format**:
```python
listings = [
    {
        "listing_id": "tesla-1",
        "source": "Tesla",
        "make": "Tesla",
        "model": "Model Y",
        "year": 2022,
        "mileage": 28000,
        "asking_price": 31500,
        "location": "Austin, TX",
        "image_urls": ["https://..."],
        "reported_range_miles": 240,
        "url": "https://...",
        "confidence": 0.87,
        "confidence_reasons": ["url_reachable", "title_present", "real_image_present"],
        # ... 45+ more fields
    },
    # ... more listings (50-100 total)
]
```

### **Internal Flow** (scraper_tool.py):
```python
def scrape_listings(...):
    sources = []
    
    # 1. Web search (DuckDuckGo or SerpAPI)
    if os.getenv("ENABLE_WEB_SEARCH", "true").lower() in ("1", "true", "yes"):
        web_engine = "serpapi" if os.getenv("SERPAPI_KEY") else "duckduckgo"
        web_results = search_web_for_used_cars(...)  # ← Calls data_pipeline scraper
        sources.append(lambda *_args, **_kwargs: web_results)
    
    # 2. Marketplace scrapers
    sources.extend([
        scrape_tesla_listings,        # ← data_pipeline/scrapers/tesla_scraper.py
        scrape_carvana_listings,      # ← data_pipeline/scrapers/carvana_scraper.py
        scrape_carmax_listings,       # ← data_pipeline/scrapers/carmax_scraper.py
        scrape_autotrader_listings,   # ← data_pipeline/scrapers/autotrader_scraper.py
        # ... more
    ])
    
    # 3. Execute all scrapers
    listings = []
    for scraper in sources:
        listings.extend(scraper(make, model, year, mileage_max, region, budget))
    
    # 4. Normalize all listings to standard format
    normalized = [_normalize_listing(listing, ...) for listing in listings]
    
    # 5. Enrich with summaries
    enriched = [_enrich_listing(listing, region) for listing in normalized]
    
    # 6. Filter by budget and URL quality
    budget_ceiling = budget * 1.10
    strict_rows = [
        listing for listing in enriched
        if listing.get("is_single_vehicle_url")
        and listing.get("asking_price", 0) > 0
        and listing.get("asking_price", 0) <= budget_ceiling
    ]
    
    return strict_rows
```

---

## MCP Tool #2: Vision Tool

### **File**: `mcp_server/tools/vision_tool.py`

### **Main Function**:
```python
def analyze_listing_images(image_url: str, listing_id: str) -> Dict[str, Any]:
    """Return a deterministic vision-style score for a listing image."""
```

### **What It Does**:
- Calls Claude Vision API (if enabled)
- Falls back to MD5 hash-based deterministic scoring
- Returns condition score (0-100)

### **How Agent Calls It**:

**File**: `agents/vision_agent.py`
```python
from mcp_server.tools.vision_tool import analyze_listing_images

def run_vision_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    scores: Dict[str, Dict[str, Any]] = {}
    
    # Loop through all listings
    for listing in state.get("raw_listings", []):
        listing_id = listing.get("listing_id", listing.get("source", "listing"))
        image_url = listing.get("image_urls", [None])[0] if listing.get("image_urls") else None
        
        # 1. Call MCP tool for each image
        scores[listing_id] = analyze_listing_images(
            image_url=image_url,
            listing_id=listing_id
        )
    
    # 2. Store all scores in state
    state["vision_scores"] = scores
    
    # 3. Return updated state
    return state
```

### **Output Format**:
```python
vision_scores = {
    "tesla-1": {
        "condition_score": 85,           # 0-100
        "damage_flags": [],              # ["minor cosmetic wear", ...]
        "interior_wear": "light",        # "light" | "moderate" | "heavy"
        "paint_issues": "none",          # "none" | "minor" | "major"
        "image_url": "https://...",
        "listing_id": "tesla-1"
    },
    "carvana-5": {
        "condition_score": 78,
        "damage_flags": ["wheel scuff"],
        "interior_wear": "moderate",
        "paint_issues": "minor",
        # ...
    },
    # ... more listings
}
```

### **Tool Implementation** (mcp_server/tools/vision_tool.py):
```python
def analyze_listing_images(image_url: str, listing_id: str) -> Dict[str, Any]:
    if not image_url:
        image_url = f"https://example.com/{listing_id}.jpg"
    
    # Option 1: Use Claude Vision API (if enabled)
    if os.getenv("ENABLE_VISION_AI", "false").lower() in ("1", "true", "yes"):
        ai_result = analyze_with_anthropic(
            image_url=image_url,
            listing_id=listing_id,
            model=os.getenv("ANTHROPIC_VISION_MODEL", "claude-sonnet-4-6"),
            temperature=0.2,
            max_tokens=300,
        )
        if ai_result:
            ai_result["image_url"] = image_url
            return ai_result
    
    # Option 2: Deterministic MD5-based scoring (default)
    digest = hashlib.md5(image_url.encode("utf-8")).hexdigest()
    score = 70 + int(digest[:2], 16) % 20  # 70-89 range
    damage_flags = []
    if int(digest[2], 16) % 3 == 0:
        damage_flags.append("minor cosmetic wear")
    if int(digest[3], 16) % 4 == 0:
        damage_flags.append("wheel scuff")
    
    return {
        "condition_score": score,
        "damage_flags": damage_flags,
        "interior_wear": "light" if score > 75 else "moderate",
        "paint_issues": "none" if score > 80 else "minor",
        "image_url": image_url,
        "listing_id": listing_id,
    }
```

---

## MCP Tool #3: Battery Tool

### **File**: `mcp_server/tools/battery_tool.py`

### **Main Function**:
```python
def estimate_battery_health(
    make: str,
    model: str,
    year: int,
    reported_range_miles: float,
    vin: str | None = None
) -> Dict[str, Any]:
    """Estimate battery health from reported range vs baseline."""
```

### **What It Does**:
- Calculates battery health % = (reported_range / baseline_range) × 100
- Classifies into tiers: A (>90%), B (80-90%), C (<80%)
- Flags vehicles needing replacement

### **How Agent Calls It**:

**File**: `agents/battery_agent.py`
```python
from mcp_server.tools.battery_tool import estimate_battery_health

def run_battery_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    scores: Dict[str, Dict[str, Any]] = {}
    
    # Loop through all listings
    for listing in state.get("raw_listings", []):
        listing_id = listing.get("listing_id", listing.get("source", "listing"))
        
        # 1. Call MCP tool with vehicle data
        scores[listing_id] = estimate_battery_health(
            make=state["make"],                                    # "Tesla"
            model=state["model"],                                  # "Model Y"
            year=state["year"],                                    # 2022
            reported_range_miles=listing.get("reported_range_miles", 240),
            vin=listing.get("vin"),
        )
    
    # 2. Store all battery scores in state
    state["battery_scores"] = scores
    
    # 3. Return updated state
    return state
```

### **Output Format**:
```python
battery_scores = {
    "tesla-1": {
        "battery_health_pct": 92.3,      # 0-110% (can exceed 100% if over-reported)
        "tier": "A",                     # "A" (>90%) | "B" (>80%) | "C"
        "replace_flag": False,           # True if <80%
        "estimated_true_range": 240.0
    },
    "carvana-5": {
        "battery_health_pct": 78.5,
        "tier": "C",
        "replace_flag": True,            # ⚠️ Battery replacement needed
        "estimated_true_range": 188.4
    },
    # ... more vehicles
}
```

### **Tool Implementation** (mcp_server/tools/battery_tool.py):
```python
def estimate_battery_health(make, model, year, reported_range_miles, vin=None):
    # Baseline range by make/model
    baseline_range = 260 if "Model" in model else 240
    
    # Calculate health percentage
    health_pct = (reported_range_miles / baseline_range) * 100
    
    # Classify into tiers
    tier = "A" if health_pct > 90 else "B" if health_pct > 80 else "C"
    replace_flag = health_pct < 80
    
    return {
        "battery_health_pct": round(health_pct, 1),
        "tier": tier,
        "replace_flag": replace_flag,
        "estimated_true_range": round(reported_range_miles, 1),
    }
```

---

## MCP Tool #4: Pricing Tool

### **File**: `mcp_server/tools/pricing_tool.py`

### **Main Function**:
```python
def price_listing(
    vehicle_age_years: int,
    mileage: int,
    condition_score: float,
    battery_health_pct: float,
    days_on_market: int,
    price_per_mile: float
) -> Dict[str, Any]:
    """Call a local price model and return fair-value estimate."""
```

### **What It Does**:
- Calls XGBoost price prediction model
- Returns fair value, low/high range
- Uses data from vision & battery agents

### **How Agent Calls It**:

**File**: `agents/price_agent.py`
```python
from mcp_server.tools.pricing_tool import price_listing

def run_price_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    fair_values: Dict[str, Dict[str, Any]] = {}
    fallback_mileage = max(10000, int(state.get("mileage_max", 60000)) // 2)
    
    # Loop through all listings
    for listing in state.get("raw_listings", []):
        listing_id = listing.get("listing_id", listing.get("source", "listing"))
        asking_price = float(listing.get("asking_price", 0) or 0)
        mileage = int(listing.get("mileage", 0) or 0)
        if mileage <= 0:
            mileage = fallback_mileage
        
        price_per_mile = asking_price / 500.0 if asking_price > 0 else 0.0
        
        # 1. Call MCP tool with all relevant data
        fair_values[listing_id] = price_listing(
            vehicle_age_years=max(1, state["year"] - 2020),
            mileage=mileage,
            # ↓ Get from vision agent output
            condition_score=state["vision_scores"].get(listing_id, {}).get("condition_score", 70),
            # ↓ Get from battery agent output
            battery_health_pct=state["battery_scores"].get(listing_id, {}).get("battery_health_pct", 85),
            days_on_market=listing.get("days_on_market", 30),
            price_per_mile=price_per_mile,
        )
    
    # 2. Store all fair values in state
    state["fair_values"] = fair_values
    
    # 3. Return updated state
    return state
```

### **Output Format**:
```python
fair_values = {
    "tesla-1": {
        "fair_value": 32150.00,          # Predicted fair market value
        "low": 29899.50,                 # 93% of fair_value
        "high": 34400.50,                # 107% of fair_value
        "source": "databricks_xgboost_v1"
    },
    "carvana-5": {
        "fair_value": 28900.00,
        "low": 26897.00,
        "high": 30923.00,
        "source": "databricks_xgboost_v1"
    },
    # ... more vehicles
}
```

### **Tool Implementation** (mcp_server/tools/pricing_tool.py):
```python
from models.price_model import predict_fair_value

def price_listing(
    vehicle_age_years, mileage, condition_score, battery_health_pct,
    days_on_market, price_per_mile
):
    # 1. Call ML model with all features
    fair_value = predict_fair_value(
        vehicle_age_years=vehicle_age_years,
        mileage=mileage,
        condition_score=condition_score,
        battery_health_pct=battery_health_pct,
        days_on_market=days_on_market,
        price_per_mile=price_per_mile,
    )
    
    # 2. Generate low/high range
    return {
        "fair_value": round(fair_value, 2),
        "low": round(fair_value * 0.93, 2),
        "high": round(fair_value * 1.07, 2),
        "source": "databricks_xgboost_v1",
    }
```

---

## Complete Data Flow Example

```
INPUT: User searches for "2022 Tesla Model Y in California under $32,000"
        ↓
┌───────────────────────────────────────────────────────────────────┐
│ STAGE 1: SCRAPER AGENT calls SCRAPER TOOL                         │
│                                                                   │
│ Agent calls:                                                      │
│   scrape_listings(                                                │
│     make="Tesla", model="Model Y", year=2022,                    │
│     mileage_max=60000, region="California", budget=32000.0       │
│   )                                                               │
│                                                                   │
│ Tool returns:                                                     │
│   raw_listings = [                                                │
│     {                                                             │
│       listing_id: "tesla-1",                                      │
│       asking_price: 31500,                                        │
│       mileage: 28000,                                             │
│       image_urls: ["https://..."],                                │
│       reported_range_miles: 240,                                  │
│       confidence: 0.87,                                           │
│       ... 45+ fields                                              │
│     },                                                            │
│     { ... 49+ more listings ... }                                 │
│   ]                                                               │
│                                                                   │
│ State updated:  state["raw_listings"] = [50 vehicles]            │
└───────────────────────────────────────────────────────────────────┘
        ↓
┌───────────────────────────────────────────────────────────────────┐
│ STAGE 2: VISION AGENT calls VISION TOOL for each listing          │
│                                                                   │
│ For each listing:                                                 │
│   Agent calls:                                                    │
│     analyze_listing_images(                                       │
│       image_url="https://...",                                    │
│       listing_id="tesla-1"                                        │
│     )                                                             │
│                                                                   │
│ Tool returns:                                                     │
│   {                                                               │
│     condition_score: 85,                                          │
│     damage_flags: [],                                             │
│     interior_wear: "light",                                       │
│     paint_issues: "none"                                          │
│   }                                                               │
│                                                                   │
│ State updated:  state["vision_scores"] = {                        │
│   "tesla-1": {condition_score: 85, ...},                          │
│   "carvana-5": {condition_score: 78, ...},                        │
│   ... (50 vehicles)                                               │
│ }                                                                 │
└───────────────────────────────────────────────────────────────────┘
        ↓
┌───────────────────────────────────────────────────────────────────┐
│ STAGE 3: BATTERY AGENT calls BATTERY TOOL for each listing        │
│                                                                   │
│ For each listing:                                                 │
│   Agent calls:                                                    │
│     estimate_battery_health(                                      │
│       make="Tesla", model="Model Y", year=2022,                  │
│       reported_range_miles=240                                    │
│     )                                                             │
│                                                                   │
│ Tool returns:                                                     │
│   {                                                               │
│     battery_health_pct: 92.3,                                     │
│     tier: "A",                                                    │
│     replace_flag: False                                           │
│   }                                                               │
│                                                                   │
│ State updated:  state["battery_scores"] = {                       │
│   "tesla-1": {battery_health_pct: 92.3, tier: "A", ...},         │
│   "carvana-5": {battery_health_pct: 78.5, tier: "C", ...},       │
│   ... (50 vehicles)                                               │
│ }                                                                 │
└───────────────────────────────────────────────────────────────────┘
        ↓
┌───────────────────────────────────────────────────────────────────┐
│ STAGE 4: PRICE AGENT calls PRICING TOOL for each listing          │
│                                                                   │
│ For each listing:                                                 │
│   Agent calls:                                                    │
│     price_listing(                                                │
│       vehicle_age_years=2,                                        │
│       mileage=28000,                                              │
│       condition_score=85,    ← FROM vision_scores                 │
│       battery_health_pct=92.3, ← FROM battery_scores              │
│       days_on_market=15,                                          │
│       price_per_mile=63.0                                         │
│     )                                                             │
│                                                                   │
│ Tool returns:                                                     │
│   {                                                               │
│     fair_value: 32150.00,                                         │
│     low: 29899.50,                                                │
│     high: 34400.50,                                               │
│     source: "databricks_xgboost_v1"                               │
│   }                                                               │
│                                                                   │
│ State updated:  state["fair_values"] = {                          │
│   "tesla-1": {fair_value: 32150, ...},                            │
│   "carvana-5": {fair_value: 28900, ...},                          │
│   ... (50 vehicles)                                               │
│ }                                                                 │
└───────────────────────────────────────────────────────────────────┘
        ↓
┌───────────────────────────────────────────────────────────────────┐
│ STAGE 5: COMPARATOR AGENT (no MCP tool call)                      │
│   - Ranks by bargain_score                                        │
│   - Filters by budget                                             │
│   - Calculates recommended_offer                                  │
│   - Returns Top 5 recommendations                                 │
└───────────────────────────────────────────────────────────────────┘
        ↓
OUTPUT: final_report = [
  {
    rank: 1,
    title: "2022 Tesla Model Y",
    asking_price: 31500,
    fair_value: 32150,
    condition_score: 85,
    battery_health_pct: 92.3,
    bargain_score: 8.5,
    recommended_offer: 30545,
    url: "https://..."
  },
  ... (4 more)
]
```

---

## Summary: MCP Tools Usage Pattern

**Pattern**:
```python
# In agents/*.py
from mcp_server.tools.{tool_name} import {function_name}

def run_{agent}_agent(state):
    # Extract input from state
    input_data = {
        "param1": state["value1"],
        "param2": state["value2"],
    }
    
    # Call MCP tool
    result = {function_name}(**input_data)
    
    # Store result in state
    state["output_key"] = result
    
    # Return updated state
    return state
```

**Benefits**:
- ✅ Clean separation of concerns
- ✅ Easy to test tools independently
- ✅ Reusable across agents
- ✅ Simple function imports (no RPC overhead)
- ✅ Full observability (see tool inputs/outputs)

