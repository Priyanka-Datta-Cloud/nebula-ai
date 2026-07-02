"""Memory retrieval ranking. Replaces pure-recency ordering with a composite score across
relevance, importance, freshness, and category preference — see docs/MEMORY.md.

Honest scope: "relevance" here is lexical (word-overlap) similarity between the current
message and each memory's content, not semantic/embedding-based similarity. That's a real,
computable signal today with zero new infrastructure; true semantic search needs an embedding
model and vector index, which remains explicitly deferred — see docs/MEMORY.md "Why no vector
memory yet". This is a genuine algorithmic improvement over pure recency, not a placeholder
for the real thing — it's just not the *final* thing.
"""

import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from app.models.memory import Memory

_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "i", "you", "me", "my", "to", "of", "in",
    "on", "for", "and", "or", "it", "that", "this", "with", "as", "be", "at", "do", "does",
    "what", "how", "when", "where", "can", "will", "would", "should", "please", "have", "has",
}


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9']+", text.lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 2}


def _lexical_relevance(query: str, content: str) -> float:
    """Jaccard-style overlap between query and memory content token sets. 0.0-1.0."""
    query_tokens = _tokenize(query)
    content_tokens = _tokenize(content)
    if not query_tokens or not content_tokens:
        return 0.0
    overlap = query_tokens & content_tokens
    union = query_tokens | content_tokens
    return len(overlap) / len(union) if union else 0.0


def _freshness(updated_at: datetime, half_life_days: float = 30.0) -> float:
    """Exponential decay: a memory updated today scores 1.0, one from `half_life_days` ago
    scores 0.5, and so on. Keeps old-but-still-true facts from disappearing entirely while
    favoring recently-reinforced ones."""
    now = datetime.now(timezone.utc)
    updated = updated_at if updated_at.tzinfo else updated_at.replace(tzinfo=timezone.utc)
    age_days = max((now - updated).total_seconds() / 86400.0, 0.0)
    return math.exp(-age_days * math.log(2) / half_life_days)


# Memories the user has explicitly told the agent to remember (preferences, standing
# instructions) are weighted slightly higher than incidental facts — see docs/MEMORY.md.
_CATEGORY_WEIGHT = {
    "preference": 1.15,
    "instruction": 1.15,
    "goal": 1.05,
    "project": 1.05,
    "skill": 1.0,
    "knowledge": 1.0,
    "fact": 1.0,
}


@dataclass
class ScoredMemory:
    memory: Memory
    score: float
    relevance: float
    freshness: float


class RankedMemoryRetriever:
    """Composite ranking: relevance (lexical overlap with the query) + importance (agent-set,
    1-5) + freshness (recency decay) + category weight. Weights are tunable constants below,
    not learned — this is a heuristic ranker, documented as such."""

    RELEVANCE_WEIGHT = 0.45
    IMPORTANCE_WEIGHT = 0.35
    FRESHNESS_WEIGHT = 0.20

    def rank(self, query: str, memories: list[Memory], limit: int) -> list[Memory]:
        scored: list[ScoredMemory] = []
        for memory in memories:
            relevance = _lexical_relevance(query, memory.content)
            freshness = _freshness(memory.updated_at)
            importance_normalized = (memory.importance - 1) / 4.0  # 1-5 -> 0.0-1.0
            base_score = (
                self.RELEVANCE_WEIGHT * relevance
                + self.IMPORTANCE_WEIGHT * importance_normalized
                + self.FRESHNESS_WEIGHT * freshness
            )
            category_weight = _CATEGORY_WEIGHT.get(memory.category, 1.0)
            score = base_score * category_weight * memory.confidence
            scored.append(ScoredMemory(memory=memory, score=score, relevance=relevance, freshness=freshness))

        scored.sort(key=lambda s: s.score, reverse=True)
        return [s.memory for s in scored[:limit]]
