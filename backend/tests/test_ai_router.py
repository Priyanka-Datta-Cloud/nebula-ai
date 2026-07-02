"""Regression tests for AIRouter failure recovery — see docs/AI_CORE.md "Failure recovery"
and docs/ARCHITECTURE_AUDIT.md. Uses a scripted FakeProvider (no real Gemini calls) so these
run offline and let us deterministically drive tool-call/error scenarios that would be hard
to reliably trigger against a real model."""

import json
from collections.abc import AsyncIterator

import pytest

from app.ai.providers.base import Message, Provider, ProviderChunk, Tool, ToolCall
from app.ai.providers.errors import ProviderTransientError
from app.ai.router import AIRouter, _MAX_TOOL_ITERATIONS


class FakeProvider(Provider):
    """Replays a scripted sequence of "turns". Each call to generate() consumes the next
    turn from the script, so tests can drive exact multi-turn tool-calling scenarios."""

    def __init__(self, turns: list[list[ProviderChunk]]) -> None:
        self.turns = turns
        self.call_count = 0

    async def generate(
        self, messages: list[Message], system_prompt: str, tools: list[Tool] | None = None, model: str | None = None
    ) -> AsyncIterator[ProviderChunk]:
        if self.call_count >= len(self.turns):
            raise AssertionError("FakeProvider ran out of scripted turns")
        turn = self.turns[self.call_count]
        self.call_count += 1
        for chunk in turn:
            yield chunk


@pytest.fixture(autouse=True)
def _patch_provider(monkeypatch):
    """Swaps in FakeProvider per-test via a module-level holder, patched into the registry."""
    holder = {"provider": None}

    def _get_active_provider():
        assert holder["provider"] is not None, "test must set _patch_provider.holder['provider']"
        return holder["provider"]

    monkeypatch.setattr("app.ai.router.get_active_provider", _get_active_provider)
    return holder


@pytest.mark.asyncio
async def test_normal_text_response_persists_correctly(db_session, _patch_provider):
    _patch_provider["provider"] = FakeProvider([[ProviderChunk(text="Hello! How can I help?")]])

    router = AIRouter(db_session)
    events = [event async for event in router.handle_chat(None, "hi")]

    done_events = [e for e in events if e["type"] == "done"]
    assert len(done_events) == 1

    conversation_id = events[0]["conversation_id"]
    conversation = await router.conversations.get_with_messages(conversation_id)
    assistant_messages = [m for m in conversation.messages if m.role == "assistant"]
    assert assistant_messages[-1].content == "Hello! How can I help?"


@pytest.mark.asyncio
async def test_malformed_tool_call_recovers_without_crashing(db_session, _patch_provider):
    """The model calls save_memory with no 'content' argument — a real malformed tool call.
    This must not crash the stream; it must come back as a failed tool_call event and let
    the model's next turn produce a normal answer."""
    _patch_provider["provider"] = FakeProvider(
        [
            [ProviderChunk(tool_call=ToolCall(name="save_memory", arguments={}))],  # missing content
            [ProviderChunk(text="Sorry, I couldn't save that — could you restate it?")],
        ]
    )

    router = AIRouter(db_session)
    events = [event async for event in router.handle_chat(None, "remember something")]

    tool_events = [e for e in events if e["type"] == "tool_call"]
    assert len(tool_events) == 1
    assert tool_events[0]["ok"] is False
    assert "content" in json.loads(tool_events[0]["result"])["error"]

    done_events = [e for e in events if e["type"] == "done"]
    assert len(done_events) == 1  # stream completed normally, not aborted

    token_events = [e for e in events if e["type"] == "token"]
    assert "".join(e["text"] for e in token_events) == "Sorry, I couldn't save that — could you restate it?"


@pytest.mark.asyncio
async def test_unauthorized_tool_name_recovers_without_crashing(db_session, _patch_provider):
    """A tool name outside the agent's AgentPermissions.allowed_tools (ai/agent_base.py) is
    now caught by the permission gate before ever reaching tool-specific logic — this is a
    real enforcement mechanism (see docs/AGENTS.md), not just an unknown-tool fallback."""
    _patch_provider["provider"] = FakeProvider(
        [
            [ProviderChunk(tool_call=ToolCall(name="delete_universe", arguments={}))],
            [ProviderChunk(text="I don't have a way to do that.")],
        ]
    )

    router = AIRouter(db_session)
    events = [event async for event in router.handle_chat(None, "delete the universe")]

    tool_events = [e for e in events if e["type"] == "tool_call"]
    assert tool_events[0]["ok"] is False
    assert "not permitted" in json.loads(tool_events[0]["result"])["error"]
    assert any(e["type"] == "done" for e in events)


@pytest.mark.asyncio
async def test_invalid_due_date_recovers_without_crashing(db_session, _patch_provider):
    _patch_provider["provider"] = FakeProvider(
        [
            [
                ProviderChunk(
                    tool_call=ToolCall(
                        name="create_task",
                        arguments={"title": "Ship it", "due_date": "not-a-date"},
                    )
                )
            ],
            [ProviderChunk(text="I had trouble with that date — want to try again?")],
        ]
    )

    router = AIRouter(db_session)
    events = [event async for event in router.handle_chat(None, "add a task due whenever")]

    tool_events = [e for e in events if e["type"] == "tool_call"]
    assert tool_events[0]["ok"] is False
    assert "due_date" in json.loads(tool_events[0]["result"])["error"]


@pytest.mark.asyncio
async def test_max_tool_iterations_exits_with_clear_message_not_blank(db_session, _patch_provider):
    """The model keeps calling tools forever (a runaway loop) — this must never leave a
    blank assistant message. It must exit after _MAX_TOOL_ITERATIONS with an explanatory note."""
    # Every scripted turn calls a tool and never produces final-only text — more turns than
    # the iteration cap, so we can be sure the cap (not running out of script) is what stops it.
    turns = [
        [ProviderChunk(tool_call=ToolCall(name="create_task", arguments={"title": f"Task {i}"}))]
        for i in range(_MAX_TOOL_ITERATIONS + 2)
    ]
    _patch_provider["provider"] = FakeProvider(turns)

    router = AIRouter(db_session)
    events = [event async for event in router.handle_chat(None, "keep making tasks forever")]

    tool_events = [e for e in events if e["type"] == "tool_call"]
    assert len(tool_events) == _MAX_TOOL_ITERATIONS  # capped, didn't run forever

    conversation_id = events[0]["conversation_id"]
    conversation = await router.conversations.get_with_messages(conversation_id)
    assistant_messages = [m for m in conversation.messages if m.role == "assistant"]
    final_message = assistant_messages[-1].content

    assert final_message.strip() != ""  # never blank
    assert "wasn't able to fully wrap up" in final_message


@pytest.mark.asyncio
async def test_provider_failure_mid_stream_persists_partial_text_and_raises(db_session, _patch_provider):
    """If the provider fails after some text has already streamed to the user, that partial
    text must be persisted (with an interruption note) rather than silently lost — and the
    failure must still propagate so the route layer can emit a sanitized SSE error event."""

    class FailingMidStreamProvider(Provider):
        async def generate(self, messages, system_prompt, tools=None, model=None):
            yield ProviderChunk(text="Here's what I found so far: ")
            raise ProviderTransientError("simulated connection drop")

    _patch_provider["provider"] = FailingMidStreamProvider()

    router = AIRouter(db_session)
    events = []
    conversation_id = None
    with pytest.raises(ProviderTransientError):
        async for event in router.handle_chat(None, "look something up"):
            events.append(event)
            if event["type"] == "conversation":
                conversation_id = event["conversation_id"]

    assert any(e["type"] == "token" for e in events)  # partial text did stream
    assert not any(e["type"] == "done" for e in events)  # never falsely signaled completion

    conversation = await router.conversations.get_with_messages(conversation_id)
    assistant_messages = [m for m in conversation.messages if m.role == "assistant"]
    assert len(assistant_messages) == 1
    assert "Here's what I found so far:" in assistant_messages[0].content
    assert "interrupted" in assistant_messages[0].content.lower()


@pytest.mark.asyncio
async def test_empty_final_turn_gets_a_fallback_message_not_blank(db_session, _patch_provider):
    """A provider quirk: the model's final turn has genuinely no text and no tool call.
    Must never persist an empty assistant message."""
    _patch_provider["provider"] = FakeProvider([[]])  # no chunks at all this turn

    router = AIRouter(db_session)
    events = [event async for event in router.handle_chat(None, "...")]

    conversation_id = events[0]["conversation_id"]
    conversation = await router.conversations.get_with_messages(conversation_id)
    assistant_messages = [m for m in conversation.messages if m.role == "assistant"]
    assert assistant_messages[-1].content.strip() != ""
