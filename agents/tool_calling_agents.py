"""
Tool-calling agents that use Claude with structured prompts to invoke MCP tools.

These agents demonstrate how to use language models with tool use to orchestrate
the web scraper, vision analyzer, and pricing tools.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

from anthropic import Anthropic, ToolUseBlock

from mcp_server.tools.scraper_tool import scrape_listings
from mcp_server.tools.vision_tool import analyze_listing_images
from mcp_server.tools.battery_tool import estimate_battery_health
from mcp_server.tools.pricing_tool import price_listing

logger = logging.getLogger(__name__)


# Initialize Anthropic client
client = Anthropic()


# Define tool schemas for Claude
SCRAPER_TOOL_SCHEMA = {
    "name": "web_scraper",
    "description": (
        "Scrapes used EV listings from multiple online marketplaces "
        "(Tesla, Carvana, CarMax, AutoTrader, Facebook, eBay, Google Search). "
        "Returns normalized listings with confidence scores."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "make": {
                "type": "string",
                "description": "Vehicle make (e.g., 'Tesla', 'Chevy', 'Ford')",
            },
            "model": {
                "type": "string",
                "description": "Vehicle model (e.g., 'Model Y', 'Bolt EV', 'Mustang Mach-E')",
            },
            "year": {
                "type": "integer",
                "description": "Model year (e.g., 2022)",
            },
            "mileage_max": {
                "type": "integer",
                "description": "Maximum acceptable mileage in miles",
            },
            "region": {
                "type": "string",
                "description": "Search region (e.g., 'California', 'Texas', 'New York')",
            },
            "budget": {
                "type": "number",
                "description": "Maximum budget in USD",
            },
        },
        "required": ["make", "model", "year", "mileage_max", "region", "budget"],
    },
}

VISION_TOOL_SCHEMA = {
    "name": "vision_analyzer",
    "description": (
        "Analyzes vehicle condition from listing images using Claude Vision API. "
        "Returns condition score (0-100), damage flags, and wear assessment."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "image_url": {
                "type": "string",
                "description": "URL of vehicle image to analyze",
            },
            "listing_id": {
                "type": "string",
                "description": "Unique identifier for the listing",
            },
        },
        "required": ["image_url", "listing_id"],
    },
}

BATTERY_TOOL_SCHEMA = {
    "name": "battery_estimator",
    "description": (
        "Estimates EV battery health percentage from reported range and vehicle specs. "
        "Returns battery health %, tier (A/B/C), and replacement flag."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "make": {
                "type": "string",
                "description": "Vehicle make",
            },
            "model": {
                "type": "string",
                "description": "Vehicle model",
            },
            "year": {
                "type": "integer",
                "description": "Model year",
            },
            "reported_range_miles": {
                "type": "number",
                "description": "EPA estimated range in miles",
            },
            "vin": {
                "type": "string",
                "description": "Vehicle VIN (optional)",
            },
        },
        "required": ["make", "model", "year", "reported_range_miles"],
    },
}

PRICING_TOOL_SCHEMA = {
    "name": "price_calculator",
    "description": (
        "Calculates fair market value for used EVs using XGBoost model trained on "
        "historical pricing data. Returns fair value, low/high range, and confidence."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "vehicle_age_years": {
                "type": "integer",
                "description": "Age of vehicle in years",
            },
            "mileage": {
                "type": "integer",
                "description": "Vehicle mileage in miles",
            },
            "condition_score": {
                "type": "integer",
                "description": "Condition score 0-100 from vision analysis",
            },
            "battery_health_pct": {
                "type": "number",
                "description": "Battery health percentage 0-100",
            },
            "days_on_market": {
                "type": "integer",
                "description": "Days listing has been active",
            },
            "price_per_mile": {
                "type": "number",
                "description": "Asking price divided by 500 (normalized basis)",
            },
        },
        "required": [
            "vehicle_age_years",
            "mileage",
            "condition_score",
            "battery_health_pct",
            "days_on_market",
            "price_per_mile",
        ],
    },
}


def scraper_agent_with_claude(
    make: str,
    model: str,
    year: int,
    mileage_max: int,
    region: str,
    budget: float,
) -> List[Dict[str, Any]]:
    """
    Web scraper agent that uses Claude with tool calling to orchestrate scraping.
    
    Claude acts as an intelligent agent that:
    1. Understands the user's search requirements
    2. Calls the web_scraper tool with appropriate parameters
    3. Interprets the results and provides feedback
    
    Args:
        make: Vehicle make
        model: Vehicle model
        year: Model year
        mileage_max: Max mileage
        region: Search region
        budget: Max budget
    
    Returns:
        List of normalized listing dictionaries
    
    Example:
        >>> listings = scraper_agent_with_claude(
        ...     make="Tesla",
        ...     model="Model Y",
        ...     year=2022,
        ...     mileage_max=60000,
        ...     region="California",
        ...     budget=32000.0
        ... )
        >>> print(f"Found {len(listings)} listings")
    """
    
    # System prompt defining Claude's role
    system_prompt = """
You are VeriCheck, an intelligent used EV inspection agent. Your role is to:

1. Help users find the best used EV deals
2. Use available tools to search for listings, analyze conditions, estimate battery health, and calculate fair prices
3. Synthesize information from multiple sources
4. Provide clear, actionable recommendations

When given a search request, use the web_scraper tool to find relevant listings.
Interpret results and guide the user toward the best options.
"""
    
    # User message with search parameters
    user_message = f"""
Please search for used EV listings with these criteria:
- Vehicle: {year} {make} {model}
- Region: {region}
- Max Mileage: {mileage_max:,} miles
- Max Budget: ${budget:,.0f}

Use the web_scraper tool to find matching listings.
"""
    
    # Conversation history
    messages = [{"role": "user", "content": user_message}]
    
    # Call Claude with tool use
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=4096,
        system=system_prompt,
        tools=[SCRAPER_TOOL_SCHEMA],
        messages=messages,
    )
    
    logger.info(f"Claude scraper agent: {response.stop_reason}")
    
    # Process tool calls
    listings = []
    for content_block in response.content:
        if isinstance(content_block, ToolUseBlock):
            if content_block.name == "web_scraper":
                tool_input = content_block.input
                
                logger.info(f"[TOOL CALL] web_scraper with input: {json.dumps(tool_input, indent=2)}")
                
                # Execute the tool
                listings = scrape_listings(
                    make=tool_input["make"],
                    model=tool_input["model"],
                    year=tool_input["year"],
                    mileage_max=tool_input["mileage_max"],
                    region=tool_input["region"],
                    budget=tool_input["budget"],
                )
                
                logger.info(f"[TOOL RESULT] Found {len(listings)} listings")
    
    return listings


def vision_agent_with_claude(
    listings: List[Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """
    Vision analysis agent that uses Claude to coordinate condition scoring.
    
    Claude:
    1. Reviews available images
    2. Calls vision_analyzer tool for each high-confidence listing
    3. Summarizes condition findings
    
    Args:
        listings: List of listing dictionaries with image_urls
    
    Returns:
        Dictionary mapping listing_id → condition scores
    """
    
    system_prompt = """
You are a vehicle condition assessment expert. Analyze the provided listings and use the 
vision_analyzer tool to assess the condition of vehicles from their images.

For each listing, determine:
1. Overall condition score (0-100)
2. Major damage or wear indicators
3. Interior vs exterior condition
4. Confidence in assessment

Report back with a summary of findings.
"""
    
    # Create listing summary for Claude
    listing_summaries = "\n".join(
        [
            f"- {listing.get('listing_id')}: {listing.get('year')} {listing.get('make')} "
            f"{listing.get('model')}, Images: {len(listing.get('image_urls', []))} available"
            for listing in listings[:5]  # Limit to first 5 for demo
        ]
    )
    
    user_message = f"""
Please analyze the condition of these vehicles from their images:

{listing_summaries}

Use the vision_analyzer tool for each listing with available images.
"""
    
    messages = [{"role": "user", "content": user_message}]
    
    # Call Claude
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=4096,
        system=system_prompt,
        tools=[VISION_TOOL_SCHEMA],
        messages=messages,
    )
    
    logger.info(f"Claude vision agent: {response.stop_reason}")
    
    # Process tool calls
    vision_scores: Dict[str, Dict[str, Any]] = {}
    for content_block in response.content:
        if isinstance(content_block, ToolUseBlock):
            if content_block.name == "vision_analyzer":
                tool_input = content_block.input
                listing_id = tool_input["listing_id"]
                
                logger.info(f"[TOOL CALL] vision_analyzer for {listing_id}")
                
                # Execute the tool
                score = analyze_listing_images(
                    image_url=tool_input["image_url"],
                    listing_id=listing_id,
                )
                
                vision_scores[listing_id] = score
                logger.info(f"[TOOL RESULT] Condition score: {score.get('condition_score')}/100")
    
    return vision_scores


def battery_agent_with_claude(
    make: str,
    model: str,
    year: int,
    listings: List[Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """
    Battery health estimation agent using Claude.
    
    Claude:
    1. Extracts battery-relevant specs from listings
    2. Calls battery_estimator tool for each vehicle
    3. Identifies tier A/B/C vehicles
    4. Flags vehicles needing battery replacement
    
    Args:
        make: Vehicle make
        model: Vehicle model
        year: Model year
        listings: List of listing dictionaries
    
    Returns:
        Dictionary mapping listing_id → battery health metrics
    """
    
    system_prompt = """
You are an EV battery health specialist. Your task is to estimate battery condition for used EVs.

For each vehicle, use the battery_estimator tool with the reported range miles.
Classify vehicles as:
- Tier A: >90% health (Excellent)
- Tier B: 80-90% health (Good)
- Tier C: <80% health (Replace soon)

Provide a risk assessment.
"""
    
    # Create listing summary
    listing_summaries = "\n".join(
        [
            f"- {listing.get('listing_id')}: {listing.get('mileage', 0):,} miles, "
            f"Range: {listing.get('reported_range_miles', 240)} miles"
            for listing in listings[:5]
        ]
    )
    
    user_message = f"""
Estimate battery health for these {year} {make} {model} vehicles:

{listing_summaries}

Use the battery_estimator tool for each vehicle.
"""
    
    messages = [{"role": "user", "content": user_message}]
    
    # Call Claude
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=4096,
        system=system_prompt,
        tools=[BATTERY_TOOL_SCHEMA],
        messages=messages,
    )
    
    logger.info(f"Claude battery agent: {response.stop_reason}")
    
    # Process tool calls
    battery_scores: Dict[str, Dict[str, Any]] = {}
    for content_block in response.content:
        if isinstance(content_block, ToolUseBlock):
            if content_block.name == "battery_estimator":
                tool_input = content_block.input
                listing_id = None
                
                logger.info(f"[TOOL CALL] battery_estimator with {tool_input}")
                
                # Execute the tool
                score = estimate_battery_health(
                    make=tool_input["make"],
                    model=tool_input["model"],
                    year=tool_input["year"],
                    reported_range_miles=tool_input["reported_range_miles"],
                    vin=tool_input.get("vin"),
                )
                
                if listing_id:
                    battery_scores[listing_id] = score
                    logger.info(f"[TOOL RESULT] Battery health: {score.get('battery_health_pct')}%")
    
    return battery_scores


def pricing_agent_with_claude(
    listings: List[Dict[str, Any]],
    vision_scores: Dict[str, Dict[str, Any]],
    battery_scores: Dict[str, Dict[str, Any]],
    year: int,
) -> Dict[str, Dict[str, Any]]:
    """
    Pricing agent that uses Claude to calculate fair market values.
    
    Claude:
    1. Synthesizes vehicle data (mileage, condition, battery health)
    2. Calls price_calculator tool for each listing
    3. Identifies overpriced vs underpriced deals
    4. Ranks by value
    
    Args:
        listings: List of listing dictionaries
        vision_scores: Condition scores from vision agent
        battery_scores: Battery health from battery agent
        year: Model year
    
    Returns:
        Dictionary mapping listing_id → fair value pricing
    """
    
    system_prompt = """
You are a used EV pricing expert. Your task is to calculate fair market values using the 
price_calculator tool.

For each vehicle, use these inputs:
- vehicle_age_years: 2024 - vehicle_year + 1
- mileage: from listing
- condition_score: from vision analysis (or 70 if unavailable)
- battery_health_pct: from battery analysis (or 85 if unavailable)
- days_on_market: from listing (or 30 if unavailable)
- price_per_mile: asking_price / 500

Identify deals:
- Great Deal: asking_price < fair_value * 0.95
- Fair Price: within fair_value range
- Overpriced: asking_price > fair_value * 1.05
"""
    
    # Create summary
    listing_summaries = "\n".join(
        [
            f"- {listing.get('listing_id')}: ${listing.get('asking_price', 0):,.0f}, "
            f"{listing.get('mileage', 0):,} miles, "
            f"Condition: {vision_scores.get(listing.get('listing_id'), {}).get('condition_score', 'N/A')}, "
            f"Battery: {battery_scores.get(listing.get('listing_id'), {}).get('battery_health_pct', 'N/A')}%"
            for listing in listings[:5]
        ]
    )
    
    user_message = f"""
Calculate fair market values for these vehicles:

{listing_summaries}

Use the price_calculator tool for each listing.
"""
    
    messages = [{"role": "user", "content": user_message}]
    
    # Call Claude
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=4096,
        system=system_prompt,
        tools=[PRICING_TOOL_SCHEMA],
        messages=messages,
    )
    
    logger.info(f"Claude pricing agent: {response.stop_reason}")
    
    # Process tool calls
    fair_values: Dict[str, Dict[str, Any]] = {}
    for content_block in response.content:
        if isinstance(content_block, ToolUseBlock):
            if content_block.name == "price_calculator":
                tool_input = content_block.input
                
                logger.info(f"[TOOL CALL] price_calculator with {tool_input}")
                
                # Execute the tool
                price_result = price_listing(
                    vehicle_age_years=tool_input["vehicle_age_years"],
                    mileage=tool_input["mileage"],
                    condition_score=tool_input["condition_score"],
                    battery_health_pct=tool_input["battery_health_pct"],
                    days_on_market=tool_input["days_on_market"],
                    price_per_mile=tool_input["price_per_mile"],
                )
                
                # Store in fair_values (would need listing_id mapping in production)
                logger.info(f"[TOOL RESULT] Fair value: ${price_result.get('fair_value', 0):,.0f}")
    
    return fair_values
