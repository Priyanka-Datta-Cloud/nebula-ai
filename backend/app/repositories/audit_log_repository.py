"""Query construction for audit logs."""

from app.models.audit_log import AuditLog
from app.repositories.base_repository import BaseRepository


class AuditLogRepository(BaseRepository[AuditLog]):
    model = AuditLog

    async def list_for_user(self, user_id: str, limit: int = 100) -> list[AuditLog]:
        stmt = (
            self._select()
            .where(AuditLog.user_id == user_id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
        return await self._all(stmt)
