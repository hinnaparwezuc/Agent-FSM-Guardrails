# Architecture

Agent FSM Guardrails separates probabilistic agent decision-making from
deterministic workflow enforcement.

## Core Flow

1. An agent proposes its next action or workflow state.
2. The FSM guardrail receives the proposed transition.
3. The guardrail compares the request against the allowed transition graph.
4. Valid transitions are executed.
5. Invalid transitions are rejected before execution.
6. Transition outcomes can be recorded for auditing and debugging.

## Components

### Agent

The agent is responsible for proposing actions. It does not have authority
to directly modify workflow state.

### FSM Guardrail

The guardrail maintains the current state and validates proposed transitions.

Example workflow:

START -> PLAN -> EXECUTE -> VERIFY -> COMPLETE

An attempt to transition directly from EXECUTE to COMPLETE is rejected
because verification cannot be skipped.

### Workflow Configuration

Workflow definitions live in JSON (`config/workflow.json` by default), separate
from agent logic, so different state machines can be configured without
modifying the core validation engine. A custom file can be passed to
`FSMGuardrail` or `GuardedAgent` via `config_path`.

On load, the configuration is validated: the initial state must be defined,
and every transition target must itself be a defined state.

### Audit Logging

Every attempted transition, allowed or blocked, is appended to a JSONL audit
log (`logs/audit.jsonl` by default) with a UTC timestamp, the from/to states,
whether it was allowed, and the reason. Each entry has an `event` field:
`transition` or `action`.

### Action Permissions

A workflow may include an `actions` section listing which actions are
permitted in each state. `GuardedAgent.request_action()` checks the current
state's list and logs the result. Without an `actions` section, actions are
not restricted.

### Loop Limit

An optional `max_transitions` setting caps the number of transitions since
start or the last reset, so loops such as `verify -> execute -> verify` cannot
run forever.

### Testing

Automated tests verify:

- valid state transitions
- invalid transition rejection
- terminal-state behavior
- workflow completion
- state reset behavior

## Planned Architecture

Already implemented:

- JSON-based workflow loading
- transition audit logs
- action-level permissions
- structured transition and action events
- transition limit and history

Future versions will support:

- configurable failure states
- LLM agent integration
