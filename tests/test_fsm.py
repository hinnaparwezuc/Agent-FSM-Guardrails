import json

import pytest

from fsm import DEFAULT_CONFIG_PATH, FSMGuardrail, main


def test_initial_state():
    fsm = FSMGuardrail()
    assert fsm.state == "start"


def test_valid_transition():
    fsm = FSMGuardrail()

    fsm.transition("plan")

    assert fsm.state == "plan"


def test_invalid_transition():
    fsm = FSMGuardrail()

    with pytest.raises(ValueError):
        fsm.transition("execute")

    assert fsm.state == "start"


def test_complete_workflow():
    fsm = FSMGuardrail()

    fsm.transition("plan")
    fsm.transition("execute")
    fsm.transition("verify")
    fsm.transition("complete")

    assert fsm.state == "complete"


def test_terminal_state_blocks_transition():
    fsm = FSMGuardrail()

    fsm.transition("plan")
    fsm.transition("execute")
    fsm.transition("verify")
    fsm.transition("complete")

    assert not fsm.can_transition("execute")


def test_reset():
    fsm = FSMGuardrail()

    fsm.transition("plan")
    fsm.reset()

    assert fsm.state == "start"


def _write_config(tmp_path, config):
    path = tmp_path / "workflow.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    return str(path)


def test_custom_config_path(tmp_path):
    path = _write_config(
        tmp_path,
        {"initial_state": "a", "states": {"a": ["b"], "b": []}},
    )

    fsm = FSMGuardrail(path)
    fsm.transition("b")

    assert fsm.state == "b"


def test_undefined_transition_target_rejected(tmp_path):
    path = _write_config(
        tmp_path,
        {"initial_state": "start", "states": {"start": ["exectue"]}},
    )

    with pytest.raises(ValueError, match="exectue"):
        FSMGuardrail(path)


def test_undefined_initial_state_rejected(tmp_path):
    path = _write_config(
        tmp_path,
        {"initial_state": "missing", "states": {"start": []}},
    )

    with pytest.raises(ValueError, match="missing"):
        FSMGuardrail(path)


def test_missing_config_file_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        FSMGuardrail(str(tmp_path / "nope.json"))


def test_non_list_transitions_rejected(tmp_path):
    path = _write_config(
        tmp_path,
        {"initial_state": "start", "states": {"start": "plan", "plan": []}},
    )

    with pytest.raises(ValueError, match="must be a list"):
        FSMGuardrail(path)


def test_is_terminal():
    fsm = FSMGuardrail()
    assert not fsm.is_terminal()

    for state in ["plan", "execute", "verify", "complete"]:
        fsm.transition(state)
    assert fsm.is_terminal()


def test_blocked_state_is_terminal():
    fsm = FSMGuardrail()
    fsm.transition("plan")
    fsm.transition("blocked")

    assert fsm.is_terminal()


def test_history_records_visited_states():
    fsm = FSMGuardrail()
    fsm.transition("plan")
    fsm.transition("execute")

    assert fsm.history == ["start", "plan", "execute"]


def test_invalid_transition_not_added_to_history():
    fsm = FSMGuardrail()

    with pytest.raises(ValueError):
        fsm.transition("complete")

    assert fsm.history == ["start"]


def test_reset_clears_history():
    fsm = FSMGuardrail()
    fsm.transition("plan")
    fsm.reset()

    assert fsm.history == ["start"]


LOOP_CONFIG = {
    "initial_state": "execute",
    "max_transitions": 3,
    "states": {"execute": ["verify"], "verify": ["execute"]},
}


def test_transition_limit_stops_loop(tmp_path):
    fsm = FSMGuardrail(_write_config(tmp_path, LOOP_CONFIG))

    fsm.transition("verify")
    fsm.transition("execute")
    fsm.transition("verify")

    assert fsm.limit_reached()
    assert not fsm.can_transition("execute")
    with pytest.raises(ValueError, match="limit reached"):
        fsm.transition("execute")
    assert fsm.state == "verify"


def test_reset_clears_transition_limit(tmp_path):
    fsm = FSMGuardrail(_write_config(tmp_path, LOOP_CONFIG))
    for state in ["verify", "execute", "verify"]:
        fsm.transition(state)

    fsm.reset()

    assert fsm.transition_count == 0
    assert fsm.can_transition("verify")


def test_no_limit_by_default(tmp_path):
    config = {**LOOP_CONFIG}
    del config["max_transitions"]
    fsm = FSMGuardrail(_write_config(tmp_path, config))

    for _ in range(50):
        fsm.transition("verify")
        fsm.transition("execute")

    assert fsm.transition_count == 100


@pytest.mark.parametrize("bad_value", [0, -1, "5", True, 2.5])
def test_invalid_max_transitions_rejected(tmp_path, bad_value):
    config = {**LOOP_CONFIG, "max_transitions": bad_value}

    with pytest.raises(ValueError, match="max_transitions"):
        FSMGuardrail(_write_config(tmp_path, config))


def test_to_mermaid(tmp_path):
    path = _write_config(
        tmp_path,
        {"initial_state": "a", "states": {"a": ["c", "b"], "b": [], "c": []}},
    )

    assert FSMGuardrail(path).to_mermaid() == "\n".join([
        "stateDiagram-v2",
        "    [*] --> a",
        "    a --> b",
        "    a --> c",
        "    b --> [*]",
        "    c --> [*]",
    ])


def test_cli_check_valid(capsys):
    assert main(["check", str(DEFAULT_CONFIG_PATH)]) == 0
    assert capsys.readouterr().out.startswith("OK: 6 states")


def test_cli_check_invalid(tmp_path, capsys):
    path = _write_config(
        tmp_path, {"initial_state": "start", "states": {"start": ["nope"]}}
    )

    assert main(["check", path]) == 1
    assert "INVALID" in capsys.readouterr().err


def test_cli_check_bad_json(tmp_path, capsys):
    path = tmp_path / "broken.json"
    path.write_text("{not json", encoding="utf-8")

    assert main(["check", str(path)]) == 1
    assert "INVALID" in capsys.readouterr().err


def test_cli_diagram(capsys):
    assert main(["diagram"]) == 0
    assert capsys.readouterr().out.startswith("stateDiagram-v2")


def test_actions_limited_by_state():
    fsm = FSMGuardrail()
    fsm.transition("plan")

    assert fsm.can_perform("search")
    assert not fsm.can_perform("write_file")

    fsm.transition("execute")
    assert fsm.can_perform("write_file")


def test_state_without_actions_allows_none():
    fsm = FSMGuardrail()  # "start" has no actions listed

    assert not fsm.can_perform("read_file")


def test_actions_unrestricted_without_actions_section(tmp_path):
    path = _write_config(
        tmp_path, {"initial_state": "a", "states": {"a": []}}
    )

    assert FSMGuardrail(path).can_perform("anything")


def test_actions_for_undefined_state_rejected(tmp_path):
    path = _write_config(
        tmp_path,
        {
            "initial_state": "a",
            "states": {"a": []},
            "actions": {"ghost": ["read_file"]},
        },
    )

    with pytest.raises(ValueError, match="ghost"):
        FSMGuardrail(path)


def test_non_list_actions_rejected(tmp_path):
    path = _write_config(
        tmp_path,
        {
            "initial_state": "a",
            "states": {"a": []},
            "actions": {"a": "read_file"},
        },
    )

    with pytest.raises(ValueError, match="must be a list"):
        FSMGuardrail(path)
