"""Repository-layer tests: verify query construction in isolation from any service logic."""

import pytest

from app.models.memory import Memory
from app.repositories.memory_repository import MemoryRepository


@pytest.mark.asyncio
async def test_repository_add_and_get(db_session):
    repo = MemoryRepository(db_session)
    memory = Memory(domain="personal", category="fact", content="repo-level test")
    saved = await repo.add(memory)

    fetched = await repo.get(saved.id)
    assert fetched is not None
    assert fetched.content == "repo-level test"


@pytest.mark.asyncio
async def test_repository_get_missing_returns_none(db_session):
    repo = MemoryRepository(db_session)
    assert await repo.get("nonexistent-id") is None
