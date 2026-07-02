"""API-level auth tests: full HTTP round trip through the real FastAPI app."""

import pytest


@pytest.mark.asyncio
async def test_register_then_me(client):
    register_resp = await client.post(
        "/api/auth/register",
        json={"email": "frank@example.com", "password": "password123", "display_name": "Frank"},
    )
    assert register_resp.status_code == 201
    token = register_resp.json()["access_token"]

    me_resp = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "frank@example.com"


@pytest.mark.asyncio
async def test_me_without_token_returns_401(client):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_duplicate_registration_returns_409(client):
    payload = {"email": "grace@example.com", "password": "password123"}
    first = await client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = await client.post("/api/auth/register", json=payload)
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_login_wrong_password_returns_401(client):
    await client.post(
        "/api/auth/register", json={"email": "henry@example.com", "password": "realpassword"}
    )
    resp = await client.post(
        "/api/auth/login", json={"email": "henry@example.com", "password": "wrongpassword"}
    )
    assert resp.status_code == 401
