"""Application configuration."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Settings:
    """Application settings."""

    # AI Provider Configuration
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    MODEL_PROVIDER: str = os.getenv("MODEL_PROVIDER", "")  # "claude" | "gemini" | ""

    # Gemini Settings
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # Agent Configuration
    MAX_BUDGET_USD: float = float(os.getenv("MAX_BUDGET_USD", "5.0"))
    MAX_TURNS: int = int(os.getenv("MAX_TURNS", "30"))
    MAX_CONTENT_TOKENS: int = int(os.getenv("MAX_CONTENT_TOKENS", "100000"))

    # Directory Configuration
    BASE_DIR: Path = Path(__file__).parent.parent
    WORKSPACE_DIR: Path = Path(os.getenv("WORKSPACE_DIR", BASE_DIR / "workspaces"))
    SCREENSHOTS_DIR: Path = Path(os.getenv("SCREENSHOTS_DIR", BASE_DIR / "screenshots"))
    REPORTS_DIR: Path = Path(BASE_DIR / "reports")
    TEMPLATES_DIR: Path = Path(BASE_DIR / "app" / "templates")
    STATIC_DIR: Path = Path(BASE_DIR / "app" / "static")

    # Agent Allowed Tools
    ALLOWED_TOOLS: list[str] = ["Bash", "Read", "Grep", "Glob", "Write"]

    def __init__(self):
        """Create necessary directories."""
        self.WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
        self.SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        self.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    def get_active_provider(self) -> str:
        """Auto-detect provider based on API keys.

        Returns:
            "claude" or "gemini"

        Raises:
            ValueError: If no API key is configured
        """
        if self.MODEL_PROVIDER:
            return self.MODEL_PROVIDER

        # Auto-detect: default to Claude if both present
        if self.ANTHROPIC_API_KEY:
            return "claude"
        elif self.GEMINI_API_KEY:
            return "gemini"
        else:
            raise ValueError("No AI provider API key configured. Please set ANTHROPIC_API_KEY or GEMINI_API_KEY in .env")

settings = Settings()
