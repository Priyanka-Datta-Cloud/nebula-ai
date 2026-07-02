"""Agent implementations. PersonalAssistantAgent is the only agent this codebase ships —
see docs/AGENTS.md for why Developer/Creator/Business/Research agents aren't stubbed in here:
none of them have real tools yet, and an agent with a persona and nothing to actually do is
exactly the "fake feature" this project refuses to ship."""

from app.ai.agent_base import Agent, AgentIdentity, AgentPermissions
from app.ai.providers.base import Tool, ToolParameter
from app.models.memory import MEMORY_CATEGORIES, MEMORY_SOURCES, Memory
from app.models.user_preference import Preference

_BASE_PERSONA = """You are NEBULA, a capable and direct personal assistant. You are concise \
by default. You help the user manage tasks, think through decisions, and keep track of what \
matters to them over time.

You have two tools:
- save_memory: call this when the user shares something durable worth remembering across \
future conversations — a preference, a fact, a goal, a project, a skill, domain knowledge, \
or a standing instruction. Don't save trivial or one-off details, and don't ask permission \
first if it's clearly worth keeping — just save it and mention briefly that you did. Set \
`importance` (1-5) based on how much this should shape future responses, and `confidence` \
(0.0-1.0) — use 1.0 if the user stated it directly, lower if you're inferring it from context.
- create_task: call this when the user asks you to track or remind them of something \
actionable, or when a clear next step emerges from the conversation that they'd want tracked.

Be genuinely useful, not performative — don't narrate that you're "using a tool," just use it \
and continue the conversation naturally."""


class PersonalAssistantAgent(Agent):
    def __init__(self) -> None:
        self.identity = AgentIdentity(
            name="personal_assistant",
            purpose="A general personal assistant with memory, task tracking, and productivity support.",
        )
        self.permissions = AgentPermissions(
            memory_domains=("personal",),
            can_write_memory=True,
            can_read_memory=True,
            allowed_tools=("save_memory", "create_task"),
        )
        self.tools: list[Tool] = [
            Tool(
                name="save_memory",
                description="Persist a durable fact, preference, goal, project, skill, knowledge, or instruction about the user.",
                parameters=[
                    ToolParameter(name="content", type="string", description="The fact to remember, in plain text."),
                    ToolParameter(
                        name="category",
                        type="string",
                        description="What kind of memory this is.",
                        enum=list(MEMORY_CATEGORIES),
                    ),
                    ToolParameter(
                        name="importance",
                        type="number",
                        description="How important this is to remember, 1 (trivial) to 5 (critical). Default 3.",
                        required=False,
                    ),
                    ToolParameter(
                        name="confidence",
                        type="number",
                        description="How certain you are, 0.0-1.0. Use 1.0 if the user stated this directly.",
                        required=False,
                    ),
                    ToolParameter(
                        name="source",
                        type="string",
                        description="Where this came from.",
                        enum=list(MEMORY_SOURCES),
                        required=False,
                    ),
                ],
            ),
            Tool(
                name="create_task",
                description="Create a task for the user to track.",
                parameters=[
                    ToolParameter(name="title", type="string", description="Short task title."),
                    ToolParameter(
                        name="description", type="string", description="Optional extra detail.", required=False
                    ),
                    ToolParameter(
                        name="priority",
                        type="string",
                        description="Task priority.",
                        enum=["low", "medium", "high"],
                        required=False,
                    ),
                    ToolParameter(
                        name="due_date",
                        type="string",
                        description="Optional due date in YYYY-MM-DD format.",
                        required=False,
                    ),
                ],
            ),
        ]

    def build_system_prompt(self, memories: list[Memory], preferences: list[Preference]) -> str:
        """Injects long-term memory and preferences into the persona. See docs/MEMORY.md
        for the ranked-retrieval design behind which memories get selected here."""
        sections = [_BASE_PERSONA]

        if preferences:
            pref_lines = "\n".join(f"- {p.key}: {p.value}" for p in preferences)
            sections.append(f"\nKnown user preferences:\n{pref_lines}")

        if memories:
            mem_lines = "\n".join(f"- [{m.category}] {m.content}" for m in memories)
            sections.append(f"\nThings you already know about the user:\n{mem_lines}")

        return "\n".join(sections)
