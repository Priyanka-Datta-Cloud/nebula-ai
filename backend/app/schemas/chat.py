"""Request/response contracts for the chat endpoint. See docs/API_SPEC.md."""

from datetime import datetime

from pydantic import BaseModel


class ChatRequest(BaseModel):
    conversation_id: str | None = None
    message: str


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    tool_name: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationOut(BaseModel):
    id: str
    title: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetailOut(ConversationOut):
    messages: list[MessageOut]
