"""Report generation endpoints."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pathlib import Path
from datetime import datetime

from app.services.agent_service import agent_service
from app.services.markdown_service import report_generator, MarkdownReport
from app.services.pdf_service import pdf_service
from app.config import settings

router = APIRouter()


class GenerateReportRequest(BaseModel):
    """Request to generate a report."""
    session_id: str
    embed_images: bool = True
    format: str = "markdown"  # "markdown", "pdf", or "both"


@router.post("/generate")
async def generate_report(request: GenerateReportRequest):
    """Generate a report for a session in the specified format(s)."""
    session = agent_service.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        # Build screenshots dictionary
        screenshots_dict = {}

        result = {}

        # Generate Markdown (needed for both markdown and PDF)
        if request.format in ["markdown", "both"]:
            markdown_path = report_generator.generate_session_report(
                session_id=request.session_id,
                repo_url=session.repo_url,
                qa_history=session.qa_history,
                screenshots_dict=screenshots_dict,
                embed_images=request.embed_images
            )

            result["markdown"] = {
                "path": str(markdown_path),
                "filename": markdown_path.name,
                "size_bytes": markdown_path.stat().st_size
            }

        # Generate PDF
        if request.format in ["pdf", "both"]:
            # Create a markdown report to get the content
            report = MarkdownReport(title="Repository Analysis Report")

            # Add metadata
            report.add_heading("Repository Information", level=2)
            report.add_list([
                f"**Repository URL:** {session.repo_url}",
                f"**Session ID:** {request.session_id}",
                f"**Total Questions:** {len(session.qa_history)}"
            ])
            report.add_horizontal_rule()

            # Add Q&A sections
            report.add_heading("Analysis Questions and Answers", level=2)
            for i, qa in enumerate(session.qa_history):
                question = qa.get('question', 'N/A')
                answer = qa.get('answer', 'N/A')
                code_blocks = qa.get('code_blocks', [])
                screenshots = screenshots_dict.get(str(i), [])

                report.add_qa_pair(
                    question=question,
                    answer=answer,
                    code_blocks=code_blocks,
                    screenshots=screenshots,
                    embed_images=request.embed_images
                )

            # Get markdown content
            markdown_content = report.generate()

            # Generate PDF filename
            pdf_filename = f"report_{request.session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            pdf_path = settings.REPORTS_DIR / pdf_filename

            # Generate PDF
            await pdf_service.generate_pdf(
                markdown_content=markdown_content,
                output_path=pdf_path,
                title="Repository Analysis Report"
            )

            result["pdf"] = {
                "path": str(pdf_path),
                "filename": pdf_path.name,
                "size_bytes": pdf_path.stat().st_size
            }

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download/{session_id}")
async def download_report(session_id: str, format: str = "markdown"):
    """Download the most recent report for a session.

    Args:
        session_id: Session ID
        format: Report format ("markdown" or "pdf")
    """
    # Find the most recent report file
    extension = "md" if format == "markdown" else "pdf"
    pattern = f"report_{session_id}_*.{extension}"
    reports = list(settings.REPORTS_DIR.glob(pattern))

    if not reports:
        raise HTTPException(status_code=404, detail=f"No {format} report found for this session")

    # Get the most recent one
    latest_report = max(reports, key=lambda p: p.stat().st_mtime)

    media_type = "text/markdown" if format == "markdown" else "application/pdf"

    return FileResponse(
        path=str(latest_report),
        media_type=media_type,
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

    # Determine media type from extension
    media_type = "application/pdf" if filename.endswith(".pdf") else "text/markdown"

    return FileResponse(
        path=str(report_path),
        media_type=media_type,
        filename=filename
    )


@router.get("/list")
async def list_reports():
    """List all available reports (both markdown and PDF)."""
    reports = []

    # List both .md and .pdf files
    for pattern in ["report_*.md", "report_*.pdf"]:
        for report_path in settings.REPORTS_DIR.glob(pattern):
            reports.append({
                "filename": report_path.name,
                "path": str(report_path),
                "size_bytes": report_path.stat().st_size,
                "created_at": report_path.stat().st_mtime,
                "format": "pdf" if report_path.suffix == ".pdf" else "markdown"
            })

    # Sort by creation time (newest first)
    reports.sort(key=lambda x: x['created_at'], reverse=True)

    return {"reports": reports}
