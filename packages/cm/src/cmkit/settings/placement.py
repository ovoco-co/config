"""Which file each line belongs in: the app's file, a repository's file, the local file."""

import tomllib
from pathlib import Path
from typing import Any

from kitcore import formats as kitformats

from cmkit import layout
from cmkit.settings.files import _toml
from cmkit.settings.model import LOCAL_FILE, REPOSITORY_FILE, SETTINGS_FILE, BadSettingsFile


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


REPOSITORY_HOME = {
    ("work_tracking", "approvers"),
    ("atc", "requirements"),
    ("branching", "release_branches"),
    ("branching", "protected_branches"),
    ("branching", "work_item_in_branch"),
}


LIST_HOME = {
    ("work_tracking", "project"),
    ("code", "repository"),
    ("code", "integration_branch"),
    ("code", "release_branch"),
    ("code", "repositories"),
}


LOCAL_HOME = {("code", "clone"), ("warehouse", "certificate")}


def is_app_file(text: str) -> bool:
    """Return whether a settings file's text is the app's file: it has a repositories section."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return False
    return isinstance(data.get("repositories"), dict)


def _app_faults(data: dict[str, Any]) -> list[str]:
    """Return a line for each line of the app's file that belongs in another file."""
    found: list[str] = []
    for section, lines in data.items():
        if section in ("settings", "repositories", "projects"):
            continue
        if section == "branching":
            name = next(iter(lines), "") if isinstance(lines, dict) else ""
            found.append(f"branching.{name} belongs in {REPOSITORY_FILE}, not {SETTINGS_FILE}")
            continue
        if not isinstance(lines, dict):
            continue
        for line in lines:
            if (section, line) in REPOSITORY_HOME:
                found.append(f"{section}.{line} belongs in {REPOSITORY_FILE}, not {SETTINGS_FILE}")
            elif (section, line) in LOCAL_HOME:
                found.append(f"{section}.{line} belongs in {LOCAL_FILE}, not {SETTINGS_FILE}")
            elif (section, line) in LIST_HOME:
                found.append(
                    f"{section}.{line} belongs in the repositories section of {SETTINGS_FILE},"
                    " one table per repository"
                )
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
