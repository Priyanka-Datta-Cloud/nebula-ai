"""Health check endpoint. Distinguishes "the API process is up" from "the AI provider is
actually reachable" — a load balancer or uptime monitor needs both, and conflating them
means you find out Gemini is down only when a user's chat fails."""

from fastapi import APIRouter

from app.ai.providers.registry import get_active_provider
from app.core.config import get_settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health():
    """Always 200 if the process is up — this is the basic liveness check."""
    return {"status": "ok"}


@router.get("/provider")
async def provider_health():
    """Actually pings the configured AI provider. Separate from the base health check so a
    provider outage doesn't make load balancers think the whole API is down."""
    settings = get_settings()
    provider = get_active_provider()
    healthy = await provider.health_check()
    return {"provider": settings.ai_provider, "healthy": healthy}
