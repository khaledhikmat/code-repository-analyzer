"""Gemini Agent Service for code repository analysis."""
from google import genai
from google.genai import types
from pathlib import Path
from typing import List, Optional
import os
import asyncio
from app.config import settings
from app.services.tools.grep_tool import grep_search
from app.services.tools.read_tool import read_file
from app.services.tools.bash_tool import run_bash
from app.services.tools.glob_tool import glob_search


class GeminiAgentService:
    """Service for Gemini API with custom code analysis tools."""

    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)
        self.model = settings.GEMINI_MODEL

    def _create_tools(self, workspace_path: str) -> List:
        """Create custom tools bound to workspace path.

        Tools are Python functions that Gemini can call automatically.
        """
        workspace = Path(workspace_path)

        # Create closures with workspace context
        def _grep(pattern: str, directory: str = ".", file_pattern: str = "*") -> str:
            """Search for a regex pattern in files within the repository.

            Args:
                pattern: Regular expression pattern to search for (e.g., 'class.*Client', 'def main')
                directory: Directory to search in, relative to repository root (default: ".")
                file_pattern: Glob pattern to filter files (e.g., "*.py", "*.js", default: "*")

            Returns:
                Search results with file paths, line numbers, and matching lines.
                Use this to find specific code patterns, function definitions, class names, etc.
            """
            full_dir = workspace / directory
            return grep_search(pattern, str(full_dir), file_pattern)

        def _read(file_path: str, max_lines: Optional[int] = None) -> str:
            """Read and return the contents of a file from the repository.

            Args:
                file_path: Path to file relative to repository root (e.g., "src/main.py")
                max_lines: Optional limit on number of lines to read

            Returns:
                Full file contents as text. Use this after finding files with grep_search or glob_search.
            """
            full_path = workspace / file_path
            return read_file(str(full_path), max_lines)

        def _bash(command: str) -> str:
            """Execute a bash command in the repository directory.

            Args:
                command: Shell command to execute (e.g., "ls -la", "git log --oneline")

            Returns:
                Command output (stdout and stderr). Use this to run git commands, list files,
                check file types, or perform other shell operations.
            """
            original_cwd = os.getcwd()
            try:
                os.chdir(workspace)
                return run_bash(command)
            finally:
                os.chdir(original_cwd)

        def _glob(pattern: str, directory: str = ".") -> str:
            """Find files matching a glob pattern in the repository.

            Args:
                pattern: Glob pattern (e.g., "**/*.py", "src/**/*.js", "*.md")
                directory: Directory to search in (default: ".")

            Returns:
                List of matching file paths. Use this to discover files before reading them.
            """
            full_dir = workspace / directory
            return glob_search(pattern, str(full_dir))

        # Assign proper names for Gemini to understand
        _grep.__name__ = "grep_search"
        _read.__name__ = "read_file"
        _bash.__name__ = "run_bash"
        _glob.__name__ = "glob_search"

        return [_grep, _read, _bash, _glob]

    def _run_query_sync(self, prompt: str, workspace_path: str) -> dict:
        """Run Gemini query with automatic function calling.

        Simpler than Claude SDK - no async generators!
        """
        tools = self._create_tools(workspace_path)

        # Add system context to help Gemini understand its role
        system_instruction = """You are a code analysis assistant helping developers understand codebases.

You have access to the following tools to explore the code repository:
- grep_search(pattern, directory=".", file_pattern="*"): Search for regex patterns in files
- read_file(file_path, max_lines=None): Read the contents of a file
- run_bash(command): Execute bash commands in the repository directory
- glob_search(pattern, directory="."): Find files matching a glob pattern

Your task is to:
1. Use these tools to explore the codebase and find relevant information
2. Read source files to understand the code structure
3. Provide clear, detailed answers with code examples when relevant
4. Quote actual code from the repository when answering questions
5. Be thorough in your search - use multiple tools if needed

Always search the codebase using the tools before answering. Do not make assumptions about code that you haven't read."""

        # Combine system instruction with user prompt
        full_prompt = f"{system_instruction}\n\nUser question: {prompt}"

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    tools=tools,
                    automatic_function_calling=types.AutomaticFunctionCallingConfig()
                )
            )

            # Extract text response
            text_response = response.text if hasattr(response, 'text') else ""

            return {
                "answer": text_response,
                "provider": "gemini",
                "model": self.model
            }

        except Exception as e:
            return {
                "answer": f"Error from Gemini: {str(e)}",
                "provider": "gemini",
                "model": self.model,
                "error": True
            }

    async def ask_question(self, question: str, workspace_path: str) -> dict:
        """Async wrapper for asking questions about code.

        Uses thread isolation for consistency with Claude SDK.
        """
        return await asyncio.to_thread(
            self._run_query_sync,
            question,
            workspace_path
        )

    async def analyze_repository(self, workspace_path: str) -> str:
        """Analyze repository structure and provide summary."""
        analysis_prompt = """
        Analyze the codebase in the current directory. Provide:
        1. Project type (language, framework)
        2. Directory structure overview
        3. Main entry points
        4. Key dependencies
        5. Architecture patterns

        Use the available tools (grep_search, read_file, run_bash, glob_search) to explore the codebase.
        """

        result = await self.ask_question(analysis_prompt, workspace_path)
        return result.get("answer", "Analysis failed")
