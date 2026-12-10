import sys
from pathlib import Path

# Make the repo root importable when run as `python examples/demo.py`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import GuardedAgent  # noqa: E402


def main():
    agent = GuardedAgent()

    print("Agent FSM Guardrails Demo\n")

    agent.request_transition("plan")
    agent.request_transition("execute")

    # Invalid: verification cannot be skipped.
    agent.request_transition("complete")

    agent.request_transition("verify")
    agent.request_transition("complete")


if __name__ == "__main__":
    main()
