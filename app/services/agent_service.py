"""Claude Agent SDK service wrapper."""
import os
import uuid
import asyncio
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass

from claude_agent_sdk import query, ClaudeAgentOptions

from app.config import settings


@dataclass
class AnalysisSession:
    """Represents an analysis session."""
    session_id: str
    repo_url: str
    workspace_path: Path
    qa_history: list[dict]


class AgentService:
    """Service for interacting with Claude Agent SDK."""

    def __init__(self):
        """Initialize the agent service."""
        self.sessions: dict[str, AnalysisSession] = {}

        # Set API key environment variable
        if settings.ANTHROPIC_API_KEY:
            os.environ['ANTHROPIC_API_KEY'] = settings.ANTHROPIC_API_KEY

    def create_session(self, repo_url: str) -> str:
        """Create a new analysis session."""
        session_id = str(uuid.uuid4())
        workspace_path = settings.WORKSPACE_DIR / session_id
        workspace_path.mkdir(parents=True, exist_ok=True)

        session = AnalysisSession(
            session_id=session_id,
            repo_url=repo_url,
            workspace_path=workspace_path,
            qa_history=[]
        )

        self.sessions[session_id] = session
        return session_id

    def get_session(self, session_id: str) -> Optional[AnalysisSession]:
        """Get an existing session."""
        return self.sessions.get(session_id)

    def _run_query_sync(self, prompt: str, options: ClaudeAgentOptions) -> List[dict]:
        """Run query synchronously in the current event loop."""
        import asyncio

        messages = []

        # Create a new event loop for this thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            async def collect_messages():
                async for message in query(prompt=prompt, options=options):
                    messages.append(message)
                return messages

            loop.run_until_complete(collect_messages())
        finally:
            loop.close()

        return messages

    def _clone_repo_simple(self, repo_url: str, workspace_path: Path) -> str:
        """Clone repository using simple subprocess - much faster than agent."""
        import subprocess
        import shutil

        try:
            # Find git executable (handles Homebrew, system, etc.)
            git_cmd = shutil.which('git')
            if not git_cmd:
                return "⚠ Error: git command not found. Please install git."

            # Simple git clone without agent overhead
            result = subprocess.run(
                [git_cmd, 'clone', repo_url, str(workspace_path / 'repo')],
                capture_output=True,
                text=True,
                timeout=120,
                env={**os.environ}  # Pass through environment
            )

            if result.returncode == 0:
                return f"✓ Successfully cloned repository from {repo_url}"
            else:
                return f"⚠ Clone completed with warnings: {result.stderr[:200]}"
        except subprocess.TimeoutExpired:
            return "⚠ Clone timed out after 2 minutes"
        except Exception as e:
            return f"⚠ Error cloning repository: {str(e)}"

    async def clone_and_analyze(
        self,
        session_id: str,
        analysis_prompt: Optional[str] = None
    ) -> List[dict]:
        """Clone repository and perform initial analysis."""
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        # Use simple git clone instead of agent for much faster performance
        clone_result = await asyncio.to_thread(
            self._clone_repo_simple,
            session.repo_url,
            session.workspace_path
        )

        return [{"type": "text", "text": clone_result}]

    async def ask_question(
        self,
        session_id: str,
        question: str,
        include_code_snippets: bool = True
    ) -> List[dict]:
        """Ask a question about the codebase."""
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        # Check if repo is cloned, if not clone it first
        repo_path = session.workspace_path / 'repo'
        if not repo_path.exists():
            clone_result = await asyncio.to_thread(
                self._clone_repo_simple,
                session.repo_url,
                session.workspace_path
            )
            if "Error" in clone_result or "timed out" in clone_result:
                return [{"type": "error", "error": clone_result}]

        options = ClaudeAgentOptions(
            cwd=str(repo_path),  # Work inside the cloned repo directory
            allowed_tools=settings.ALLOWED_TOOLS
        )

        prompt = question
        if include_code_snippets:
            prompt += """

            When you find relevant code:
            1. Quote the exact code snippet in a markdown code block
            2. Include the file path as a comment above the code
            3. Include line numbers if relevant
            4. Explain what the code does
            """

        # Run in a separate thread to avoid async context issues
        try:
            messages = await asyncio.to_thread(
                self._run_query_sync,
                prompt,
                options
            )
            return messages
        except Exception as e:
            return [{"type": "error", "error": str(e)}]

    def extract_code_blocks(self, text: str) -> list[dict]:
        """Extract code blocks from markdown-formatted text."""
        import re

        # Pattern to match markdown code blocks with optional language
        pattern = r'```(\w+)?\n(.*?)```'
        matches = re.findall(pattern, text, re.DOTALL)

        code_blocks = []
        for lang, code in matches:
            # Try to extract file path from comments
            file_path = None
            lines = code.strip().split('\n')
            if lines and (lines[0].startswith('#') or lines[0].startswith('//')):
                # Try to extract path from comment
                comment = lines[0]
                # Look for path patterns
                path_match = re.search(r'[\w/.-]+\.\w+', comment)
                if path_match:
                    file_path = path_match.group(0)

            code_blocks.append({
                'language': lang or 'text',
                'code': code.strip(),
                'file_path': file_path
            })

        return code_blocks

    def add_to_history(self, session_id: str, question: str, answer: str, code_blocks: list[dict]):
        """Add Q&A to session history."""
        session = self.get_session(session_id)
        if session:
            session.qa_history.append({
                'question': question,
                'answer': answer,
                'code_blocks': code_blocks
            })


# Singleton instance
agent_service = AgentService()
