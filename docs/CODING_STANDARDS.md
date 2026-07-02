# CODING_STANDARDS.md

## Backend (Python / FastAPI)

- Python 3.11+, fully type-hinted, `async def` for all I/O-bound routes/services.
- Layering is one-directional: `routes -> services -> repositories -> models`. Routes never
  touch the DB directly; services never know about HTTP; repositories never contain business
  logic or validation, only query construction (`BaseRepository[Model]` + per-model
  subclasses in `repositories/`). This keeps the service layer reusable by future agents
  directly, not just via HTTP, and keeps query logic in one place per model instead of
  duplicated across every service method that touches it.
- Pydantic models (`schemas/`) are the only types that cross the API boundary — SQLAlchemy
  models (`models/`) never get returned directly from a route.
- One module = one responsibility: a provider only knows how to talk to its API; the router
  only orchestrates; a service only knows its domain (memory, tasks, conversations).
- All env-derived config goes through `core/config.py` (`pydantic-settings`) — no `os.environ`
  scattered through the codebase.
- Naming: `snake_case` for functions/variables, `PascalCase` for classes, files match their
  primary export (`memory_service.py` → `MemoryService`).

## Frontend (TypeScript / Next.js)

- Strict TypeScript (`strict: true`), no `any` without a comment explaining why.
- Server vs. client components: default to server components; `"use client"` only where
  interactivity (state, effects, event handlers) actually requires it — e.g. the chat
  composer, not the whole chat page.
- All backend calls go through `lib/api.ts` — components never call `fetch` directly against
  the backend, so the API contract has one place to change.
- Styling is Tailwind utility classes against the design tokens in `tailwind.config.ts`
  (UI_GUIDELINES.md) — no inline hex colors, no ad hoc spacing values outside the scale.
- Component naming: `PascalCase` files and exports, one component per file, colocated types.

## Both

- No commented-out dead code committed.
- Every public function/endpoint has a one-line docstring explaining *why*, not restating
  *what* the signature already says.
- Errors are handled at the boundary closest to where they're meaningful (provider errors
  caught in the provider, not three layers up).
