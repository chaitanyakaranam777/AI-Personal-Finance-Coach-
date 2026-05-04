# 🚀 FinCoach AI — Setup Guide

## Quick Start (Windows)

### Step 1: Start the servers
Double-click `start.bat` OR run these 2 commands in separate terminals:

**Terminal 1 — Backend:**
```
cd fincoach/backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```
cd fincoach/frontend
npm install
npm run dev
```

### Step 2: Add your Anthropic API Key
Edit `backend/.env`:
```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```
Get your key at: https://console.anthropic.com/

### Step 3: Seed Database with Dataset
Run this command to load the financial dataset:
```
cd fincoach/backend
python seed_data.py your@email.com yourpassword
```

### Step 4: Open the App
Go to: **http://localhost:5173**

Login with **any email and password** — it auto-creates your account!

---

## Features
- ✅ Login with ANY email/password (auto-registers)
- ✅ Beautiful dark dashboard with 6 KPI cards
- ✅ Live charts (Cash Flow, Savings Trend, Category Donut)  
- ✅ AI Chat powered by Claude (needs API key)
- ✅ Records table with pagination
- ✅ Analytics, Budget Planner, Insights pages
- ✅ Financial health alerts

## URLs
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
