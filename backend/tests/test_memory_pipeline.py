"""Tests for the memory extraction pipeline's validation and permission gate — see
ai/memory_pipeline.py."""

import pytest

from app.ai.memory_pipeline import MemoryAnalyzer, MemoryPermissionDenied, MemoryPermissionGate


def test_analyzer_fills_in_defaults():
    result = MemoryAnalyzer().analyze({"content": "likes tea"})
    assert result.category == "fact"
    assert result.importance == 3
    assert result.confidence == 1.0
    assert result.source == "user_explicit"


def test_analyzer_uses_provided_values():
    result = MemoryAnalyzer().analyze(
        {"content": "wants to run a marathon", "category": "goal", "importance": 5, "confidence": 0.8, "source": "inferred"}
    )
    assert result.category == "goal"
    assert result.importance == 5
    assert result.confidence == 0.8
    assert result.source == "inferred"


def test_analyzer_rejects_missing_content():
    with pytest.raises(ValueError, match="content"):
        MemoryAnalyzer().analyze({})


def test_analyzer_rejects_invalid_category():
    with pytest.raises(ValueError, match="category"):
        MemoryAnalyzer().analyze({"content": "x", "category": "not_a_real_category"})


def test_analyzer_rejects_out_of_range_importance():
    with pytest.raises(ValueError, match="importance"):
        MemoryAnalyzer().analyze({"content": "x", "importance": 99})


def test_analyzer_rejects_out_of_range_confidence():
    with pytest.raises(ValueError, match="confidence"):
        MemoryAnalyzer().analyze({"content": "x", "confidence": 5.0})


def test_permission_gate_blocks_when_memory_disabled():
    with pytest.raises(MemoryPermissionDenied, match="disabled"):
        MemoryPermissionGate().check(
            memory_enabled=False, agent_can_write_memory=True, domain="personal", agent_memory_domains=["personal"]
        )


def test_permission_gate_blocks_when_agent_cannot_write_memory():
    with pytest.raises(MemoryPermissionDenied, match="permission"):
        MemoryPermissionGate().check(
            memory_enabled=True, agent_can_write_memory=False, domain="personal", agent_memory_domains=["personal"]
        )


def test_permission_gate_blocks_domain_not_in_scope():
    with pytest.raises(MemoryPermissionDenied, match="domain"):
        MemoryPermissionGate().check(
            memory_enabled=True, agent_can_write_memory=True, domain="business", agent_memory_domains=["personal"]
        )


def test_permission_gate_allows_when_everything_checks_out():
    MemoryPermissionGate().check(
        memory_enabled=True, agent_can_write_memory=True, domain="personal", agent_memory_domains=["personal"]
    )  # should not raise
