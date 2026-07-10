@echo off
REM VeriCheck Quick Deploy to Hugging Face Spaces (Windows)
REM
REM Prerequisites:
REM 1. Hugging Face account (create at huggingface.co)
REM 2. Git installed and in PATH
REM 3. Hugging Face CLI: pip install huggingface-hub
REM
REM Usage:
REM   deploy-huggingface.bat YOUR_HF_USERNAME SPACE_NAME
REM
REM Example:
REM   deploy-huggingface.bat john-doe vericheck-demo

setlocal enabledelayedexpansion

if "%~1"=="" (
    echo.
    echo ^❌ Please provide your Hugging Face username
    echo.
    echo Usage: deploy-huggingface.bat YOUR_HF_USERNAME [SPACE_NAME]
    echo.
    echo Example: deploy-huggingface.bat john-doe vericheck-demo
    echo.
    pause
    exit /b 1
)

set HF_USERNAME=%~1
set SPACE_NAME=%~2
if "!SPACE_NAME!"=="" set SPACE_NAME=vericheck-used-cars

echo.
echo ^🚀 VeriCheck Hugging Face Deployment
echo ====================================
echo.
echo Username: !HF_USERNAME!
echo Space Name: !SPACE_NAME!
echo.

REM Step 1: Login
echo 📝 Step 1: Logging in to Hugging Face...
call huggingface-cli login
if !errorlevel! neq 0 (
    echo ^❌ Login failed
    pause
    exit /b 1
)

REM Step 2: Inform about Space creation
echo.
echo 📝 Step 2: Creating Hugging Face Space...
echo.
echo Please create a Space manually:
echo 1. Go to https://huggingface.co/spaces/new
echo 2. Fill in:
echo    - Space name: !SPACE_NAME!
echo    - License: Open RAIL
echo    - SDK: Streamlit
echo 3. Click "Create Space"
echo.
pause /prompt "Press any key after creating the Space..."

REM Step 3-8: Clone, copy, and push
set SPACE_REPO=https://huggingface.co/spaces/!HF_USERNAME!/!SPACE_NAME!
set TEMP_DIR=%TEMP%\!SPACE_NAME!

echo.
echo 📝 Step 3: Cloning Space repository...
if exist "!TEMP_DIR!" rmdir /s /q "!TEMP_DIR!"
git clone "!SPACE_REPO!" "!TEMP_DIR!"
cd /d "!TEMP_DIR!"

echo 📝 Step 4: Copying VeriCheck files...
REM Copy all files from current directory to temp (user should run from project root)
for /d %%D in (%CD%\..) do (
    xcopy "%%D\*" . /E /I /Y >nul 2>&1
)

echo 📝 Step 5: Initializing git repository...
git init
git config user.email "deployment@vericheck.ai"
git config user.name "VeriCheck Deployer"

echo 📝 Step 6: Adding Hugging Face remote...
git remote add origin "!SPACE_REPO!"

echo 📝 Step 7: Setting up git credentials...
git config credential.helper wincred

echo 📝 Step 8: Pushing to Hugging Face Spaces...
git add .
git commit -m "Deploy VeriCheck to Hugging Face Spaces"
git push -u origin main

if !errorlevel! equ 0 (
    echo.
    echo ^✅ Deployment Complete!
    echo.
    echo Your Space is now live at:
    echo   https://huggingface.co/spaces/!HF_USERNAME!/!SPACE_NAME!
    echo.
    echo 📋 Next Steps:
    echo   1. Add API keys in Space Settings ^→ Repository secrets
    echo   2. Wait 2-5 minutes for first build
    echo   3. Visit your Space URL to access the app
    echo   4. Share the link with others!
    echo.
) else (
    echo.
    echo ^❌ Deployment failed
    echo Check error messages above
    echo.
)

pause
