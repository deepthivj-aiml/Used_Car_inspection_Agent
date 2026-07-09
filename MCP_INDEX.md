# MCP Documentation Index

## Overview: How MCP Is Used in VeriCheck

MCP Tools in VeriCheck are **reusable Python functions** in `mcp_server/tools/` that encapsulate specific business logic and are called directly by agents.

---

## 📚 Documentation Files

### 1. **MCP_SUMMARY.md** ⭐ START HERE
**Quick overview** - Read this first for a 5-minute understanding.

**Contains:**
- What MCP tools are in VeriCheck
- The 4 main tools (scraper, vision, battery, pricing)
- How agents use tools
- Tool call flow diagram
- File structure overview
- Testing individual tools
- Environment variables

**Read this if:** You want a quick introduction

---

### 2. **MCP_TOOLS_USAGE.md** 📖 DETAILED GUIDE
**Deep dive** - Complete explanation of each tool's implementation.

**Contains:**
- Architecture diagram (shows all layers)
- Scraper Tool (detailed implementation)
- Vision Tool (detailed implementation)
- Battery Tool (detailed implementation)
- Pricing Tool (detailed implementation)
- Complete data flow example
- Usage pattern summary
- Benefits of the MCP approach

**Read this if:** You want to understand what each tool does

---

### 3. **MCP_CODE_REFERENCE.md** 💻 CODE EXAMPLES
**Exact code** - Copy-paste ready code for each tool usage.

**Contains:**
- Import statements for each tool
- Complete agent code for all 5 agents
- Complete tool code for all tools
- State flow diagram (with state values)
- Environment variables reference
- Testing code for each tool
- Summary table of all tools

**Read this if:** You want to see the actual code

---

### 4. **MCP_ARCHITECTURE.md** 🏗️ VISUAL DIAGRAMS
**System architecture** - Visual representation of how everything connects.

**Contains:**
- System architecture diagram (4 layers)
- Tool invocation call stack
- Example: Finding best Tesla Model Y
- Complete request → response flow
- MCP tools quick reference table
- Key points summary

**Read this if:** You want to visualize the architecture

---

## 🎯 Which File Should I Read?

### "I just want to understand MCP quickly"
→ **Read MCP_SUMMARY.md** (5 min)

### "I want to understand how scraper/vision/battery/price tools work"
→ **Read MCP_TOOLS_USAGE.md** (15 min)

### "I want to see exact code examples and copy-paste"
→ **Read MCP_CODE_REFERENCE.md** (10 min)

### "I want to see the architecture & data flow"
→ **Read MCP_ARCHITECTURE.md** (10 min)

### "I want the complete picture"
→ **Read all 4 in order** (40 min)

---

## 📋 Quick Reference

### The 4 MCP Tools

```
┌─────────────────────────────────────────────────────────────┐
│ SCRAPER TOOL                                                │
│ scrape_listings(make, model, year, mileage, region, budget) │
│ → Returns: List[50-100 vehicles]                            │
│ Called by: agents/scraper_agent.py (1× per search)          │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ VISION TOOL                                                 │
│ analyze_listing_images(image_url, listing_id)              │
│ → Returns: {condition_score, damage_flags, ...}             │
│ Called by: agents/vision_agent.py (50× per search)          │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ BATTERY TOOL                                                │
│ estimate_battery_health(make, model, year, range_miles)    │
│ → Returns: {battery_health_pct, tier, replace_flag}        │
│ Called by: agents/battery_agent.py (50× per search)         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ PRICING TOOL                                                │
│ price_listing(age, mileage, condition, battery, dom, $/mi) │
│ → Returns: {fair_value, low, high}                          │
│ Called by: agents/price_agent.py (50× per search)           │
└─────────────────────────────────────────────────────────────┘
```

### Call Flow

```
Search Input
    ↓
scraper_tool (1 call, returns 50 vehicles)
    ↓
vision_tool (50 calls, condition scores)
    ↓
battery_tool (50 calls, battery health)
    ↓
pricing_tool (50 calls, fair values)
    ↓
Comparator (deterministic ranking)
    ↓
Top 5 Results
```

---

## 🔍 File Locations

**Tools:**
- `mcp_server/tools/scraper_tool.py`
- `mcp_server/tools/vision_tool.py`
- `mcp_server/tools/battery_tool.py`
- `mcp_server/tools/pricing_tool.py`

**Agents:**
- `agents/scraper_agent.py` → calls scraper_tool
- `agents/vision_agent.py` → calls vision_tool
- `agents/battery_agent.py` → calls battery_tool
- `agents/price_agent.py` → calls pricing_tool
- `agents/comparator_agent.py` → no tool calls

**Orchestrators:**
- `agents/graph.py` (Sequential)
- `agents/graph_langgraph.py` (LangGraph)
- `agents/graph_hybrid.py` (LangGraph + Claude)

---

## 💡 Key Insights

✅ **Not an RPC protocol** - Just clean Python functions  
✅ **Direct imports** - `from mcp_server.tools.X import func`  
✅ **Testable** - Each tool can be tested independently  
✅ **Observable** - Full visibility into inputs/outputs  
✅ **Composable** - Output of one → input to next  
✅ **No overhead** - Direct function calls, no network  

---

## 🚀 Common Tasks

### Test a single tool
See **MCP_CODE_REFERENCE.md** → "Testing MCP Tools in Isolation"

### Understand agent-to-tool flow
See **MCP_CODE_REFERENCE.md** → "Complete State Flow Diagram"

### See the architecture
See **MCP_ARCHITECTURE.md** → "System Architecture"

### Understand data transformations
See **MCP_TOOLS_USAGE.md** → "Complete Data Flow Example"

### Add a new tool
See **MCP_CODE_REFERENCE.md** for the pattern

### Debug tool calls
See **MCP_ARCHITECTURE.md** → "Call Stack" for trace flow

---

## 📖 Reading Recommendations

### For Beginners
1. MCP_SUMMARY.md (overview)
2. MCP_ARCHITECTURE.md (visual understanding)
3. MCP_CODE_REFERENCE.md (see actual code)

### For Developers
1. MCP_CODE_REFERENCE.md (copy-paste reference)
2. MCP_TOOLS_USAGE.md (implementation details)
3. MCP_ARCHITECTURE.md (debugging)

### For Architects
1. MCP_ARCHITECTURE.md (system design)
2. MCP_TOOLS_USAGE.md (data flow)
3. MCP_CODE_REFERENCE.md (implementation)

---

## 🔗 Related Documentation

- **LANGGRAPH_MIGRATION.md** - How to use LangGraph with MCP tools
- **LANGGRAPH_QUICKREF.md** - Quick reference for LangGraph integration
- **COMPLETE_TECHNICAL_DEEPDIVE.md** - Full system architecture

---

## ❓ FAQ

**Q: What is MCP in VeriCheck?**  
A: Reusable Python functions in `mcp_server/tools/` that encapsulate business logic and are called by agents.

**Q: Why is it called "MCP Tools"?**  
A: They follow the Model Context Protocol pattern of tool use - they're reusable, well-defined functions that agents can call.

**Q: How many MCP tools are there?**  
A: 4 main tools: scraper, vision, battery, pricing. (2 unused: competitor, compliance)

**Q: How many times are tools called?**  
A: Scraper: 1×, Vision: 50×, Battery: 50×, Price: 50× per search

**Q: Can I test tools independently?**  
A: Yes! See MCP_CODE_REFERENCE.md for isolated testing examples.

**Q: Do the tools use RPC or API calls?**  
A: No RPC - they're direct Python function calls. But they may call external services (APIs, ML models, scrapers).

**Q: What happens if a tool fails?**  
A: Agent catches exception, agent may retry or use fallback values.

**Q: Can I replace a tool?**  
A: Yes - just implement the same function signature and import it instead.

---

## 📊 Statistics

| Metric | Value |
|--------|-------|
| Total MCP tools (active) | 4 |
| Lines of code per tool | 50-200 |
| Tool calls per search | 151 (1+50+50+50) |
| Tools with AI (optional) | 2 (vision, scraper) |
| Tools with ML | 1 (pricing) |
| Tools that are deterministic | 2 (battery, pricing) |

---

## 🎓 Learning Path

```
START
  ↓
[Read MCP_SUMMARY.md] (5 min)
  ↓
[Read MCP_ARCHITECTURE.md] (10 min)
  ↓
[Read MCP_CODE_REFERENCE.md] (10 min)
  ↓
[Read MCP_TOOLS_USAGE.md] (15 min)
  ↓
[Test tools individually] (5 min)
  ↓
[Run full workflow] (5 min)
  ↓
[Understand LangGraph integration] (see LANGGRAPH_MIGRATION.md)
  ↓
MASTERY ✅
```

Total time: ~50 minutes

---

## 🔗 Quick Navigation

| Document | Read Time | Best For |
|----------|-----------|----------|
| MCP_SUMMARY.md | 5 min | Quick overview |
| MCP_ARCHITECTURE.md | 10 min | Visual learners |
| MCP_CODE_REFERENCE.md | 10 min | Developers |
| MCP_TOOLS_USAGE.md | 15 min | Implementation details |

---

**Last Updated:** 2026-07-08  
**Status:** Complete & Verified ✅

