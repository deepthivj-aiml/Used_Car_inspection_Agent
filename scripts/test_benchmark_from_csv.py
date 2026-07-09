#!/usr/bin/env python3
"""Test loading benchmark results from existing CSV files."""
import sys
from pathlib import Path

# Add repo root to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from services.llm_benchmark import OUTPUT_DIR

# Load existing CSVs
accuracy_csv = OUTPUT_DIR / "llm_agent_accuracy_grid.csv"
case_csv = OUTPUT_DIR / "llm_agent_case_results.csv"
best_csv = OUTPUT_DIR / "llm_agent_best_params.csv"

if accuracy_csv.exists() and case_csv.exists() and best_csv.exists():
    accuracy_df = pd.read_csv(accuracy_csv)
    case_df = pd.read_csv(case_csv)
    best_df = pd.read_csv(best_csv)
    
    print(f"✅ Accuracy CSV: {len(accuracy_df)} rows")
    print(f"✅ Case CSV: {len(case_df)} rows")
    print(f"✅ Best CSV: {len(best_df)} rows")
    print("\nBest Parameters:")
    print(best_df.to_string(index=False))
    print("\nAccuracy Grid (first 5):")
    print(accuracy_df.head().to_string(index=False))
else:
    print("❌ CSV files not found")
    print(f"   Accuracy: {accuracy_csv}")
    print(f"   Case: {case_csv}")
    print(f"   Best: {best_csv}")
