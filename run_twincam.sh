#!/bin/bash
# TwinCam Launcher Script for Unix / macOS / Linux
# Launches the Streamlit Web Application using the project's virtual environment

echo ""
echo "============================================================="
echo "🤖 TwinCam: Face & Body Digital Twin Avatar Web Application"
echo "============================================================="
echo ""

# Get script parent directory
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

if [ ! -f ".venv/bin/python" ]; then
    echo "[ERROR] Virtual environment not found. Please setup dependencies first."
    echo "Run: python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    echo ""
    exit 1
fi

echo "[INFO] Activating virtual environment..."
source .venv/bin/activate

echo "[INFO] Starting TwinCam Streamlit dashboard..."
echo ""
streamlit run twincam_app.py
