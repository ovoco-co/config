"""Which file each line belongs in: the app's file, a repository's file, the local file."""

import tomllib
from pathlib import Path
from typing import Any

from kitcore import formats as kitformats

from cmkit import layout
from cmkit.settings import lines as settings_lines
from cmkit.settings.files import _toml
from cmkit.settings.model import SETTINGS_FILE, BadSettingsFile


def _formatted(data: dict[str, Any], where: str, kind: str) -> dict[str, Any]:
    """Return a file's tables with its format line taken; raise BadSettingsFile for a bad one."""
    try:
        stated = layout.FORMATS.take(data, where, kind)
    except kitformats.FormatFault as error:
        raise BadSettingsFile(str(error)) from error
    listed = "repositories" in data
    if kind == "settings" and stated is not None and stated != (2 if listed else 1):
        shown = "it has a repositories section" if listed else "it has no repositories section"
        more = _layout_faults(data) if listed else []
        raise BadSettingsFile("\n".join([f"{where} says format {stated}, but {shown}", *more]))
    return data


def is_app_file(text: str) -> bool:
    """Return whether a settings file's text is the app's file: it has a repositories section."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return False
    return isinstance(data.get("repositories"), dict)


def _misplaced(name: str, file: str) -> str | None:
    """Return the message for a line written in a file it doesn't belong in, or None."""
    home = settings_lines.home_of(name, file)
    if home is None:
        return None
    if home.startswith("the repositories section"):
        return f"{name} belongs in {home}"
    return f"{name} belongs in {home}, not {file}"


def _app_faults(data: dict[str, Any]) -> list[str]:
    """Return a line for each line of the app's file that belongs in another file."""
    found: list[str] = []
    for section, lines in data.items():
        if section in settings_lines.SPLIT_SECTIONS or not isinstance(lines, dict):
            continue
        for line in lines:
            said = _misplaced(f"{section}.{line}", SETTINGS_FILE)
            if said:
                found.append(said)
    return found


def _layout_faults(app: dict[str, Any]) -> list[str]:
    """Return each misplaced line of the app's file, and the settings repository where unnamed."""
    found = _app_faults(app)
    lines = app.get("settings", {})
    name = lines.get("repository") if isinstance(lines, dict) else None
    if not isinstance(name, str) or not name.strip():
        found.append("Settings file names no settings.repository")
    return found


def _cmdb_database(folder: Path, data: dict[str, Any]) -> str:
    """Return the CM database the CMDB module's cmdb section names, or "" where none does.

    The section is in the local file where the workspace has one, else in the settings file.
    """
    section = data.get("cmdb")
    if not isinstance(section, dict):
        path = layout.local_file(folder)
        local = _toml(path.read_bytes().decode("utf-8-sig"), path) if path.is_file() else {}
        section = local.get("cmdb")
    named = section.get("database") if isinstance(section, dict) else None
    return named.strip() if isinstance(named, str) else ""
