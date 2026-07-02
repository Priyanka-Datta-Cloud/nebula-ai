"""Regression tests proving cross-user data isolation — the core requirement of this pass.
These specifically cover the gaps found and fixed: update/delete had no ownership check at
all, and conversation lookup by ID had no ownership check either. See docs/ARCHITECTURE_AUDIT.md."""

import pytest

from app.services.conversation_service import ConversationService
from app.services.memory_service import MemoryService
from app.services.task_service import TaskService


@pytest.mark.asyncio
async def test_user_cannot_update_another_users_memory(db_session):
    service = MemoryService(db_session)
    memory = await service.create(domain="personal", category="fact", content="user A's secret", user_id="user-a")

    result = await service.update(memory.id, category="fact", content="hacked", requesting_user_id="user-b")

    assert result is None
    # Confirm it genuinely wasn't modified, not just that the service returned None.
    unchanged = await service.list(domain="personal", user_id="user-a")
    assert unchanged[0].content == "user A's secret"


@pytest.mark.asyncio
async def test_user_cannot_delete_another_users_memory(db_session):
    service = MemoryService(db_session)
    memory = await service.create(domain="personal", category="fact", content="keep me", user_id="user-a")

    deleted = await service.delete(memory.id, requesting_user_id="user-b")

    assert deleted is False
    still_there = await service.list(domain="personal", user_id="user-a")
    assert len(still_there) == 1


@pytest.mark.asyncio
async def test_owner_can_update_and_delete_their_own_memory(db_session):
    service = MemoryService(db_session)
    memory = await service.create(domain="personal", category="fact", content="mine", user_id="user-a")

    updated = await service.update(memory.id, category="goal", content="updated", requesting_user_id="user-a")
    assert updated is not None
    assert updated.content == "updated"

    deleted = await service.delete(memory.id, requesting_user_id="user-a")
    assert deleted is True


@pytest.mark.asyncio
async def test_user_cannot_update_or_delete_another_users_task(db_session):
    service = TaskService(db_session)
    task = await service.create(title="user A's task", user_id="user-a")

    update_result = await service.update(task.id, requesting_user_id="user-b", status="done")
    assert update_result is None

    delete_result = await service.delete(task.id, requesting_user_id="user-b")
    assert delete_result is False


@pytest.mark.asyncio
async def test_conversation_get_or_create_does_not_leak_across_users(db_session):
    """The core fix: passing another user's conversation_id must never attach the request to
    that conversation — it must silently fall back to creating a fresh one instead."""
    service = ConversationService(db_session)
    owned = await service.get_or_create(None, user_id="user-a")
    assert owned.user_id == "user-a"

    # user-b tries to reuse user-a's conversation id
    result = await service.get_or_create(owned.id, user_id="user-b")

    assert result.id != owned.id  # got a fresh conversation, not user-a's
    assert result.user_id == "user-b"


@pytest.mark.asyncio
async def test_anonymous_request_cannot_hijack_an_owned_conversation(db_session):
    service = ConversationService(db_session)
    owned = await service.get_or_create(None, user_id="user-a")

    result = await service.get_or_create(owned.id, user_id=None)

    assert result.id != owned.id


@pytest.mark.asyncio
async def test_legacy_unowned_conversation_remains_usable(db_session):
    """A conversation created before auth existed (user_id=None) must still be reusable —
    this is the permissive-by-default behavior for unowned data, not a regression."""
    service = ConversationService(db_session)
    legacy = await service.get_or_create(None, user_id=None)
    assert legacy.user_id is None

    reused = await service.get_or_create(legacy.id, user_id=None)
    assert reused.id == legacy.id
