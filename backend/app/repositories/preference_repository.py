"""Query construction for preferences."""

from sqlalchemy import select

from app.models.user_preference import Preference
from app.repositories.base_repository import BaseRepository


class PreferenceRepository(BaseRepository[Preference]):
    model = Preference

    async def list(self, user_id: str | None = None) -> list[Preference]:
        stmt = self._select()
        if user_id is not None:
            stmt = stmt.where(Preference.user_id == user_id)
        return await self._all(stmt)

    async def get_by_key(self, key: str, user_id: str | None) -> Preference | None:
        """Scoped by (key, user_id) — not key alone. See docs/DATABASE.md for why
        Preference.key stopped being a usable lookup key on its own."""
        stmt = select(Preference).where(Preference.key == key, Preference.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
