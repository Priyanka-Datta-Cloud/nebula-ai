"""Orchestration layer: loads context, picks an agent (via the registry — see
ai/agent_registry.py), routes to a model tier (ai/model_router.py), and drives the provider
through its tool-calling loop, executing tool calls against the real service layer through the
memory pipeline's validation/permission gates (ai/memory_pipeline.py). See docs/AI_CORE.md.

Failure recovery:
- A malformed or failing tool call never crashes the stream — see _execute_tool_safely.
- Hitting the tool-call iteration cap yields a clear message, never a blank bubble.
- A provider failure mid-stream persists whatever was already shown, then re-raises.
- An "advanced" tier model failing before any content streamed falls back to the "fast" tier
  automatically once — see _stream_turn.
"""

import json
from collections.abc import AsyncIterator
from datetime import date
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.agent_registry import get_agent_registry
from app.ai.memory_pipeline import MemoryAnalyzer, MemoryPermissionDenied, MemoryPermissionGate
from app.ai.model_router import ModelRouter, RoutingDecision
from app.ai.providers.base import Message as ProviderMessage
from app.ai.providers.base import Provider, ProviderChunk, ToolCall
from app.ai.providers.errors import ProviderError
from app.ai.providers.registry import get_active_provider
from app.ai.tool_errors import ToolExecutionError
from app.core.logging import get_logger
from app.services.conversation_service import ConversationService
from app.services.memory_service import MemoryService
from app.services.preference_service import PreferenceService
from app.services.task_service import TaskService

_MAX_TOOL_ITERATIONS = 4  # guards against a runaway tool-call loop
_MAX_ITERATIONS_MESSAGE = (
    "\n\n_I wasn't able to fully wrap up that response within my step limit, but the actions "
    "above were completed. Let me know if you'd like me to continue._"
)
_INTERRUPTED_MESSAGE = "\n\n_[This response was interrupted by a connection issue and may be incomplete.]_"
_EMPTY_FALLBACK_WITH_TOOLS = "Done — see the actions above."
_EMPTY_FALLBACK_NO_TOOLS = "I don't have a response for that — could you rephrase?"
_MEMORY_ENABLED_PREFERENCE_KEY = "memory_enabled"

logger = get_logger("nebula.ai.router")


class AIRouter:
    def __init__(self, db: AsyncSession, user_id: str | None = None) -> None:
        self.db = db
        self.user_id = user_id
        self.conversations = ConversationService(db)
        self.memories = MemoryService(db)
        self.tasks = TaskService(db)
        self.preferences = PreferenceService(db)
        # Agent selection: resolved through the registry (ai/agent_registry.py) rather than
        # hardcoded. Only one real agent exists today; this is the seam future agent
        # selection (by task type, explicit user choice, etc.) plugs into.
        self.agent = get_agent_registry().get("personal_assistant")
        self._memory_enabled = True  # set per-request in handle_chat once preferences load

    async def handle_chat(
        self, conversation_id: str | None, user_message: str
    ) -> AsyncIterator[dict[str, Any]]:
        """Async generator of event dicts the chat route turns into SSE. Yields:
        {"type": "conversation", "conversation_id": ...}
        {"type": "token", "text": ...}
        {"type": "tool_call", "name": ..., "arguments": ..., "result": ..., "ok": bool}
        {"type": "done", "message_id": ...}
        """
        conversation = await self.conversations.get_or_create(conversation_id, user_id=self.user_id)
        yield {"type": "conversation", "conversation_id": conversation.id}

        await self.conversations.add_message(conversation.id, "user", user_message)
        await self.conversations.set_title_if_new(conversation, user_message)

        history = await self._load_history(conversation.id)
        memories = await self.memories.relevant(
            domain=self.agent.domain, limit=10, user_id=self.user_id, query=user_message
        )
        preferences = await self.preferences.list(user_id=self.user_id)
        self._memory_enabled = self._read_memory_enabled(preferences)
        system_prompt = self.agent.build_system_prompt(memories, preferences)

        provider = get_active_provider()
        router = ModelRouter(provider)
        model, decision = router.select(user_message)
        logger.info(
            "model_routing_decision",
            extra={"conversation_id": conversation.id, "tier": decision.tier, "reasons": decision.reasons, "model": model},
        )

        working_messages = history

        final_text = ""
        any_tool_called = False
        hit_max_iterations = False
        turn_text = ""  # tracked outside the try so the except block can see a partial in-progress turn

        try:
            for _ in range(_MAX_TOOL_ITERATIONS):
                tool_called = False
                turn_text = ""

                async for chunk in self._stream_turn(
                    provider, working_messages, system_prompt, model, decision
                ):
                    if chunk.text:
                        turn_text += chunk.text
                        yield {"type": "token", "text": chunk.text}
                    if chunk.tool_call:
                        tool_called = True
                        any_tool_called = True
                        ok, result = await self._execute_tool_safely(chunk.tool_call, conversation.id)
                        yield {
                            "type": "tool_call",
                            "name": chunk.tool_call.name,
                            "arguments": chunk.tool_call.arguments,
                            "result": result,
                            "ok": ok,
                        }
                        working_messages = working_messages + [
                            ProviderMessage(role="assistant", content="", tool_call=chunk.tool_call),
                            ProviderMessage(role="tool", content=result, tool_name=chunk.tool_call.name),
                        ]
                        await self.conversations.add_message(
                            conversation.id, "tool", result, tool_name=chunk.tool_call.name
                        )

                final_text += turn_text
                turn_text = ""  # folded into final_text; clear so the except handler below never double-counts it
                if not tool_called:
                    break  # model gave a final text answer, no further tool calls needed
            else:
                # The for-loop ran to completion without `break` — the model was still
                # calling tools when we hit the iteration cap.
                hit_max_iterations = True

        except ProviderError:
            # Persist whatever the user actually saw before re-raising, so reloading the
            # conversation later matches what was on screen — never silently dropped.
            partial = (final_text + turn_text).strip()
            if partial:
                await self.conversations.add_message(
                    conversation.id, "assistant", partial + _INTERRUPTED_MESSAGE
                )
            logger.warning(
                "chat_interrupted_by_provider_error",
                extra={"conversation_id": conversation.id, "had_partial_text": bool(partial)},
            )
            raise

        if hit_max_iterations:
            final_text = final_text.strip() + _MAX_ITERATIONS_MESSAGE
            logger.warning(
                "chat_hit_max_tool_iterations",
                extra={"conversation_id": conversation.id, "max_iterations": _MAX_TOOL_ITERATIONS},
            )
        elif not final_text.strip():
            final_text = _EMPTY_FALLBACK_WITH_TOOLS if any_tool_called else _EMPTY_FALLBACK_NO_TOOLS

        message = await self.conversations.add_message(conversation.id, "assistant", final_text)
        yield {"type": "done", "message_id": message.id}

    async def _stream_turn(
        self,
        provider: Provider,
        working_messages: list[ProviderMessage],
        system_prompt: str,
        model: str | None,
        decision: RoutingDecision,
    ) -> AsyncIterator[ProviderChunk]:
        """Streams one turn. If the chosen model is the "advanced" tier and the call fails
        before any content has been produced, falls back to the "fast" tier once and retries
        the same turn — a genuine, testable fallback, not just a retry of the same request.
        A failure after content has already streamed, or a failure at the "fast" tier, is not
        retried here — it propagates to handle_chat's own recovery/persistence logic."""
        started = False
        try:
            async for chunk in provider.generate(
                working_messages, system_prompt, tools=self.agent.tools, model=model
            ):
                started = True
                yield chunk
        except ProviderError:
            if started or decision.tier != "advanced":
                raise
            fallback_model = provider.model_for_tier("fast")
            logger.warning(
                "model_fallback_to_fast_tier",
                extra={"original_model": model, "fallback_model": fallback_model},
            )
            async for chunk in provider.generate(
                working_messages, system_prompt, tools=self.agent.tools, model=fallback_model
            ):
                yield chunk

    def _read_memory_enabled(self, preferences) -> bool:
        for pref in preferences:
            if pref.key == _MEMORY_ENABLED_PREFERENCE_KEY:
                return pref.value.strip().lower() not in ("false", "0", "no", "off")
        return True  # default: memory is on unless the user has explicitly disabled it

    async def _load_history(self, conversation_id: str) -> list[ProviderMessage]:
        conversation = await self.conversations.get_with_messages(conversation_id)
        if not conversation:
            return []
        return [
            ProviderMessage(role=m.role, content=m.content, tool_name=m.tool_name)
            for m in conversation.messages
            if m.role in ("user", "assistant")  # tool-result replay is handled in-loop above
        ]

    async def _execute_tool_safely(self, tool_call: ToolCall, conversation_id: str) -> tuple[bool, str]:
        """Never raises. Returns (ok, result_json) — a failure becomes a structured error
        result fed back to the model as a tool result, not a crashed stream."""
        try:
            result = await self._execute_tool(tool_call, conversation_id)
            return True, result
        except ToolExecutionError as exc:
            logger.warning(
                "tool_execution_failed",
                extra={"tool": exc.tool_name, "conversation_id": conversation_id, "reason": exc.message},
            )
            return False, json.dumps({"error": exc.message})
        except Exception as exc:  # noqa: BLE001 - last line of defense, must never crash the stream
            logger.exception(
                "tool_execution_unexpected_error",
                extra={"tool": tool_call.name, "conversation_id": conversation_id},
            )
            return False, json.dumps({"error": f"'{tool_call.name}' failed unexpectedly: {type(exc).__name__}"})

    async def _execute_tool(self, tool_call: ToolCall, conversation_id: str) -> str:
        """Executes a tool call against the real service layer, after two real gates:
        (1) is this tool in the agent's allowed_tools (AgentPermissions)? (2) for
        save_memory specifically, does MemoryPermissionGate allow it (global memory toggle +
        agent's memory-domain permissions)? Raises ToolExecutionError on any failure —
        callers (_execute_tool_safely) turn that into a recoverable tool result."""
        if tool_call.name not in self.agent.permissions.allowed_tools:
            raise ToolExecutionError(
                tool_call.name, f"the '{self.agent.identity.name}' agent is not permitted to use this tool"
            )

        args = tool_call.arguments

        if tool_call.name == "save_memory":
            try:
                extracted = MemoryAnalyzer().analyze(args)
            except ValueError as exc:
                raise ToolExecutionError("save_memory", str(exc)) from exc

            try:
                MemoryPermissionGate().check(
                    memory_enabled=self._memory_enabled,
                    agent_can_write_memory=self.agent.permissions.can_write_memory,
                    domain=self.agent.domain,
                    agent_memory_domains=list(self.agent.permissions.memory_domains),
                )
            except MemoryPermissionDenied as exc:
                raise ToolExecutionError("save_memory", exc.reason) from exc

            memory = await self.memories.create(
                domain=self.agent.domain,
                category=extracted.category,
                content=extracted.content,
                user_id=self.user_id,
                importance=extracted.importance,
                confidence=extracted.confidence,
                source=extracted.source,
            )
            return json.dumps({"saved": True, "memory_id": memory.id})

        if tool_call.name == "create_task":
            title = args.get("title")
            if not title or not isinstance(title, str):
                raise ToolExecutionError("create_task", "missing or invalid required field 'title'")

            due_date_str = args.get("due_date")
            due_date = None
            if due_date_str:
                try:
                    due_date = date.fromisoformat(due_date_str)
                except (ValueError, TypeError) as exc:
                    raise ToolExecutionError(
                        "create_task", f"invalid due_date '{due_date_str}' — expected YYYY-MM-DD"
                    ) from exc

            priority = args.get("priority", "medium")
            if priority not in ("low", "medium", "high"):
                raise ToolExecutionError("create_task", f"invalid priority '{priority}'")

            task = await self.tasks.create(
                title=title,
                description=args.get("description"),
                priority=priority,
                due_date=due_date,
                conversation_id=conversation_id,
                user_id=self.user_id,
            )
            return json.dumps({"created": True, "task_id": task.id})

        raise ToolExecutionError(tool_call.name, f"unknown tool '{tool_call.name}'")
