# AI_CORE.md

## The Provider interface

Every AI provider implements one async method:

```python
class Provider(ABC):
    async def generate(
        self,
        messages: list[Message],
        system_prompt: str,
        tools: list[Tool] | None = None,
    ) -> AsyncIterator[ProviderChunk]:
        ...
```

`ProviderChunk` is a small union: a text delta, or a `ToolCall` (name + arguments). This is
the only shape `AIRouter` knows about — it never sees Gemini-specific (or, later, OpenAI- or
Claude-specific) request/response formats. Each provider's job is purely translation: NEBULA's
generic `Message`/`Tool` shape in, NEBULA's generic `ProviderChunk` stream out.

## GeminiProvider

Wraps Google's `generateContent` (streaming) REST endpoint. Translates NEBULA's generic
`Tool` definitions into Gemini's `functionDeclarations` format, and translates Gemini's
`functionCall` parts back into generic `ToolCall`s. Reads `GEMINI_API_KEY` from environment —
never hardcoded, never logged.

## ProviderRegistry

```
ProviderRegistry.get_active_provider() -> Provider
```

Reads `AI_PROVIDER` from env (default `gemini`), returns the matching registered provider
instance. Adding a provider = write the class, register it in `registry.py`. Nothing else in
the codebase changes.

## AIRouter

The orchestration layer. Given an incoming user message:

1. Resolves which **Agent** should handle it (currently always `PersonalAssistantAgent` —
   this is the seam where Business/Developer/Creator agent routing plugs in later).
2. Asks the agent for its system prompt (persona + injected memory/preferences context) and
   tool definitions.
3. Calls the active `Provider` with the conversation history + system prompt + tools.
4. If the provider yields a `ToolCall`, the router executes it against the real service layer
   (e.g. `MemoryService.create()`), appends the tool result to the conversation, and continues
   the generation loop until the provider yields a final text response.
5. Persists the final assistant message.

## Agent pattern

An `Agent` is a small, declarative object: `name`, `persona` (system prompt template),
`tools` (which functions it's allowed to call), `memory_scope` (which memory types it reads/
writes). `PersonalAssistantAgent` is the first one. `BusinessAgent`, `DeveloperAgent`,
`CreatorAgent` will follow the exact same shape with different personas/tools — see AGENTS.md.

## Why tool-calling instead of string-matching for memory

An earlier, simpler design would scan user messages for phrases like "remember that..." and
save them as memory. That's brittle and isn't really "the AI deciding" — it's pattern
matching dressed up as intelligence. Real function/tool calling means the model itself
judges, in context, whether something is worth persisting, and structures it as a clean
`{content, category}` call. This is the actual mechanism that lets NEBULA behave like an
intelligent layer rather than a scripted one.

## Error handling and retries (Phase 5 hardening)

`ai/providers/errors.py` defines a small exception hierarchy — `ProviderAuthError`,
`ProviderRateLimitError`, `ProviderTimeoutError`, `ProviderTransientError`,
`ProviderResponseError` — all subclasses of `ProviderError`. Every `Provider` implementation
must raise one of these (never a bare/generic exception) so callers can distinguish "this
will never work, don't retry" (auth) from "this will probably work if you wait" (rate limit,
timeout, transient 5xx).

`GeminiProvider.generate()` retries automatically (exponential backoff, capped, up to
`GEMINI_MAX_RETRIES`) for rate-limit/timeout/transient failures — but **only before any
content has streamed to the caller**. Once a chunk has been yielded, a mid-stream failure
raises immediately rather than retrying, because retrying at that point would duplicate or
corrupt output the user has already started seeing. This tradeoff is deliberate, not a gap.

The chat route (`api/routes/chat.py`) catches `ProviderError` subclasses and maps each to a
sanitized, user-facing SSE `error` event — never the raw exception string. See
docs/SECURITY.md for why this specific behavior was a real finding, not just a nice-to-have.

## Tool-call failure recovery (hardened after static audit)

A static review of `AIRouter` found three real gaps, all fixed and covered by
`tests/test_ai_router.py`:

1. **Malformed/failing tool calls used to crash the whole stream.** A missing required
   argument (e.g. `save_memory` called with no `content`) raised a bare `KeyError` that
   propagated all the way to the SSE error handler, ending the conversation turn abruptly.
   Now, `_execute_tool` validates arguments explicitly and raises `ToolExecutionError`
   (`ai/tool_errors.py`) with a clear message; `_execute_tool_safely` catches it (and any
   other unexpected exception, as a last line of defense) and turns it into a structured
   `{"error": ...}` tool result fed back to the model — so the model can apologize, ask for
   clarification, or try something else in the same turn, instead of the stream just ending.
   The frontend surfaces this distinctly (`ToolCallBadge` shows a warning state when
   `ok: false`) rather than pretending the action succeeded.
2. **Hitting the tool-call iteration cap used to persist a blank assistant message.** If the
   model kept calling tools until `_MAX_TOOL_ITERATIONS` was reached, the loop exited with no
   final text — and an empty string got saved and shown as the assistant's reply. Now this
   case is detected (`for...else` on the iteration loop) and a clear "I wasn't able to fully
   wrap up that response within my step limit" message is synthesized instead.
3. **A mid-stream provider failure used to lose whatever the user had already seen.** If
   `GeminiProvider` failed after streaming some text, no assistant message was persisted at
   all — reopening the conversation later showed a user message with no reply, even though
   the user watched partial text appear and then an error banner in the same session. Now the
   partial text is persisted with an appended interruption note before the error is
   re-raised. Writing the regression test for this surfaced a real second bug in the fix's
   first draft: the in-progress turn's text was tracked in a variable that hadn't yet been
   merged into the running total when the exception hit, so the "partial" content being
   persisted was actually empty. Fixed by tracking that variable outside the per-iteration
   scope so the `except` block can see it — see the comment in `handle_chat` for the mechanics.

## Provider health checks

`Provider.health_check()` is part of the base interface (default: `True`, meaning "assume
healthy unless overridden"). `GeminiProvider.health_check()` does a cheap models-list call
(no generation tokens spent) with a short timeout, used by `GET /api/health/provider`.

## Intelligence routing (this pass)

`ai/model_router.py`: `ComplexityAnalyzer` scores an incoming message with real, computable
heuristics (message length, presence of a code block, multi-part questions, keywords
associated with analysis/design/research work) and routes to a "fast" or "advanced" tier.
`Provider.model_for_tier(tier)` is part of the base `Provider` interface (default: `None`,
meaning no tiering) — `GeminiProvider` overrides it to map tiers onto two real, current Gemini
models (`GEMINI_MODEL_FAST` / `GEMINI_MODEL_ADVANCED`).

**Honest scope**: this routes between two models from **one** vendor (Gemini). It does not
route across OpenAI/Claude/local models — there are no keys or local runtime configured, and
routing to a provider that doesn't exist would be fake. The interface is vendor-agnostic
(`model_for_tier` is on the base `Provider` ABC), so adding a second real vendor to route
across is "implement `model_for_tier` on that provider and register it" — no router changes.
An "AI Council" mode (multiple models analyzing the same query, one synthesizing a final
answer) was explicitly requested at one point in this project's history and explicitly not
built: it multiplies cost and latency per query with no evaluation harness to justify when
that's worth it, and simulating "council deliberation" without real multi-vendor calls would
be exactly the kind of fake feature this project avoids.

**Fallback handling**: if the "advanced" tier model fails before any content has streamed to
the user, `AIRouter._stream_turn` automatically retries the same turn once against the "fast"
tier model. A failure after content has already streamed, or a failure at the "fast" tier
itself, is not retried here — it propagates to `handle_chat`'s existing interruption-recovery
logic (persist partial content, sanitized SSE error). See `tests/test_model_router.py` and
the fallback-specific assertions in `tests/test_ai_router.py`.

### A real correction made this pass

`gemini-2.0-flash` — the default model used throughout this project since its very first
version — was shut down by Google on 2026-06-01. This went uncaught for as long as it did
because nothing in this sandboxed build environment ever executed a live API call against it;
only static/syntax checking was possible. Fixed to current, real, GA models
(`gemini-3-flash` default, `gemini-2.5-flash-lite` / `gemini-3.1-pro` for routing tiers) after
verifying via web search rather than continuing to guess at model names. Worth internalizing:
model catalogs are exactly the kind of fast-moving fact that static code review can't catch —
a live smoke test against the real API (which this environment cannot run) is the only thing
that actually would have.
