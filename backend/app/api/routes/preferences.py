"""Preference endpoints. See docs/API_SPEC.md."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_scoped
from app.core.database import get_db
from app.models.user import User
from app.schemas.preference import PreferenceOut, PreferenceSet
from app.services.preference_service import PreferenceService

router = APIRouter(prefix="/preferences", tags=["preferences"])


@router.get("", response_model=list[PreferenceOut])
async def list_preferences(
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = PreferenceService(db)
    user_id = current_user.id if current_user else None
    return await service.list(user_id=user_id)


@router.put("/{key}", response_model=PreferenceOut)
async def set_preference(
    key: str,
    body: PreferenceSet,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = PreferenceService(db)
    user_id = current_user.id if current_user else None
    pref = await service.set(key, body.value, user_id=user_id)
    await db.commit()
    return pref
