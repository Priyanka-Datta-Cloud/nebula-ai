# NEBULA — Master Document

NEBULA is an AI Operating System: a single intelligence layer (memory + reasoning + tools)
that multiple specialized "modules" plug into — Personal Assistant, Business AI, Developer AI,
Creator AI. The modules are not separate apps; they are different *agents* (system prompts +
tool sets) sharing one router, one memory store, and one conversation history.

## Document Index

| Doc | Purpose |
|---|---|
| VISION.md | Why NEBULA exists, who it's for, what it is not |
| ROADMAP.md | Phased build plan and current status |
| ARCHITECTURE.md | System design, data flow, request lifecycle |
| FEATURES.md | Feature inventory by status (live / planned / future) |
| AI_CORE.md | Provider abstraction, AI Router, agent design |
| AGENTS.md | Agent definitions — persona, tools, memory scope |
| MEMORY.md | Short-term vs long-term memory, schema, retrieval strategy |
| DATABASE.md | Schema, migrations strategy, Postgres migration path |
| API_SPEC.md | REST endpoints, request/response contracts |
| SECURITY.md | Secrets handling, auth status, threat model for this phase |
| DEPLOYMENT.md | How to run locally, how to deploy later |
| UI_GUIDELINES.md | Design tokens, component rules, motion principles |
| CODING_STANDARDS.md | Conventions for backend and frontend code |

## Current Phase

**Phase 1–3 of 9** (see ROADMAP.md): Foundation, premium UI shell, and a working AI chat
system for the Personal Assistant module, backed by Gemini through a provider abstraction
layer. Business AI, Developer AI, and Creator AI are designed-for but not yet built — see
FEATURES.md for what's real today vs. what's planned.

## Ground Rule

Nothing in this codebase is a placeholder that *looks* functional but isn't. If a feature
isn't built yet, it doesn't appear in the UI as a clickable dead end — it's absent, and its
status is tracked in FEATURES.md instead.
