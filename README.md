# Agent FSM Guardrails

A finite-state-machine (FSM) validation layer for constraining AI agent workflows through deterministic state transitions.

> **Status:** Early development — the core FSM structure, transition validation, configuration, tests, and demo workflow are currently being built and refined.

## Problem

LLM-based agents can behave unpredictably, including skipping required workflow steps or attempting actions outside an expected sequence.

This project explores using a deterministic finite-state machine as a guardrail between an agent's proposed action and its execution.

Instead of allowing an agent to directly control workflow state, proposed transitions are checked against a predefined set of allowed transitions.

## Concept

A workflow may define a sequence such as:

```text
START → PLAN → EXECUTE → VERIFY → COMPLETE
```

Each state lists the states it may move to next. An agent sitting in
`EXECUTE` that proposes `COMPLETE` is rejected, because `VERIFY` cannot be
skipped. Every attempt, allowed or blocked, is written to an audit log.

## Project Layout

```text
fsm.py                 FSMGuardrail: loads the workflow and validates transitions
agent.py               GuardedAgent: routes proposed transitions through the guardrail
audit.py               AuditLogger: appends transition events to a JSONL file
config/workflow.json   Default workflow definition
examples/demo.py       Runnable demo
tests/                 pytest suite
docs/architecture.md   Design notes
```

## Requirements

- Python 3.8+
- `pytest` (only to run the tests)

## Usage

Run the demo:

```bash
python examples/demo.py
```

Expected output:

```text
Agent FSM Guardrails Demo

ALLOWED: start -> plan
ALLOWED: plan -> execute
BLOCKED: execute -> complete
ALLOWED: execute -> verify
ALLOWED: verify -> complete
```

Each attempt is appended to `logs/audit.jsonl` in the current working directory.

Use the guardrail directly:

```python
from fsm import FSMGuardrail

fsm = FSMGuardrail()              # loads config/workflow.json
fsm.can_transition("plan")        # True
fsm.transition("plan")            # state is now "plan"
fsm.transition("complete")        # raises ValueError
```

To use a different workflow, pass its path: `FSMGuardrail("path/to/workflow.json")`.

## Workflow Configuration

```json
{
  "initial_state": "start",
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

States with an empty list are terminal.

## Running Tests

```bash
pytest
```

## Roadmap

Planned features (see [docs/architecture.md](docs/architecture.md) for details):

- action-level permissions
- configurable failure states
- LLM agent integration
- structured transition events
