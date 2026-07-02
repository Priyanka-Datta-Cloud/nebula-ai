"""Task CRUD endpoints. See docs/API_SPEC.md."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_scoped
from app.core.database import get_db
from app.models.user import User
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate
from app.services.task_service import TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
async def list_tasks(
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = TaskService(db)
    user_id = current_user.id if current_user else None
    return await service.list(status=status, user_id=user_id)


@router.post("", response_model=TaskOut)
async def create_task(
    body: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = TaskService(db)
    user_id = current_user.id if current_user else None
    task = await service.create(**body.model_dump(), user_id=user_id)
    await db.commit()
    return task


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: str,
    body: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = TaskService(db)
    user_id = current_user.id if current_user else None
    task = await service.update(task_id, requesting_user_id=user_id, **body.model_dump(exclude_unset=True))
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    await db.commit()
    return task


@router.delete("/{task_id}")
async def delete_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = TaskService(db)
    user_id = current_user.id if current_user else None
    deleted = await service.delete(task_id, requesting_user_id=user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
    await db.commit()
    return {"deleted": True}
