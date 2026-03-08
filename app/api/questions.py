"""Question and answer endpoints."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json
from pathlib import Path

from app.services.agent_service import agent_service
from app.services.screenshot_service import screenshot_service
from app.services.agent_factory import get_agent_service, get_provider_info
from app.services.gemini_agent_service import GeminiAgentService

router = APIRouter()


class AskQuestionRequest(BaseModel):
    """Request to ask a question about the codebase."""
    session_id: str
    question: str
    generate_screenshots: bool = True


@router.post("/ask")
async def ask_question(request: AskQuestionRequest):
    """Ask a question about the repository using the configured AI provider."""
    session = agent_service.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        full_response = ""

        # Get the appropriate provider service
        service = get_agent_service()
        provider_info = get_provider_info()

        # Use different logic based on provider
        if isinstance(service, GeminiAgentService):
            # Gemini service - simpler interface
            repo_path = session.workspace_path / 'repo'

            # Clone repo if needed
            if not repo_path.exists():
                import asyncio
                clone_result = await asyncio.to_thread(
                    agent_service._clone_repo_simple,
                    session.repo_url,
                    session.workspace_path
                )
                if "Error" in clone_result or "timed out" in clone_result:
                    raise HTTPException(status_code=500, detail=clone_result)

            # Ask question using Gemini
            result = await service.ask_question(request.question, str(repo_path))
            full_response = result.get("answer", "")
            messages = [{"type": "text", "text": full_response}]

        else:
            # Claude service - use existing implementation
            messages = await agent_service.ask_question(
                request.session_id,
                request.question,
                include_code_snippets=request.generate_screenshots
            )

        # Convert message objects to serializable format and extract text
        # (Only needed for Claude messages - Gemini already returns dicts)
        serializable_messages = []

        if not isinstance(service, GeminiAgentService):
            # Claude service - need to parse message objects
            for message in messages:
                msg_type = type(message).__name__

                # Handle different message types from Claude SDK
                if isinstance(message, dict):
                    serializable_messages.append(message)
                    if message.get('type') == 'text':
                        full_response += message.get('text', '')
                else:
                    # Message objects - extract text content
                    msg_dict = {'type': msg_type}

                    # SystemMessage or UserMessage - extract text from content blocks
                    if hasattr(message, 'content'):
                        content = message.content
                        # Content might be a list of blocks
                        if isinstance(content, list):
                            for block in content:
                                if hasattr(block, 'text'):
                                    text = str(block.text)
                                    full_response += text
                                    msg_dict['text'] = msg_dict.get('text', '') + text
                                    msg_dict['type'] = 'text'
                        elif hasattr(content, 'text'):
                            text = str(content.text)
                            full_response += text
                            msg_dict['text'] = text
                            msg_dict['type'] = 'text'
                        elif isinstance(content, str):
                            full_response += content
                            msg_dict['text'] = content
                            msg_dict['type'] = 'text'

                    # Plain text attribute
                    elif hasattr(message, 'text'):
                        text = str(message.text)
                        full_response += text
                        msg_dict['text'] = text
                        msg_dict['type'] = 'text'

                    serializable_messages.append(msg_dict)

            messages = serializable_messages
        else:
            # Gemini - messages already serializable
            serializable_messages = messages

        # Extract code blocks from response
        code_blocks = agent_service.extract_code_blocks(full_response)

        # Generate screenshots if requested
        screenshot_paths = []
        if request.generate_screenshots and code_blocks:
            # Start screenshot service if not already started
            if not screenshot_service.browser:
                await screenshot_service.start()

            for block in code_blocks:
                try:
                    screenshot_path = await screenshot_service.generate_screenshot(
                        code=block['code'],
                        language=block.get('language'),
                        file_path=block.get('file_path')
                    )
                    screenshot_paths.append(str(screenshot_path))
                except Exception as e:
                    print(f"Screenshot generation error: {e}")

        # Add to session history
        agent_service.add_to_history(
            request.session_id,
            request.question,
            full_response,
            code_blocks
        )

        return {
            "answer": full_response,
            "messages": messages,
            "code_blocks": code_blocks,
            "screenshots": screenshot_paths,
            "status": "complete",
            "provider": provider_info['provider'],
            "model": provider_info.get('model', 'claude-agent-sdk')
        }

    except Exception as e:
        print(f"Error in ask_question: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{session_id}")
async def get_question_history(session_id: str):
    """Get Q&A history for a session."""
    session = agent_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return {
        "session_id": session_id,
        "history": session.qa_history
    }
