"""User preferences, injected into the agent's system prompt every turn.

Uses a surrogate `id` primary key plus a UNIQUE constraint on (user_id, key) — NOT a
composite (user_id, key) primary key. That was the first draft of this fix, but a composite
primary key requires every column to be NOT NULL (PostgreSQL enforces this even though
SQLite doesn't), which conflicts with `user_id` needing to stay nullable for unauthenticated/
local use (auth isn't enforced yet — see docs/AUTH.md). The surrogate-key + unique-constraint
pattern is the standard, cross-database-safe way to express "unique per owner" when the owner
column can be absent. See docs/DATABASE.md and
migrations/versions/0002_preference_composite_key.py.

`value` is encrypted at rest (EncryptedString — see core/encryption.py); `key` stays
plaintext deliberately, since it needs to remain usable in SQL WHERE clauses and the
UNIQUE(user_id, key) constraint — Fernet ciphertext is non-deterministic (a random nonce per
encryption), so an encrypted column can never be compared or uniquely constrained at the DB
level. Preference keys ("tone", "timezone") aren't sensitive on their own; the values can be."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint

from app.core.encrypted_types import EncryptedString
from app.models.conversation import Base, _now, _uuid
from sqlalchemy.orm import Mapped, mapped_column


class Preference(Base):
    __tablename__ = "preferences"
    __table_args__ = (UniqueConstraint("user_id", "key", name="uq_preferences_user_id_key"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    key: Mapped[str] = mapped_column(String(100))
    value: Mapped[str] = mapped_column(EncryptedString)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )
