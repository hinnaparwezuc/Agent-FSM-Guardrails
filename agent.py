from typing import Optional

from audit import AuditLogger
from fsm import FSMGuardrail


class GuardedAgent:
    """Agent wrapper that validates actions through an FSM guardrail."""

    def __init__(
        self,
        config_path: Optional[str] = None,
        log_path: str = "logs/audit.jsonl",
    ):
        self.guardrail = FSMGuardrail(config_path)
        self.audit = AuditLogger(log_path)

    def request_transition(self, next_state: str) -> bool:
        """Attempt a state transition through the guardrail."""

        previous_state = self.guardrail.state

        if not self.guardrail.can_transition(next_state):
            self.audit.log_transition(
                from_state=previous_state,
                to_state=next_state,
                allowed=False,
                reason="Transition not permitted by workflow configuration",
            )

            print(
                f"BLOCKED: {previous_state} -> {next_state}"
            )

            return False

        self.guardrail.transition(next_state)

        self.audit.log_transition(
            from_state=previous_state,
            to_state=next_state,
            allowed=True,
            reason="Transition permitted by workflow configuration",
        )

        print(
            f"ALLOWED: {previous_state} -> {next_state}"
        )

        return True
