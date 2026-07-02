"""Service-layer tests for TaskService."""

import pytest

from app.services.task_service import TaskService


@pytest.mark.asyncio
async def test_create_and_list_tasks(db_session):
    service = TaskService(db_session)
    await service.create(title="Buy milk", priority="low")
    await service.create(title="Ship NEBULA", priority="high")

    tasks = await service.list()
    assert len(tasks) == 2


@pytest.mark.asyncio
async def test_filter_tasks_by_status(db_session):
    service = TaskService(db_session)
    task = await service.create(title="Do the thing")
    await service.update(task.id, status="done")

    done = await service.list(status="done")
    todo = await service.list(status="todo")
    assert len(done) == 1
    assert len(todo) == 0


@pytest.mark.asyncio
async def test_delete_task(db_session):
    service = TaskService(db_session)
    task = await service.create(title="Temporary")
    assert await service.delete(task.id) is True
    assert await service.delete(task.id) is False  # already gone
