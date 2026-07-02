# ARCHITECTURE_AUDIT.md

Audit of NEBULA as shipped (Phase 1-3 MVP) before the production-hardening pass. Written
before any changes in this round, so the "after" state can be checked against it.

## Strengths (keep these)

- **Provider abstraction is genuinely decoupled.** `Provider.generate()` is the only surface
  `AIRouter` touches; `GeminiProvider` does pure translation. Adding OpenAI/Claude is additive.
- **Tool-calling memory is real**, not regex-based — the model decides what's worth saving.
- **Layering is clean**: routes never touch the DB directly, services never know about HTTP.
- **Docs are honest** about what's live vs. planned — `FEATURES.md`/`ROADMAP.md` already do
  the "no fake features" discipline this audit is reinforcing elsewhere.

## Weaknesses / Risks (ordered by priority)

### P0 — Blocking for any real deployment
1. **No authentication.** Every endpoint is open; there's no concept of a user. This is the
   single biggest gap between "MVP" and "platform" — all other hardening is moot if anyone
   can hit `/api/chat` and burn your Gemini quota.
2. **No data ownership.** `conversations`, `memories`, `tasks`, `preferences` have no
   `user_id`. Even once auth exists, there's nothing to scope queries to a user yet.
3. **No migrations.** `Base.metadata.create_all()` can create a schema but can't evolve one.
   Any production deploy needs version-controlled, reversible schema changes.
4. **No retry/timeout handling in `GeminiProvider`.** A single dropped connection or 429
   currently surfaces as a raw, unhandled exception all the way to the SSE error event.

### P1 — Needed before this could be called "hardened"
5. **No tests at all.** Zero regression protection — every future change is a guess.
6. **No rate limiting / security headers.** Even with auth, nothing stops a single user from
   hammering the chat endpoint, and there's no `Content-Security-Policy`/`X-Frame-Options`/etc.
7. **No structured logging.** Errors are caught and stringified but never logged with context
   (request id, user id, provider, latency) — debugging a production incident would be guesswork.
8. **Repository/service boundary is blurred.** Services currently do both query construction
   *and* business logic. Fine at MVP size; will tangle as Business/Developer/Creator agents
   add their own data needs.

### P2 — Real, but not urgent
9. **No CI, no linting enforced.** Code quality currently depends entirely on care taken
   per-commit, with nothing automated catching regressions.
10. **No command palette / keyboard nav**, despite being in the original brief — cosmetic
    relative to P0/P1, deferred correctly until the foundation underneath it is solid.
11. **`init_db()` is dev-only.** Fine for local single-user use; wrong for anything else.

## What this pass will NOT do (and why)

- **Won't ship a frontend login page yet.** The backend auth system built in this pass is
  real and fully functional (register/login/JWT/password hashing), but wiring a login UI
  with token storage, refresh handling, and protected-route redirects is its own scoped piece
  of work. Shipping a login *form* without that is exactly the "fake feature" this project
  has avoided so far. It's the very next thing to build — now genuinely unblocked.
- **Won't enforce auth on existing routes yet.** Turning on required auth today would break
  the frontend immediately, since it has no token to send (regression — explicitly against
  the rules for this pass). `user_id` columns are added as nullable, auth endpoints are fully
  live, and the enforcement switch is documented as the literal next step.
- **Won't build vector/semantic memory.** Same reasoning as the original MVP: faking semantic
  search without a real embedding pipeline is worse than not having it.
- **Won't write exhaustive test coverage.** This pass adds a real, running test *system*
  (pytest + fixtures + a representative test per layer; vitest + RTL + Playwright configured
  with real example tests) — not 100% coverage, which would be a multi-day effort on its own.

## Priority order for this pass

P0 items 1-4, then P1 items 5-8, then as much of P2 as fits (9 fully, 10 partially via a real
command palette, 11 documented with the migration path).

---

## Follow-up pass: backend correctness fixes (before frontend auth work)

Before starting frontend authentication, a deeper static review of `AIRouter` and
`PreferenceService` (prompted by "local execution validation" — see docs/TESTING.md) found
and fixed real bugs, none of which were caught by the original py_compile/tsc checks since
they were logic bugs, not syntax bugs:

1. **AIRouter: blank assistant messages after hitting the tool-call iteration cap.** Fixed —
   see docs/AI_CORE.md "Tool-call failure recovery".
2. **AIRouter: malformed tool-call arguments crashed the entire SSE stream.** Fixed — same section.
3. **AIRouter: a mid-stream provider failure lost the partial response** that had already
   streamed to the user, instead of persisting it. Fixed — and the fix's *first draft* had a
   second bug (a variable-scoping issue meant the "partial" text being persisted was actually
   empty), caught only because a regression test was written and traced through by hand
   before trusting it. This is the value of the regression-tests requirement, not a formality.
4. **PreferenceService/Preference model: `key` as the sole primary key made two different
   users sharing a preference key structurally impossible** (would raise a DB integrity
   error) and, in the service layer's original lookup logic, could have silently corrupted
   one user's preference with another's write. Fixed at the schema level — surrogate `id` +
   `UNIQUE(user_id, key)` — see docs/DATABASE.md. A composite `(user_id, key)` primary key
   was the first approach tried and rejected once it became clear PostgreSQL requires all
   primary-key columns to be `NOT NULL`, which conflicts with `user_id` staying nullable for
   unauthenticated use.

All four are covered by new regression tests (`test_ai_router.py`, `test_preference_service.py`).

---

## Follow-up pass: Privacy Vault, Memory Engine V2, Agent Framework, Intelligence Router

Real findings from this pass, beyond the features explicitly requested:

1. **`gemini-2.0-flash` (the default model since this project's first version) was shut down
   by Google on 2026-06-01.** Never caught until this pass, because nothing in this sandboxed
   environment can execute a live API call — only static checks were ever possible. Fixed
   after verifying current model names via web search rather than continuing to guess.
2. **SQLite does not enforce foreign keys by default.** Every `ON DELETE CASCADE`/`SET NULL`
   declared across the schema since the very first auth pass would have silently been a no-op
   on SQLite. Caught writing the account-deletion test for the Privacy Vault, fixed with a
   connection-level pragma in `core/database.py`. This means every prior claim in this
   project's docs that "deleting a user cascades to their data" was true in the *schema
   declaration* but would not have been true in *actual SQLite behavior* until this fix.
3. **`update_memory`/`delete_memory`/`update_task`/`delete_task`/conversation retrieval had
   no ownership enforcement at all** before the security-hardening pass that added it — any
   authenticated user could modify or read another user's data by ID. Fixed with explicit
   ownership checks in the service layer, covered by `test_data_isolation.py`.

All three are the kind of bug that "the code compiles and the architecture looks right"
does not catch — they were found by either running a real search against current information,
or by tracing through what a specific test actually needed to prove, not by review alone.
