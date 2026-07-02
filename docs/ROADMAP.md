# ROADMAP.md

Status legend: ✅ done · 🟡 partial (see notes) · 🔜 designed, not built · ⬜ not started

## Phase 1 — Foundation
✅ Folder structure, docs, backend skeleton, frontend skeleton, env-based config

## Phase 2 — Premium UI
✅ Design tokens, layout shell, landing page, dashboard shell, command-palette-ready structure

## Phase 3 — AI Chat System
✅ Provider abstraction, Gemini provider, AI Router, chat endpoint + streaming UI, tool-calling
   (save_memory, create_task) wired end to end

## Phase 4 — Memory System
✅ Long-term memory CRUD + DB schema, now with `user_id` scoping ready for auth
🔜 Vector/embedding-based semantic retrieval (current retrieval is recency + keyword based —
   see MEMORY.md for why this is the honest MVP version, not the final one)

## Phase 5 — Agents (multi-agent framework)
✅ Single agent (Personal Assistant) live, using the full Agent pattern (persona + tools + memory scope)
🔜 Business / Developer / Creator / Research / Planning agents — same pattern, new prompts + tools

## Phase 6 — Business AI
⬜ CRM, dashboard, analytics, AI business advisor, Marketing/Sales/Finance/Ops agents

## Phase 7 — Developer AI
⬜ Codebase analyzer, AI debugger, architecture planner, git assistant

## Phase 8 — Creator AI
⬜ Writing/design/media studio, creative memory, content calendar

## Phase 9 — Deployment
🟡 **Auth backend**: register/login/JWT/password hashing — fully built (docs/AUTH.md).
   **Auth enforcement + frontend login UI**: not built — literal next step, see AUTH.md.
🟡 **Database migrations**: Alembic wired up, initial schema migration written
   (`migrations/versions/0001_initial_schema.py`). Postgres driver installed
   (`asyncpg`/`psycopg2-binary`); switching `DATABASE_URL` is the only remaining step.
🟡 **Testing**: pytest (backend) and Vitest/RTL/Playwright (frontend) are set up with real,
   representative tests per layer — not exhaustive coverage. See docs/TESTING.md.
✅ **AI provider hardening**: retries, timeouts, structured errors, structured logging,
   health checks — see docs/AI_CORE.md.
⬜ Rate limiting on NEBULA's own API, security headers, CI/CD, hosting — see
   docs/ARCHITECTURE_AUDIT.md for the prioritized list of what's left.

## Explicitly deferred (and why)
- **Frontend login/auth UI**: the backend is fully functional; wiring token storage, refresh,
  and protected routes is scoped separately — see docs/AUTH.md "Wiring the frontend".
- **Auth enforcement on existing routes**: switching `get_current_user_optional` to
  `get_current_user` today would break the frontend, which has no token to send yet.
- **Vector memory**: would require committing to an embedding provider and vector store
  before the rest of the architecture has proven itself. The retrieval interface is already
  abstracted so swapping in pgvector/Chroma later doesn't touch calling code.
- **API rate limiting / security headers**: real work, correctly sequenced after auth
  enforcement exists (so limits can be keyed by user, not just IP) — tracked for the next pass.
