import json

from agent import GuardedAgent


def _read_events(log_file):
    with log_file.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def test_allowed_transition_updates_state_and_logs(tmp_path):
    log_file = tmp_path / "audit.jsonl"
    agent = GuardedAgent(log_path=str(log_file))

    assert agent.request_transition("plan") is True
    assert agent.guardrail.state == "plan"

    events = _read_events(log_file)
    assert len(events) == 1
    assert events[0]["from_state"] == "start"
    assert events[0]["to_state"] == "plan"
    assert events[0]["allowed"] is True


def test_blocked_transition_keeps_state_and_logs(tmp_path):
    log_file = tmp_path / "audit.jsonl"
    agent = GuardedAgent(log_path=str(log_file))

    assert agent.request_transition("complete") is False
    assert agent.guardrail.state == "start"

    events = _read_events(log_file)
    assert len(events) == 1
    assert events[0]["from_state"] == "start"
    assert events[0]["to_state"] == "complete"
    assert events[0]["allowed"] is False


def test_cannot_skip_verification(tmp_path):
    log_file = tmp_path / "audit.jsonl"
    agent = GuardedAgent(log_path=str(log_file))

    agent.request_transition("plan")
    agent.request_transition("execute")

    assert agent.request_transition("complete") is False
    assert agent.guardrail.state == "execute"


def test_full_workflow_logs_every_attempt(tmp_path):
    log_file = tmp_path / "audit.jsonl"
    agent = GuardedAgent(log_path=str(log_file))

    for state in ["plan", "execute", "complete", "verify", "complete"]:
        agent.request_transition(state)

    assert agent.guardrail.state == "complete"
    assert [e["allowed"] for e in _read_events(log_file)] == [
        True, True, False, True, True,
    ]


def test_custom_config_path(tmp_path):
    config = tmp_path / "workflow.json"
    config.write_text(
        json.dumps({"initial_state": "a", "states": {"a": ["b"], "b": []}}),
        encoding="utf-8",
    )
    agent = GuardedAgent(
        config_path=str(config), log_path=str(tmp_path / "audit.jsonl")
    )

    assert agent.request_transition("b") is True
    assert agent.request_transition("a") is False


def test_blocked_transition_logs_warning(tmp_path, caplog):
    agent = GuardedAgent(log_path=str(tmp_path / "audit.jsonl"))

    with caplog.at_level("INFO", logger="agent"):
        agent.request_transition("plan")
        agent.request_transition("complete")

    assert [r.levelname for r in caplog.records] == ["INFO", "WARNING"]
    assert caplog.records[1].getMessage() == "BLOCKED: plan -> complete"


def test_reset_returns_to_start_and_logs(tmp_path):
    log_file = tmp_path / "audit.jsonl"
    agent = GuardedAgent(log_path=str(log_file))

    agent.request_transition("plan")
    agent.reset()

    assert agent.guardrail.state == "start"

    events = _read_events(log_file)
    assert len(events) == 2
    assert events[1]["from_state"] == "plan"
    assert events[1]["to_state"] == "start"
    assert events[1]["reason"] == "Workflow reset"


def test_agent_history(tmp_path):
    agent = GuardedAgent(log_path=str(tmp_path / "audit.jsonl"))

    agent.request_transition("plan")
    agent.request_transition("complete")  # blocked, not recorded
    agent.request_transition("execute")

    assert agent.history == ["start", "plan", "execute"]


def test_limit_reached_is_logged_with_reason(tmp_path):
    config = tmp_path / "workflow.json"
    config.write_text(
        json.dumps({
            "initial_state": "a",
            "max_transitions": 1,
            "states": {"a": ["b"], "b": ["a"]},
        }),
        encoding="utf-8",
    )
    log_file = tmp_path / "audit.jsonl"
    agent = GuardedAgent(config_path=str(config), log_path=str(log_file))

    assert agent.request_transition("b") is True
    assert agent.request_transition("a") is False

    assert _read_events(log_file)[-1]["reason"] == "Transition limit reached"


def test_request_action_allowed_and_blocked_are_logged(tmp_path):
    log_file = tmp_path / "audit.jsonl"
    agent = GuardedAgent(log_path=str(log_file))
    agent.request_transition("plan")

    assert agent.request_action("search") is True
    assert agent.request_action("write_file") is False

    events = _read_events(log_file)[1:]
    assert [e["event"] for e in events] == ["action", "action"]
    assert [e["allowed"] for e in events] == [True, False]
    assert events[1]["state"] == "plan"
    assert events[1]["action"] == "write_file"


def test_transition_events_are_labelled(tmp_path):
    log_file = tmp_path / "audit.jsonl"
    agent = GuardedAgent(log_path=str(log_file))
    agent.request_transition("plan")

    assert _read_events(log_file)[0]["event"] == "transition"
