from __future__ import annotations

from typing import Any, Dict


def evaluate_compliance(vehicle_specs: Dict[str, Any], destination_country: str = "US", destination_state: str = "CA") -> Dict[str, Any]:
    """Return a lightweight compliance signal for the listing."""
    charging_std = "compatible" if vehicle_specs.get("charging_std", "CCS") == "CCS" else "warn"
    homologation = "pass"
    tariff_cost_usd = 0.0 if destination_country == "US" else 600.0
    return {
        "homologation": homologation,
        "charging_std": charging_std,
        "tariff_cost_usd": round(tariff_cost_usd, 2),
        "policy_signal": "tailwind" if homologation == "pass" else "headwind",
    }
