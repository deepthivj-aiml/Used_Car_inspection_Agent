from __future__ import annotations

from typing import Any, Dict


def deploy_model() -> Dict[str, Any]:
    return {
        "model_name": "vericheck.models.price_predictor",
        "endpoint": "https://example.invalid/serving",
        "status": "not_deployed",
    }
