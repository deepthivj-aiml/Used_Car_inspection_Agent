# MCP Tools Code Reference - Exact Usage Examples

## Quick Reference: How Each Agent Calls MCP Tools

---

## 1️⃣ Scraper Agent → Scraper Tool

### Import
```python
from mcp_server.tools.scraper_tool import scrape_listings
```

### Agent Code
**File**: `agents/scraper_agent.py`
```python
from __future__ import annotations

from typing import Any, Dict

from mcp_server.tools.scraper_tool import scrape_listings  # ← MCP Tool import


def run_scraper_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Stage 1: Scrape listings from all marketplaces
    
    Input state keys needed:
      - make: str
      - model: str
      - year: int
      - mileage_max: int
      - region: str
      - budget: float
      - input_urls: List[str] (optional)
    
    Output state keys added:
      - raw_listings: List[Dict]
    """
    # 1. Call MCP tool
    listings = scrape_listings(
        make=state["make"],
        model=state["model"],
        year=state["year"],
        mileage_max=state["mileage_max"],
        region=state["region"],
        budget=state["budget"],
        input_urls=state.get("input_urls", []),
    )
    
    # 2. Store result in state
    state["raw_listings"] = listings
    
    # 3. Return updated state
    return state
```

### Tool Code
**File**: `mcp_server/tools/scraper_tool.py`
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
    use_live = os.getenv("ENABLE_LIVE_SCRAPING", "false").lower() in ("1", "true", "yes")
    use_demo = os.getenv("ENABLE_DEMO_LISTINGS", "false").lower() in ("1", "true", "yes")
    
    sources = []
    
    # ← Web search
    if os.getenv("ENABLE_WEB_SEARCH", "true").lower() in ("1", "true", "yes"):
        web_engine = "serpapi" if os.getenv("SERPAPI_KEY") else "duckduckgo"
        web_results = search_web_for_used_cars(
            make, model, year, mileage_max, region, budget,
            engine=web_engine, result_limit=10
        )
        sources.append(lambda *_args, **_kwargs: web_results)
    
    # ← Marketplace scrapers
    if use_demo:
        sources.extend([
            scrape_tesla_listings,      # data_pipeline/scrapers/tesla_scraper.py
            scrape_carvana_listings,    # data_pipeline/scrapers/carvana_scraper.py
            scrape_carmax_listings,     # data_pipeline/scrapers/carmax_scraper.py
            scrape_autotrader_listings, # data_pipeline/scrapers/autotrader_scraper.py
            scrape_facebook_listings,   # data_pipeline/scrapers/facebook_scraper.py
            scrape_ebay_listings,       # data_pipeline/scrapers/ebay_scraper.py
        ])
    
    # Execute all scrapers
    listings = []
    for scraper in sources:
        listings.extend(scraper(make, model, year, mileage_max, region, budget))
    
    # Normalize & filter
    normalized = [_normalize_listing(listing, make, model, year, region, budget, serpapi_key) for listing in listings]
    enriched = [_enrich_listing(listing, region) for listing in normalized]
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

## 2️⃣ Vision Agent → Vision Tool

### Import
```python
from mcp_server.tools.vision_tool import analyze_listing_images
```

### Agent Code
**File**: `agents/vision_agent.py`
```python
from __future__ import annotations

from typing import Any, Dict

from mcp_server.tools.vision_tool import analyze_listing_images  # ← MCP Tool import


def run_vision_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Stage 2: Analyze vehicle condition from images
    
    Input state keys needed:
      - raw_listings: List[Dict]  ← From scraper agent
    
    Output state keys added:
      - vision_scores: Dict[listing_id, Dict]
    """
    scores: Dict[str, Dict[str, Any]] = {}
    
    # Loop through each listing
    for listing in state.get("raw_listings", []):
        listing_id = listing.get("listing_id", listing.get("source", "listing"))
        image_url = listing.get("image_urls", [None])[0] if listing.get("image_urls") else None
        
        # Call MCP tool for this image
        scores[listing_id] = analyze_listing_images(
            image_url=image_url,
            listing_id=listing_id
        )
    
    # Store all scores in state
    state["vision_scores"] = scores
    
    # Return updated state
    return state
```

### Tool Code
**File**: `mcp_server/tools/vision_tool.py`
```python
def analyze_listing_images(image_url: str, listing_id: str) -> Dict[str, Any]:
    """Return a deterministic vision-style score for a listing image."""
    if not image_url:
        image_url = f"https://example.com/{listing_id}.jpg"
    
    # Option 1: Use Claude Vision API (if enabled)
    if os.getenv("ENABLE_VISION_AI", "false").lower() in ("1", "true", "yes"):
        ai_result = analyze_with_anthropic(
            image_url=image_url,
            listing_id=listing_id,
            model=os.getenv("ANTHROPIC_VISION_MODEL", "claude-sonnet-4-6"),
            temperature=_get_env_float("ANTHROPIC_VISION_TEMPERATURE", 0.2),
            max_tokens=_get_env_int("ANTHROPIC_VISION_MAX_TOKENS", 300),
        )
        if ai_result:
            ai_result["image_url"] = image_url
            return ai_result
    
    # Option 2: MD5-based deterministic scoring (default)
    digest = hashlib.md5(image_url.encode("utf-8")).hexdigest()
    score = 70 + int(digest[:2], 16) % 20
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

## 3️⃣ Battery Agent → Battery Tool

### Import
```python
from mcp_server.tools.battery_tool import estimate_battery_health
```

### Agent Code
**File**: `agents/battery_agent.py`
```python
from __future__ import annotations

from typing import Any, Dict

from mcp_server.tools.battery_tool import estimate_battery_health  # ← MCP Tool import


def run_battery_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Stage 3: Estimate battery health for all vehicles
    
    Input state keys needed:
      - make: str
      - model: str
      - year: int
      - raw_listings: List[Dict]  ← From scraper agent
    
    Output state keys added:
      - battery_scores: Dict[listing_id, Dict]
    """
    scores: Dict[str, Dict[str, Any]] = {}
    
    # Loop through each listing
    for listing in state.get("raw_listings", []):
        listing_id = listing.get("listing_id", listing.get("source", "listing"))
        
        # Call MCP tool for battery health
        scores[listing_id] = estimate_battery_health(
            make=state["make"],
            model=state["model"],
            year=state["year"],
            reported_range_miles=listing.get("reported_range_miles", 240),
            vin=listing.get("vin"),
        )
    
    # Store all battery scores in state
    state["battery_scores"] = scores
    
    # Return updated state
    return state
```

### Tool Code
**File**: `mcp_server/tools/battery_tool.py`
```python
def estimate_battery_health(
    make: str,
    model: str,
    year: int,
    reported_range_miles: float,
    vin: str | None = None
) -> Dict[str, Any]:
    """Estimate battery health from reported range vs baseline."""
    # Baseline range varies by make/model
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

## 4️⃣ Price Agent → Pricing Tool

### Import
```python
from mcp_server.tools.pricing_tool import price_listing
```

### Agent Code
**File**: `agents/price_agent.py`
```python
from __future__ import annotations

from typing import Any, Dict

from mcp_server.tools.pricing_tool import price_listing  # ← MCP Tool import


def run_price_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Stage 5: Calculate fair market values
    
    Input state keys needed:
      - raw_listings: List[Dict]        ← From scraper agent
      - vision_scores: Dict             ← From vision agent
      - battery_scores: Dict            ← From battery agent
      - year: int
    
    Output state keys added:
      - fair_values: Dict[listing_id, Dict]
    """
    fair_values: Dict[str, Dict[str, Any]] = {}
    fallback_mileage = max(10000, int(state.get("mileage_max", 60000)) // 2)
    
    # Loop through each listing
    for listing in state.get("raw_listings", []):
        listing_id = listing.get("listing_id", listing.get("source", "listing"))
        asking_price = float(listing.get("asking_price", 0) or 0)
        mileage = int(listing.get("mileage", 0) or 0)
        if mileage <= 0:
            mileage = fallback_mileage
        
        price_per_mile = asking_price / 500.0 if asking_price > 0 else 0.0
        
        # Call MCP tool with data from previous agents
        fair_values[listing_id] = price_listing(
            vehicle_age_years=max(1, state["year"] - 2020),
            mileage=mileage,
            # ← Get from vision_scores
            condition_score=state["vision_scores"].get(listing_id, {}).get("condition_score", 70),
            # ← Get from battery_scores
            battery_health_pct=state["battery_scores"].get(listing_id, {}).get("battery_health_pct", 85),
            days_on_market=listing.get("days_on_market", 30),
            price_per_mile=price_per_mile,
        )
    
    # Store all fair values in state
    state["fair_values"] = fair_values
    
    # Return updated state
    return state
```

### Tool Code
**File**: `mcp_server/tools/pricing_tool.py`
```python
from models.price_model import predict_fair_value


def price_listing(
    vehicle_age_years: int,
    mileage: int,
    condition_score: float,
    battery_health_pct: float,
    days_on_market: int,
    price_per_mile: float
) -> Dict[str, Any]:
    """Call a local price model and return fair-value estimate."""
    # Call ML model with all features
    fair_value = predict_fair_value(
        vehicle_age_years=vehicle_age_years,
        mileage=mileage,
        condition_score=condition_score,
        battery_health_pct=battery_health_pct,
        days_on_market=days_on_market,
        price_per_mile=price_per_mile,
    )
    
    # Return fair value with low/high range
    return {
        "fair_value": round(fair_value, 2),
        "low": round(fair_value * 0.93, 2),
        "high": round(fair_value * 1.07, 2),
        "source": "databricks_xgboost_v1",
    }
```

---

## 5️⃣ Comparator Agent (No MCP Tool)

### Agent Code
**File**: `agents/comparator_agent.py`
```python
from __future__ import annotations

from typing import Any, Dict, List

from models.bargain_scorer import score_bargain  # Local function, not MCP tool


def run_comparator_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Stage 6: Build final ranked report
    
    Input state keys needed:
      - raw_listings: List[Dict]
      - fair_values: Dict
      - vision_scores: Dict
      - battery_scores: Dict
      - budget: float
    
    Output state keys added:
      - final_report: List[Dict]
      - best_pick: Dict
    """
    ranked = build_ranked_report(
        listings=state.get("raw_listings", []),
        fair_values=state.get("fair_values", {}),
        vision_scores=state.get("vision_scores", {}),
        battery_scores=state.get("battery_scores", {}),
        oem_cpo=state.get("oem_cpo", {}),
        budget=state.get("budget", 0.0),
    )
    
    state["final_report"] = ranked
    state["best_pick"] = ranked[0] if ranked else {}
    
    return state
```

---

## Complete State Flow Diagram

```python
# Initial state
state = {
    "make": "Tesla",
    "model": "Model Y",
    "year": 2022,
    "mileage_max": 60000,
    "region": "California",
    "budget": 32000.0,
    "raw_listings": [],           # ← Empty initially
    "vision_scores": {},          # ← Empty initially
    "battery_scores": {},         # ← Empty initially
    "fair_values": {},            # ← Empty initially
    "final_report": [],           # ← Empty initially
}

# STAGE 1: Scraper Agent
state = run_scraper_agent(state)
# Now state["raw_listings"] = [50+ vehicles with asking_price, image_urls, ...]

# STAGE 2: Vision Agent
state = run_vision_agent(state)
# Now state["vision_scores"] = {
#   "tesla-1": {condition_score: 85, ...},
#   "carvana-2": {condition_score: 78, ...},
#   ...
# }

# STAGE 3: Battery Agent
state = run_battery_agent(state)
# Now state["battery_scores"] = {
#   "tesla-1": {battery_health_pct: 92.3, tier: "A", ...},
#   "carvana-2": {battery_health_pct: 78.5, tier: "C", ...},
#   ...
# }

# STAGE 4: OEM Agent (currently no-op)
state = run_oem_agent(state)

# STAGE 5: Price Agent
state = run_price_agent(state)
# Now state["fair_values"] = {
#   "tesla-1": {fair_value: 32150, low: 29899, high: 34400, ...},
#   "carvana-2": {fair_value: 28900, low: 26897, high: 30923, ...},
#   ...
# }

# STAGE 6: Comparator Agent
state = run_comparator_agent(state)
# Now state["final_report"] = [
#   {rank: 1, title: "2022 Tesla Model Y", bargain_score: 8.5, ...},
#   {rank: 2, title: "2022 Tesla Model Y", bargain_score: 7.2, ...},
#   ...
# ]
```

---

## Environment Variables for MCP Tools

### Scraper Tool
```bash
# Web search method
ENABLE_WEB_SEARCH=true                 # Enable/disable web search (default: true)
SERPAPI_KEY=...                        # If set, uses SerpAPI; otherwise DuckDuckGo

# Scrapers
ENABLE_DEMO_LISTINGS=false             # Use demo data (default: false)
ENABLE_LIVE_SCRAPING=false             # Use Selenium-based scrapers (default: false)
ENABLE_MULTI_SITE_SCRAPER=true         # Multi-site scraper (default: true)
MULTI_SITE_MAX_PAGES=2                 # Pages to scrape per site (default: 2)
MULTI_SITE_HEADLESS=true               # Headless browser (default: true)
MULTI_SITE_FETCH_DETAILS=true          # Fetch detail pages (default: true)

# Enrichment
ENABLE_LISTING_SUMMARY=false           # Use Claude to summarize listings (default: false)
```

### Vision Tool
```bash
# AI mode
ENABLE_VISION_AI=false                 # Use Claude Vision API (default: false)
ANTHROPIC_VISION_MODEL=claude-sonnet-4-6  # Vision model to use
ANTHROPIC_VISION_TEMPERATURE=0.2       # Temperature for AI (default: 0.2)
ANTHROPIC_VISION_MAX_TOKENS=300        # Max tokens for AI response (default: 300)
```

### Price Tool
```bash
# (No specific env vars; uses ML model loaded from disk)
```

---

## Testing MCP Tools in Isolation

### Test Scraper Tool
```python
from mcp_server.tools.scraper_tool import scrape_listings

listings = scrape_listings(
    make="Tesla",
    model="Model Y",
    year=2022,
    mileage_max=60000,
    region="California",
    budget=32000.0,
)
print(f"Found {len(listings)} listings")
print(f"First listing: {listings[0]}")
```

### Test Vision Tool
```python
from mcp_server.tools.vision_tool import analyze_listing_images

score = analyze_listing_images(
    image_url="https://example.com/car.jpg",
    listing_id="test-1"
)
print(f"Condition score: {score['condition_score']}/100")
print(f"Damage flags: {score['damage_flags']}")
```

### Test Battery Tool
```python
from mcp_server.tools.battery_tool import estimate_battery_health

health = estimate_battery_health(
    make="Tesla",
    model="Model Y",
    year=2022,
    reported_range_miles=240
)
print(f"Battery health: {health['battery_health_pct']}%")
print(f"Tier: {health['tier']}")
print(f"Replace needed: {health['replace_flag']}")
```

### Test Price Tool
```python
from mcp_server.tools.pricing_tool import price_listing

price = price_listing(
    vehicle_age_years=2,
    mileage=28000,
    condition_score=85,
    battery_health_pct=92.3,
    days_on_market=15,
    price_per_mile=63.0
)
print(f"Fair value: ${price['fair_value']:,.2f}")
print(f"Range: ${price['low']:,.2f} - ${price['high']:,.2f}")
```

---

## Summary: MCP Tools in VeriCheck

| Tool | Agent | Inputs | Outputs | File |
|------|-------|--------|---------|------|
| **scrape_listings** | Scraper | make, model, year, mileage, region, budget | List[Dict] raw_listings | `mcp_server/tools/scraper_tool.py` |
| **analyze_listing_images** | Vision | image_url, listing_id | Dict condition_score, damage_flags | `mcp_server/tools/vision_tool.py` |
| **estimate_battery_health** | Battery | make, model, year, range_miles | Dict battery_health_pct, tier | `mcp_server/tools/battery_tool.py` |
| **price_listing** | Price | age, mileage, condition, battery, dom, $/mi | Dict fair_value, low, high | `mcp_server/tools/pricing_tool.py` |

