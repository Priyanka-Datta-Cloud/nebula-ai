"""Records security-relevant events. Deliberately a thin, fire-and-forget-style service —
callers never let an audit-log write failure block the actual request; a missed audit entry
is bad, but blocking a login because the audit table had a transient issue is worse. See
docs/SECURITY.md."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.audit_log import AuditLog
from app.repositories.audit_log_repository import AuditLogRepository

logger = get_logger("nebula.audit")

# Known event types — not a DB-enforced enum (SQLite/cross-dialect simplicity), but centralized
# here so every call site uses the same vocabulary instead of ad hoc strings drifting apart.
EVENT_LOGIN_SUCCESS = "login_success"
EVENT_LOGIN_FAILURE = "login_failure"
EVENT_REGISTER = "register"
EVENT_MEMORY_DELETED = "memory_deleted"
EVENT_RATE_LIMITED = "rate_limited"
EVENT_ACCOUNT_DELETED = "account_deleted"


class AuditService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = AuditLogRepository(db)

    async def record(
        self,
        event_type: str,
        user_id: str | None = None,
        detail: str | None = None,
        ip_address: str | None = None,
    ) -> None:
        try:
            entry = AuditLog(event_type=event_type, user_id=user_id, detail=detail, ip_address=ip_address)
            await self.repo.add(entry)
        except Exception:  # noqa: BLE001 - audit logging must never break the request it's auditing
            logger.exception("audit_log_write_failed", extra={"event_type": event_type})

    async def list_for_user(self, user_id: str, limit: int = 100) -> list[AuditLog]:
        return await self.repo.list_for_user(user_id, limit=limit)
