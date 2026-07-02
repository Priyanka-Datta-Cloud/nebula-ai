"""Tests for the agent registry and permission model — see ai/agent_base.py, agent_registry.py."""

import pytest

from app.ai.agent_registry import AgentNotFoundError, AgentRegistry, get_agent_registry


def test_personal_assistant_is_registered():
    registry = get_agent_registry()
    agent = registry.get("personal_assistant")
    assert agent.identity.name == "personal_assistant"
    assert "save_memory" in agent.permissions.allowed_tools
    assert "create_task" in agent.permissions.allowed_tools
    assert agent.permissions.memory_domains == ("personal",)


def test_unknown_agent_raises():
    registry = get_agent_registry()
    with pytest.raises(AgentNotFoundError):
        registry.get("nonexistent_agent")


def test_registry_list_agents():
    registry = get_agent_registry()
    names = [a.identity.name for a in registry.list_agents()]
    assert "personal_assistant" in names


def test_empty_registry_has_no_agents():
    empty = AgentRegistry()
    assert empty.list_agents() == []
