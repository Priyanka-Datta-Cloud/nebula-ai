"""Generic repository base. Repositories own query construction only — no business logic,
no validation, no orchestration. That stays in the service layer above them.
See docs/ARCHITECTURE.md for the layering rule this enforces."""

from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    model: type[ModelT]

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, id_: str) -> ModelT | None:
        return await self.db.get(self.model, id_)

    async def add(self, instance: ModelT) -> ModelT:
        self.db.add(instance)
        await self.db.flush()
        return instance

    async def delete(self, instance: ModelT) -> None:
        await self.db.delete(instance)

    async def _all(self, stmt) -> list[ModelT]:
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    def _select(self):
        return select(self.model)
