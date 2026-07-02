# NORTH_STAR.md

NEBULA is an AI Operating System, not a chatbot or a feature list. Every module, service,
agent, or feature added to this codebase should strengthen one or more of six pillars:
**Think, Remember, Create, Execute, Protect, Learn**. This document is the filter new work
gets run through, and an honest scorecard of where NEBULA actually stands today — not an
aspirational description.

Status legend: ✅ real and working · 🟡 partial · ⬜ not built

## 1. Think — reason, analyze, plan, decide

- ✅ Tool-calling loop lets the agent decide, mid-conversation, whether something is worth
  remembering or tracking as a task — genuine reasoning over structured actions, not
  keyword-matched.
- ✅ Complexity-based model routing (`ai/model_router.py`) — a real, if heuristic, "how hard
  is this request" judgment that picks between two real models.
- 🟡 Failure recovery (malformed tool calls, max-iteration handling, mid-stream persistence)
  is reasoning about *its own operation*, not the user's problem — real, but narrow.
- ⬜ No multi-step planning ("break this goal into steps and execute them over time") beyond
  the single-turn tool-calling loop. This is the most honest gap under "Think" — NEBULA reacts
  well within a turn; it doesn't yet decompose a goal across turns/sessions.

## 2. Remember — long-term memory, context, knowledge, personalization

- ✅ Real long-term memory: user-scoped, encrypted at rest, with importance/confidence/source
  metadata, ranked retrieval (relevance + importance + freshness + category), user-editable.
- ✅ Preferences injected into every conversation's system prompt.
- 🟡 "Relevance" in ranking is lexical overlap, not semantic — documented honestly throughout
  as the deliberate, current tradeoff versus a real embedding/vector pipeline.
- ⬜ No cross-session summarization ("here's what we've discussed across the last 10
  conversations") — each conversation's short-term history is separate; only long-term memory
  bridges sessions.

## 3. Create — code, documents, designs, media, business assets

- ⬜ This pillar is essentially unbuilt. NEBULA can converse and remember, but has no file
  generation, no code-authoring tool, no document/design output beyond chat text. This is the
  weakest pillar today, and — bluntly — the one most likely to have been silently
  overshadowed by how much Think/Remember/Protect work has accumulated. Worth prioritizing
  explicitly next if "Create" matters to you, rather than continuing to deepen the others.

## 4. Execute — workflows, automation, tool usage, multi-agent collaboration

- ✅ Real tool usage: `save_memory`, `create_task`, both genuinely executed against the
  database, not simulated.
- ✅ Agent framework infrastructure (`ai/agent_base.py`, `ai/agent_registry.py`) — permissions,
  tool allowlists, memory-domain scoping, all enforced, not just declared.
- ⬜ Exactly one agent exists. No multi-agent *collaboration* (one agent handing off to
  another, agents working in parallel) — the framework supports registering more agents, but
  nothing exercises that path today, since a second agent needs real tools first (see
  docs/AGENTS.md).
- ⬜ No workflow/automation beyond a single chat turn's tool-calling loop (no scheduled jobs,
  no "do X every morning," no multi-turn autonomous task execution).

## 5. Protect — privacy, security, encryption, permission control, auditability

The most built-out pillar, and deliberately so — it's foundational to everything else being
trustworthy:
- ✅ Auth (JWT, bcrypt, environment-gated enforcement), ownership checks on every data route,
  encryption at rest for memory/preferences, persisted audit logging, rate limiting, security
  headers, sanitized error responses, data export, account deletion.
- ✅ Per-agent memory-domain permissions (real enforcement, not policy text).
- 🟡 No refresh tokens / device management / "logout everywhere" yet — access tokens are
  long-lived (24h default) with no revocation mechanism short of rotating the JWT secret
  (which invalidates everyone's session, a blunt instrument).
- ⬜ No frontend auth UI at all — the backend is fully functional and tested via API, but
  there's no login/register page, no token storage strategy, no protected routes in the
  Next.js app. This is the most-deferred real gap in the whole project at this point — it's
  been pushed back across several passes in favor of backend-security depth.

## 6. Learn — personalization, adaptation, knowledge organization, long-term context

- 🟡 Overlaps heavily with "Remember" — the memory system *is* most of what "Learn" means
  today (the agent adapts its responses based on accumulated preferences/facts/goals).
- ⬜ No explicit feedback loop (the user correcting the assistant and that correction
  measurably changing future behavior beyond "a new memory got saved"). No pattern detection
  across conversations (e.g., noticing a recurring frustration or a recurring type of request
  and adapting proactively rather than only when told to remember something).

## What this scorecard suggests about what's next

Two real gaps stand out more than any specific missing feature:
1. **Create is essentially a blank pillar.** Everything built so far makes NEBULA a better
   *place to talk to and be remembered by* — nothing yet makes it a place to *produce* things.
2. **The frontend has no authentication UI**, despite the backend auth system being complete,
   tested, and now enforced in production. Every Protect-pillar feature added since is backend
   capability a user still has no way to actually reach through the app.

Both are legitimate directions — which one (or something else) should be next is a real
product decision, not something to default into. Happy to go either way, or somewhere else
entirely, once you've weighed in.
