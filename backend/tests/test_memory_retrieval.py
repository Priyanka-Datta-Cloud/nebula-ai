"""Tests for ranked memory retrieval — see ai/memory_retrieval.py."""

from datetime import datetime, timedelta, timezone

from app.ai.memory_retrieval import RankedMemoryRetriever
from app.models.memory import Memory


def _memory(content, importance=3, confidence=1.0, category="fact", days_old=0):
    return Memory(
        id=content[:8],
        domain="personal",
        category=category,
        content=content,
        importance=importance,
        confidence=confidence,
        created_at=datetime.now(timezone.utc) - timedelta(days=days_old),
        updated_at=datetime.now(timezone.utc) - timedelta(days=days_old),
    )


def test_relevance_ranks_matching_content_higher():
    memories = [
        _memory("the user enjoys hiking in the mountains on weekends"),
        _memory("the user's favorite pizza topping is mushroom"),
    ]
    ranked = RankedMemoryRetriever().rank("tell me about hiking and mountains", memories, limit=2)
    assert ranked[0].content.startswith("the user enjoys hiking")


def test_higher_importance_ranks_higher_when_relevance_tied():
    memories = [
        _memory("fact A", importance=1),
        _memory("fact B", importance=5),
    ]
    ranked = RankedMemoryRetriever().rank("", memories, limit=2)
    assert ranked[0].content == "fact B"


def test_fresher_memory_ranks_higher_when_otherwise_tied():
    memories = [
        _memory("old fact", days_old=200),
        _memory("new fact", days_old=0),
    ]
    ranked = RankedMemoryRetriever().rank("", memories, limit=2)
    assert ranked[0].content == "new fact"


def test_limit_is_respected():
    memories = [_memory(f"fact {i}") for i in range(20)]
    ranked = RankedMemoryRetriever().rank("", memories, limit=5)
    assert len(ranked) == 5


def test_preference_category_gets_a_boost():
    memories = [
        _memory("random trivia fact", category="fact", importance=3),
        _memory("prefers dark mode", category="preference", importance=3),
    ]
    ranked = RankedMemoryRetriever().rank("", memories, limit=2)
    assert ranked[0].content == "prefers dark mode"
