import logging
from typing import Optional

from audit import AuditLogger
from fsm import FSMGuardrail

logger = logging.getLogger(__name__)


class GuardedAgent:
    """Agent wrapper that validates actions through an FSM guardrail."""

    def __init__(
        self,
        config_path: Optional[str] = None,
        log_path: str = "logs/audit.jsonl",
    ):
        self.guardrail = FSMGuardrail(config_path)
        self.audit = AuditLogger(log_path)

    @property
    def history(self) -> list[str]:
        """States visited so far, starting with the initial state."""
        return list(self.guardrail.history)

    def request_transition(self, next_state: str) -> bool:
        """Attempt a state transition through the guardrail."""

        previous_state = self.guardrail.state

        if not self.guardrail.can_transition(next_state):
            if self.guardrail.limit_reached():
                reason = "Transition limit reached"
            else:
                reason = "Transition not permitted by workflow configuration"

            self.audit.log_transition(
                from_state=previous_state,
                to_state=next_state,
                allowed=False,
                reason=reason,
            )

            logger.warning("BLOCKED: %s -> %s", previous_state, next_state)

            return False

        self.guardrail.transition(next_state)

        self.audit.log_transition(
            from_state=previous_state,
            to_state=next_state,
            allowed=True,
            reason="Transition permitted by workflow configuration",
        )

        logger.info("ALLOWED: %s -> %s", previous_state, next_state)

        return True

    def request_action(self, action: str) -> bool:
        """Check whether the agent may perform an action in its current state."""

        state = self.guardrail.state
        allowed = self.guardrail.can_perform(action)

        self.audit.log_action(
            state=state,
            action=action,
            allowed=allowed,
            reason=(
                "Action permitted in current state"
                if allowed
                else "Action not permitted in current state"
            ),
        )

        if allowed:
            logger.info("ALLOWED: action %s in %s", action, state)
        else:
            logger.warning("BLOCKED: action %s in %s", action, state)

        return allowed

    def reset(self) -> None:
        """Reset the workflow to its initial state and record it."""

        previous_state = self.guardrail.state
        self.guardrail.reset()

        self.audit.log_transition(
            from_state=previous_state,
            to_state=self.guardrail.state,
            allowed=True,
            reason="Workflow reset",
        )

        logger.info("RESET: %s -> %s", previous_state, self.guardrail.state)
