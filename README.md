# Agent FSM Guardrails

[![Tests](https://github.com/hinnaparwezuc/Agent-FSM-Guardrails/actions/workflows/tests.yml/badge.svg)](https://github.com/hinnaparwezuc/Agent-FSM-Guardrails/actions/workflows/tests.yml)

A finite-state-machine (FSM) guardrail that keeps AI agents on a defined workflow.
The agent proposes the next step; the guardrail decides whether it is allowed.

## Why

LLM agents can skip required steps or act out of order. Instead of letting the
agent control workflow state directly, every proposed transition is checked
against a fixed set of allowed transitions, and every attempt is logged.

```text
START → PLAN → EXECUTE → VERIFY → COMPLETE
```

An agent in `EXECUTE` that tries to jump to `COMPLETE` is blocked, because
`VERIFY` cannot be skipped.

## Features

- Workflows defined in JSON, with no code changes needed
- Config validated on load (undefined states and typos fail loudly)
- Blocked transitions leave the state unchanged
- Every attempt, allowed or blocked, recorded in a JSONL audit log
- Transition limit to stop runaway loops
- Transition history, terminal-state detection and logged resets
- Mermaid diagram export and a command-line config checker
- Tested with pytest and linted with ruff on every push via GitHub Actions

## Quick Start

Requires Python 3.10+.

```bash
git clone https://github.com/hinnaparwezuc/Agent-FSM-Guardrails.git
cd Agent-FSM-Guardrails
python examples/demo.py
```

Output:

```text
Agent FSM Guardrails Demo

ALLOWED: start -> plan
ALLOWED: plan -> execute
BLOCKED: execute -> complete
ALLOWED: execute -> verify
ALLOWED: verify -> complete
```

## Usage

```python
from agent import GuardedAgent

agent = GuardedAgent()                 # default workflow, logs to logs/audit.jsonl

agent.request_transition("plan")       # True
agent.request_transition("complete")   # False: blocked and logged
agent.guardrail.state                  # "plan"
agent.guardrail.is_terminal()          # False
agent.history                          # ["start", "plan"]
agent.reset()                          # back to "start", recorded in the log
```

Options:

```python
GuardedAgent(config_path="my_workflow.json", log_path="my_logs/audit.jsonl")
```

Messages go through Python's `logging` module. `BLOCKED` warnings show by
default; to also see `ALLOWED` and `RESET`, call
`logging.basicConfig(level=logging.INFO)`.

## Workflow Configuration

Each state lists the states it may move to next. States with an empty list are
terminal. `max_transitions` (optional) stops runaway loops such as
`verify → execute → verify → …`.

```json
{
  "initial_state": "start",
  "max_transitions": 20,
  "states": {
    "start": ["plan"],
    "plan": ["execute", "blocked"],
    "execute": ["verify", "blocked"],
    "verify": ["execute", "complete", "blocked"],
    "complete": [],
    "blocked": []
  }
}
```

The default workflow as a diagram (generated with `FSMGuardrail().to_mermaid()`):

```mermaid
stateDiagram-v2
    [*] --> start
    start --> plan
    plan --> blocked
    plan --> execute
    execute --> blocked
    execute --> verify
    verify --> blocked
    verify --> complete
    verify --> execute
    complete --> [*]
    blocked --> [*]
```

## Command Line

Run these from the project folder:

```bash
python -m fsm check my_workflow.json   # validate a workflow file
python -m fsm diagram                  # print the default workflow as Mermaid
```

## Audit Log

Each attempt is one JSON line:

```json
{"timestamp": "2026-01-01T12:00:00+00:00", "from_state": "execute", "to_state": "complete", "allowed": false, "reason": "Transition not permitted by workflow configuration"}
```

## Project Layout

```text
fsm.py                 FSMGuardrail: loads the workflow and validates transitions
agent.py               GuardedAgent: routes proposed transitions through the guardrail
audit.py               AuditLogger: appends transition events to a JSONL file
config/workflow.json   Default workflow
examples/demo.py       Runnable demo
tests/                 pytest suite
docs/architecture.md   Design notes
```

## Running Tests

```bash
pip install pytest ruff
pytest
ruff check .
```

## Roadmap

- Action-level permissions
- Configurable failure states
- LLM agent integration
- Structured transition events

See [docs/architecture.md](docs/architecture.md) for details.

## License

MIT. See [LICENSE](LICENSE).
