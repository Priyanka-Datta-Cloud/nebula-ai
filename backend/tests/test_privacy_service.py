"""Data export and account deletion — the core Privacy Vault operations."""

import pytest

from app.models.user import User
from app.services.memory_service import MemoryService
from app.services.preference_service import PreferenceService
from app.services.privacy_service import PrivacyService
from app.services.task_service import TaskService


@pytest.mark.asyncio
async def test_export_includes_all_owned_data(db_session):
    memory_service = MemoryService(db_session)
    task_service = TaskService(db_session)
    pref_service = PreferenceService(db_session)

    await memory_service.create(domain="personal", category="fact", content="likes tea", user_id="user-1")
    await task_service.create(title="Write report", user_id="user-1")
    await pref_service.set("tone", "friendly", user_id="user-1")
    # Another user's data must never appear in user-1's export.
    await memory_service.create(domain="personal", category="fact", content="user 2's secret", user_id="user-2")

    export = await PrivacyService(db_session).export_all_data("user-1")

    assert len(export["memories"]) == 1
    assert export["memories"][0]["content"] == "likes tea"
    assert len(export["tasks"]) == 1
    assert export["tasks"][0]["title"] == "Write report"
    assert export["preferences"]["tone"] == "friendly"


@pytest.mark.asyncio
async def test_delete_account_removes_owned_data(db_session):
    user = User(id="user-del", email="del@example.com", hashed_password="x")
    db_session.add(user)
    await db_session.flush()

    memory_service = MemoryService(db_session)
    await memory_service.create(domain="personal", category="fact", content="temp", user_id="user-del")

    await PrivacyService(db_session).delete_account("user-del")
    await db_session.flush()

    remaining_user = await db_session.get(User, "user-del")
    assert remaining_user is None

    remaining_memories = await memory_service.list(domain="personal", user_id="user-del")
    assert len(remaining_memories) == 0  # cascaded via ON DELETE CASCADE
