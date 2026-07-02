# MEMORY.md

## Two tiers

**Short-term memory** = conversation history. Stored as `Message` rows linked to a
`Conversation`. Passed in full (up to a token budget) to the provider on every turn.

**Long-term memory** = durable facts about the user, stored as `Memory` rows, independent of
any single conversation. Survives across sessions and (eventually) across agents.

## Memory schema

```
Memory
  id
  domain        # "personal" | "business" | "dev" | "creative" (namespacing, see AGENTS.md)
  category       # "preference" | "fact" | "goal" | "project"
  content        # the actual fact, in plain text
  created_at
  updated_at
```

## How memory gets written

Only via the `save_memory` tool, called by the model itself mid-conversation (see AI_CORE.md
for why this is tool-calling, not regex). The user can also view/edit/delete memories directly
in Settings — memory is never a black box.

## How memory gets read (retrieval strategy — current vs. future)

**Current (honest MVP)**: every chat turn injects the user's full preference set (small,
bounded) plus the 10 most-recently-updated memories. This is recency-based, not semantic.
It's deliberately simple because:
1. It requires no embedding provider or vector database — one less dependency to get wrong
   before the rest of the system has been used.
2. For a single user with a memory store in the tens-to-low-hundreds of entries, recency is a
   reasonable approximation of relevance.

**Future (Phase 4 follow-up)**: a `MemoryRetriever` interface already sits between
`AIRouter` and the memory table specifically so this can change without touching callers:

```python
class MemoryRetriever(ABC):
    async def relevant(self, query: str, domain: str, limit: int) -> list[Memory]: ...
```

`RecencyMemoryRetriever` is the implementation today. A future `VectorMemoryRetriever`
(pgvector or Chroma + an embedding model) implements the same interface — `AIRouter` doesn't
change at all when that lands.

## Why no vector memory yet

Building "vector memory" with no real embedding pipeline behind it — e.g. fake cosine
similarity over un-embedded text — would be exactly the kind of fake feature this build is
explicitly avoiding. The interface is ready; the real implementation is honestly deferred.

## Memory Engine V2 (this pass)

Extended `Memory` with `importance` (1-5), `confidence` (0.0-1.0), `source`
("user_explicit"|"inferred"|"manual"), and `agent_shareable` (bool) — see
`models/memory.py`. Categories expanded to preference/fact/goal/project/skill/knowledge/
instruction.

**Extraction pipeline** (`ai/memory_pipeline.py`) formalizes what was always happening
implicitly through the `save_memory` tool call into named stages — but honestly: the
"Analyzer" and "Importance Scoring" stages are the model's own judgment (it provides
`category`/`importance`/`confidence` as structured tool arguments), not a separate ML
classifier. This module *validates* that judgment against the schema and enforces the
permission gate; it doesn't re-derive it. Building a second, separate classification model to
double-check the LLM's own structured output would be redundant infrastructure, not a real
improvement.

**Retrieval ranking** (`ai/memory_retrieval.py`, `RankedMemoryRetriever`) replaced pure
recency with a composite score: relevance (lexical/word-overlap match with the current
message — not semantic/embedding-based, see "Why no vector memory yet" above, still true) +
importance + freshness (exponential decay) + a small category weight (preferences/
instructions rank slightly higher, since they're usually most relevant to shaping responses).
Runs over a bounded candidate pool (100 most-recently-updated rows per domain) rather than the
full table, so it stays cheap as memory grows.

**Permission gate**: a global `memory_enabled` preference (default on) blocks all memory
writes when disabled — checked in `MemoryPermissionGate`, enforced server-side in
`AIRouter._execute_tool`, not just hidden in a UI. See docs/PRIVACY.md "Memory controls".
