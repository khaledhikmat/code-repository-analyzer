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
# Edit .env and add: ANTHROPIC_API_KEY=your_key_here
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

## Architecture Highlights

- **Claude Agent SDK**: Handles all code exploration using grep, read, bash tools
- **Playwright + Pygments**: Generates professional code screenshots
- **FastAPI + HTMX**: Lightweight, fast web interface
- **Streaming SSE**: Real-time updates as agent works

## Cost Estimates

- Initial analysis: $0.10 - $0.50
- Per question: $0.02 - $0.10
- Screenshots: Free (local generation)

Set `MAX_BUDGET_USD=5.0` in .env to control costs.

## Troubleshooting

**API key issues:** Make sure `ANTHROPIC_API_KEY` is set in `.env`

**Playwright errors:** Run `playwright install chromium`

**Port in use:** Change port in `app/main.py` or use:
```bash
uvicorn app.main:app --port 8001
```

---

That's it! You're ready to analyze repositories with Claude Agent SDK.
