"""Factory for creating AI provider agent services."""
from typing import Union
from app.config import settings
from app.services.agent_service import AgentService
from app.services.gemini_agent_service import GeminiAgentService


def get_agent_service() -> Union[AgentService, GeminiAgentService]:
    """Factory to create appropriate agent service based on configuration.

    Auto-detects provider from API keys if MODEL_PROVIDER not set.
    Defaults to Claude if both keys present.

    Returns:
        AgentService (Claude) or GeminiAgentService (Gemini)

    Raises:
        ValueError: If no API key is configured or provider is unknown
    """
    provider = settings.get_active_provider()

    if provider == "claude":
        if not settings.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY not configured")
        return AgentService()

    elif provider == "gemini":
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")
        return GeminiAgentService(api_key=settings.GEMINI_API_KEY)

    else:
        raise ValueError(f"Unknown provider: {provider}")


def get_provider_info() -> dict:
    """Get information about active AI provider.

    Returns:
        Dictionary with provider information including:
        - provider: Active provider name ("claude" or "gemini")
        - available_providers: List of configured providers
        - model: Model name (for Gemini)
        - error: Error message (if no provider configured)
    """
    try:
        provider = settings.get_active_provider()

        info = {
            "provider": provider,
            "available_providers": []
        }

        if settings.ANTHROPIC_API_KEY:
            info["available_providers"].append("claude")
        if settings.GEMINI_API_KEY:
            info["available_providers"].append("gemini")

        if provider == "gemini":
            info["model"] = settings.GEMINI_MODEL

        return info

    except ValueError as e:
        return {
            "provider": None,
            "error": str(e),
            "available_providers": []
        }
