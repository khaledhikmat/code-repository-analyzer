"""Bash execution tool for Gemini function calling."""
import subprocess
from typing import Optional


def run_bash(command: str, timeout: int = 30) -> str:
    """Execute bash command in workspace.

    Args:
        command: Bash command to execute
        timeout: Command timeout in seconds (default: 30)

    Returns:
        Command output (stdout + stderr)
    """
    try:
        # Security: Warn about potentially dangerous commands
        dangerous_patterns = ['rm -rf /', 'dd if=', 'mkfs', ':(){:|:&};:']
        if any(pattern in command for pattern in dangerous_patterns):
            return f"Error: Command blocked for safety: {command}"

        result = subprocess.run(
            ['bash', '-c', command],
            capture_output=True,
            text=True,
            timeout=timeout
        )

        output = ""
        if result.stdout:
            output += result.stdout
        if result.stderr:
            output += "\n[stderr]\n" + result.stderr

        return output if output else "Command completed with no output"

    except subprocess.TimeoutExpired:
        return f"Error: Command timed out (>{timeout}s)"
    except Exception as e:
        return f"Error executing command: {str(e)}"
