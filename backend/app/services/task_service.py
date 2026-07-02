"""Task business logic. Query construction lives in TaskRepository."""

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.repositories.task_repository import TaskRepository


class TaskService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = TaskRepository(db)

    async def create(
        self,
        title: str,
        description: str | None = None,
        priority: str = "medium",
        due_date: date | None = None,
        conversation_id: str | None = None,
        user_id: str | None = None,
    ) -> Task:
        task = Task(
            title=title,
            description=description,
            priority=priority,
            due_date=due_date,
            conversation_id=conversation_id,
            user_id=user_id,
        )
        return await self.repo.add(task)

    async def list(self, status: str | None = None, user_id: str | None = None) -> list[Task]:
        return await self.repo.list(status=status, user_id=user_id)

    async def update(self, task_id: str, requesting_user_id: str | None = None, **fields) -> Task | None:
        """Ownership-checked the same way as MemoryService.update() — see its docstring."""
        task = await self.repo.get(task_id)
        if not task:
            return None
        if task.user_id is not None and task.user_id != requesting_user_id:
            return None
        for key, value in fields.items():
            if value is not None:
                setattr(task, key, value)
        await self.db.flush()
        return task

    async def delete(self, task_id: str, requesting_user_id: str | None = None) -> bool:
        task = await self.repo.get(task_id)
        if not task:
            return False
        if task.user_id is not None and task.user_id != requesting_user_id:
            return False
        await self.repo.delete(task)
        return True
