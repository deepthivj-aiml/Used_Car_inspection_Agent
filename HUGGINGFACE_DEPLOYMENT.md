# Deploy VeriCheck to Hugging Face Spaces (FREE)

## Quick Start (5 minutes)

### Step 1: Create a Hugging Face Account & Space
1. Go to [huggingface.co](https://huggingface.co) and sign up (free)
2. Click **"Create" → "New Space"**
3. Fill in:
   - **Space name**: `vericheck-used-cars` (or your choice)
   - **License**: Select any (Open RAIL recommended)
   - **Space SDK**: Select **"Streamlit"**
4. Click **"Create Space"**

### Step 2: Configure Secrets (API Keys)
In your Space settings:
1. Go to **Settings → Repository secrets**
2. Add these secrets:
   ```
   ANTHROPIC_API_KEY = "sk-ant-..." (from https://console.anthropic.com)
   GOOGLE_API_KEY = "" (optional, for Google Search)
   ```
3. For **demo mode** (no API keys needed): Skip this step, use environment defaults

### Step 3: Clone & Push Code
```bash
# Clone your Space (you get git URL from Space page)
git clone https://huggingface.co/spaces/YOUR-USERNAME/vericheck-used-cars
cd vericheck-used-cars

# Copy files from your local repo
cp -r ../Used_Car_inspection_Agent/* .

# Push to Hugging Face
git add .
git commit -m "Initial VeriCheck deployment"
git push
```

### Step 4: Wait for Build & Access
- Hugging Face auto-builds when you push
- Space is live at: `https://huggingface.co/spaces/YOUR-USERNAME/vericheck-used-cars`
- First build takes ~2-5 minutes
- Your Space restarts automatically if idle

---

## What Gets Deployed

✅ **Full VeriCheck Stack:**
- Streamlit dashboard (`dashboard/streamlit_app.py`)
- LangGraph orchestrator (`agents/graph_langgraph.py`)
- MCP tools (`mcp_server/tools/`)
- All scrapers + Vision/Battery/Price agents

✅ **Zero Cost:**
- Hugging Face Spaces free tier includes 50GB disk, 16GB RAM
- No credit card required
- Public app is FREE
- Private app: $15/month (optional)

✅ **Auto-Scaling:**
- Scales up when traffic arrives
- Scales down when idle
- No manual DevOps needed

---

## Feature Matrix: Deployment Modes

| Feature | Demo Mode | Full Mode |
|---------|-----------|-----------|
| Listings Search | Deterministic (seeded data) | Live market scraping |
| Vision Analysis | MD5-based scoring | Claude Vision API |
| Battery Estimation | Heuristic | ML model |
| Fair Value Pricing | Simple formula | XGBoost model |
| LangGraph Orchestration | ✅ Yes | ✅ Yes |
| API Keys Required | ❌ No | ✅ Anthropic |
| Cost | FREE | ~$0.10/search (Claude) |

---

## Files Required for Hugging Face

```
vericheck-used-cars/
├── app.py                          ← Main entry point
├── requirements.txt                ← Dependencies  
├── .streamlit/
│   └── config.toml                 ← Streamlit config
├── agents/                         ← All orchestrators
├── dashboard/
│   └── streamlit_app.py            ← UI code
├── mcp_server/
│   └── tools/                      ← MCP tools
├── data_pipeline/                  ← Scrapers
├── models/                         ← Pricing models
├── services/                       ← AI clients
├── .gitignore                      ← Excludes .env
└── README.md                       ← Usage guide
```

---

## Setup Instructions (Detailed)

### Option A: Via Hugging Face Web UI (Easiest)
1. Create Space (see Step 1 above)
2. Click **"Files" → "Add file" → "Upload files"**
3. Upload all project files
4. Add secrets in Settings
5. Commit & Streamlit auto-deploys

### Option B: Via Git Push (Recommended)
```bash
# 1. Create Space on huggingface.co

# 2. Clone Space repo
git clone https://huggingface.co/spaces/USERNAME/vericheck-used-cars
cd vericheck-used-cars

# 3. Copy your VeriCheck code
cp -r /path/to/Used_Car_inspection_Agent/* .

# 4. Update .gitignore to exclude secrets
echo ".env" >> .gitignore
echo ".streamlit/secrets.toml" >> .gitignore

# 5. Push to Hugging Face
git config user.email "you@example.com"
git config user.name "Your Name"
git add .
git commit -m "Deploy VeriCheck to Hugging Face Spaces"
git push

# Space auto-builds & deploys! ✅
```

### Option C: Via Hugging Face CLI
```bash
pip install huggingface-hub

# Login to Hugging Face
huggingface-cli login

# Create & Push Space
huggingface-cli repo create vericheck-used-cars --type space --space-sdk streamlit
git clone https://huggingface.co/spaces/YOUR-USERNAME/vericheck-used-cars
cd vericheck-used-cars
cp -r /path/to/Used_Car_inspection_Agent/* .
git add .
git commit -m "Initial deployment"
git push
```

---

## Troubleshooting

### "Build Failed"
**Solution**: Check logs in Space Settings → Build logs
- Usually: missing imports or wrong file paths
- Fix: Ensure `requirements.txt` has all packages
- Tip: Test locally first: `streamlit run dashboard/streamlit_app.py`

### "Streamlit is taking too long to load"
**Solution**: Hugging Face Spaces free tier scales down when idle
- First visit takes 30-60 seconds as it wakes up
- Subsequent visits are instant
- If you need fast load times, upgrade to paid tier

### "API Key errors in logs"
**Solution**: Add secrets via Space Settings → Repository secrets
- Never commit `.env` files
- Use Hugging Face Secrets for API keys
- Streamlit auto-loads `ANTHROPIC_API_KEY` etc.

### "Import errors for agents/graph_langgraph"
**Solution**: Ensure all agent files are uploaded
- Verify folder structure matches local repo
- Check `__init__.py` files exist in all package directories
- Rebuild Space: Settings → Factory Reset (or just push again)

---

## Accessing Your Deployed App

Once deployed, your Space is live at:
```
https://huggingface.co/spaces/YOUR-USERNAME/vericheck-used-cars
```

### Share with Others
- Public Space: Anyone can access via link
- Private Space: $15/month (invite-only)
- Embed in website: Get embed code from Space settings

### Monitor Performance
- View logs: Settings → Build logs & App logs
- Check usage: Settings → Hardware usage
- Monitor errors: Logs show Streamlit crash reports

---

## Advanced: Custom Domain

Upgrade to paid tier to use custom domain:
```
vericheck.yourdomain.com → Hugging Face Space
```
(Setup in Space settings → Hardware configuration)

---

## Cost Breakdown

| Component | Cost |
|-----------|------|
| Hugging Face Space (Free Tier) | $0 |
| Streamlit Runtime | $0 (included) |
| Anthropic API Calls (if enabled) | ~$0.10/search |
| Bandwidth | Unlimited |
| **Total Monthly** | **$0 - $5** (depending on usage) |

💡 **Tip**: Use demo mode (no API keys) for free unlimited searches with deterministic results!

---

## Next Steps After Deployment

1. **Share your Space**: Get the public link from Hugging Face
2. **Monitor logs**: Watch for errors or performance issues
3. **Iterate**: Push updates with `git push`
4. **Upgrade storage** (if needed): Settings → Hardware configuration
5. **Add collaborators**: Settings → Permissions

---

## Comparison: VeriCheck Deployment Options

| Platform | Cost | Setup Time | Auto-Scale | Public |
|----------|------|-----------|-----------|--------|
| **Hugging Face Spaces** | FREE | 5 min | ✅ Yes | ✅ Yes |
| AWS Lightsail | $3.50/mo | 15 min | ❌ Manual | ✅ Yes |
| Heroku | $50+/mo | 10 min | ✅ Yes | ✅ Yes |
| Render | FREE | 5 min | ✅ Yes | ✅ Yes |
| Cloud Run | $0-5/mo | 10 min | ✅ Yes | ✅ Yes |

**Recommendation: Hugging Face Spaces is FREE + easiest setup! 🚀**

---

## Support & Resources

- [Hugging Face Spaces Docs](https://huggingface.co/docs/hub/spaces)
- [Streamlit Deployment Guide](https://docs.streamlit.io/deploy)
- [VeriCheck GitHub](https://github.com/deepthivj-aiml/Used_Car_inspection_Agent)
- [Community Discord](https://discord.gg/huggingface)

Happy deploying! 🎉
