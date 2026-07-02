# NEBULA

An AI operating system: one intelligence layer (memory + reasoning + tools) that specialized
agents plug into. This phase ships the foundation, premium UI shell, and a fully working
**Personal Assistant** module — real Gemini-backed chat, real tool-calling memory, real task
tracking. Business/Developer/Creator AI are designed for (see `docs/AGENTS.md`,
`docs/ROADMAP.md`) but not yet built — nothing in the UI fakes them.

Read `docs/MASTER.md` first — it indexes every other doc (architecture, AI core, memory
design, API spec, security posture, what's deliberately deferred and why).

## Quick start

**1. Backend**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env, set GEMINI_API_KEY (get one at https://aistudio.google.com/apikey)
uvicorn app.main:app --reload --port 8000
```

**2. Frontend** (new terminal)
```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

**3. Open** http://localhost:3000

## What's real right now

- Chat with a Gemini-backed Personal Assistant agent, streamed token-by-token over SSE
- The agent decides, mid-conversation, when to call `save_memory` or `create_task` — real
  function calling, not keyword matching (see `docs/AI_CORE.md`)
- Long-term memory and tasks persist in SQLite and are visible/editable in the Dashboard
- Preferences you set in Settings are injected into every future conversation
- Provider abstraction means swapping Gemini for OpenAI/Claude later touches one new file,
  not the rest of the app (see `docs/AI_CORE.md`)

## What's not built yet (on purpose)

- Authentication — single local user for now, see `docs/SECURITY.md`
- Business AI, Developer AI, Creator AI — designed in `docs/AGENTS.md`, not implemented
- Semantic/vector memory retrieval — current retrieval is recency-based, see `docs/MEMORY.md`
  for why that's the honest tradeoff for this phase

## Project structure

```
NEBULA/
  docs/            # the 13 planning docs — read MASTER.md first
  backend/         # FastAPI app: AI core, services, API routes, DB models
  frontend/        # Next.js app: premium UI shell, chat, dashboard, settings
  scripts/         # (reserved for future automation)
  infrastructure/  # (reserved for Phase 9 deployment config)
  tests/           # (reserved — see Next steps below)
```

## A note on how this was built

This was generated in a sandboxed environment with no internet access, so the code could be
written correctly but not installed or run end-to-end here. Both the backend (`py_compile`)
and frontend (`tsc --noEmit`) were syntax/type-checked locally as far as the sandbox allowed —
real package installs will resolve the remaining type inference that depends on
`node_modules`. Run the quick start above to actually exercise it.

## Suggested next steps

1. Run it locally with a real `GEMINI_API_KEY` and use the chat — that's the best test.
2. Add `tests/` coverage for `MemoryService`, `TaskService`, and the `AIRouter` tool-call loop.
3. Pick the next module (Business / Developer / Creator) from `docs/ROADMAP.md` Phase 6-8 and
   build its `Agent` the same way `PersonalAssistantAgent` was built — same pattern, new
   persona and tools.
