"""Long-term memory. `content` is encrypted at rest (EncryptedString — see
core/encryption.py). See docs/MEMORY.md and docs/PRIVACY.md.

Field naming note: the request that drove this schema used "type" for the category field.
This model keeps the existing column name `category` (added in an earlier pass, already
migrated, already used throughout the codebase) rather than renaming it — a rename here would
be a second breaking migration purely for cosmetic reasons, not a functional improvement. The
API and docs refer to it as "category"; treat it as equivalent to what was called "type".

Fields added this pass (Memory Engine V2):
- importance: 1-5, set by the agent's judgment when it calls save_memory (see ai/agents.py
  tool schema) or defaulted to 3. Used in retrieval ranking (MemoryService.relevant()).
- confidence: 0.0-1.0, how certain the extraction is — 1.0 for something the user stated
  directly, lower for something inferred. Also agent-provided.
- source: where this memory came from — "user_explicit" (user stated it directly),
  "inferred" (the agent deduced it from context), or "manual" (created directly via the API,
  not through a conversation — e.g. a future Settings UI "add memory" form).
- agent_shareable: whether agents *other than* the one that created this memory may read it.
  Real hook for the Phase 4 agent framework's per-agent memory scoping — see
  ai/agent_base.py AgentPermissions.memory_domains and ai/memory_pipeline.py.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String

from app.core.encrypted_types import EncryptedString
from app.models.conversation import Base, _now, _uuid
from sqlalchemy.orm import Mapped, mapped_column

MEMORY_CATEGORIES = (
    "preference",
    "fact",
    "goal",
    "project",
    "skill",
    "knowledge",
    "instruction",
)
MEMORY_SOURCES = ("user_explicit", "inferred", "manual")


class Memory(Base):
    __tablename__ = "memories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    domain: Mapped[str] = mapped_column(String(20), default="personal", index=True)
    category: Mapped[str] = mapped_column(String(20))  # see MEMORY_CATEGORIES above
    content: Mapped[str] = mapped_column(EncryptedString)
    importance: Mapped[int] = mapped_column(Integer, default=3)  # 1 (trivial) - 5 (critical)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)  # 0.0-1.0
    source: Mapped[str] = mapped_column(String(20), default="user_explicit")
    agent_shareable: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now, index=True
    )
