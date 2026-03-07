"""Report generation endpoints."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pathlib import Path

from app.services.agent_service import agent_service
from app.services.markdown_service import report_generator
from app.config import settings

router = APIRouter()


class GenerateReportRequest(BaseModel):
    """Request to generate a report."""
    session_id: str
    embed_images: bool = True


@router.post("/generate")
async def generate_report(request: GenerateReportRequest):
    """Generate a Markdown report for a session."""
    session = agent_service.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        # Build screenshots dictionary
        # For now, we'll need to track screenshots per Q&A
        # This is a simplified version - in production you'd track these properly
        screenshots_dict = {}

        # Generate the report
        report_path = report_generator.generate_session_report(
            session_id=request.session_id,
            repo_url=session.repo_url,
            qa_history=session.qa_history,
            screenshots_dict=screenshots_dict,
            embed_images=request.embed_images
        )

        return {
            "report_path": str(report_path),
            "filename": report_path.name,
            "size_bytes": report_path.stat().st_size
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download/{session_id}")
async def download_report(session_id: str):
    """Download the most recent report for a session."""
    # Find the most recent report file
    pattern = f"report_{session_id}_*.md"
    reports = list(settings.REPORTS_DIR.glob(pattern))

    if not reports:
        raise HTTPException(status_code=404, detail="No report found for this session")

    # Get the most recent one
    latest_report = max(reports, key=lambda p: p.stat().st_mtime)

    return FileResponse(
        path=str(latest_report),
        media_type="text/markdown",
        filename=latest_report.name
    )


@router.get("/download-by-name/{filename}")
async def download_report_by_name(filename: str):
    """Download a specific report by filename."""
    report_path = settings.REPORTS_DIR / filename

    if not report_path.exists():
        raise HTTPException(status_code=404, detail="Report not found")

    # Security check - ensure the file is actually in the reports directory
    if not str(report_path.resolve()).startswith(str(settings.REPORTS_DIR.resolve())):
        raise HTTPException(status_code=403, detail="Access denied")

    return FileResponse(
        path=str(report_path),
        media_type="text/markdown",
        filename=filename
    )


@router.get("/list")
async def list_reports():
    """List all available reports."""
    reports = []
    for report_path in settings.REPORTS_DIR.glob("report_*.md"):
        reports.append({
            "filename": report_path.name,
            "path": str(report_path),
            "size_bytes": report_path.stat().st_size,
            "created_at": report_path.stat().st_mtime
        })

    # Sort by creation time (newest first)
    reports.sort(key=lambda x: x['created_at'], reverse=True)

    return {"reports": reports}
