#!/bin/bash

# VeriCheck Quick Deploy to Hugging Face Spaces
# This script automates the deployment process
# 
# Prerequisites:
# 1. Hugging Face account (create at huggingface.co)
# 2. Git installed
# 3. Hugging Face CLI: pip install huggingface-hub
#
# Usage:
#   bash deploy-huggingface.sh YOUR_HF_USERNAME SPACE_NAME

set -e

HF_USERNAME=${1:-}
SPACE_NAME=${2:-vericheck-used-cars}

if [ -z "$HF_USERNAME" ]; then
    echo "❌ Please provide your Hugging Face username"
    echo "Usage: bash deploy-huggingface.sh YOUR_HF_USERNAME [SPACE_NAME]"
    echo ""
    echo "Example: bash deploy-huggingface.sh john-doe vericheck-demo"
    exit 1
fi

echo "🚀 VeriCheck Hugging Face Deployment"
echo "===================================="
echo ""
echo "Username: $HF_USERNAME"
echo "Space Name: $SPACE_NAME"
echo ""

# Step 1: Login to Hugging Face
echo "📝 Step 1: Logging in to Hugging Face..."
huggingface-cli login

# Step 2: Create Space
echo "📝 Step 2: Creating Hugging Face Space..."
echo "Creating space: $SPACE_NAME"
echo "Go to https://huggingface.co/spaces/new to create manually, or use:"
echo "  huggingface-cli repo create $SPACE_NAME --type space --space-sdk streamlit"
echo ""
read -p "Press Enter after creating the Space on huggingface.co..."

# Step 3: Clone Space repo
echo "📝 Step 3: Cloning Space repository..."
SPACE_REPO="https://huggingface.co/spaces/$HF_USERNAME/$SPACE_NAME"
git clone "$SPACE_REPO" "/tmp/$SPACE_NAME"
cd "/tmp/$SPACE_NAME"

# Step 4: Copy VeriCheck files
echo "📝 Step 4: Copying VeriCheck files..."
cp -r "$(git rev-parse --show-toplevel)"/* .
rm -rf .git  # Remove old git config

# Step 5: Initialize new git repo
echo "📝 Step 5: Initializing git repository..."
git init
git config user.email "deployment@vericheck.ai"
git config user.name "VeriCheck Deployer"

# Step 6: Add remote
echo "📝 Step 6: Adding Hugging Face remote..."
git remote add origin "$SPACE_REPO"

# Step 7: Configure git credentials
echo "📝 Step 7: Setting up git credentials..."
git config credential.helper store

# Step 8: Commit and push
echo "📝 Step 8: Pushing to Hugging Face Spaces..."
git add .
git commit -m "Deploy VeriCheck to Hugging Face Spaces

- LangGraph orchestration
- MCP tools integration
- Streamlit dashboard
- Full pipeline: Scraper → Vision → Battery → Price → Comparator"

git push -u origin main

echo ""
echo "✅ Deployment Complete!"
echo ""
echo "Your Space is now live at:"
echo "  https://huggingface.co/spaces/$HF_USERNAME/$SPACE_NAME"
echo ""
echo "📋 Next Steps:"
echo "  1. Add API keys in Space Settings → Repository secrets"
echo "  2. Wait 2-5 minutes for first build"
echo "  3. Visit your Space URL to access the app"
echo "  4. Share the link with others!"
echo ""
echo "💡 Tips:"
echo "  - Use 'git push' to redeploy with updates"
echo "  - Check logs in Space Settings if issues occur"
echo "  - Set ENABLE_DEMO=false to use real market data"
echo ""
