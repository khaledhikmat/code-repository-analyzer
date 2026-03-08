# Quick Start Guide

## Installation (5 minutes)

1. **Set up Python environment:**
```bash
python3 -m venv .venv
source .venv/bin/activate  # Windows: venv\Scripts\activate
pip3 install -r requirements.txt
playwright install chromium
```

2. **Configure API key:**
```bash
cp .env.example .env
# Edit .env and add one of:
# For Claude: ANTHROPIC_API_KEY=your_key_here
# For Gemini: GEMINI_API_KEY=your_key_here
# Or both (see AI Provider Selection below)
```

3. **Run the app:**
```bash
python3 run.py
# Or using uvicorn directly:
uvicorn app.main:app --reload
```

4. **Open browser:**
```
http://localhost:8000
```

## Usage Flow

1. **Enter Repository URL** → Creates analysis session
2. **Analyze** → Agent clones and explores the repo
3. **Ask Questions** → Get answers with code screenshots
4. **Generate Report** → Download Markdown with all Q&A

## Example Questions to Try

- "Where is user authentication handled?"
- "Are there any SQL injection vulnerabilities?"
- "What testing framework is used?"
- "How does the API routing work?"
- "Show me the database schema"

## Key Features

✅ No RAG setup required - Agent SDK explores autonomously
✅ Real-time streaming responses
✅ Beautiful code screenshots with syntax highlighting
✅ Self-contained Markdown reports
✅ Session-based conversation history

## AI Provider Selection

**Choose your AI provider:**

### Option 1: Claude Agent SDK (Default)
```bash
# In .env:
ANTHROPIC_API_KEY=your_key_here
```
- Built-in code analysis tools
- Highest quality responses
- Cost: $3/M input tokens (Sonnet), $1/M (Haiku)

### Option 2: Google Gemini API
```bash
# In .env:
GEMINI_API_KEY=your_key_here
MODEL_PROVIDER=gemini
GEMINI_MODEL=gemini-2.5-flash  # or gemini-2.5-pro
```
- Custom tool implementation
- **FREE tier available** (gemini-2.5-flash)
- 40-60% cheaper than Claude
- Cost: $0/M (free tier) or $1.25/M (Pro)

### Option 3: Both (Switch Providers)
```bash
# In .env:
ANTHROPIC_API_KEY=your_claude_key
GEMINI_API_KEY=your_gemini_key
MODEL_PROVIDER=gemini  # or "claude" to switch
```

The app will display which provider is active in the UI.

## Architecture Highlights

- **Multi-AI Support**: Claude Agent SDK or Google Gemini API
- **Playwright + Pygments**: Generates professional code screenshots
- **FastAPI + HTMX**: Lightweight, fast web interface
- **Provider Auto-Detection**: Automatically selects AI based on configured keys

## Cost Estimates

**Claude:**
- Initial analysis: $0.10 - $0.50
- Per question: $0.02 - $0.10
- Screenshots: Free (local generation)

**Gemini 2.5 Flash:**
- **FREE** tier available for development and testing
- No cost for initial analysis or questions (within free limits)
- Screenshots: Free (local generation)

**Gemini 2.5 Pro:**
- Initial analysis: ~$0.05 - $0.25 (40-60% cheaper than Claude)
- Per question: ~$0.01 - $0.05

Set `MAX_BUDGET_USD=5.0` in .env to control costs.

## Troubleshooting

**API key issues:** Make sure either `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` is set in `.env`

**"No AI provider API key configured":** Add at least one API key to `.env`

**Gemini import errors:** Run `pip install google-genai`

**Playwright errors:** Run `playwright install chromium`

**Port in use:** Change port in `app/main.py` or use:
```bash
uvicorn app.main:app --port 8001
```

---

That's it! You're ready to analyze repositories with Claude or Gemini!
