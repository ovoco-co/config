"""The exit codes every command returns, and how a result is printed."""

import json
from typing import Any

OK, FOUND, FAILED = 0, 1, 2


def show(as_json: bool, result: Any, lines: list[str]) -> None:
    """Print a result for a person, or as JSON."""
    print(json.dumps(result, indent=2, default=str) if as_json else "\n".join(lines))
