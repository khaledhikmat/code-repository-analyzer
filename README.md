# Code Repository Analyzer

A powerful web application that uses Claude Agent SDK to analyze code repositories. Users can ask questions about any GitHub or GitLab repository, generate syntax-highlighted code screenshots, and export comprehensive Markdown reports.

## Features

- 🤖 **Multi-AI Provider Support**: Choose between Claude Agent SDK or Google Gemini API
- 🔍 **Autonomous Code Analysis**: Intelligent repository exploration with custom tools (no RAG required!)
- 💬 **Interactive Q&A**: Ask questions about any codebase and get detailed answers with code examples
- 📸 **Code Screenshots**: Automatically generate beautiful syntax-highlighted screenshots using Playwright + Pygments
- 📄 **Markdown Reports**: Export all Q&A sessions as self-contained Markdown reports with embedded screenshots
- 💰 **Cost Optimization**: Free tier with Gemini 2.5 Flash or pay-as-you-go with Claude/Gemini Pro
- 🔄 **Provider Auto-Detection**: Automatically selects AI provider based on configured API keys

## Architecture

**Tech Stack:**
- **Backend**: FastAPI (async Python web framework)
- **AI Providers**:
  - Claude Agent SDK (built-in code analysis tools)
  - Google Gemini API (custom tool implementation)
- **Screenshots**: Playwright + Pygments (browser automation + syntax highlighting)
- **Frontend**: HTMX + Jinja2 (lightweight, server-side rendering)

**Why No RAG?**
According to Anthropic's research, agentic search (letting AI explore code autonomously using grep, read, and bash tools) outperforms traditional RAG approaches for programming tasks. Both Claude Agent SDK and our custom Gemini implementation use this agentic approach.

## Prerequisites

- Python 3.11+
- **One of the following AI provider API keys:**
  - Anthropic API key ([get one here](https://console.anthropic.com/)) - for Claude
  - Google AI API key ([get one here](https://aistudio.google.com/apikey)) - for Gemini (has FREE tier!)
  - Or both (for provider switching)
- Docker (optional, for containerized deployment)

## Quick Start

### Local Development

1. **Clone the repository:**
```bash
git clone <your-repo-url>
cd compliance
```

2. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Install Playwright browsers:**
```bash
playwright install chromium
```

5. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env and add one of:
# ANTHROPIC_API_KEY=your_claude_key  (for Claude)
# GEMINI_API_KEY=your_gemini_key     (for Gemini - FREE tier available!)
# Or both for provider switching
```

**AI Provider Selection:**
- **Claude only**: Set `ANTHROPIC_API_KEY`
- **Gemini only**: Set `GEMINI_API_KEY` and `MODEL_PROVIDER=gemini`
- **Both providers**: Set both keys, use `MODEL_PROVIDER=claude` or `MODEL_PROVIDER=gemini` to choose
- **Auto-detect**: If both keys present and `MODEL_PROVIDER` not set, defaults to Claude

See `.env.example` for all configuration options.

6. **Run the application:**
```bash
python3 run.py
# Or with uvicorn:
uvicorn app.main:app --reload
```

7. **Open your browser:**
```
http://localhost:8000
```

### Docker Deployment

1. **Set environment variable:**
```bash
export ANTHROPIC_API_KEY=your_api_key_here
```

2. **Build and run:**
```bash
docker-compose up -d
```

3. **Access the application:**
```
http://localhost:8000
```

## Usage Guide

### Step 1: Create Analysis Session

1. Enter a GitHub or GitLab repository URL
2. Click "Create Analysis Session"
3. A unique session ID will be created for your analysis

### Step 2: Analyze Repository

1. Click "Start Repository Analysis"
2. The Claude Agent will autonomously:
   - Clone the repository
   - Explore the directory structure
   - Identify programming languages and frameworks
   - Provide an initial overview

### Step 3: Ask Questions

Ask questions about the codebase such as:
- "Where is user authentication handled?"
- "Are there any security vulnerabilities?"
- "How does the database connection work?"
- "What testing framework is used?"

The agent will:
- Search through the code using grep and file operations
- Read relevant files
- Extract and display code snippets
- Generate syntax-highlighted screenshots (if enabled)

### Step 4: Generate Report

1. Click "Generate Report"
2. Choose whether to embed screenshots (self-contained but larger file)
3. Download your Markdown report with all Q&A pairs and screenshots

## API Endpoints

### Repository Management
- `POST /api/repos/sessions` - Create new analysis session
- `GET /api/repos/sessions/{session_id}` - Get session info
- `GET /api/repos/provider-info` - Get active AI provider information
- `POST /api/repos/analyze` - Analyze repository

### Questions
- `POST /api/questions/ask` - Ask question (returns provider and model info)
- `GET /api/questions/history/{session_id}` - Get Q&A history

### Reports
- `POST /api/reports/generate` - Generate Markdown report
- `GET /api/reports/download/{session_id}` - Download report
- `GET /api/reports/list` - List all reports

## Configuration

Edit `.env` to customize settings:

```env
# AI Provider Configuration
# Provide one or both API keys
ANTHROPIC_API_KEY=your_claude_key
GEMINI_API_KEY=your_gemini_key

# Optional: Force specific provider (auto-detected if not set)
MODEL_PROVIDER=gemini  # or "claude"

# Gemini Model Selection (default: gemini-2.5-flash)
GEMINI_MODEL=gemini-2.5-flash  # FREE tier available!
# GEMINI_MODEL=gemini-2.5-pro  # Higher quality, $1.25/M input

# Agent Settings
MAX_BUDGET_USD=5.0          # Cost limit per session
MAX_TURNS=30                # Max agent iterations
MAX_CONTENT_TOKENS=100000   # Context window limit

# Directory Configuration
WORKSPACE_DIR=/tmp/workspaces
SCREENSHOTS_DIR=/tmp/screenshots
```

## Project Structure

```
compliance/
├── app/
│   ├── main.py                       # FastAPI application
│   ├── config.py                     # Configuration management
│   ├── api/
│   │   ├── repos.py                  # Repository endpoints
│   │   ├── questions.py              # Q&A endpoints
│   │   └── reports.py                # Report generation
│   ├── services/
│   │   ├── agent_service.py          # Claude Agent SDK wrapper
│   │   ├── gemini_agent_service.py   # Gemini API wrapper
│   │   ├── agent_factory.py          # AI provider factory
│   │   ├── screenshot_service.py     # Playwright screenshots
│   │   ├── markdown_service.py       # Report generation
│   │   └── tools/                    # Custom tools for Gemini
│   │       ├── grep_tool.py          # Regex search
│   │       ├── read_tool.py          # File reading
│   │       ├── bash_tool.py          # Command execution
│   │       └── glob_tool.py          # Pattern matching
│   ├── templates/
│   │   └── index.html                # HTMX frontend
│   └── static/
│       └── styles.css                # Styling
├── workspaces/                        # Cloned repositories
├── screenshots/                       # Generated screenshots
├── reports/                           # Generated reports
├── requirements.txt
├── .env.example                       # Environment template
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## How It Works

### AI Provider Architecture

The application supports two AI providers with a unified interface:

#### Claude Agent SDK
1. **Built-in Tools**: Claude has native tools:
   - `Bash`: Execute git commands and shell operations
   - `Read`: Read file contents
   - `Grep`: Search through code
   - `Glob`: Pattern-based file matching

2. **Agentic Search**: Explores code on-demand without RAG:
   - Uses grep to find relevant files
   - Reads files strategically
   - Follows imports and references
   - Makes intelligent decisions about what to explore

3. **Context Management**: Automatic compaction and summarization

#### Google Gemini API
1. **Custom Tools**: Implements equivalent functionality:
   - `grep_search`: Regex-based code search
   - `read_file`: File reading with encoding support
   - `run_bash`: Safe command execution
   - `glob_search`: Pattern-based file discovery

2. **Automatic Function Calling**: Gemini natively calls Python functions
   - Simpler than Claude's async generators
   - Direct tool execution
   - Workspace-scoped security

3. **Cost Advantage**: FREE tier + lower paid pricing
   - Gemini 2.5 Flash: Free tier available
   - Gemini 2.5 Pro: 40-60% cheaper than Claude

#### Provider Factory
The `agent_factory.py` module:
- Auto-detects provider from API keys
- Returns appropriate service implementation
- Transparent to endpoints (same interface)

### Screenshot Generation

1. **Extract Code**: Agent provides code snippets in markdown format
2. **Syntax Highlight**: Pygments generates HTML with proper syntax coloring
3. **Render**: Playwright browser renders the styled HTML
4. **Capture**: Screenshot saved as PNG with retina quality

### Report Generation

1. **Collect Q&A**: All questions, answers, and code blocks stored in session
2. **Generate Screenshots**: Create images for all code snippets
3. **Build Markdown**: Assemble report with embedded or linked images
4. **Export**: Save as `.md` file ready for sharing

## Cost Management

AI providers can consume significant tokens. To manage costs:

- Set `MAX_BUDGET_USD` in `.env` to limit spending per session
- Use `MAX_TURNS` to prevent runaway agent loops
- Choose provider based on budget needs
- Monitor provider consoles for usage

### Cost Comparison

| Provider | Model | Input Cost | Free Tier | Typical Analysis Cost |
|----------|-------|------------|-----------|----------------------|
| **Claude** | Sonnet 4.6 | $3/M tokens | ❌ No | $0.10 - $0.50 |
| **Claude** | Haiku 4.5 | $1/M tokens | ❌ No | $0.03 - $0.15 |
| **Gemini** | 2.5 Flash | $0/M tokens | ✅ **Yes** | **$0.00** (free tier) |
| **Gemini** | 2.5 Pro | $1.25/M tokens | Limited | $0.05 - $0.25 |

**Recommendation:**
- **Development/Testing**: Use Gemini 2.5 Flash (FREE)
- **Production (quality priority)**: Use Claude Sonnet
- **Production (cost priority)**: Use Gemini 2.5 Pro (40-60% cheaper)

## Troubleshooting

### "No AI provider API key configured"
Make sure at least one API key is set in `.env`:
```bash
# For Claude:
ANTHROPIC_API_KEY=your_key_here

# Or for Gemini:
GEMINI_API_KEY=your_key_here
MODEL_PROVIDER=gemini
```

### "Claude Agent SDK not found"
```bash
pip install claude-agent-sdk
```

### "Google Gemini not found"
```bash
pip install google-genai
```

### "Playwright browsers not installed"
```bash
playwright install chromium
```

### "API key not set"
Make sure either `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` is set in `.env` or environment variables.

### Large repositories timeout
Increase `MAX_TURNS` or use more specific questions to guide the agent.

### Screenshots not generating
Ensure Playwright chromium browser is installed:
```bash
playwright install --with-deps chromium
```

## Security Considerations

- **Sandbox Execution**: Agent SDK runs in isolated workspace directories
- **Tool Restrictions**: Only specific tools are allowed (Bash, Read, Grep, Glob, Write)
- **Repository Isolation**: Each session gets its own workspace directory
- **Environment Variables**: Never commit API keys to version control

## Recent Enhancements

- [x] **Multi-AI Provider Support**: Claude and Gemini API integration
- [x] **Cost Optimization**: FREE tier with Gemini 2.5 Flash
- [x] **Provider Auto-Detection**: Automatic selection based on API keys
- [x] **Custom Tool Implementation**: Full tool parity for Gemini

## Future Enhancements

- [ ] Support for private repositories (SSH keys/tokens)
- [ ] Multi-repository comparison
- [ ] Export to PDF format
- [ ] User authentication and persistent sessions (in progress - see implementation-plan.md)
- [ ] Real-time collaboration (multiple users per session)
- [ ] Custom compliance rule definitions
- [ ] Integration with CI/CD pipelines
- [ ] Saved analysis templates
- [ ] Additional AI providers (OpenAI, Azure OpenAI, etc.)

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request with tests

## License

MIT License - see LICENSE file for details

## Acknowledgments

- Built with [Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk) and [Google Gemini API](https://ai.google.dev/)
- Inspired by Anthropic's research on agentic search vs RAG for code analysis
- Uses [Playwright](https://playwright.dev/) for browser automation
- Syntax highlighting by [Pygments](https://pygments.org/)
- Multi-provider architecture enables cost optimization and flexibility

## Support

For issues and questions:
- GitHub Issues: [Create an issue](https://github.com/your-repo/issues)
- Anthropic Docs: [Agent SDK Documentation](https://docs.anthropic.com/)

---

Built with ❤️ using Claude Agent SDK and Google Gemini API
