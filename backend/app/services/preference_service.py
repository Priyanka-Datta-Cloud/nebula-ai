"""Preference business logic. Query construction lives in PreferenceRepository."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_preference import Preference
from app.repositories.preference_repository import PreferenceRepository


class PreferenceService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = PreferenceRepository(db)

    async def list(self, user_id: str | None = None) -> list[Preference]:
        return await self.repo.list(user_id=user_id)

    async def set(self, key: str, value: str, user_id: str | None = None) -> Preference:
        """Scoped by (key, user_id) via the repository — see docs/DATABASE.md /
        docs/ARCHITECTURE_AUDIT.md for why `Preference.key` being globally unique was a real
        cross-user data bug, now fixed at the schema level (surrogate id + UNIQUE(user_id, key))."""
        pref = await self.repo.get_by_key(key, user_id)
        if pref:
            pref.value = value
        else:
            pref = Preference(key=key, value=value, user_id=user_id)
            self.db.add(pref)
        await self.db.flush()
        return pref
