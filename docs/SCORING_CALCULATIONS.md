# VeriCheck Scoring & Pricing Calculations

## Overview

VeriCheck uses a multi-factor scoring system to rank used electric vehicles by value. This document explains how each metric is calculated.

---

## 1. Fair Price Calculation

**Location:** `models/price_model.py::predict_fair_value()`

Fair price is calculated using a **deterministic heuristic model** based on multiple vehicle characteristics.

### Formula:
```
Fair Price = (Price Per Mile × 1000) × Age Factor × Mileage Factor × Condition Factor × Battery Factor × Days Factor
```

### Factors:

| Factor | Formula | Range | Explanation |
|--------|---------|-------|-------------|
| **Age Factor** | `max(1, 1.0 - (vehicle_age_years - 1) × 0.04)` | 0.8 - 1.0 | Vehicles lose ~4% value per year after year 1 |
| **Mileage Factor** | `max(0.8, 1.0 - mileage / 250000)` | 0.8 - 1.0 | Each mile reduces value; max depreciation at 250k miles |
| **Condition Factor** | `condition_score / 100` | 0 - 1.0 | Direct mapping of 0-100 condition score |
| **Battery Factor** | `battery_health_pct / 100` | 0 - 1.0 | Battery health as percentage (70-110% of baseline) |
| **Days Factor** | `max(0.9, 1.0 - days_on_market / 1000)` | 0.9 - 1.0 | Stale listings lose value; max 10% after 1000 days |

### Price Per Mile Calculation:
```
Price Per Mile = Asking Price / 500
```
This normalizes the price to a per-mile basis, reducing sensitivity to outliers.

### Example:
```
Vehicle: 2022 Tesla Model Y, 28,000 miles, $31,500 asking
Age (2 years):       1.0 - (2-1) × 0.04 = 0.96
Mileage:             1.0 - 28000/250000 = 0.888
Condition (85/100):  0.85
Battery (92%):       0.92
Days on Market (15): 1.0 - 15/1000 = 0.985
Price Per Mile:      31500 / 500 = 63

Fair Price = 63 × 1000 × 0.96 × 0.888 × 0.85 × 0.92 × 0.985
           = $32,150 (rounded)
```

### Why Fair Price Shows 0:
❌ **Common causes:**
- Asking price is 0 or missing → Price per mile becomes 0
- Fair value calculation encounters missing condition_score or battery_health_pct
- Workflow hasn't completed all pipeline steps

✅ **Fix:** Ensure raw listings have `asking_price` field populated

---

## 2. Condition Score Calculation

**Location:** `mcp_server/tools/vision_tool.py::analyze_listing_images()`

### Option A: AI-Based (When `ENABLE_VISION_AI=true`)
Uses Anthropic Claude Vision API to analyze vehicle images:
- Detects damage, wear, paint issues
- Returns score 0-100 based on visual condition
- Provides damage flags (e.g., "minor cosmetic wear")

### Option B: Deterministic (Proxy Mode - Default)
When API unavailable, uses **image URL hash** for reproducible scoring:

```python
digest = hashlib.md5(image_url.encode("utf-8")).hexdigest()
condition_score = 70 + int(digest[:2], 16) % 20  # Range: 70-90
```

**Example:**
- Image URL: `https://example.com/tesla-1.jpg`
- MD5 hash: `ab12cd...`
- Score: `70 + (171 % 20) = 70 + 11 = 81`

### Damage Flags (Deterministic):
- Bit 2 of hash mod 3: "minor cosmetic wear"
- Bit 3 of hash mod 4: "wheel scuff"
- Interior wear: "light" if score > 75, else "moderate"
- Paint issues: "none" if score > 80, else "minor"

### Typical Scores:
| Score Range | Condition | Damage |
|-------------|-----------|--------|
| 90-100 | Excellent | None/Minimal |
| 80-89 | Good | Light wear |
| 70-79 | Fair | Moderate wear |
| < 70 | Poor | Significant damage |

---

## 3. Battery Score Calculation

**Location:** `mcp_server/tools/battery_tool.py::estimate_battery_health()`

Battery score reflects EV health - critical for used EV pricing.

### Formula:
```
Battery Health % = (Reported Range Miles / Baseline Range) × 100
```

### Baseline Ranges:
| Model Type | Baseline |
|------------|----------|
| Tesla Model Y/3/X | 260 miles |
| Other EVs | 240 miles |

### Battery Tiers:
| Health % | Tier | Assessment | Replace Flag |
|----------|------|-----------|--------------|
| > 90% | A | Excellent | No |
| 80-90% | B | Good | No |
| < 80% | C | Fair/Poor | **YES** |

### Example:
```
Vehicle: 2022 Tesla Model Y
Reported Range: 240 miles
Baseline: 260 miles
Battery Health = (240 / 260) × 100 = 92.3%
Tier: A (Excellent)
Replace Flag: No
```

### Typical Scores for Age:
| Age | Expected Health % | Reason |
|-----|-------------------|--------|
| 0-2 years | 95-100% | Minimal degradation |
| 2-3 years | 90-95% | Normal degradation |
| 3-5 years | 85-92% | Moderate degradation |
| 5+ years | 75-85% | Significant degradation |

---

## 4. Final Score (/100) - Composite Ranking

**Location:** `dashboard/streamlit_app.py::_build_single_ranked_table()`

The dashboard Score (/100) combines three metrics into a **single ranking score**.

### Formula:
```
Score (/100) = [
    (50% × Price Alignment) + 
    (25% × Condition/100) + 
    (25% × Battery Health/100)
] × 100
```

### Components:

#### A. Price Alignment (50% weight)
Measures how close asking price is to fair value:

```
Price Diff = |Asking Price - Fair Price|
Price Diff % = Price Diff / Fair Price
Price Alignment = max(0, 1 - Price Diff %)
```

**Interpretation:**
- `1.0` = Asking = Fair Price (Perfect deal) → Score: +50
- `0.8` = Asking 20% above fair (Less attractive) → Score: +40
- `0.0` = Asking > 100% above fair → Score: +0

#### B. Condition Score (25% weight)
Normalized from 0-100:

```
Condition Component = Condition Score / 100
```

**Examples:**
- 85 condition → 0.85 → +21.25 points
- 75 condition → 0.75 → +18.75 points

#### C. Battery Health (25% weight)
Normalized from percentage:

```
Battery Component = Battery Health % / 100
```

**Examples:**
- 92% health → 0.92 → +23 points
- 80% health → 0.80 → +20 points

### Example Calculation:

**Vehicle #1: 2022 Tesla Model Y (Austin, TX)**
```
Asking Price: $31,500
Fair Price: $32,150
Condition: 85/100
Battery: 92%

Price Alignment = max(0, 1 - |31500-32150|/32150)
                = max(0, 1 - 650/32150)
                = max(0, 1 - 0.0202)
                = 0.9798 × 50 = 48.99

Condition = 85 / 100 = 0.85 × 25 = 21.25

Battery = 92 / 100 = 0.92 × 25 = 23.00

Score (/100) = 48.99 + 21.25 + 23.00 = 93.24 ⭐ Excellent Deal!
```

**Vehicle #2: 2020 Tesla Model Y (Seattle, WA)**
```
Asking Price: $25,200
Fair Price: $25,800
Condition: 72/100
Battery: 79%

Price Alignment = max(0, 1 - 600/25800) = 0.977 × 50 = 48.85

Condition = 72 / 100 = 0.72 × 25 = 18.00

Battery = 79 / 100 = 0.79 × 25 = 19.75

Score (/100) = 48.85 + 18.00 + 19.75 = 86.60 ✓ Good Deal
```

### Score Interpretation:

| Score | Rating | Meaning |
|-------|--------|---------|
| 90-100 | ⭐⭐⭐ Excellent | Best deals - high alignment, great condition, strong battery |
| 80-89 | ⭐⭐ Good | Solid deals - good price + condition |
| 70-79 | ⭐ Fair | Acceptable - may need negotiation |
| < 70 | ⚠️ Poor | Less attractive - high price or low condition/battery |

---

## 5. Top 5 Ranking Methodology

The dashboard **automatically ranks all vehicles** by composite Score (/100):

### Ranking Steps:
1. **Calculate Score (/100)** for each vehicle using above formula
2. **Sort by Score** (descending) - highest scores first
3. **Break ties** by Price Diff (ascending) - lower price differences first
4. **Display Top 5** with ranks 1-5

### Example Top 5 List:
```
Rank | Location | Asking | Fair | Score | Battery | Condition
-----|----------|--------|------|-------|---------|----------
  1  | Austin   | $31500 | $32150 | 93.24 | 92%   | 85
  2  | Denver   | $30800 | $31200 | 89.15 | 88%   | 78
  3  | San Fran | $28900 | $29400 | 87.44 | 85%   | 82
  4  | Phoenix  | $27500 | $27900 | 79.62 | 82%   | 75
  5  | Seattle  | $25200 | $25800 | 86.60 | 79%   | 72
```

---

## 6. Additional Bargain Metrics

Beyond the Score (/100), these metrics help with negotiation:

### Bargain Score (0-10 scale)
Measures negotiation potential:
```
Bargain Score = (Overpricing Gap / Fair Price) + Condition Penalty + Days Signal + OEM Signal
```
- Higher = More room to negotiate
- Used for recommended offer price

### Price Difference ($)
Absolute difference between asking and fair price:
```
Price Diff = |Asking Price - Fair Price|
```
- Negative = Below fair value (Great!)
- Positive = Above fair value (Negotiate!)

### Budget Status
```
Within Budget: Asking < Your Budget
Negotiable: Asking < Budget + 8%
Out of Range: Asking > Budget + 8%
```

---

## 7. Troubleshooting

### ❌ Fair Price = 0
**Solutions:**
- Check asking_price in source data
- Verify condition_score is calculated (vision agent ran)
- Verify battery_health_pct is calculated (battery agent ran)
- Ensure workflow completes all 6 agents

### ❌ Battery Score = 0
**Solutions:**
- Verify `reported_range_miles` in listing
- Check vehicle year/model is recognized
- Ensure battery agent completed

### ❌ Condition Score = 0
**Solutions:**
- Verify `image_urls` in listing
- Check vision agent completed
- For proxy mode: ensure image URL hash is computed

### ⚠️ All Vehicles Same Score
**Solutions:**
- Check if data is loading (might be demo data)
- Verify vision & battery agents have different scores
- Confirm fair price calculations vary by vehicle

---

## 8. Environment Variables

Control calculation modes:

```bash
# Vision scoring
ENABLE_VISION_AI=false              # Use deterministic (proxy) mode
ANTHROPIC_VISION_MODEL=claude-sonnet-4-6
ANTHROPIC_VISION_TEMPERATURE=0.2
ANTHROPIC_VISION_MAX_TOKENS=300

# Battery estimation
# (No variables - uses baseline ranges)

# Pricing
# (No variables - deterministic model)
```

---

## 9. Production Recommendation

For **production deployment**, consider:

1. **Replace Fair Price Model** with XGBoost trained on historical data
2. **Add Real VIN Decoder** for accurate battery specifications
3. **Use Live Computer Vision** (Anthropic Claude) for condition scoring
4. **Adjust Weighting** based on market feedback:
   - Current: 50% price, 25% condition, 25% battery
   - Alternative: 40% price, 30% condition, 30% battery (condition-focused)

---

## 10. Examples - Top 5 Used Tesla Model Y Listings

### #1 - Best Deal (Score: 93.24)
- **Location:** Austin, TX
- **Asking:** $31,500 | **Fair:** $32,150 | **Diff:** -$650 ✅
- **Mileage:** 28,000 miles
- **Condition:** 85/100 (Good)
- **Battery:** 92% (Tier A - Excellent)
- **Why Best:** Priced below fair value + excellent battery health

### #2 - Good Deal (Score: 89.15)
- **Location:** Denver, CO
- **Asking:** $30,800 | **Fair:** $31,200 | **Diff:** -$400 ✅
- **Mileage:** 35,000 miles
- **Condition:** 78/100 (Fair)
- **Battery:** 88% (Tier B - Good)
- **Why Good:** Below fair price but condition slightly lower

### #3 - Value Play (Score: 87.44)
- **Location:** San Francisco, CA
- **Asking:** $28,900 | **Fair:** $29,400 | **Diff:** -$500 ✅
- **Mileage:** 45,000 miles
- **Condition:** 82/100 (Good)
- **Battery:** 85% (Tier B - Good)
- **Why Value:** Older model but strong condition/battery for price

### #4 - Negotiable (Score: 79.62)
- **Location:** Phoenix, AZ
- **Asking:** $27,500 | **Fair:** $27,900 | **Diff:** -$400 ✅
- **Mileage:** 52,000 miles
- **Condition:** 75/100 (Fair)
- **Battery:** 82% (Tier B - Good)
- **Why Less Attractive:** Condition is borderline fair

### #5 - Mature Vehicle (Score: 86.60)
- **Location:** Seattle, WA
- **Asking:** $25,200 | **Fair:** $25,800 | **Diff:** -$600 ✅
- **Mileage:** 68,000 miles
- **Condition:** 72/100 (Fair)
- **Battery:** 79% (Tier C - Fair, Battery Replace Flag: YES)
- **Why Ranked 5th:** Older with lower battery health; may need replacement soon

---

## Summary Table

| Metric | Source | Range | Top 5 Avg | Notes |
|--------|--------|-------|-----------|-------|
| **Fair Price** | Price Model | $20k-$50k | $29.3k | Deterministic; based on 5 factors |
| **Condition Score** | Vision Tool | 0-100 | 78.4 | AI-based or hash-based proxy |
| **Battery Health** | Battery Tool | 0-110% | 85.2% | Based on reported range ratio |
| **Score (/100)** | Dashboard | 0-100 | 87.4 | Composite ranking metric |
| **Rank** | Comparator | 1-N | 3 | Based on Score (/100) |

