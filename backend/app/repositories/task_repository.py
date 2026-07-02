"""Query construction for tasks."""

from app.models.task import Task
from app.repositories.base_repository import BaseRepository


class TaskRepository(BaseRepository[Task]):
    model = Task

    async def list(self, status: str | None = None, user_id: str | None = None) -> list[Task]:
        stmt = self._select().order_by(Task.created_at.desc())
        if status:
            stmt = stmt.where(Task.status == status)
        if user_id is not None:
            stmt = stmt.where(Task.user_id == user_id)
        return await self._all(stmt)
