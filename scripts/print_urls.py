import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.graph import run_vericheck_workflow


def main():
    state = run_vericheck_workflow({
        "make": "Tesla",
        "model": "Model Y",
        "year": 2022,
        "mileage_max": 60000,
        "region": "California",
        "budget": 32000.0,
    })
    for i, item in enumerate(state.get("final_report", []), start=1):
        print(f"{i}. {item.get('source')} ${item.get('asking_price')} -> {item.get('url')}")

if __name__ == '__main__':
    main()
