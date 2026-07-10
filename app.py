"""
VeriCheck Used Car Inspection Agent - Streamlit App
Deployed on Hugging Face Spaces (Free Tier)

Entry point for Hugging Face deployment.
Runs: dashboard/streamlit_app.py
"""

import os
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set environment for Hugging Face Spaces
os.environ.setdefault("ENABLE_DEMO", "true")  # Demo mode by default (no API keys needed)

# Import and run the Streamlit app
try:
    from dashboard import streamlit_app
except ImportError as e:
    print(f"⚠️  Import error: {e}")
    print("Make sure all project files are in the correct directories")
    sys.exit(1)
