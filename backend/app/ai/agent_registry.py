"""Agent registry. Real infrastructure for agent lookup/selection — today it holds exactly
one agent (PersonalAssistantAgent), but AIRouter resolves its agent through this registry
rather than hardcoding the class, so adding a second real agent later is "register it here",
not "rewrite the router". See docs/AGENTS.md."""

from app.ai.agent_base import Agent


class AgentNotFoundError(Exception):
    pass


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, Agent] = {}

    def register(self, agent: Agent) -> None:
        self._agents[agent.identity.name] = agent

    def get(self, name: str) -> Agent:
        if name not in self._agents:
            raise AgentNotFoundError(f"No agent registered as '{name}'")
        return self._agents[name]

    def list_agents(self) -> list[Agent]:
        return list(self._agents.values())


_registry: AgentRegistry | None = None


def get_agent_registry() -> AgentRegistry:
    """Lazily builds and caches the singleton registry, registering every real agent this
    codebase ships. Adding a new agent = write the class, add one line here."""
    global _registry
    if _registry is None:
        from app.ai.agents import PersonalAssistantAgent

        _registry = AgentRegistry()
        _registry.register(PersonalAssistantAgent())
    return _registry
