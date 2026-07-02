# AGENTS.md

Each agent = persona (system prompt) + tools (functions it can call) + memory scope (what it
reads/writes). This file is the spec; `backend/app/ai/agents.py` is the implementation of the
first one.

## PersonalAssistantAgent (live)

**Persona**: A capable, direct personal assistant. Concise by default unless the user's
preferences say otherwise. Proactively offers to remember durable facts (preferences, goals,
ongoing projects) rather than letting them be lost at the end of the conversation, but never
saves something without it being clearly worth persisting.

**Tools**:
- `save_memory(content: str, category: "preference"|"fact"|"goal"|"project")` — writes to
  long-term memory.
- `create_task(title: str, description: str | None, priority: "low"|"medium"|"high", due_date: str | None)`
  — writes a task the user can see in the Tasks view.

**Memory scope**: reads all memory + preferences for context injection; writes via tools only
(never silently).

**Reads on every turn**: last N messages of the active conversation, the 10 most recently
relevant long-term memories, all stored preferences.

## Future agents (designed, not built — Phase 6–8)

### BusinessAgent
Persona: a pragmatic operator/advisor, not a hype-man — gives tradeoffs, not just upside.
Tools (planned): `create_crm_contact`, `log_deal_stage`, `generate_report`, `analyze_metric`.
Memory scope: business-tagged memory only (separate namespace from personal memory).

### DeveloperAgent
Persona: a senior engineer who reads before writing — explains tradeoffs, flags risk.
Tools (planned): `read_repo_file`, `propose_diff`, `run_tests`, `search_codebase`.
Memory scope: project/codebase memory namespace.

### CreatorAgent
Persona: a collaborator with taste — pushes back on generic ideas, asks what makes this one different.
Tools (planned): `save_creative_asset`, `update_content_calendar`, `generate_concept_variations`.
Memory scope: creative-project memory namespace.

### ResearchAgent / PlanningAgent (cross-cutting, used by other agents)
Not user-facing directly — invoked by other agents when a task needs multi-step research or
decomposition into a plan. Planned for Phase 5+.

## Namespacing principle

As agents multiply, memory gets a `domain` tag (`personal`, `business`, `dev`, `creative`).
`PersonalAssistantAgent` only ever reads/writes `domain="personal"` (default today, since it's
the only agent live). This is already reflected in the `Memory` model's `domain` column so
later agents don't require a migration.

## Agent Framework (this pass)

Real infrastructure now exists (`ai/agent_base.py`, `ai/agent_registry.py`), replacing the
previous hardcoded `PersonalAssistantAgent()` instantiation in `AIRouter`:

- `AgentIdentity(name, purpose)` — who the agent is.
- `AgentPermissions(memory_domains, can_write_memory, can_read_memory, allowed_tools)` —
  what it's allowed to do, **enforced**, not just documented. `AIRouter._execute_tool` checks
  every incoming tool call's name against `agent.permissions.allowed_tools` before executing
  it, and `save_memory` specifically goes through `MemoryPermissionGate`, which checks the
  target domain against `agent.permissions.memory_domains`. This is the actual mechanism
  behind "a Developer Agent cannot access personal memories unless explicitly allowed" — not
  a policy statement, a real check that raises `ToolExecutionError` if violated.
- `AgentRegistry` — `AIRouter` resolves its agent via `get_agent_registry().get("personal_assistant")`
  rather than a hardcoded import. Adding a second real agent is "write the class, register it
  in `agent_registry.get_agent_registry()`" — no `AIRouter` changes needed.

**Still exactly one agent ships**: `PersonalAssistantAgent`, migrated onto this base with no
behavior change. Developer/Creator/Business/Research agents are still not built — the
framework existing doesn't create a reason to stub them; they still each need real tools
(a repo reader, a CRM, a research engine, etc.) before they'd be anything more than a prompt.
