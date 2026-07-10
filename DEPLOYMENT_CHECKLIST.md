# VeriCheck Hugging Face Deployment Checklist

## Pre-Deployment (Local Testing)

- [ ] Clone the repository locally
- [ ] Create virtual environment: `python -m venv .venv`
- [ ] Activate venv: `.venv\Scripts\activate` (Windows) or `source .venv/bin/activate` (Mac/Linux)
- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Test locally: `streamlit run dashboard/streamlit_app.py`
- [ ] Verify all imports work without errors
- [ ] Test with ENABLE_DEMO=true (no API keys needed)
- [ ] Verify .env is in .gitignore
- [ ] Commit to GitHub (optional, but recommended)

## Hugging Face Account Setup

- [ ] Create account at https://huggingface.co (free)
- [ ] Verify email address
- [ ] Create access token: https://huggingface.co/settings/tokens
- [ ] Set token as `write` access for repo creation

## Hugging Face Space Creation

- [ ] Go to https://huggingface.co/spaces/new
- [ ] Fill in:
  - **Space name**: `vericheck-used-cars` (or your choice)
  - **License**: "Open RAIL" (recommended)
  - **SDK**: "Streamlit" ⭐ IMPORTANT
- [ ] Click "Create Space"
- [ ] Note the git URL: `https://huggingface.co/spaces/USERNAME/SPACENAME`

## Deployment Methods (Choose One)

### Option A: Web Upload (Simplest)
- [ ] Go to Space → Files section
- [ ] Click "Add file" → "Upload files"
- [ ] Select all project files and upload
- [ ] Wait for auto-build (2-5 minutes)
- [ ] Check logs if build fails

### Option B: Git Push (Recommended)
- [ ] Have Git installed and configured
- [ ] Run deployment script:
  - **Windows**: `deploy-huggingface.bat YOUR_USERNAME SPACE_NAME`
  - **Mac/Linux**: `bash deploy-huggingface.sh YOUR_USERNAME SPACE_NAME`
- [ ] Or manually:
  ```bash
  git clone https://huggingface.co/spaces/USERNAME/SPACENAME
  cd SPACENAME
  cp -r /path/to/Used_Car_inspection_Agent/* .
  git add .
  git commit -m "Deploy VeriCheck"
  git push
  ```

### Option C: Hugging Face CLI
- [ ] Install CLI: `pip install huggingface-hub`
- [ ] Login: `huggingface-cli login`
- [ ] Upload: `huggingface-cli repo upload SPACE-ID .`

## Configuration (API Keys & Secrets)

### For Demo Mode (Recommended First)
- [ ] Keep default settings (no API keys needed)
- [ ] ENABLE_DEMO=true (automatic)
- [ ] ENABLE_WEB_SEARCH=false (uses seeded data)
- [ ] ENABLE_VISION_AI=false (fast MD5 scoring)
- [ ] Launch and test with demo data

### For Production Mode (Optional)
- [ ] Get Anthropic API key: https://console.anthropic.com/account/keys
- [ ] Go to Space Settings → Repository secrets
- [ ] Add secret:
  - **Name**: `ANTHROPIC_API_KEY`
  - **Value**: `sk-ant-...` (your key)
- [ ] (Optional) Add more secrets for additional features
- [ ] Set environment variables in Space settings:
  - ENABLE_DEMO=false
  - ENABLE_WEB_SEARCH=true (optional, for live data)
  - ENABLE_VISION_AI=true (optional, uses API quota)

## Post-Deployment Verification

- [ ] Wait 2-5 minutes for build to complete
- [ ] Check Space logs: Settings → Build logs
- [ ] Visit Space URL: `https://huggingface.co/spaces/USERNAME/SPACENAME`
- [ ] App loads without errors
- [ ] Can enter search parameters
- [ ] Search executes and returns results
- [ ] Results display with scores and rankings
- [ ] No console errors in app logs

## Testing

- [ ] Test with demo data (default)
- [ ] Search for: Tesla Model Y, 2022, California, <$35,000
- [ ] Verify results include:
  - Listings with condition scores
  - Battery health percentages
  - Fair value estimates
  - Top 5 ranked vehicles
- [ ] Click links to verify listing URLs are valid
- [ ] Test multiple searches
- [ ] Test error handling (invalid inputs)

## Troubleshooting

### Build Fails During Deployment
- [ ] Check logs: Space Settings → Build logs
- [ ] Look for missing imports or file not found errors
- [ ] Verify all required files are uploaded
- [ ] Ensure requirements.txt includes all dependencies
- [ ] Delete Space and recreate if necessary

### App Crashes on Load
- [ ] Check logs: Space Settings → App logs
- [ ] Verify imports match file structure
- [ ] Ensure __init__.py exists in all package directories
- [ ] Test locally first with `streamlit run dashboard/streamlit_app.py`
- [ ] Check for circular imports

### Slow Performance
- [ ] First load takes 30-60 seconds (Space wakes up)
- [ ] Subsequent visits are instant
- [ ] If consistently slow: upgrade to paid tier for dedicated resources
- [ ] Reduce scraper depth (fewer marketplace sites)

### API Key Errors
- [ ] Ensure secret is named exactly: ANTHROPIC_API_KEY
- [ ] Verify key format: sk-ant-...
- [ ] Regenerate key if uncertain
- [ ] Streamlit auto-loads secrets as env vars
- [ ] Check Space logs for specific error messages

## Updating Your Space

- [ ] Make changes locally
- [ ] Test with `streamlit run dashboard/streamlit_app.py`
- [ ] Commit: `git commit -am "Update description"`
- [ ] Push: `git push`
- [ ] Space auto-rebuilds (~2-5 minutes)
- [ ] Verify changes are live

## Sharing Your Space

- [ ] Public Space URL: `https://huggingface.co/spaces/USERNAME/SPACENAME`
- [ ] Get embed code: Space Settings → Embed
- [ ] Share on social media with: `#VeriCheck #UsedCars`
- [ ] Add to your portfolio
- [ ] Link from GitHub README

## Optional Enhancements

- [ ] Add Space description and cover image
- [ ] Create custom logo/branding
- [ ] Add usage analytics (Hugging Face provides dashboard)
- [ ] Upgrade to paid tier for:
  - Faster startup (dedicated resources)
  - Custom domain
  - Private/invite-only access
  - More storage/compute

## Monitoring & Maintenance

- [ ] Check logs weekly for errors
- [ ] Monitor API usage (if using Anthropic)
- [ ] Update requirements.txt if security patches released
- [ ] Redeploy with `git push`
- [ ] Consider setting up alerts for build failures

---

## Quick Reference: Essential Commands

```bash
# Setup local environment
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Mac/Linux
pip install -r requirements.txt

# Test locally
streamlit run dashboard/streamlit_app.py

# Deploy to Hugging Face
git clone https://huggingface.co/spaces/USERNAME/SPACENAME
cd SPACENAME
cp -r /path/to/Used_Car_inspection_Agent/* .
git add .
git commit -m "Deploy VeriCheck"
git push

# Update after changes
git commit -am "Fix bug"
git push
```

---

## Support Resources

- **Hugging Face Docs**: https://huggingface.co/docs/hub/spaces
- **Streamlit Docs**: https://docs.streamlit.io/
- **VeriCheck GitHub**: https://github.com/deepthivj-aiml/Used_Car_inspection_Agent
- **Anthropic API Docs**: https://docs.anthropic.com/

---

## Success Criteria ✅

- [ ] App loads without errors
- [ ] Can search for vehicles
- [ ] Results display with scores
- [ ] No API key errors (demo mode works)
- [ ] Space is publicly accessible
- [ ] Others can visit your Space URL

**Once all items are checked: Deployment is complete! 🎉**
