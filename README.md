# Code Repository Analyzer

A powerful web application that uses Claude Agent SDK to analyze code repositories. Users can ask questions about any GitHub or GitLab repository, generate syntax-highlighted code screenshots, and export comprehensive Markdown reports.

## Features

- 🔍 **Autonomous Code Analysis**: Uses Claude Agent SDK for intelligent repository exploration (no RAG required!)
- 💬 **Interactive Q&A**: Ask questions about any codebase and get detailed answers with code examples
- 📸 **Code Screenshots**: Automatically generate beautiful syntax-highlighted screenshots using Playwright + Pygments
- 📄 **Markdown Reports**: Export all Q&A sessions as self-contained Markdown reports with embedded screenshots
- 🚀 **Streaming Responses**: Real-time feedback as the agent analyzes your code

## Architecture

**Tech Stack:**
- **Backend**: FastAPI (async Python web framework)
- **AI**: Claude Agent SDK (autonomous code analysis with built-in tools)
- **Screenshots**: Playwright + Pygments (browser automation + syntax highlighting)
- **Frontend**: HTMX + Jinja2 (lightweight, server-side rendering)

**Why No RAG?**
According to Anthropic's research, agentic search (letting Claude explore code autonomously using grep, read, and bash tools) outperforms traditional RAG approaches for programming tasks. The Agent SDK handles all code exploration automatically.

## Prerequisites

- Python 3.11+
- Anthropic API key ([get one here](https://console.anthropic.com/))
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
# Edit .env and add your ANTHROPIC_API_KEY
```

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
- `POST /api/repos/analyze` - Analyze repository (streaming)

### Questions
- `POST /api/questions/ask` - Ask question (streaming)
- `GET /api/questions/history/{session_id}` - Get Q&A history

### Reports
- `POST /api/reports/generate` - Generate Markdown report
- `GET /api/reports/download/{session_id}` - Download report
- `GET /api/reports/list` - List all reports

## Configuration

Edit `.env` to customize settings:

```env
# Anthropic API Configuration
ANTHROPIC_API_KEY=your_api_key_here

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
│   ├── main.py                    # FastAPI application
│   ├── config.py                  # Configuration management
│   ├── api/
│   │   ├── repos.py               # Repository endpoints
│   │   ├── questions.py           # Q&A endpoints
│   │   └── reports.py             # Report generation
│   ├── services/
│   │   ├── agent_service.py       # Claude Agent SDK wrapper
│   │   ├── screenshot_service.py  # Playwright screenshots
│   │   └── markdown_service.py    # Report generation
│   ├── templates/
│   │   └── index.html             # HTMX frontend
│   └── static/
│       └── styles.css             # Styling
├── workspaces/                     # Cloned repositories
├── screenshots/                    # Generated screenshots
├── reports/                        # Generated reports
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## How It Works

### Claude Agent SDK

The application uses the Claude Agent SDK, which provides:

1. **Autonomous Tool Usage**: Claude can use built-in tools like:
   - `Bash`: Execute git commands and shell operations
   - `Read`: Read file contents
   - `Grep`: Search through code
   - `Glob`: Pattern-based file matching

2. **Agentic Search**: Instead of pre-indexing (RAG), the agent explores code on-demand:
   - Uses grep to find relevant files
   - Reads files strategically
   - Follows imports and references
   - Makes intelligent decisions about what to explore

3. **Context Management**: Automatic compaction and summarization to prevent context overflow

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

The Claude Agent SDK can consume significant tokens. To manage costs:

- Set `MAX_BUDGET_USD` in `.env` to limit spending per session
- Use `MAX_TURNS` to prevent runaway agent loops
- Enable prompt caching (automatic with Agent SDK)
- Monitor the Anthropic console for usage

Typical costs:
- Initial repository analysis: $0.10 - $0.50
- Per question: $0.02 - $0.10
- Screenshot generation: No API costs (local Playwright)

## Troubleshooting

### "Claude Agent SDK not found"
```bash
pip install claude-agent-sdk
```

### "Playwright browsers not installed"
```bash
playwright install chromium
```

### "API key not set"
Make sure `ANTHROPIC_API_KEY` is set in `.env` or environment variables.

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

## Future Enhancements

- [ ] Support for private repositories (SSH keys/tokens)
- [ ] Multi-repository comparison
- [ ] Export to PDF format
- [ ] Real-time collaboration (multiple users per session)
- [ ] Custom compliance rule definitions
- [ ] Integration with CI/CD pipelines
- [ ] Saved analysis templates

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request with tests

## License

MIT License - see LICENSE file for details

## Acknowledgments

- Built with [Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk)
- Inspired by Anthropic's research on agentic search vs RAG for code analysis
- Uses [Playwright](https://playwright.dev/) for browser automation
- Syntax highlighting by [Pygments](https://pygments.org/)

## Support

For issues and questions:
- GitHub Issues: [Create an issue](https://github.com/your-repo/issues)
- Anthropic Docs: [Agent SDK Documentation](https://docs.anthropic.com/)

---

Built with ❤️ using Claude Agent SDK
