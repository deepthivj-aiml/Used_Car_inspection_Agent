from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.llm_benchmark import run_llm_benchmark


def main() -> None:
    result = run_llm_benchmark()
    print(f"Ran {result['case_count']} benchmark cases")
    print(f"Accuracy grid: {result['accuracy_csv']}")
    print(f"Case results: {result['case_csv']}")
    print(f"Best params: {result['best_csv']}")


if __name__ == "__main__":
    main()