from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import re
from typing import Any, Dict, Optional

import requests

ROOT_DIR = Path(__file__).resolve().parents[1]


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file(ROOT_DIR / ".env")


def _get_env(name: str) -> str:
    return os.getenv(name, "").strip()


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _truncate_words(text: str, limit: int) -> str:
    words = re.findall(r"\S+", text or "")
    return " ".join(words[:limit])


def _get_env_float(name: str, default: float) -> float:
    try:
        return float(_get_env(name) or default)
    except Exception:
        return default


def _get_env_int(name: str, default: int) -> int:
    try:
        return int(float(_get_env(name) or default))
    except Exception:
        return default


def summarize_listing_context_with_metadata(
    text: str,
    *,
    model: str = "facebook/bart-large-cnn",
    temperature: float = 0.2,
    max_new_tokens: int = 80,
) -> Dict[str, Any]:
    """Summarize listing context and return metadata for benchmarking and tuning."""
    if not text:
        return {
            "summary": None,
            "confidence": 0.0,
            "provider_active": False,
            "model": model,
            "temperature": temperature,
            "mode": "empty_input",
        }

    api_key = _get_env("HUGGINGFACE_API_KEY")
    if not api_key:
        base_summary = _truncate_words(text, 28)
        confidence = _clamp(0.72 - abs(temperature - 0.2) * 0.35)
        return {
            "summary": base_summary or None,
            "confidence": round(confidence, 3),
            "provider_active": False,
            "model": model,
            "temperature": temperature,
            "mode": "proxy",
        }

    headers = {"Authorization": f"Bearer {api_key}"}
    payload = {
        "inputs": text[:2000],
        "parameters": {
            "temperature": temperature,
            "max_new_tokens": max_new_tokens,
            "do_sample": temperature > 0,
        },
        "options": {"wait_for_model": True},
    }

    try:
        response = requests.post(
            f"https://api-inference.huggingface.co/models/{model}",
            headers=headers,
            json=payload,
            timeout=60,
        )
        if not response.ok:
            return {
                "summary": None,
                "confidence": 0.0,
                "provider_active": True,
                "model": model,
                "temperature": temperature,
                "mode": "provider_error",
                "status_code": response.status_code,
            }
        data = response.json()
        if isinstance(data, list) and data and isinstance(data[0], dict):
            value = data[0].get("summary_text")
            if isinstance(value, str) and value.strip():
                confidence = _clamp(0.84 - abs(temperature - 0.2) * 0.22)
                return {
                    "summary": value.strip(),
                    "confidence": round(confidence, 3),
                    "provider_active": True,
                    "model": model,
                    "temperature": temperature,
                    "mode": "live",
                }
    except Exception:
        pass

    return {
        "summary": None,
        "confidence": 0.0,
        "provider_active": True,
        "model": model,
        "temperature": temperature,
        "mode": "provider_exception",
    }


def summarize_listing_context(text: str) -> Optional[str]:
    """Use Hugging Face Inference API for a small listing summary when available."""
    result = summarize_listing_context_with_metadata(
        text,
        model=_get_env("HF_SUMMARY_MODEL") or "facebook/bart-large-cnn",
        temperature=_get_env_float("HF_SUMMARY_TEMPERATURE", 0.2),
        max_new_tokens=_get_env_int("HF_SUMMARY_MAX_NEW_TOKENS", 80),
    )
    return result.get("summary")


def analyze_with_anthropic(
    image_url: str,
    listing_id: str,
    *,
    model: str = "claude-sonnet-4-6",
    temperature: float = 0.2,
    max_tokens: int = 300,
) -> Optional[Dict[str, Any]]:
    """Call Anthropic Claude Vision for a structured inspection score when credentials exist."""
    api_key = _get_env("ANTHROPIC_API_KEY")
    if not api_key or not image_url:
        return None

    try:
        image_response = requests.get(image_url, timeout=20)
        if image_response.status_code != 200:
            return None
        mime_type = image_response.headers.get("content-type", "image/jpeg")
        encoded = base64.b64encode(image_response.content).decode("ascii")

        payload = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": mime_type,
                                "data": encoded,
                            },
                        },
                        {
                            "type": "text",
                            "text": (
                                "Score exterior condition 0-100. Return JSON with keys: "
                                "condition_score, damage_flags, interior_wear, paint_issues"
                            ),
                        },
                    ],
                }
            ],
        }
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers=headers,
            json=payload,
            timeout=60,
        )
        if not response.ok:
            return None

        body = response.json()
        text_blocks = []
        for block in body.get("content", []):
            if isinstance(block, dict) and block.get("type") == "text":
                text_blocks.append(block.get("text", ""))
        if not text_blocks:
            return None

        payload_text = "\n".join(text_blocks)
        try:
            parsed = json.loads(payload_text)
            confidence = _clamp(0.88 - abs(temperature - 0.2) * 0.28)
            return {
                "condition_score": int(parsed.get("condition_score", 75)),
                "damage_flags": parsed.get("damage_flags", []),
                "interior_wear": parsed.get("interior_wear", "moderate"),
                "paint_issues": parsed.get("paint_issues", "minor"),
                "listing_id": listing_id,
                "confidence": round(confidence, 3),
                "model": model,
                "temperature": temperature,
                "provider_active": True,
            }
        except Exception:
            return None
    except Exception:
        return None
