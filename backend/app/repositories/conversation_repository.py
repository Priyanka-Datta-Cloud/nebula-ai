"""Query construction for conversations and messages."""

from app.models.conversation import Conversation, Message
from app.repositories.base_repository import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    model = Conversation

    async def list_recent(self, user_id: str | None = None) -> list[Conversation]:
        stmt = self._select().order_by(Conversation.updated_at.desc())
        if user_id is not None:
            stmt = stmt.where(Conversation.user_id == user_id)
        return await self._all(stmt)


class MessageRepository(BaseRepository[Message]):
    model = Message

    async def add_message(
        self, conversation_id: str, role: str, content: str, tool_name: str | None = None
    ) -> Message:
        message = Message(
            conversation_id=conversation_id, role=role, content=content, tool_name=tool_name
        )
        return await self.add(message)
