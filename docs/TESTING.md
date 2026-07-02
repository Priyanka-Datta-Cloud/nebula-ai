# TESTING.md

## Backend — pytest

```bash
cd backend
source .venv/bin/activate
pip install -r requirements.txt
pytest                    # run all tests
pytest --cov=app          # with coverage
pytest tests/test_auth_service.py -v   # a single file, verbose
```

### What's covered (Phase 4, this pass)

| File | Layer | What it tests |
|---|---|---|
| `test_repositories.py` | Repository | Query construction in isolation |
| `test_memory_service.py` | Service | Memory CRUD, recency retrieval, user isolation |
| `test_task_service.py` | Service | Task CRUD, status filtering |
| `test_auth_service.py` | Service | Registration, login, password hashing, JWT round-trip |
| `test_gemini_provider.py` | Provider | Message/tool translation, retry-then-succeed, retry-exhaustion, health check — all with `httpx` mocked, no real network/API key needed |
| `test_api_auth.py` | API (HTTP) | Register→me round trip, 401 on missing token, 409 on duplicate email |
| `test_api_tasks_and_memory.py` | API (HTTP) | Create/list/delete over real HTTP against the FastAPI app |
| `test_api_health.py` | API (HTTP) | Health endpoints respond with the expected shape |

Every test runs against an isolated in-memory SQLite DB (`conftest.py`'s `db_session`
fixture) — no test touches a real database file or a real Gemini API key.

### What's NOT covered yet

Full coverage of `AIRouter`'s tool-calling loop end-to-end (it's exercised indirectly via the
Gemini provider tests and the API tests, but there's no dedicated test that drives a multi-turn
tool-call conversation through `AIRouter` itself). Worth adding before Business/Developer/Creator
agents are built on the same pattern.

## Frontend — Vitest + React Testing Library

```bash
cd frontend
npm install
npm run test         # run once
npm run test:watch   # watch mode
```

### What's covered (Phase 4, this pass)

| File | What it tests |
|---|---|
| `MessageBubble.test.tsx` | Renders user vs. assistant messages correctly, avatar visibility |
| `ToolCallBadge.test.tsx` | Correct human-readable label per tool, renders nothing for unknown tools |
| `ChatComposer.test.tsx` | Enter-to-send, empty-message guard, disabled state while streaming |
| `NebulaCore.test.tsx` | Size prop applies, animation classes apply only when requested |
| `api.test.ts` | SSE parsing logic in `streamChat` — conversation/token/tool_call/done events, error on non-200 |

## Frontend — Playwright (E2E)

```bash
cd frontend
npx playwright install   # one-time browser download
npm run test:e2e
```

Requires both the backend (`uvicorn app.main:app --reload --port 8000`) and frontend
(`npm run dev`) running locally first — this pass does not add auto-start/teardown for E2E
runs, since that's an orchestration script, not a testing-framework concern; see
`playwright.config.ts` for where that would plug in (`webServer` option) if added later.

`tests/e2e/smoke.spec.ts` covers: landing page renders and links to chat, chat page shows the
correct empty state and composer behavior, dashboard renders its sections, settings accepts
input. These are smoke tests — they verify pages render and are interactive, not full
conversation flows (which would need a live Gemini key and aren't suitable for CI).

## Honest note on verification in this build environment

This pass was written in a sandboxed environment with no network access, so none of the test
suites above were actually executed here — `pip install`/`npm install` can't reach PyPI/npm.
Every backend file was verified with `python -m py_compile` (real syntax check) and every
frontend file with `tsc --noEmit` (real type check, modulo the expected noise from
`node_modules` not being installed — see inline comments in test files for what's actually
been reasoned through vs. what needs a real run to confirm). Running `pytest` and
`npm run test` locally, with dependencies actually installed, is the real verification step —
do that before trusting this pass in CI.
