# HalluciCheck v3.0 — AI Hallucination Detector (FREE)

Powered by **Groq + Llama 3.3 70B** — completely free, no credit card needed.

## Quick Start (Windows)

1. Double-click **`setup.bat`** — installs all dependencies
2. Double-click **`run_app.bat`** — starts the app at http://localhost:8501
3. Get a free API key from **https://console.groq.com** and paste it in the app

## Manual Setup

```bash
pip install streamlit requests pymupdf
python -m streamlit run app.py
```

## Getting Your Free Groq API Key

1. Go to https://console.groq.com
2. Sign up with Google or email (completely free)
3. Click "API Keys" → "Create API Key"
4. Copy the key (starts with `gsk_...`)
5. Paste it into the app

Free tier limits: 14,400 requests/day · 6,000 tokens/minute — more than enough for personal use.

## Features

- 📝 Paste Text — analyze any AI-generated text
- 🌐 Web URL — fetch and analyze any webpage  
- 📄 Upload File — TXT, MD, CSV, PDF support
- Claim-by-claim verdicts: Supported / Contradicted / Unverifiable
- Confidence scores and Trust Score (0–100)

## Dependencies

| Package | Purpose |
|---|---|
| streamlit | Web UI |
| requests | URL fetching + Groq API calls |
| pymupdf | PDF text extraction (optional) |
