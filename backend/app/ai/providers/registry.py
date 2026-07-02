"""Resolves which Provider is active. Adding a new vendor = write the class, register it
here. AIRouter and everything above it never changes. See docs/AI_CORE.md."""

from app.ai.providers.base import Provider
from app.ai.providers.gemini_provider import GeminiProvider
from app.core.config import get_settings

_REGISTRY: dict[str, type[Provider]] = {
    "gemini": GeminiProvider,
    # "openai": OpenAIProvider,      # Phase: future provider
    # "anthropic": AnthropicProvider, # Phase: future provider
}


def get_active_provider() -> Provider:
    settings = get_settings()
    provider_cls = _REGISTRY.get(settings.ai_provider)
    if provider_cls is None:
        raise ValueError(
            f"Unknown AI_PROVIDER '{settings.ai_provider}'. "
            f"Available: {', '.join(_REGISTRY)}"
        )
    return provider_cls()
