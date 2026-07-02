"""API-level tests for tasks/memory endpoints — the real HTTP surface the frontend uses."""

import pytest


@pytest.mark.asyncio
async def test_create_and_list_task(client):
    create_resp = await client.post("/api/tasks", json={"title": "Ship it", "priority": "high"})
    assert create_resp.status_code == 200
    task_id = create_resp.json()["id"]

    list_resp = await client.get("/api/tasks")
    assert list_resp.status_code == 200
    assert any(t["id"] == task_id for t in list_resp.json())


@pytest.mark.asyncio
async def test_update_nonexistent_task_returns_404(client):
    resp = await client.patch("/api/tasks/does-not-exist", json={"status": "done"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_and_delete_memory(client):
    create_resp = await client.post(
        "/api/memory", json={"domain": "personal", "category": "fact", "content": "test fact"}
    )
    assert create_resp.status_code == 200
    memory_id = create_resp.json()["id"]

    delete_resp = await client.delete(f"/api/memory/{memory_id}")
    assert delete_resp.status_code == 200

    list_resp = await client.get("/api/memory")
    assert all(m["id"] != memory_id for m in list_resp.json())
