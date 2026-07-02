"""The Provider interface. Every AI vendor integration implements this and nothing else in
the codebase needs to know vendor-specific request/response shapes. See docs/AI_CORE.md."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Literal


@dataclass
class Message:
    """A single turn in a conversation, in NEBULA's generic shape. `tool_call` is set on an
    assistant turn that invoked a function, so providers can replay it faithfully when a
    tool-result turn follows (required by Gemini's and most function-calling protocols)."""

    role: Literal["user", "assistant", "tool"]
    content: str
    tool_name: str | None = None
    tool_call: "ToolCall | None" = None


@dataclass
class ToolParameter:
    name: str
    type: Literal["string", "number", "boolean"]
    description: str
    required: bool = True
    enum: list[str] | None = None


@dataclass
class Tool:
    """A function the model is allowed to call. Providers translate this into their own
    function-calling schema (Gemini's functionDeclarations, OpenAI's tools, etc.)."""

    name: str
    description: str
    parameters: list[ToolParameter] = field(default_factory=list)


@dataclass
class ToolCall:
    name: str
    arguments: dict[str, Any]


@dataclass
class ProviderChunk:
    """One streamed unit from a provider: either a text delta or a tool call, never both."""

    text: str | None = None
    tool_call: ToolCall | None = None
    finished: bool = False


class Provider(ABC):
    """Implement this once per AI vendor. AIRouter only ever talks to this interface."""

    @abstractmethod
    async def generate(
        self,
        messages: list[Message],
        system_prompt: str,
        tools: list[Tool] | None = None,
        model: str | None = None,
    ) -> AsyncIterator[ProviderChunk]:
        """Streams the model's response. Yields text chunks and/or tool calls. Raises a
        subclass of ProviderError (see errors.py) on failure — never a bare/generic
        exception, so callers can distinguish retryable from non-retryable failures.
        `model`: optional override of the provider's default model — used by the
        intelligence router (ai/model_router.py) to pick a faster/cheaper or more capable
        model per-request without needing a whole second Provider instance."""
        raise NotImplementedError

    async def health_check(self) -> bool:
        """Cheap liveness probe, used by /api/health. Default: assume healthy if not
        overridden — a real provider should override this with an actual low-cost check
        (see GeminiProvider.health_check for the reference implementation)."""
        return True

    def model_for_tier(self, tier: str) -> str | None:
        """Maps an abstract capability tier ("fast" | "advanced") to a real model name for
        this provider. Default: None, meaning "no tiering, use whatever generate() defaults
        to" — a provider only needs to override this if it actually has multiple models to
        route between (see GeminiProvider.model_for_tier). Part of the base interface, not
        Gemini-specific, so ai/model_router.py works generically across any future provider."""
        return None
