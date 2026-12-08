"""Read a handler outcome the way a client receives it, via tool_result."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from tool_result import payload_of  # noqa: E402


def result_payload(outcome) -> dict:
    """The structuredContent object a client gets for this outcome."""
    return payload_of(outcome)[0]


def result_text(outcome) -> str:
    """The text channel (before fencing) a client gets for this outcome."""
    return payload_of(outcome)[1]
