"""Grep search tool for Gemini function calling."""
import subprocess
from pathlib import Path
from typing import Optional


def grep_search(
    pattern: str,
    directory: str = ".",
    file_pattern: str = "*",
    max_results: int = 100
) -> str:
    """Search for regex pattern in files.

    Args:
        pattern: Regular expression to search for
        directory: Directory to search in (relative to workspace)
        file_pattern: Glob pattern for files (e.g., "*.py", "*.js")
        max_results: Maximum number of results to return

    Returns:
        Search results with file paths and line numbers
    """
    try:
        result = subprocess.run(
            [
                'grep',
                '-r',           # Recursive
                '-n',           # Show line numbers
                '-H',           # Show file names
                '--include', file_pattern,
                pattern,
                directory
            ],
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            if len(lines) > max_results:
                return '\n'.join(lines[:max_results]) + f'\n\n... ({len(lines) - max_results} more results)'
            return result.stdout
        elif result.returncode == 1:
            return "No matches found"
        else:
            return f"Error: {result.stderr}"

    except subprocess.TimeoutExpired:
        return "Error: Search timed out (>30s)"
    except Exception as e:
        return f"Error: {str(e)}"
