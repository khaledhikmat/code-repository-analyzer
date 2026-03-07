"""Main FastAPI application."""
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

from app.config import settings
from app.api import repos, questions, reports

# Initialize FastAPI app
app = FastAPI(
    title="Code Repository Analyzer",
    description="Analyze code repositories using Claude Agent SDK",
    version="0.1.0"
)

# Mount static files
app.mount("/static", StaticFiles(directory=str(settings.STATIC_DIR)), name="static")

# Mount screenshots directory
app.mount("/screenshots", StaticFiles(directory=str(settings.SCREENSHOTS_DIR)), name="screenshots")

# Mount reports directory
app.mount("/reports", StaticFiles(directory=str(settings.REPORTS_DIR)), name="reports")

# Setup templates
templates = Jinja2Templates(directory=str(settings.TEMPLATES_DIR))

# Include routers
app.include_router(repos.router, prefix="/api/repos", tags=["Repositories"])
app.include_router(questions.router, prefix="/api/questions", tags=["Questions"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "anthropic_api_key_set": bool(settings.ANTHROPIC_API_KEY)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
