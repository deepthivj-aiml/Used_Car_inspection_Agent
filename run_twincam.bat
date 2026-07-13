@echo off
REM TwinCam Launcher Script
REM Launches the Streamlit Web Application using the project's virtual environment

echo.
echo =============================================================
echo 🤖 TwinCam: Face & Body Digital Twin Avatar Web Application
echo =============================================================
echo.

set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found. Please setup dependencies first.
    echo Run: python -m venv .venv ^& .venv\Scripts\activate ^& pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

echo [INFO] Activating virtual environment...
call .venv\Scripts\activate

echo [INFO] Starting TwinCam Streamlit dashboard...
echo.
.venv\Scripts\streamlit.exe run twincam_app.py

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Application closed with exit code %errorlevel%.
    pause
)
