from __future__ import annotations

from typing import Any, Dict

from mcp_server.tools.competitor_tool import fetch_oem_ceiling


def run_oem_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    state["oem_cpo"] = fetch_oem_ceiling(make=state["make"], model=state["model"], year=state["year"], trim=None)
    return state
