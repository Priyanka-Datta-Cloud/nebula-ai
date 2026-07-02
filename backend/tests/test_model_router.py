"""Tests for complexity-based model routing — see ai/model_router.py."""

from app.ai.model_router import ComplexityAnalyzer, ModelRouter
from app.ai.providers.base import Provider


class _StubProvider(Provider):
    async def generate(self, messages, system_prompt, tools=None, model=None):
        yield  # pragma: no cover - not exercised in these tests

    def model_for_tier(self, tier):
        return {"fast": "stub-fast-model", "advanced": "stub-advanced-model"}.get(tier)


def test_short_simple_message_routes_to_fast():
    decision = ComplexityAnalyzer().score("what's the weather like today")
    assert decision.tier == "fast"


def test_long_message_routes_to_advanced():
    decision = ComplexityAnalyzer().score("x" * 700)
    assert decision.tier == "advanced"
    assert "long message" in decision.reasons


def test_code_block_routes_to_advanced():
    decision = ComplexityAnalyzer().score("can you fix this?\n```python\nprint(1)\n```")
    assert decision.tier == "advanced"


def test_advanced_keyword_routes_to_advanced():
    decision = ComplexityAnalyzer().score("can you help me design the architecture for this service")
    assert decision.tier == "advanced"


def test_multi_part_question_routes_to_advanced():
    decision = ComplexityAnalyzer().score("what is this? why does it work? how do I use it?")
    assert decision.tier == "advanced"


def test_model_router_resolves_real_model_name():
    router = ModelRouter(_StubProvider())
    model, decision = router.select("what's 2+2")
    assert decision.tier == "fast"
    assert model == "stub-fast-model"

    model, decision = router.select("design a scalable architecture for this")
    assert decision.tier == "advanced"
    assert model == "stub-advanced-model"
