import os
from typing import Any, Dict

try:
    from mcp.server.fastmcp import FastMCP
except Exception:  # pragma: no cover
    FastMCP = None

from mcp_server.tools.scraper_tool import scrape_listings
from mcp_server.tools.vision_tool import analyze_listing_images
from mcp_server.tools.battery_tool import estimate_battery_health
from mcp_server.tools.pricing_tool import price_listing
from mcp_server.tools.compliance_tool import evaluate_compliance
from mcp_server.tools.competitor_tool import fetch_oem_ceiling


if FastMCP is not None:
    mcp = FastMCP("vericheck")
else:
    class FastMCP:  # type: ignore[override]
        def __init__(self, name: str):
            self.name = name

        def tool(self, func=None):
            if func is None:
                def _decorator(f):
                    return f
                return _decorator
            return func

        def run(self, transport: str = "stdio", mount_path: str | None = None):
            print("FastMCP is unavailable. Install `mcp` to run the MCP server.")

    mcp = FastMCP("vericheck")


@mcp.tool()
def scraper_tool(make: str, model: str, year: int, mileage_max: int, region: str, budget: float) -> Dict[str, Any]:
    return {"listings": scrape_listings(make, model, year, mileage_max, region, budget)}


@mcp.tool()
def vision_tool(image_url: str, listing_id: str) -> Dict[str, Any]:
    return analyze_listing_images(image_url=image_url, listing_id=listing_id)


@mcp.tool()
def battery_tool(make: str, model: str, year: int, reported_range_miles: float, vin: str | None = None) -> Dict[str, Any]:
    return estimate_battery_health(make, model, year, reported_range_miles, vin)


@mcp.tool()
def pricing_tool(vehicle_age_years: int, mileage: int, condition_score: float, battery_health_pct: float, days_on_market: int, price_per_mile: float) -> Dict[str, Any]:
    return price_listing(vehicle_age_years, mileage, condition_score, battery_health_pct, days_on_market, price_per_mile)


@mcp.tool()
def compliance_tool(vehicle_specs: Dict[str, Any], destination_country: str = "US", destination_state: str = "CA") -> Dict[str, Any]:
    return evaluate_compliance(vehicle_specs, destination_country, destination_state)


@mcp.tool()
def competitor_tool(make: str, model: str, year: int, trim: str | None = None) -> Dict[str, Any]:
    return fetch_oem_ceiling(make, model, year, trim)


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    mount_path = os.getenv("MCP_MOUNT_PATH")
    print(f"Starting {mcp.name} server (transport={transport})")
    mcp.run(transport=transport, mount_path=mount_path)
