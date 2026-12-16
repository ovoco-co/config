"""Reading a settings file's TOML, with the file named in every fault."""

import tomllib
from pathlib import Path
from typing import Any

from cmkit.settings.model import BadSettingsFile


def _toml(body: str, path: Path) -> dict[str, Any]:
    """Return a TOML file's tables; raise BadSettingsFile naming the file and the fault."""
    try:
        return tomllib.loads(body)
    except tomllib.TOMLDecodeError as error:
        advice = (
            "; write a Windows path with forward slashes, or in single quotation marks"
            if "\\" in str(error)
            else ""
        )
        raise BadSettingsFile(f"Settings file {path} is not valid TOML: {error}{advice}") from error
