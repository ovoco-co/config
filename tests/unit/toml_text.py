"""The TOML form of a value that a test writes into a settings file."""

import json
from pathlib import Path


def toml_string(value: str | Path) -> str:
    """Return the value as a quoted TOML string, with each backslash and quotation mark escaped.

    A Windows path such as C:\\Users holds backslashes, which TOML reads as escapes.
    """
    return json.dumps(str(value), ensure_ascii=False)
