"""Conversation/message business logic. Query construction lives in ConversationRepository
and MessageRepository."""

from app.models.conversation import Conversation, Message
from app.repositories.conversation_repository import ConversationRepository, MessageRepository
from sqlalchemy.ext.asyncio import AsyncSession


class ConversationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.conversations = ConversationRepository(db)
        self.messages = MessageRepository(db)

    async def get_or_create(
        self, conversation_id: str | None, user_id: str | None = None
    ) -> Conversation:
        """If `conversation_id` is provided but belongs to a different user (or the requester
        is anonymous and the conversation has an owner), it is NOT reused — a fresh
        conversation is created instead. This is the fix for a real gap: without this check,
        an authenticated user could pass another user's conversation_id and both read its
        history (fed into the AI's context) and continue writing into it. See docs/AUTH.md."""
        if conversation_id:
            convo = await self.conversations.get(conversation_id)
            if convo and (convo.user_id is None or convo.user_id == user_id):
                return convo
        convo = Conversation(user_id=user_id)
        return await self.conversations.add(convo)

    async def list_conversations(self, user_id: str | None = None) -> list[Conversation]:
        return await self.conversations.list_recent(user_id=user_id)

    async def get_with_messages(self, conversation_id: str) -> Conversation | None:
        return await self.conversations.get(conversation_id)

    async def add_message(
        self, conversation_id: str, role: str, content: str, tool_name: str | None = None
    ) -> Message:
        return await self.messages.add_message(conversation_id, role, content, tool_name)

    async def set_title_if_new(self, conversation: Conversation, first_user_message: str) -> None:
        """Gives new conversations a real title instead of leaving them as 'New conversation'."""
        if conversation.title == "New conversation":
            conversation.title = first_user_message[:60]
            await self.db.flush()

    async def delete_conversation(self, conversation_id: str, requesting_user_id: str | None = None) -> bool:
        """Ownership-checked the same way as MemoryService.update()/delete() — see those
        docstrings. Cascades to messages via ON DELETE CASCADE on Message.conversation_id."""
        convo = await self.conversations.get(conversation_id)
        if not convo:
            return False
        if convo.user_id is not None and convo.user_id != requesting_user_id:
            return False
        await self.conversations.delete(convo)
        return True
