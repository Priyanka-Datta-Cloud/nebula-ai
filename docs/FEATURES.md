# FEATURES.md

Status legend: ✅ Live and real · 🔜 Designed, scaffolded, not built · ⬜ Not started

## Personal Assistant (this phase's deep module)
- ✅ Real-time AI chat (Gemini, streaming)
- ✅ Conversation history (persisted, multi-conversation)
- ✅ Long-term memory (model-initiated via tool-calling: the agent decides to call
  `save_memory` when you tell it something worth remembering — not keyword-matched)
- ✅ User preferences (explicit settings, injected into every chat's system prompt)
- ✅ Task creation from conversation (agent calls `create_task` tool)
- ✅ Task list view/management (CRUD)
- 🔜 Daily planner / calendar view
- 🔜 Smart reminders (needs a notification/scheduling layer)
- 🔜 Personal knowledge base browsing UI (data model exists via memory; no dedicated UI yet)

## Cross-cutting AI Core
- ✅ Provider abstraction (`Provider` interface)
- ✅ Gemini provider (production)
- 🔜 OpenAI provider, Anthropic provider, local model provider
- ✅ AI Router (agent selection point — currently routes only to Personal Assistant)
- 🔜 Multi-agent routing (Business / Developer / Creator / Research / Planning agents)
- 🔜 Vector/semantic memory retrieval (current retrieval: recency + simple relevance, see MEMORY.md)

## Business AI
⬜ Not started. CRM, dashboard, analytics, AI business advisor, Marketing/Sales/Finance/Ops agents.

## Developer AI
⬜ Not started. Codebase analyzer, AI debugger, architecture planner, git assistant, test assistant.

## Creator AI
⬜ Not started. Writing/design/media studio, creative memory, content calendar.

## Platform
- ✅ Premium UI shell (landing, dashboard, chat, settings)
- ✅ Backend authentication (register/login/JWT/password hashing) — see docs/AUTH.md
- 🔜 Frontend login UI + auth enforcement on data routes (backend is ready; not yet wired)
- 🔜 Multi-user support (backend data model ready via `user_id`; not enforced yet)
- ✅ Database migrations (Alembic, initial schema committed)
- ✅ Repository pattern (query construction separated from service business logic)
- ✅ AI provider hardening: retries, timeouts, structured errors, structured logging, health checks
- ✅ Backend test suite (pytest) — repository/service/provider/API layers
- ✅ Frontend test suite (Vitest + RTL for components, Playwright for E2E smoke tests)
- ⬜ Command palette (designed for in UI_GUIDELINES.md, not implemented)
- ⬜ API rate limiting, security headers, CI/CD, hosting/deployment config
