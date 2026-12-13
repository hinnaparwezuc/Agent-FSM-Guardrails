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
whether it was allowed, and the reason.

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

Future versions will support:

- action-level permissions
- configurable failure states
- LLM agent integration
- structured transition events
