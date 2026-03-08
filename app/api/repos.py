"""Repository management endpoints."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json

from app.services.agent_service import agent_service
from app.services.agent_factory import get_agent_service, get_provider_info

router = APIRouter()


class CreateSessionRequest(BaseModel):
    """Request to create a new analysis session."""
    repo_url: str


class AnalyzeRequest(BaseModel):
    """Request to analyze a repository."""
    session_id: str
    analysis_prompt: str = None


@router.post("/sessions")
async def create_session(request: CreateSessionRequest):
    """Create a new analysis session for a repository."""
    try:
        # Use agent_service for session creation (it's provider-agnostic)
        session_id = agent_service.create_session(request.repo_url)

        # Get provider info to return to client
        provider_info = get_provider_info()

        return {
            "session_id": session_id,
            "repo_url": request.repo_url,
            "status": "created",
            "provider": provider_info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """Get session information."""
    session = agent_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return {
        "session_id": session.session_id,
        "repo_url": session.repo_url,
        "workspace_path": str(session.workspace_path),
        "qa_count": len(session.qa_history)
    }


@router.get("/provider-info")
async def get_active_provider():
    """Get information about active AI provider."""
    return get_provider_info()


@router.post("/analyze")
async def analyze_repository(request: AnalyzeRequest):
    """Analyze a repository using the configured AI provider."""
    session = agent_service.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        # Get the appropriate provider service
        service = get_agent_service()
        provider_info = get_provider_info()

        # Clone repo if needed (provider-agnostic)
        messages = await agent_service.clone_and_analyze(
            request.session_id,
            request.analysis_prompt
        )

        # Extract clean summary from messages
        summary = ""
        for message in messages:
            if isinstance(message, dict):
                if message.get('type') == 'text':
                    summary += message.get('text', '')
            elif hasattr(message, 'content'):
                content = message.content
                if isinstance(content, list):
                    for block in content:
                        if hasattr(block, 'text'):
                            summary += str(block.text)
                elif isinstance(content, str):
                    summary += content
                elif hasattr(content, 'text'):
                    summary += str(content.text)

        return {
            "summary": summary,
            "status": "complete",
            "provider": provider_info['provider']
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
