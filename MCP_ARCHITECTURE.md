# MCP Architecture & Tool Invocation Flow

## System Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                         USER / FRONTEND LAYER                          │
│                    dashboard/streamlit_app.py                          │
│                                                                        │
│   Input:                           Output:                            │
│   - Make, Model, Year              - Top 5 Rankings                    │
│   - Mileage, Region, Budget        - Condition Scores                  │
│                                    - Battery Health                    │
│                                    - Fair Values                       │
└────────────────────────┬─────────────────────────────────────────────┘
                         │
                         ▼
┌────────────────────────────────────────────────────────────────────────┐
│              ORCHESTRATOR / WORKFLOW LAYER                             │
│              agents/graph.py (Sequential)                              │
│              OR                                                        │
│              agents/graph_langgraph.py (LangGraph)                     │
│              OR                                                        │
│              agents/graph_hybrid.py (LangGraph + Claude)               │
│                                                                        │
│  State Machine Flow:                                                  │
│  ┌──────────┐  ┌──────────┐  ┌────────┐  ┌────────┐  ┌──────────┐  │
│  │ Scraper  │→ │  Vision  │→ │Battery │→ │ Price  │→ │Comparator │  │
│  │  Agent   │  │  Agent   │  │ Agent  │  │ Agent  │  │  Agent   │  │
│  └──────────┘  └──────────┘  └────────┘  └────────┘  └──────────┘  │
│        ↓              ↓            ↓           ↓            ↓         │
│     Calls          Calls        Calls       Calls        No Tool      │
│     MCP Tool       MCP Tool     MCP Tool    MCP Tool      Call         │
└────────┬──────────┬────────────┬────────────┬─────────────────────────┘
         │          │            │            │
         │          │            │            │
         ▼          ▼            ▼            ▼
┌────────────────────────────────────────────────────────────────────────┐
│                    MCP TOOLS LAYER (Reusable Functions)               │
│                    mcp_server/tools/*.py                              │
│                                                                        │
│  ┌─────────────────────────┐  ┌───────────────────┐                 │
│  │  scraper_tool.py        │  │  vision_tool.py   │                 │
│  │                         │  │                   │                 │
│  │ def scrape_listings()   │  │ def analyze_      │                 │
│  │   - Input: make, model, │  │   listing_images()│                 │
│  │     year, mileage, ..   │  │   - Input: image_ │                 │
│  │   - Output: listings    │  │     url, listing_ │                 │
│  │     [50-100 vehicles]   │  │     id            │                 │
│  └─────────────────────────┘  │   - Output: {     │                 │
│                               │     condition_    │                 │
│  ┌─────────────────────────┐  │     score, ...}   │                 │
│  │  battery_tool.py        │  └───────────────────┘                 │
│  │                         │                                        │
│  │ def estimate_battery_   │  ┌───────────────────┐                │
│  │   health()              │  │  pricing_tool.py  │                │
│  │   - Input: make, model, │  │                   │                │
│  │     year, range_miles   │  │ def price_listing()                │
│  │   - Output: {battery_   │  │   - Input: age,   │                │
│  │     health_pct, tier}   │  │     mileage,      │                │
│  └─────────────────────────┘  │     condition,    │                │
│                               │     battery, ...  │                │
│                               │   - Output: {fair_│                │
│                               │     value, low,   │                │
│                               │     high}         │                │
│                               └───────────────────┘                │
└──────────┬──────────────┬──────────────┬────────────────────────────┘
           │              │              │
           │              │              │
           ▼              ▼              ▼
┌────────────────────────────────────────────────────────────────────────┐
│             DATA PROCESSING / EXTERNAL SERVICES LAYER                 │
│          (services/, data_pipeline/, models/)                         │
│                                                                        │
│  ┌───────────────────────────────────────────────────────────────┐   │
│  │ Scrapers Layer (data_pipeline/scrapers/)                      │   │
│  │  - Tesla: Tesla.com API                                       │   │
│  │  - Carvana: Web scraper + Selenium                            │   │
│  │  - CarMax: REST API                                           │   │
│  │  - AutoTrader: HTML parsing                                   │   │
│  │  - Facebook: Selenium-based                                   │   │
│  │  - eBay Motors: Web scraper                                   │   │
│  │  - Google Search: DuckDuckGo HTML or SerpAPI                  │   │
│  └───────────────────────────────────────────────────────────────┘   │
│                                                                        │
│  ┌───────────────────────────────────────────────────────────────┐   │
│  │ AI Services (services/ai_clients.py)                          │   │
│  │  - Claude Vision API: Image condition analysis                │   │
│  │  - Claude Text API: Listing summarization                     │   │
│  └───────────────────────────────────────────────────────────────┘   │
│                                                                        │
│  ┌───────────────────────────────────────────────────────────────┐   │
│  │ ML Models (models/)                                           │   │
│  │  - XGBoost price model: Fair value prediction                 │   │
│  │  - Bargain scorer: Deal quality scoring                       │   │
│  └───────────────────────────────────────────────────────────────┘   │
│                                                                        │
│  ┌───────────────────────────────────────────────────────────────┐   │
│  │ Utilities (services/)                                         │   │
│  │  - url_utils: URL validation & content checking               │   │
│  │  - benchmark_evaluation: LLM benchmark framework              │   │
│  └───────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Tool Invocation Call Stack

### Example: Finding Best Tesla Model Y Under $32K

```
┌─────────────────────────────────────────────────────────────────┐
│ User clicks "Search" on Streamlit Dashboard                     │
│   Input: Tesla, Model Y, 2022, 60000 mi, $32,000, California   │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│ agents/graph.py::run_vericheck_workflow(user_inputs)            │
│                                                                 │
│ Initializes state:                                              │
│ {                                                               │
│   "make": "Tesla",                                              │
│   "model": "Model Y",                                           │
│   "year": 2022,                                                 │
│   "mileage_max": 60000,                                         │
│   "region": "California",                                       │
│   "budget": 32000.0,                                            │
│   "raw_listings": [],                                           │
│   "vision_scores": {},                                          │
│   "battery_scores": {},                                         │
│   "fair_values": {},                                            │
│   "final_report": [],                                           │
│ }                                                               │
└──────────────────────┬──────────────────────────────────────────┘
                       │
          ┌────────────┴────────────────────────────┐
          │                                         │
          ▼                                         ▼
     ┌──────────────┐                     ┌──────────────┐
     │ STAGE 1:     │                     │ STAGE 2-5:   │
     │ SCRAPER CALL │                     │ NEXT STAGES  │
     └──────────────┘                     └──────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│ agents/scraper_agent.py::run_scraper_agent(state)              │
│                                                                 │
│ state = run_scraper_agent(state)  ← Returns updated state       │
│                                                                 │
│ Step 1: Extract input from state                                │
│   {                                                             │
│     "make": "Tesla",         ← Extracted                        │
│     "model": "Model Y",      ← Extracted                        │
│     "year": 2022,            ← Extracted                        │
│     "mileage_max": 60000,    ← Extracted                        │
│     "region": "California",  ← Extracted                        │
│     "budget": 32000.0,       ← Extracted                        │
│     "input_urls": []         ← Extracted                        │
│   }                                                             │
│                                                                 │
│ Step 2: Call MCP Tool ↓                                         │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│ mcp_server/tools/scraper_tool.py::scrape_listings()             │
│                                                                 │
│ Function Signature:                                             │
│   scrape_listings(                                              │
│     make="Tesla",                                               │
│     model="Model Y",                                            │
│     year=2022,                                                  │
│     mileage_max=60000,                                          │
│     region="California",                                        │
│     budget=32000.0,                                             │
│     input_urls=[]                                               │
│   )                                                             │
│                                                                 │
│ Implementation:                                                 │
│   1. Check env vars (ENABLE_WEB_SEARCH, ENABLE_DEMO, ...)      │
│   2. Collect scrapers from data_pipeline:                      │
│      - scrape_tesla_listings()        ← Tesla.com API          │
│      - scrape_carvana_listings()      ← Carvana scraper        │
│      - scrape_carmax_listings()       ← CarMax API             │
│      - scrape_autotrader_listings()   ← AutoTrader scraper     │
│      - search_web_for_used_cars()     ← Google/DuckDuckGo      │
│   3. Execute all scrapers                                      │
│   4. Normalize all listings to standard format                 │
│   5. Filter by confidence & budget                             │
│   6. Return list of 50-100 vehicles                            │
│                                                                 │
│ Return:                                                         │
│   [                                                             │
│     {                                                           │
│       "listing_id": "tesla-1",                                  │
│       "source": "Tesla",                                        │
│       "make": "Tesla",                                          │
│       "model": "Model Y",                                       │
│       "year": 2022,                                             │
│       "mileage": 28000,                                         │
│       "asking_price": 31500,                                    │
│       "location": "Austin, TX",                                 │
│       "image_urls": ["https://..."],                            │
│       "reported_range_miles": 240,                              │
│       "url": "https://...",                                     │
│       "confidence": 0.87,                                       │
│       "confidence_reasons": ["url_reachable", ...],             │
│       ... (45+ more fields)                                     │
│     },                                                          │
│     { ... 49+ more listings ... }                               │
│   ]                                                             │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│ agents/scraper_agent.py (continued)                            │
│                                                                 │
│ Step 3: Store result in state                                   │
│   state["raw_listings"] = listings  ← 50+ vehicles             │
│                                                                 │
│ Step 4: Return updated state                                    │
│   return state                                                  │
│                                                                 │
│ Updated State:                                                  │
│ {                                                               │
│   ... (all original keys) ...                                   │
│   "raw_listings": [                                             │
│     {listing_id: "tesla-1", asking_price: 31500, ...},          │
│     {listing_id: "carvana-5", asking_price: 29900, ...},        │
│     ...                                                         │
│   ]                                                             │
│ }                                                               │
└──────────────────────┬──────────────────────────────────────────┘
                       │
          ┌────────────┴────────────────────────────┐
          │                                         │
          ▼                                         ▼
     ┌──────────────┐                     ┌──────────────┐
     │ VISION AGENT │                     │ OTHER STAGES │
     │ (calls tool) │                     │              │
     └──────────────┘                     └──────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│ agents/vision_agent.py::run_vision_agent(state)                │
│                                                                 │
│ For each listing in state["raw_listings"] (50 vehicles):        │
│   listing_id = "tesla-1"                                        │
│   image_url = "https://tesla.com/img/model-y.jpg"              │
│                                                                 │
│   Call MCP Tool ↓                                               │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│ mcp_server/tools/vision_tool.py::analyze_listing_images()       │
│                                                                 │
│ Function Signature:                                             │
│   analyze_listing_images(                                       │
│     image_url="https://tesla.com/img/model-y.jpg",             │
│     listing_id="tesla-1"                                        │
│   )                                                             │
│                                                                 │
│ Implementation:                                                 │
│   if ENABLE_VISION_AI:                                          │
│     → Call services/ai_clients.py::analyze_with_anthropic()     │
│       → Claude Vision API analyzes image                        │
│       → Returns condition_score, damage_flags, etc.             │
│   else:                                                         │
│     → Use MD5 hash-based deterministic scoring                  │
│       → Reproducible, fast, no API calls                        │
│                                                                 │
│ Return:                                                         │
│   {                                                             │
│     "condition_score": 85,                                      │
│     "damage_flags": [],                                         │
│     "interior_wear": "light",                                   │
│     "paint_issues": "none",                                     │
│     "image_url": "https://...",                                 │
│     "listing_id": "tesla-1"                                     │
│   }                                                             │
└──────────────────────┬──────────────────────────────────────────┘
                       │
          ┌────────────┴────────────────────────────┐
          │ (repeat for 50 listings)                │
          ▼                                         ▼
┌──────────────┐                            ┌──────────────┐
│ vision_scores│                            │ ... (more)   │
│ accumulated  │                            │              │
└──────────────┘                            └──────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│ agents/vision_agent.py (continued)                             │
│                                                                 │
│ state["vision_scores"] = {                                      │
│   "tesla-1": {condition_score: 85, ...},                        │
│   "carvana-5": {condition_score: 78, ...},                      │
│   ... (50 entries)                                              │
│ }                                                               │
│                                                                 │
│ return state  ← Updated with vision scores                      │
└──────────────────────┬──────────────────────────────────────────┘
                       │
          ┌────────────┴────────────────────────────┐
          │                                         │
          ▼                                         ▼
     ┌──────────────┐                     ┌──────────────┐
     │ BATTERY AGENT│                     │ PRICE AGENT  │
     │ (calls tool) │                     │ (calls tool) │
     └──────────────┘                     └──────────────┘
          │                                    │
          ▼                                    ▼
┌─────────────────────────┐        ┌─────────────────────────┐
│ estimate_battery_health │        │ price_listing           │
│ (for each listing)      │        │ (for each listing)      │
│                         │        │ Uses vision_scores +    │
│ Returns:                │        │ battery_scores input    │
│ battery_health_pct: 92% │        │                         │
│ tier: "A"               │        │ Returns:                │
│ replace_flag: false     │        │ fair_value: 32150       │
│                         │        │ low: 29899              │
│                         │        │ high: 34400             │
└─────────────────────────┘        └─────────────────────────┘
          │                                    │
          ▼                                    ▼
┌─────────────────────────────────────────────────────────────────┐
│ agents/comparator_agent.py::run_comparator_agent()             │
│                                                                 │
│ Input state now has:                                            │
│   - raw_listings (50 vehicles)                                  │
│   - vision_scores (50 condition scores)                         │
│   - battery_scores (50 battery assessments)                     │
│   - fair_values (50 pricing estimates)                          │
│                                                                 │
│ Process:                                                        │
│   1. Loop through all listings                                  │
│   2. Calculate bargain_score for each:                          │
│      bargain_score = (fair_value - asking_price) / fair_value  │
│   3. Filter by budget ($32,000 max)                             │
│   4. Sort by bargain_score DESC                                 │
│   5. Take top 5                                                 │
│                                                                 │
│ Return:                                                         │
│   final_report = [                                              │
│     {                                                           │
│       rank: 1,                                                  │
│       title: "2022 Tesla Model Y",                              │
│       asking_price: 31500,                                      │
│       fair_value: 32150,                                        │
│       condition_score: 85,                                      │
│       battery_health_pct: 92.3,                                 │
│       bargain_score: 8.5,                                       │
│       recommended_offer: 30545,                                 │
│       url: "https://...",                                       │
│       ... (30+ more fields)                                     │
│     },                                                          │
│     { rank: 2, ... },                                           │
│     { rank: 3, ... },                                           │
│     { rank: 4, ... },                                           │
│     { rank: 5, ... }                                            │
│   ]                                                             │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│ dashboard/streamlit_app.py                                      │
│                                                                 │
│ Display results:                                                │
│   - Top vehicle photo                                           │
│   - Title & details                                             │
│   - Asking price vs Fair value                                  │
│   - Condition & Battery scores                                  │
│   - Recommended offer                                           │
│   - Link to listing                                             │
└─────────────────────────────────────────────────────────────────┘
```

---

## MCP Tools Quick Reference Table

| Stage | Agent | MCP Tool | Function Signature | Inputs | Outputs |
|-------|-------|----------|-------------------|--------|---------|
| 1️⃣ | Scraper | `scraper_tool` | `scrape_listings()` | make, model, year, mileage_max, region, budget | List[50+ vehicles] |
| 2️⃣ | Vision | `vision_tool` | `analyze_listing_images()` | image_url, listing_id | condition_score (0-100), damage_flags |
| 3️⃣ | Battery | `battery_tool` | `estimate_battery_health()` | make, model, year, range_miles | battery_pct (%), tier (A/B/C) |
| 4️⃣ | OEM | (none) | N/A | N/A | N/A |
| 5️⃣ | Price | `pricing_tool` | `price_listing()` | age, mileage, condition, battery, dom, $/mi | fair_value, low, high |
| 6️⃣ | Comparator | (none) | N/A | N/A | Top 5 ranked vehicles |

---

## Key Points

✅ **MCP Tools are reusable functions** in `mcp_server/tools/` that encapsulate business logic

✅ **Each agent calls specific MCP tools** based on its responsibilities

✅ **State is passed through the pipeline** - each agent adds to the state

✅ **Tools are independent** and can be tested/called directly

✅ **No RPC overhead** - simple Python function imports

✅ **Full observability** - see exactly what each tool receives and returns

