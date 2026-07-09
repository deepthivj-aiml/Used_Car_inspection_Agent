from __future__ import annotations

from typing import Any, Dict, List


def calculate_bargain_metrics(listing: Dict[str, Any], fair_value: float, budget: float, oem_cpo_price: float) -> Dict[str, Any]:
    asking_price = float(listing.get("asking_price", 0))
    overpricing_gap = asking_price - fair_value
    budget_gap = asking_price - budget
    dom_signal = 1 if listing.get("days_on_market", 0) > 45 else 0
    condition_penalty = max(0.0, (80 - float(listing.get("condition_score", 80))) / 20)
    oem_gap_signal = 0.5 if oem_cpo_price and asking_price < oem_cpo_price else 0.0

    if budget_gap <= 0:
        budget_status = "within_budget"
    elif budget_gap <= budget * 0.08:
        budget_status = "negotiable"
    else:
        budget_status = "out_of_range"

    bargain_score = round((overpricing_gap / fair_value) + condition_penalty + dom_signal * 0.5 + oem_gap_signal, 2)
    bargain_score = max(0.0, min(10.0, bargain_score))
    recommended_offer = max(fair_value * 0.97, budget - 500)
    walk_away_price = min(fair_value * 1.05, budget)

    return {
        "budget_status": budget_status,
        "bargain_score": bargain_score,
        "recommended_offer": round(recommended_offer, 2),
        "walk_away_price": round(walk_away_price, 2),
    }


def build_ranked_report(listings: List[Dict[str, Any]], fair_values: Dict[str, Dict[str, Any]], vision_scores: Dict[str, Dict[str, Any]], battery_scores: Dict[str, Dict[str, Any]], oem_cpo: Dict[str, Any], budget: float) -> List[Dict[str, Any]]:
    ranked: List[Dict[str, Any]] = []
    for listing in listings:
        listing_id = listing.get("listing_id", listing.get("source", "listing"))
        fair_value = fair_values.get(listing_id, {}).get("fair_value", listing.get("asking_price", 0) * 0.95)
        vision = vision_scores.get(listing_id, {})
        battery = battery_scores.get(listing_id, {})
        metrics = calculate_bargain_metrics(
            listing={
                **listing,
                "condition_score": vision.get("condition_score", 80),
                "battery_health_pct": battery.get("battery_health_pct", 85),
            },
            fair_value=fair_value,
            budget=budget,
            oem_cpo_price=oem_cpo.get("oem_cpo_price", 0),
        )
        ranked.append(
            {
                "rank": 0,
                "source": listing.get("source", "Unknown"),
                "title": listing.get("title", ""),
                "location": listing.get("location", "Unknown"),
                "asking_price": listing.get("asking_price", 0),
                "mileage": listing.get("mileage", 0),
                "rating": listing.get("rating", 0.0),
                "review_count": listing.get("review_count", 0),
                "confidence": listing.get("confidence", 0.0),
                "confidence_reasons": listing.get("confidence_reasons", []),
                "evidence_fields_present": listing.get("evidence_fields_present", {}),
                "image_urls": listing.get("image_urls", []),
                "thumbnail_url": listing.get("thumbnail_url", ""),
                "summary": listing.get("summary", listing.get("snippet", "")),
                "vin": listing.get("vin", ""),
                "exterior_color": listing.get("exterior_color", ""),
                "interior_color": listing.get("interior_color", ""),
                "engine": listing.get("engine", ""),
                "transmission": listing.get("transmission", ""),
                "drivetrain": listing.get("drivetrain", ""),
                "fuel_type": listing.get("fuel_type", ""),
                "mpg": listing.get("mpg", ""),
                "stock_type": listing.get("stock_type", ""),
                "seller_name": listing.get("seller_name", ""),
                "seller_address": listing.get("seller_address", ""),
                "phone_number": listing.get("phone_number", ""),
                "features": listing.get("features", []),
                "fair_value": round(float(fair_value), 2),
                "condition_score": vision.get("condition_score", 80),
                "damage_flags": vision.get("damage_flags", []),
                "battery_health_pct": battery.get("battery_health_pct", 85),
                "battery_tier": battery.get("tier", "B"),
                "days_on_market": listing.get("days_on_market", 0),
                "url_status": listing.get("url_status", 0),
                "oem_cpo_price": oem_cpo.get("oem_cpo_price", 0),
                "budget_status": metrics["budget_status"],
                "bargain_score": metrics["bargain_score"],
                "recommended_offer": metrics["recommended_offer"],
                "walk_away_price": metrics["walk_away_price"],
                "savings_vs_asking": round(float(listing.get("asking_price", 0)) - metrics["recommended_offer"], 2),
                "url": listing.get("url", f"https://{listing.get('source','site').lower().replace(' ','')}.com/{listing_id}"),
                "compliance": {"status": "pass", "tariff_cost_usd": 0},
            }
        )

    ranked.sort(key=lambda item: item["bargain_score"], reverse=True)
    for index, row in enumerate(ranked, start=1):
        row["rank"] = index
    return ranked
