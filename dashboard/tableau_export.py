from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List


def export_csv(rows: List[Dict[str, Any]], output_path: str = "dashboard/vericheck_report.csv") -> str:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["rank", "source", "asking_price", "fair_value", "bargain_score", "recommended_offer"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return str(path)
