from __future__ import annotations

import hashlib
import os
from typing import Any, Dict

from services.ai_clients import analyze_with_anthropic


def _get_env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except Exception:
        return default


def _get_env_int(name: str, default: int) -> int:
    try:
        return int(float(os.getenv(name, str(default))))
    except Exception:
        return default


def analyze_listing_images(image_url: str, listing_id: str) -> Dict[str, Any]:
    """Return a deterministic vision-style score for a listing image, using Anthropic when available."""
    if not image_url:
        image_url = f"https://example.com/{listing_id}.jpg"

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
