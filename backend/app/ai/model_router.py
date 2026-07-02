"""Intelligence routing: picks which model tier ("fast" vs "advanced") should handle a given
request, based on a real heuristic complexity signal computed from the message itself.

Honest scope: today this routes between two real Gemini models (see
core/config.py gemini_model_fast/gemini_model_advanced) — not across vendors. The interface
is vendor-agnostic (`Provider.model_for_tier()` is part of the base Provider ABC, not
Gemini-specific), so adding OpenAI/Claude/a local model as a second real routable option is
"implement model_for_tier() on that Provider and register it" — no changes needed here. What
this module deliberately does NOT do: route across multiple *vendors* simultaneously (no
OpenAI/Claude keys configured, nothing to route to), or run a "council" of multiple models on
one query (real cost/latency multiplication with no evaluation harness to justify it — see
docs/AI_CORE.md "Intelligence routing" for the fuller reasoning). See docs/AI_CORE.md.
"""

import re
from dataclasses import dataclass

from app.ai.providers.base import Provider

# Heuristic, not learned — a real signal computable with zero new infrastructure. A message
# is routed to the "advanced" tier if it shows signs of needing deeper reasoning: it's long,
# contains code, asks a multi-part question, or uses language associated with analysis/design
# work rather than a quick factual question.
_ADVANCED_KEYWORDS = (
    "architecture", "analyze", "analysis", "research", "strategy", "compare", "comparison",
    "refactor", "design", "in depth", "in-depth", "comprehensive", "trade-off", "tradeoff",
    "explain why", "step by step", "step-by-step", "optimize", "debug", "algorithm",
    "prove", "derive", "evaluate", "critique", "plan out",
)
_LONG_MESSAGE_THRESHOLD = 600  # characters
_MULTI_PART_QUESTION_THRESHOLD = 3  # question marks


@dataclass(frozen=True)
class RoutingDecision:
    tier: str  # "fast" | "advanced"
    reasons: tuple[str, ...]


class ComplexityAnalyzer:
    def score(self, message: str) -> RoutingDecision:
        reasons: list[str] = []
        text = message.lower()

        if len(message) > _LONG_MESSAGE_THRESHOLD:
            reasons.append("long message")
        if "```" in message:
            reasons.append("contains a code block")
        if text.count("?") >= _MULTI_PART_QUESTION_THRESHOLD:
            reasons.append("multi-part question")
        matched_keywords = [kw for kw in _ADVANCED_KEYWORDS if kw in text]
        if matched_keywords:
            reasons.append(f"advanced-reasoning language ({', '.join(matched_keywords[:3])})")

        if reasons:
            return RoutingDecision(tier="advanced", reasons=tuple(reasons))
        return RoutingDecision(tier="fast", reasons=("short, direct request",))


class ModelRouter:
    """Combines the complexity analyzer with the active provider's tier->model mapping.
    AIRouter uses this once per incoming message to pick a model, and again (forced to
    "fast") if the advanced-tier call fails before streaming any content — see
    ai/router.py `_stream_turn` for the fallback mechanics."""

    def __init__(self, provider: Provider) -> None:
        self.provider = provider
        self.analyzer = ComplexityAnalyzer()

    def select(self, message: str) -> tuple[str | None, RoutingDecision]:
        decision = self.analyzer.score(message)
        model = self.provider.model_for_tier(decision.tier)
        return model, decision
