"""Service-layer tests: MemoryService business logic against a real (in-memory) DB.
No mocking of the DB layer — these exercise the actual repository + service code path."""

import pytest

from app.services.memory_service import MemoryService


@pytest.mark.asyncio
async def test_create_and_list_memory(db_session):
    service = MemoryService(db_session)
    await service.create(domain="personal", category="preference", content="likes concise answers")

    memories = await service.list(domain="personal")
    assert len(memories) == 1
    assert memories[0].content == "likes concise answers"
    assert memories[0].category == "preference"


@pytest.mark.asyncio
async def test_relevant_respects_limit_and_domain(db_session):
    service = MemoryService(db_session)
    for i in range(15):
        await service.create(domain="personal", category="fact", content=f"fact {i}")
    await service.create(domain="business", category="fact", content="business fact")

    relevant = await service.relevant(domain="personal", limit=10)
    assert len(relevant) == 10
    assert all(m.domain == "personal" for m in relevant)


@pytest.mark.asyncio
async def test_update_memory(db_session):
    service = MemoryService(db_session)
    memory = await service.create(domain="personal", category="fact", content="original")

    updated = await service.update(memory.id, category="goal", content="updated")
    assert updated is not None
    assert updated.content == "updated"
    assert updated.category == "goal"


@pytest.mark.asyncio
async def test_update_missing_memory_returns_none(db_session):
    service = MemoryService(db_session)
    result = await service.update("does-not-exist", category="fact", content="x")
    assert result is None


@pytest.mark.asyncio
async def test_delete_memory(db_session):
    service = MemoryService(db_session)
    memory = await service.create(domain="personal", category="fact", content="to delete")

    deleted = await service.delete(memory.id)
    assert deleted is True

    remaining = await service.list(domain="personal")
    assert len(remaining) == 0


@pytest.mark.asyncio
async def test_memory_isolation_by_user(db_session):
    """user_id scoping (Phase 3 addition) actually isolates data when provided."""
    service = MemoryService(db_session)
    await service.create(domain="personal", category="fact", content="user A fact", user_id="user-a")
    await service.create(domain="personal", category="fact", content="user B fact", user_id="user-b")

    a_memories = await service.list(domain="personal", user_id="user-a")
    assert len(a_memories) == 1
    assert a_memories[0].content == "user A fact"
