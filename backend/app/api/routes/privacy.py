"""Privacy vault endpoints: data export and account deletion. Both require strict auth
(get_current_user, not the scoped/optional variant) — these are identity-bound operations
that should never be reachable anonymously regardless of the environment-gated enforcement
setting elsewhere. See docs/PRIVACY.md."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import verify_password
from app.models.user import User
from app.schemas.privacy import DeleteAccountRequest
from app.services.audit_service import EVENT_ACCOUNT_DELETED, AuditService
from app.services.privacy_service import PrivacyService

router = APIRouter(prefix="/privacy", tags=["privacy"])


@router.get("/export")
async def export_my_data(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = PrivacyService(db)
    return await service.export_all_data(current_user.id)


@router.delete("/account")
async def delete_my_account(
    body: DeleteAccountRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not body.confirm:
        raise HTTPException(status_code=400, detail="Set confirm=true to acknowledge this is permanent.")
    if not verify_password(body.password, current_user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect password.")

    audit = AuditService(db)
    # Recorded before deletion (AuditLog.user_id uses ON DELETE SET NULL, not CASCADE, so this
    # entry survives the account deletion — see PrivacyService.delete_account docstring).
    await audit.record(EVENT_ACCOUNT_DELETED, user_id=current_user.id)

    service = PrivacyService(db)
    await service.delete_account(current_user.id)
    await db.commit()
    return {"deleted": True}
