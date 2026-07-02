"""Errors raised while executing a tool call the model requested. Distinct from
`ai/providers/errors.py` (which is about the provider connection itself) — this is about the
tool *call* being malformed or its execution failing, which should be recoverable: the error
is fed back to the model as a tool result so it can apologize/retry/ask for clarification,
rather than aborting the whole conversation turn. See docs/AI_CORE.md "Failure recovery"."""


class ToolExecutionError(Exception):
    def __init__(self, tool_name: str, message: str) -> None:
        self.tool_name = tool_name
        self.message = message
        super().__init__(f"{tool_name}: {message}")
