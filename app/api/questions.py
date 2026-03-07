"""Question and answer endpoints."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json
from pathlib import Path

from app.services.agent_service import agent_service
from app.services.screenshot_service import screenshot_service

router = APIRouter()


class AskQuestionRequest(BaseModel):
    """Request to ask a question about the codebase."""
    session_id: str
    question: str
    generate_screenshots: bool = True


@router.post("/ask")
async def ask_question(request: AskQuestionRequest):
    """Ask a question about the repository (non-streaming)."""
    session = agent_service.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        full_response = ""

        # Get all agent responses (now returns list directly)
        messages = await agent_service.ask_question(
            request.session_id,
            request.question,
            include_code_snippets=request.generate_screenshots
        )

        # Convert message objects to serializable format and extract text
        serializable_messages = []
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
            "status": "complete"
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
