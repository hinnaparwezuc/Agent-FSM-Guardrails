import json
from pathlib import Path
from typing import Dict, Optional, Set

# Default workflow, resolved relative to this file so it loads from any
# working directory.
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "config" / "workflow.json"


class FSMGuardrail:
    """Validates agent workflow transitions using a configurable FSM."""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = (
            Path(config_path) if config_path is not None else DEFAULT_CONFIG_PATH
        )

        self.initial_state: str
        self.transitions: Dict[str, Set[str]]

        self._load_config()

        self.state = self.initial_state

        # Every state visited since start or the last reset, in order.
        self.history: list[str] = [self.initial_state]

    def _load_config(self) -> None:
        """Load states and allowed transitions from a JSON workflow."""

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Workflow configuration not found: {self.config_path}"
            )

        with self.config_path.open("r", encoding="utf-8") as file:
            config = json.load(file)

        if "initial_state" not in config or "states" not in config:
            raise ValueError(
                "Workflow configuration must define "
                "'initial_state' and 'states'."
            )

        self.initial_state = config["initial_state"]

        # Each state must map to a list of next states. A bare string such as
        # "plan" would otherwise be split into single letters by set().
        for state, allowed_states in config["states"].items():
            if not isinstance(allowed_states, list):
                raise ValueError(
                    f"Transitions for state '{state}' must be a list, "
                    f"got {type(allowed_states).__name__}."
                )

        self.transitions = {
            state: set(allowed_states)
            for state, allowed_states in config["states"].items()
        }

        if self.initial_state not in self.transitions:
            raise ValueError(
                f"Initial state '{self.initial_state}' "
                "is not defined in workflow states."
            )

        # Every transition target must itself be a defined state, so a typo
        # in the config fails loudly instead of creating an unreachable path.
        for state, allowed_states in self.transitions.items():
            undefined = allowed_states - self.transitions.keys()
            if undefined:
                raise ValueError(
                    f"State '{state}' has transitions to undefined "
                    f"state(s): {', '.join(sorted(undefined))}"
                )

    def can_transition(self, next_state: str) -> bool:
        """Return whether the requested transition is allowed."""
        return next_state in self.transitions.get(self.state, set())

    def transition(self, next_state: str) -> None:
        """Move to the next state when the transition is valid."""

        if not self.can_transition(next_state):
            raise ValueError(
                f"Invalid transition: {self.state} -> {next_state}"
            )

        self.state = next_state
        self.history.append(next_state)

    def reset(self) -> None:
        """Reset the workflow to its configured initial state."""
        self.state = self.initial_state
        self.history = [self.initial_state]

    def is_terminal(self) -> bool:
        """Return whether the current state has no outgoing transitions."""
        return not self.transitions[self.state]
