"""Audit log: a persisted, queryable record of security-relevant events — distinct from the
structured application logs in core/logging.py, which go to stdout and aren't designed for
"show me every failed login for this user in the last 30 days"-style queries. See docs/AUTH.md."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text

from app.models.conversation import Base, _now, _uuid
from sqlalchemy.orm import Mapped, mapped_column


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    # Nullable: some audited events (e.g. a failed login with an unknown email) have no
    # resolvable user yet. ON DELETE SET NULL, not CASCADE — deleting a user's account should
    # not erase the security record that they existed and what they did.
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    event_type: Mapped[str] = mapped_column(String(50), index=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
