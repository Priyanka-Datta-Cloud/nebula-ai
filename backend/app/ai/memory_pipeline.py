"""Memory extraction pipeline. Formalizes the stages the model already performs implicitly
through the save_memory tool call into named, testable units:

    Conversation -> Memory Analyzer -> Importance Scoring -> Permission Check -> Encrypted Storage

Honest architecture note: "Memory Analyzer" and "Importance Scoring" are NOT separate ML
models or heuristic classifiers running behind the scenes — that would be fake infrastructure
duplicating what the LLM tool call already does. The analysis and scoring genuinely happen
inside the agent's own reasoning: `save_memory`'s tool schema (ai/agents.py) asks the model to
provide `category`, `importance`, `confidence`, and `source` as structured arguments when it
decides something is worth remembering. This module is the *validation and enforcement* layer
around that model-provided judgment — it does not re-derive it. See docs/MEMORY.md.
"""

from dataclasses import dataclass

from app.models.memory import MEMORY_CATEGORIES, MEMORY_SOURCES


class MemoryPermissionDenied(Exception):
    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass
class ExtractedMemory:
    """Validated output of the analysis stage — what the model provided, checked against
    the schema, with safe defaults filled in for anything it omitted."""

    content: str
    category: str
    importance: int
    confidence: float
    source: str


class MemoryAnalyzer:
    """Validates and normalizes the raw tool-call arguments the model provided. This is
    schema validation, not content analysis — the model already did the analysis."""

    def analyze(self, raw_args: dict) -> ExtractedMemory:
        content = raw_args.get("content")
        if not content or not isinstance(content, str):
            raise ValueError("missing or invalid required field 'content'")

        category = raw_args.get("category", "fact")
        if category not in MEMORY_CATEGORIES:
            raise ValueError(f"invalid category '{category}' — must be one of {MEMORY_CATEGORIES}")

        importance = raw_args.get("importance", 3)
        try:
            importance = int(importance)
        except (TypeError, ValueError):
            raise ValueError(f"invalid importance '{importance}' — must be an integer 1-5")
        if not 1 <= importance <= 5:
            raise ValueError(f"importance {importance} out of range — must be 1-5")

        confidence = raw_args.get("confidence", 1.0)
        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            raise ValueError(f"invalid confidence '{confidence}' — must be a number 0.0-1.0")
        if not 0.0 <= confidence <= 1.0:
            raise ValueError(f"confidence {confidence} out of range — must be 0.0-1.0")

        source = raw_args.get("source", "user_explicit")
        if source not in MEMORY_SOURCES:
            raise ValueError(f"invalid source '{source}' — must be one of {MEMORY_SOURCES}")

        return ExtractedMemory(
            content=content, category=category, importance=importance, confidence=confidence, source=source
        )


class MemoryPermissionGate:
    """The real permission check in the pipeline: is memory writing allowed at all for this
    user (their global toggle), and is this agent allowed to write to this memory domain (its
    AgentPermissions — see ai/agent_base.py)? Raises MemoryPermissionDenied rather than
    silently dropping the write, so the caller can surface a clear message."""

    def check(self, *, memory_enabled: bool, agent_can_write_memory: bool, domain: str, agent_memory_domains: list[str]) -> None:
        if not memory_enabled:
            raise MemoryPermissionDenied(
                "Memory is disabled in your privacy settings — nothing was saved. "
                "Re-enable it in Settings if you'd like the assistant to remember things."
            )
        if not agent_can_write_memory:
            raise MemoryPermissionDenied("This agent does not have permission to write memories.")
        if domain not in agent_memory_domains:
            raise MemoryPermissionDenied(
                f"This agent is not permitted to write memories in the '{domain}' domain."
            )
