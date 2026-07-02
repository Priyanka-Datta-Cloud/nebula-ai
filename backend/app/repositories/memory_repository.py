"""Query construction for long-term memory. The `relevant()` recency query is the seam a
future VectorMemoryRepository implementation replaces — see docs/MEMORY.md."""

from app.models.memory import Memory
from app.repositories.base_repository import BaseRepository


class MemoryRepository(BaseRepository[Memory]):
    model = Memory

    async def list(
        self, domain: str | None = None, category: str | None = None, user_id: str | None = None
    ) -> list[Memory]:
        stmt = self._select().order_by(Memory.updated_at.desc())
        if domain:
            stmt = stmt.where(Memory.domain == domain)
        if category:
            stmt = stmt.where(Memory.category == category)
        if user_id is not None:
            stmt = stmt.where(Memory.user_id == user_id)
        return await self._all(stmt)

    async def relevant(self, domain: str, limit: int, user_id: str | None = None) -> list[Memory]:
        stmt = (
            self._select()
            .where(Memory.domain == domain)
            .order_by(Memory.updated_at.desc())
            .limit(limit)
        )
        if user_id is not None:
            stmt = stmt.where(Memory.user_id == user_id)
        return await self._all(stmt)

    async def candidate_pool(self, domain: str, pool_size: int, user_id: str | None = None) -> list[Memory]:
        """A cheap DB-level prefilter (most-recently-updated `pool_size` rows) that ranking
        (ai/memory_retrieval.py) then re-scores and truncates further. This keeps ranking from
        needing to load a user's entire memory history for every chat turn, while still giving
        the ranker a real candidate set wider than the final `limit` to choose from."""
        stmt = (
            self._select()
            .where(Memory.domain == domain)
            .order_by(Memory.updated_at.desc())
            .limit(pool_size)
        )
        if user_id is not None:
            stmt = stmt.where(Memory.user_id == user_id)
        return await self._all(stmt)
