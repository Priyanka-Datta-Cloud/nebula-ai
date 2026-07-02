"""User-facing privacy operations: export everything, delete everything. Both operate
directly against the repositories rather than going through domain services, since these are
cross-cutting operations over every table a user owns data in, not a single domain's
business logic. See docs/PRIVACY.md."""

from datetime import datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation, Message
from app.models.memory import Memory
from app.models.task import Task
from app.models.user import User
from app.models.user_preference import Preference


class PrivacyService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def export_all_data(self, user_id: str) -> dict[str, Any]:
        """Returns everything NEBULA has stored for this user, decrypted, in one JSON-ready
        structure — a real data export, not a token gesture. Memory content and preference
        values come back through the ORM (already decrypted by EncryptedString)."""
        conversations_result = await self.db.execute(
            select(Conversation).where(Conversation.user_id == user_id)
        )
        conversations = list(conversations_result.scalars().all())

        conversation_export = []
        for convo in conversations:
            messages_result = await self.db.execute(
                select(Message).where(Message.conversation_id == convo.id).order_by(Message.created_at)
            )
            messages = list(messages_result.scalars().all())
            conversation_export.append(
                {
                    "id": convo.id,
                    "title": convo.title,
                    "created_at": convo.created_at.isoformat(),
                    "messages": [
                        {
                            "role": m.role,
                            "content": m.content,
                            "tool_name": m.tool_name,
                            "created_at": m.created_at.isoformat(),
                        }
                        for m in messages
                    ],
                }
            )

        memories_result = await self.db.execute(select(Memory).where(Memory.user_id == user_id))
        memories = [
            {
                "domain": m.domain,
                "category": m.category,
                "content": m.content,  # decrypted automatically by EncryptedString on read
                "importance": m.importance,
                "created_at": m.created_at.isoformat(),
                "updated_at": m.updated_at.isoformat(),
            }
            for m in memories_result.scalars().all()
        ]

        tasks_result = await self.db.execute(select(Task).where(Task.user_id == user_id))
        tasks = [
            {
                "title": t.title,
                "description": t.description,
                "status": t.status,
                "priority": t.priority,
                "due_date": t.due_date.isoformat() if t.due_date else None,
                "created_at": t.created_at.isoformat(),
            }
            for t in tasks_result.scalars().all()
        ]

        prefs_result = await self.db.execute(select(Preference).where(Preference.user_id == user_id))
        preferences = {p.key: p.value for p in prefs_result.scalars().all()}

        return {
            "exported_at": datetime.utcnow().isoformat() + "Z",
            "conversations": conversation_export,
            "memories": memories,
            "tasks": tasks,
            "preferences": preferences,
        }

    async def delete_account(self, user_id: str) -> None:
        """Deletes the user and everything owned by them. Conversations/memories/tasks/
        preferences use ON DELETE CASCADE (see model definitions), so deleting the User row
        cascades automatically at the DB level — this method deletes the User row and relies
        on that. AuditLog rows use ON DELETE SET NULL, not CASCADE, deliberately: the fact
        that an account existed and did X is a security record, not personal data the user
        has a right to erase in the same way — see docs/PRIVACY.md for the reasoning and its
        limits (this is a design choice, not settled law — consult real counsel for actual
        GDPR/CCPA compliance obligations)."""
        user = await self.db.get(User, user_id)
        if user:
            await self.db.execute(delete(User).where(User.id == user_id))
