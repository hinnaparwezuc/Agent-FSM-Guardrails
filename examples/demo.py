import logging
import sys
from pathlib import Path

# Make the repo root importable when run as `python examples/demo.py`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import GuardedAgent  # noqa: E402


def main():
    # Show the agent's ALLOWED/BLOCKED messages on the console.
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    agent = GuardedAgent()

    print("Agent FSM Guardrails Demo\n")

    agent.request_transition("plan")
    agent.request_action("search")

    # Invalid: no writing files while still planning.
    agent.request_action("write_file")

    agent.request_transition("execute")
    agent.request_action("write_file")

    # Invalid: verification cannot be skipped.
    agent.request_transition("complete")

    agent.request_transition("verify")
    agent.request_transition("complete")


if __name__ == "__main__":
    main()
