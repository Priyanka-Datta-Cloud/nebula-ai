"""Long-term memory business logic. Query construction lives in MemoryRepository; this
layer owns validation/orchestration only. See docs/ARCHITECTURE.md for the layering rule.
See docs/MEMORY.md for the ranked-retrieval design `relevant()` implements."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.memory_retrieval import RankedMemoryRetriever
from app.models.memory import Memory
from app.repositories.memory_repository import MemoryRepository

_CANDIDATE_POOL_SIZE = 100  # see MemoryRepository.candidate_pool docstring


class MemoryService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = MemoryRepository(db)
        self.retriever = RankedMemoryRetriever()

    async def create(
        self,
        domain: str,
        category: str,
        content: str,
        user_id: str | None = None,
        importance: int = 3,
        confidence: float = 1.0,
        source: str = "user_explicit",
        agent_shareable: bool = True,
    ) -> Memory:
        memory = Memory(
            domain=domain,
            category=category,
            content=content,
            user_id=user_id,
            importance=importance,
            confidence=confidence,
            source=source,
            agent_shareable=agent_shareable,
        )
        return await self.repo.add(memory)

    async def list(
        self, domain: str | None = None, category: str | None = None, user_id: str | None = None
    ) -> list[Memory]:
        return await self.repo.list(domain=domain, category=category, user_id=user_id)

    async def relevant(
        self, domain: str, limit: int = 10, user_id: str | None = None, query: str = ""
    ) -> list[Memory]:
        """Ranked by relevance + importance + freshness + category weight — see
        ai/memory_retrieval.py. `query` (typically the user's latest message) drives the
        relevance component; omitting it degrades gracefully to importance+freshness+category
        ranking, which is still a real improvement over pure recency."""
        candidates = await self.repo.candidate_pool(
            domain=domain, pool_size=_CANDIDATE_POOL_SIZE, user_id=user_id
        )
        return self.retriever.rank(query, candidates, limit)

    async def update(
        self, memory_id: str, category: str | None, content: str | None, requesting_user_id: str | None = None
    ) -> Memory | None:
        """Returns None (not just on missing memory) if the memory has an owner and the
        requester isn't them — treated identically to "not found" rather than a distinct 403,
        so an unauthorized request can't be used to confirm a memory's existence. Unowned
        (user_id=None) memories — the pre-auth-enforcement default — remain editable by any
        requester, matching existing behavior. See docs/AUTH.md."""
        memory = await self.repo.get(memory_id)
        if not memory:
            return None
        if memory.user_id is not None and memory.user_id != requesting_user_id:
            return None
        if category is not None:
            memory.category = category
        if content is not None:
            memory.content = content
        await self.db.flush()
        return memory

    async def delete(self, memory_id: str, requesting_user_id: str | None = None) -> bool:
        memory = await self.repo.get(memory_id)
        if not memory:
            return False
        if memory.user_id is not None and memory.user_id != requesting_user_id:
            return False
        await self.repo.delete(memory)
        return True
