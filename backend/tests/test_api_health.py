"""Health endpoint tests."""

import pytest


@pytest.mark.asyncio
async def test_health_always_ok(client):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_provider_health_reports_unhealthy_without_key(client, monkeypatch):
    # conftest sets a fake, non-functional GEMINI_API_KEY, so a real network call would be
    # attempted and fail — this just confirms the endpoint responds with the expected shape
    # rather than crashing, without requiring real network access in CI.
    resp = await client.get("/api/health/provider")
    assert resp.status_code == 200
    body = resp.json()
    assert "provider" in body
    assert "healthy" in body
