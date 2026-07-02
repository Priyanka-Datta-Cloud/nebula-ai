"""Memory CRUD endpoints. See docs/API_SPEC.md."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_scoped
from app.core.database import get_db
from app.models.user import User
from app.schemas.memory import MemoryCreate, MemoryOut, MemoryUpdate
from app.services.audit_service import EVENT_MEMORY_DELETED, AuditService
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/memory", tags=["memory"])


@router.get("", response_model=list[MemoryOut])
async def list_memories(
    domain: str | None = None,
    category: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = MemoryService(db)
    user_id = current_user.id if current_user else None
    return await service.list(domain=domain, category=category, user_id=user_id)


@router.post("", response_model=MemoryOut)
async def create_memory(
    body: MemoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = MemoryService(db)
    user_id = current_user.id if current_user else None
    memory = await service.create(
        domain=body.domain, category=body.category, content=body.content, user_id=user_id
    )
    await db.commit()
    return memory


@router.patch("/{memory_id}", response_model=MemoryOut)
async def update_memory(
    memory_id: str,
    body: MemoryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = MemoryService(db)
    user_id = current_user.id if current_user else None
    memory = await service.update(
        memory_id, category=body.category, content=body.content, requesting_user_id=user_id
    )
    if not memory:
        # Deliberately identical 404 whether the memory doesn't exist or belongs to someone
        # else — see MemoryService.update() docstring on why that's not a bug.
        raise HTTPException(status_code=404, detail="Memory not found")
    await db.commit()
    return memory


@router.delete("/{memory_id}")
async def delete_memory(
    memory_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = MemoryService(db)
    audit = AuditService(db)
    user_id = current_user.id if current_user else None
    deleted = await service.delete(memory_id, requesting_user_id=user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Memory not found")
    await audit.record(EVENT_MEMORY_DELETED, user_id=user_id, detail=memory_id)
    await db.commit()
    return {"deleted": True}
