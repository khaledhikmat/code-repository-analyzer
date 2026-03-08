"""File reading tool for Gemini function calling."""
from pathlib import Path
from typing import Optional


def read_file(file_path: str, max_lines: Optional[int] = None) -> str:
    """Read contents of a file.

    Args:
        file_path: Path to file (relative to workspace)
        max_lines: Optional limit on number of lines to read

    Returns:
        File contents as string
    """
    try:
        path = Path(file_path)

        if not path.exists():
            return f"Error: File not found: {file_path}"

        if not path.is_file():
            return f"Error: Not a file: {file_path}"

        content = path.read_text(encoding='utf-8')

        if max_lines:
            lines = content.split('\n')
            if len(lines) > max_lines:
                return '\n'.join(lines[:max_lines]) + f'\n\n... ({len(lines) - max_lines} more lines)'

        return content

    except UnicodeDecodeError:
        return f"Error: Cannot read file (binary or unsupported encoding): {file_path}"
    except Exception as e:
        return f"Error reading file: {str(e)}"
