"""Execute registered tools only after deterministic workflow checks."""
from typing import Any, Callable, Mapping

from agent import GuardedAgent


class GuardedToolExecutor:
    """Single-session tool gateway with a bounded number of attempts.

    All tool calls must pass through execute(); this is not a sandbox.
    """

    def __init__(self, agent: GuardedAgent,
                 tools: Mapping[str, Callable[..., Any]],
                 max_attempts: int = 20):
        if (isinstance(max_attempts, bool) or not isinstance(max_attempts, int)
                or max_attempts < 1):
            raise ValueError("max_attempts must be a positive integer")
        if agent.guardrail.actions is None:
            raise ValueError("Explicit action permissions are required")
        self.agent = agent
        self._tools = dict(tools)
        self.max_attempts = max_attempts
        self.attempts = 0

    def execute(self, name: str, **kwargs: Any) -> Any:
        """Check budget, registration and state before invoking a tool."""
        state = self.agent.guardrail.state
        if self.attempts >= self.max_attempts:
            self.agent.audit.log_action(state, name, False, "Tool attempt limit reached")
            raise PermissionError("Tool attempt limit reached")
        self.attempts += 1
        if self.agent.guardrail.is_terminal():
            self.agent.audit.log_action(state, name, False, "Terminal state")
            raise PermissionError("Workflow is already terminal")
        if name not in self._tools:
            self.agent.audit.log_action(state, name, False, "Unknown tool")
            raise PermissionError(f"Unknown tool: {name}")
        if not self.agent.request_action(name):
            raise PermissionError(f"Tool {name!r} is not allowed in state {state!r}")
        try:
            result = self._tools[name](**kwargs)
        except Exception:
            self.agent.audit.log_action(state, name, True, "Tool execution failed")
            raise
        self.agent.audit.log_action(state, name, True, "Tool execution succeeded")
        return result
