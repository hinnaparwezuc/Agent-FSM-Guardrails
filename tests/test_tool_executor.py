import json
from unittest.mock import Mock

import pytest

from agent import GuardedAgent
from tool_executor import GuardedToolExecutor


def setup_executor(tmp_path, max_attempts=20):
    agent = GuardedAgent(log_path=str(tmp_path / "audit.jsonl"))
    search = Mock(return_value="result")
    write = Mock(return_value="saved")
    executor = GuardedToolExecutor(agent, {"search": search, "write_file": write}, max_attempts)
    return agent, executor, search, write


def test_permitted_tool_executes(tmp_path):
    agent, executor, search, _ = setup_executor(tmp_path)
    agent.request_transition("plan")
    assert executor.execute("search", query="hello") == "result"
    search.assert_called_once_with(query="hello")


def test_forbidden_tool_never_executes(tmp_path):
    agent, executor, _, write = setup_executor(tmp_path)
    agent.request_transition("plan")
    with pytest.raises(PermissionError):
        executor.execute("write_file")
    write.assert_not_called()


def test_unknown_tool_consumes_budget(tmp_path):
    agent, executor, search, _ = setup_executor(tmp_path, max_attempts=1)
    agent.request_transition("plan")
    with pytest.raises(PermissionError):
        executor.execute("unknown")
    with pytest.raises(PermissionError):
        executor.execute("search")
    search.assert_not_called()


def test_terminal_state_blocks_tools(tmp_path):
    agent, executor, _, write = setup_executor(tmp_path)
    for state in ("plan", "execute", "verify", "complete"):
        assert agent.request_transition(state)
    with pytest.raises(PermissionError):
        executor.execute("write_file")
    write.assert_not_called()


def test_execution_outcomes_are_logged(tmp_path):
    agent, executor, search, _ = setup_executor(tmp_path)
    agent.request_transition("plan")
    executor.execute("search")
    search.side_effect = RuntimeError("tool failed")
    with pytest.raises(RuntimeError):
        executor.execute("search")
    events = [json.loads(line) for line in (tmp_path / "audit.jsonl").read_text().splitlines()]
    reasons = [event["reason"] for event in events]
    assert "Tool execution succeeded" in reasons
    assert "Tool execution failed" in reasons
