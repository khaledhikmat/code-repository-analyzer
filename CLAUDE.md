# Claude Session Context

**Last Updated:** March 7, 2026
**Project:** Code Repository Analyzer
**Status:** Production-ready (MVP), planning new features

---

## Project Overview

A web application that analyzes GitHub/GitLab repositories using Claude Agent SDK. Users can ask questions about code, get AI-powered answers, and generate reports with syntax-highlighted code screenshots.

### What Makes This Special
- **No RAG needed**: Uses Claude Agent SDK's autonomous search (grep, bash, read tools) which outperforms traditional RAG for code analysis
- **Beautiful screenshots**: Playwright + Pygments for high-quality syntax-highlighted code images
- **Fast & lightweight**: HTMX frontend, FastAPI backend, no heavy JavaScript frameworks

---

## Technology Stack

### Backend
- **Framework**: FastAPI 0.115.0 (async Python)
- **AI**: Claude Agent SDK 0.1.0 (Anthropic)
- **Screenshots**: Playwright 1.48.0 + Pygments 2.18.0
- **Server**: Uvicorn with hot reload

### Frontend
- **UI**: HTMX 1.9.10 + Jinja2 templates
- **Style**: Custom CSS (clean, professional)
- **No build step**: Server-side rendering only

### Current Limitations
- **Storage**: In-memory sessions (lost on restart)
- **Auth**: None (single-user)
- **Reports**: Markdown only (no PDF yet)
- **Database**: None

---

## How It Works

### Workflow
1. User enters GitHub/GitLab repo URL
2. App creates session and clones repo to `/tmp/workspaces/{session_id}/`
3. User can optionally analyze repo (or skip to questions)
4. User asks questions about the code
5. Claude Agent SDK autonomously searches codebase and answers
6. Optional: Generate code screenshots (Playwright renders Pygments HTML to PNG)
7. User generates Markdown report with embedded base64 screenshots

### Key Design Decisions

#### Why `/tmp/workspaces`?
- Avoids triggering Uvicorn's file watcher (which would reload server and lose sessions)
- Automatic cleanup on system restart
- Fast SSD performance

#### Why simplified repo analysis?
- Original approach used Claude Agent SDK for cloning → too slow (30-60 seconds)
- New approach: Direct `git clone` subprocess → fast (2-10 seconds)
- Only uses agent for actual analysis questions

#### Why async context workaround?
- Claude Agent SDK's async generators conflict with FastAPI's streaming
- Solution: `asyncio.to_thread()` with isolated event loop
- Changed from streaming to returning `List[dict]`

---

## File Structure

```
compliance/
├── run.py                          # Entry point (uvicorn runner)
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment template
├── app/
│   ├── main.py                     # FastAPI app setup
│   ├── config.py                   # Settings (API keys, paths)
│   ├── api/
│   │   ├── repos.py                # Session management endpoints
│   │   ├── questions.py            # Q&A endpoints
│   │   └── reports.py              # Report generation endpoints
│   ├── services/
│   │   ├── agent_service.py        # Claude SDK wrapper (in-memory sessions)
│   │   ├── screenshot_service.py   # Playwright + Pygments screenshots
│   │   └── markdown_service.py     # Markdown report generation
│   ├── templates/
│   │   └── index.html              # HTMX frontend (single page)
│   └── static/
│       └── styles.css              # UI styling
├── workspaces/                     # [Deprecated] Now in /tmp/workspaces
├── screenshots/                    # [Deprecated] Now in /tmp/screenshots
└── reports/                        # Generated markdown reports
```

---

## Critical Code Patterns

### 1. Agent Service with Async Isolation

**Location:** `app/services/agent_service.py`

**Problem:** Claude SDK async generators + FastAPI = async context errors

**Solution:**
```python
def _run_query_sync(self, prompt: str, options: ClaudeAgentOptions) -> List[dict]:
    """Run in isolated event loop to avoid context errors."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        async def collect_messages():
            messages = []
            async for message in query(prompt=prompt, options=options):
                messages.append(message)
            return messages
        return loop.run_until_complete(collect_messages())
    finally:
        loop.close()

async def ask_question(self, session_id: str, question: str) -> List[dict]:
    """Async wrapper using thread isolation."""
    return await asyncio.to_thread(
        self._run_query_sync,
        prompt,
        options
    )
```

**Why:** Prevents `RuntimeError: Attempted to exit cancel scope in a different task`

### 2. Fast Repo Cloning

**Location:** `app/services/agent_service.py:_clone_repo_simple()`

**Problem:** Agent-based cloning took 30-60 seconds

**Solution:**
```python
def _clone_repo_simple(self, repo_url: str, workspace_path: Path) -> str:
    """Direct git clone - much faster than agent."""
    result = subprocess.run(
        ['git', 'clone', repo_url, str(workspace_path / 'repo')],
        capture_output=True,
        text=True,
        timeout=120
    )
    if result.returncode != 0:
        raise RuntimeError(f"Git clone failed: {result.stderr}")
    return "Repository cloned successfully"
```

**Why:** 2-10 seconds vs 30-60 seconds, simpler, more reliable

### 3. Message Object Parsing

**Location:** `app/api/questions.py`

**Problem:** Claude SDK returns message objects, not dicts

**Solution:**
```python
for message in messages:
    if hasattr(message, 'content'):
        content = message.content
        if isinstance(content, list):
            for block in content:
                if hasattr(block, 'text'):
                    full_response += str(block.text)
                elif hasattr(block, 'content'):
                    full_response += str(block.content)
```

**Why:** Handles both `SystemMessage` objects and dict formats

### 4. Screenshot Generation

**Location:** `app/services/screenshot_service.py`

**Flow:**
1. Extract code from agent response
2. Detect language (file extension or content analysis)
3. Generate HTML with Pygments syntax highlighting
4. Render HTML to PNG using Playwright
5. Return path to screenshot

**Key Settings:**
```python
viewport={'width': 1200, 'height': 800}
device_scale_factor=2  # Retina quality
theme='monokai'  # Dark theme for code
```

### 5. Frontend Session Management

**Location:** `app/templates/index.html`

**State Management:**
```javascript
let currentSessionId = null;  // Track active session
let qaCount = 0;              // Track Q&A items

// Session flow:
// 1. Create session → store currentSessionId
// 2. Show analysis section
// 3. Show questions section
// 4. Show report section
```

**Debugging:** Extensive `console.log()` statements for tracking session state

---

## Known Issues & Solutions

### Issue 1: Session Lost After Server Reload
**Cause:** In-memory storage + file changes trigger reload
**Solution:** Use `/tmp/workspaces` (not in project dir)
**Status:** ✅ Resolved

### Issue 2: Claude SDK Async Errors
**Cause:** Async generator context conflicts with FastAPI
**Solution:** `asyncio.to_thread()` with isolated event loop
**Status:** ✅ Resolved

### Issue 3: Slow Initial Analysis
**Cause:** Agent SDK cloning repos was slow
**Solution:** Direct `git clone` subprocess
**Status:** ✅ Resolved

### Issue 4: Screenshots Not Displayed
**Cause:** Full path vs filename in URL
**Solution:** `filename = screenshotPath.split('/').pop()`
**Status:** ✅ Resolved

### Issue 5: Message Parsing Errors
**Cause:** Expected dicts, got SystemMessage objects
**Solution:** Use `hasattr()` checks, handle both formats
**Status:** ✅ Resolved

---

## Environment Configuration

### Required Settings
```env
ANTHROPIC_API_KEY=your_key_here
MAX_BUDGET_USD=5.0
MAX_TURNS=30
WORKSPACE_DIR=/tmp/workspaces      # Critical for avoiding reloads!
SCREENSHOTS_DIR=/tmp/screenshots
```

### Optional Settings
```env
DEBUG=true
HOST=0.0.0.0
PORT=8000
```

---

## API Endpoints

### Session Management
```
POST /api/repos/sessions
- Body: {repo_url: string}
- Returns: {session_id: string}

POST /api/repos/analyze
- Body: {session_id: string}
- Returns: {summary: string}
```

### Questions
```
POST /api/questions/ask
- Body: {session_id, question, generate_screenshots}
- Returns: {answer, code_blocks, screenshots}
```

### Reports
```
POST /api/reports/generate
- Body: {session_id, embed_images}
- Returns: {filename, size_bytes, path}

GET /api/reports/download/{session_id}
- Returns: Markdown file download

GET /api/reports/list
- Returns: {reports: [...]}

GET /api/reports/download-by-name/{filename}
- Returns: Report file download
```

---

## What's Working Great

✅ Claude Agent SDK integration (autonomous code search)
✅ Fast repo cloning (2-10 seconds)
✅ Beautiful code screenshots (Playwright + Pygments)
✅ Clean HTMX frontend (no complex JavaScript)
✅ Markdown reports with embedded images
✅ Server stability (no more auto-reload issues)

---

## What's Next (Planned Features)

See `implementation-plan.md` for detailed planning.

### Phase 1: PDF Export (2-3 days)
- Add WeasyPrint for PDF generation
- Match current UI theme in PDFs
- Professional headers/footers with page numbers
- Preserve screenshot quality

### Phase 2: User Auth & Persistence (9-10 days)
- SQLite database (migrate to PostgreSQL later)
- JWT authentication with bcrypt passwords
- Demo mode (anonymous users, ephemeral sessions)
- Auth mode (registered users, persistent sessions)
- User isolation (users only see own sessions)
- Session history survives server restarts

---

## How to Continue Development

### Starting a New Session
1. Read this file (CLAUDE.md) for context
2. Read `implementation-plan.md` for next steps
3. Check `.env` file for current configuration
4. Review recent git commits for latest changes

### Before Making Changes
1. Understand the async isolation pattern (critical!)
2. Test with `/tmp/workspaces` path (avoid reloads)
3. Remember: Claude SDK returns objects, not dicts
4. Always parse message content with `hasattr()` checks

### Testing Workflow
```bash
# Start server
python run.py

# In browser
http://localhost:8000

# Check logs for:
- [DEBUG] Session created: <uuid>
- [SUCCESS] messages
- No [ERROR] or WARNING messages about reloads
```

### Common Gotchas
1. **Don't change workspace paths** - `/tmp/workspaces` prevents reloads
2. **Don't use agent for cloning** - Use direct `git clone` subprocess
3. **Don't expect dict messages** - Always check `hasattr(message, 'content')`
4. **Don't forget auth headers** - When adding auth, update all API calls

---

## User Feedback History

### Positive
- "Analysis works great after we fixed the cloning speed"
- "Screenshots look professional"
- "Love the simple HTMX interface"

### Requests
- PDF export (planned - Phase 1)
- User accounts (planned - Phase 2)
- Persistent sessions (planned - Phase 2)
- Multi-user support (planned - Phase 2)

---

## Implementation Philosophy

### Keep It Simple
- Prefer existing tools over custom solutions
- Use FastAPI/SQLAlchemy conventions
- Avoid overengineering

### Performance First
- Optimize clone time (subprocess > agent)
- Use async where beneficial
- Lazy-load reports

### Security Conscious
- Never commit secrets
- Validate user inputs
- Implement proper session isolation
- Use bcrypt for passwords (when auth added)

---

## Quick Reference Commands

```bash
# Install dependencies
pip install -r requirements.txt
playwright install

# Run application
python run.py

# Future: Database migrations (when Phase 2 implemented)
alembic revision --autogenerate -m "Description"
alembic upgrade head

# Future: Create secret key (when Phase 2 implemented)
openssl rand -hex 32
```

---

## When User Asks About...

### "Can we add X feature?"
1. Check if it requires database (→ wait for Phase 2)
2. Check if it conflicts with async patterns
3. Consider impact on session storage
4. Propose plan before implementing

### "Why is X slow?"
1. Check if using agent when subprocess would work
2. Check if using streaming vs batch responses
3. Check Claude SDK budget/turn limits
4. Profile with timing logs

### "Something broke after restart"
1. Check if workspaces in `/tmp/` (should be)
2. Check if sessions were expected to persist (they don't yet)
3. Verify `.env` settings unchanged
4. Check for file watcher reload warnings

---

## Remember

- **This is a planning session** - implementation-plan.md has the roadmap
- **PDF first, then auth** - staged rollout reduces risk
- **Demo mode is important** - let users try before registering
- **SQLite → PostgreSQL** - start simple, scale when needed
- **User chose**: SQLite, demo mode, PDF first, match UI theme

**Ready to implement when user confirms!** 🚀