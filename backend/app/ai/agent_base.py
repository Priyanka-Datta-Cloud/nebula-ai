"""Real agent framework infrastructure: identity, permissions, and the base Agent interface
every agent (today: just PersonalAssistantAgent) must implement. See docs/AGENTS.md.

No agent ships in this codebase with a personality prompt and no real, working tools — an
agent like that would be exactly the "fake feature" this project has refused to ship
throughout. This module is infrastructure; docs/AGENTS.md documents which agents are real
today and what each additional one needs before it can exist for real.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.ai.providers.base import Tool
from app.models.memory import Memory
from app.models.user_preference import Preference


@dataclass(frozen=True)
class AgentIdentity:
    name: str
    purpose: str


@dataclass(frozen=True)
class AgentPermissions:
    """What this agent is allowed to do. Enforced by AIRouter, not by convention — see
    AIRouter._execute_tool_safely and memory_pipeline.MemoryPermissionGate."""

    # Which memory domains this agent may read/write. A future DeveloperAgent scoped to
    # domain="dev" could not read domain="personal" memories even if it wanted to — this is
    # the real mechanism behind "Developer Agent cannot access personal memories unless
    # explicitly allowed."
    memory_domains: tuple[str, ...]
    can_write_memory: bool = True
    can_read_memory: bool = True
    # Tool names this agent may invoke. AIRouter checks incoming tool_call.name against this
    # before execution — an agent's own `tools` list should be a subset of this, but this is
    # the actual enforced gate, not just the schema advertised to the model.
    allowed_tools: tuple[str, ...] = field(default_factory=tuple)


class Agent(ABC):
    """Base interface every agent implements. Not a dataclass — subclasses hold real state
    (their Tool definitions) and behavior (system prompt construction)."""

    identity: AgentIdentity
    permissions: AgentPermissions
    tools: list[Tool]

    @abstractmethod
    def build_system_prompt(self, memories: list[Memory], preferences: list[Preference]) -> str:
        """Builds the persona + injected context. See MEMORY.md for what's injected and why."""
        raise NotImplementedError

    @property
    def domain(self) -> str:
        """Convenience: an agent's primary memory domain is its first permitted domain.
        Agents with multiple memory_domains should not rely on this — it's a shorthand for
        the common single-domain case (every agent today)."""
        return self.permissions.memory_domains[0]
