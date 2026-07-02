"""Chat endpoints: streamed chat + conversation history. See docs/API_SPEC.md."""

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.ai.providers.errors import ProviderAuthError, ProviderError
from app.ai.router import AIRouter
from app.api.deps import get_current_user_scoped
from app.core.database import get_db
from app.core.logging import get_logger
from app.models.user import User
from app.schemas.chat import ChatRequest, ConversationDetailOut, ConversationOut
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/chat", tags=["chat"])
logger = get_logger("nebula.api.chat")


@router.post("")
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
) -> EventSourceResponse:
    """Streams the assistant's response over SSE while it generates. See docs/API_SPEC.md
    for the event shapes."""
    ai_router = AIRouter(db, user_id=current_user.id if current_user else None)

    async def event_stream():
        try:
            async for event in ai_router.handle_chat(request.conversation_id, request.message):
                event_type = event.pop("type")
                yield {"event": event_type, "data": json.dumps(event)}
            await db.commit()
        except ProviderAuthError:
            await db.rollback()
            logger.error("chat_provider_auth_error", extra={"user_id": current_user.id if current_user else None})
            yield {
                "event": "error",
                "data": json.dumps(
                    {"message": "The AI provider rejected the request. Check the server's API key configuration."}
                ),
            }
        except ProviderError as exc:
            await db.rollback()
            logger.error(
                "chat_provider_error",
                extra={"error_type": type(exc).__name__, "user_id": current_user.id if current_user else None},
            )
            yield {
                "event": "error",
                "data": json.dumps({"message": "The AI provider is temporarily unavailable. Please try again."}),
            }
        except Exception as exc:  # noqa: BLE001 - sanitized before reaching the client
            await db.rollback()
            logger.exception("chat_unexpected_error")
            yield {"event": "error", "data": json.dumps({"message": "Something went wrong processing your message."})}

    return EventSourceResponse(event_stream())


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = ConversationService(db)
    user_id = current_user.id if current_user else None
    return await service.list_conversations(user_id=user_id)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailOut)
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = ConversationService(db)
    user_id = current_user.id if current_user else None
    conversation = await service.get_with_messages(conversation_id)
    if not conversation or (conversation.user_id is not None and conversation.user_id != user_id):
        # Identical response whether the conversation doesn't exist or belongs to someone
        # else — see ConversationService docstring on why that's deliberate, not a bug.
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_scoped),
):
    service = ConversationService(db)
    user_id = current_user.id if current_user else None
    deleted = await service.delete_conversation(conversation_id, requesting_user_id=user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await db.commit()
    return {"deleted": True}
