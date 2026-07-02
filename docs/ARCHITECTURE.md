# ARCHITECTURE.md

## High-level shape

```
User (browser)
   |
Frontend (Next.js)  ── /chat UI, dashboard, settings
   |  fetch (REST + SSE stream)
   v
Backend (FastAPI)
   |
   |── API layer (routes)        — HTTP contracts, validation (Pydantic schemas), auth extraction
   |── Service layer             — business logic (ConversationService, MemoryService, TaskService)
   |── Repository layer          — query construction only (MemoryRepository, TaskRepository, ...)
   |── AI layer                  — AIRouter -> Agent -> Provider
   |── Data layer                — SQLAlchemy models, DB session
   v
SQLite (dev) / PostgreSQL (prod, via Alembic-managed schema)
```

## Why a Repository layer (added Phase 2/3 hardening)

Services originally constructed SQLAlchemy `select()` statements directly. As `user_id`
scoping was added for auth (Phase 3), every service's queries needed a matching `user_id`
filter — exactly the kind of repeated, easy-to-forget-in-one-place logic a repository layer
exists to centralize. `BaseRepository[Model]` owns query construction; `XService` owns
validation/orchestration and calls the repository. See docs/CODING_STANDARDS.md for the rule
this enforces: repositories never contain business logic, services never build `select()`
statements directly.

## Request lifecycle: a chat message

1. Frontend POSTs `{conversation_id, message}` to `/api/chat`.
2. `ChatRoute` validates input, calls `ConversationService`.
3. `ConversationService` loads conversation history (short-term memory) and asks
   `MemoryService` for relevant long-term memories + preferences.
4. `AIRouter` builds the Personal Assistant agent's system prompt (persona + injected
   memory/preferences context) and tool definitions (`save_memory`, `create_task`).
5. `AIRouter` calls `ProviderRegistry.get_active_provider()` → currently `GeminiProvider`.
6. The provider streams tokens back. If the model emits a tool call, `AIRouter` executes it
   against the real service layer (writes to the DB) and continues the turn.
7. The final assistant message is persisted and streamed to the frontend over SSE.

## Why a Provider abstraction

`Provider` (backend/app/ai/providers/base.py) defines `generate()` and a shared `Tool`/
`ToolCall` data shape. `GeminiProvider` is the only implementation today. Adding OpenAI or
Claude later means writing a new class that satisfies the same interface — no changes to
`AIRouter`, routes, services, or the frontend. Selection is `AI_PROVIDER` in `.env`.

## Why this isn't "just a chatbot"

The chat endpoint is one entry point into a shared system: the same `MemoryService` and
`TaskService` will be called by the Business, Developer, and Creator agents in later phases.
The agent is swappable (different system prompt + tool set); the memory and data layer
underneath it is shared. That's the "AI operating system" property — one brain, many faces.

## Database strategy

SQLAlchemy ORM with `DATABASE_URL` env var. Defaults to local SQLite
(`sqlite:///./nebula.db`) for zero-setup local dev. Swapping to Postgres is a one-line env
change (`postgresql+psycopg://...`) — no model changes needed, since SQLAlchemy abstracts
the dialect. See DATABASE.md.

## Frontend architecture

Next.js App Router, TypeScript, Tailwind. `lib/api.ts` is the single client for talking to
the backend (base URL from `NEXT_PUBLIC_API_URL`). Components are split into `ui/` (generic,
reusable primitives), `chat/` (chat-specific), and `layout/` (shell/nav/sidebar).
