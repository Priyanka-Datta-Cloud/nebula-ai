"""Tasks the Personal Assistant agent creates via the create_task tool, or the user creates directly."""

from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text

from app.models.conversation import Base, _now, _uuid
from sqlalchemy.orm import Mapped, mapped_column


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="todo", index=True)  # todo|in_progress|done
    priority: Mapped[str] = mapped_column(String(10), default="medium")  # low|medium|high
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    conversation_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )
