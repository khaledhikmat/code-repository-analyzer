"""Glob pattern matching tool for Gemini function calling."""
from pathlib import Path
from typing import List


def glob_search(pattern: str, directory: str = ".") -> str:
    """Search for files matching glob pattern.

    Args:
        pattern: Glob pattern (e.g., "**/*.py", "src/**/*.js")
        directory: Directory to search in

    Returns:
        Newline-separated list of matching file paths
    """
    try:
        dir_path = Path(directory)

        if not dir_path.exists():
            return f"Error: Directory not found: {directory}"

        matches = list(dir_path.glob(pattern))

        if not matches:
            return f"No files found matching pattern: {pattern}"

        # Sort by modification time (most recent first)
        matches.sort(key=lambda p: p.stat().st_mtime, reverse=True)

        # Limit to 500 results
        if len(matches) > 500:
            results = '\n'.join(str(p) for p in matches[:500])
            return results + f'\n\n... ({len(matches) - 500} more files)'

        return '\n'.join(str(p) for p in matches)

    except Exception as e:
        return f"Error: {str(e)}"
