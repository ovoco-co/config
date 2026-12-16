"""The lines cm settings show lists, each with the file it came from."""

import json
from typing import Any

from cmkit.settings.model import LOCAL_FILE, REPOSITORY_FILE, SETTINGS_FILE, ShownLine


def _flat(prefix: str, lines: Any) -> list[tuple[str, Any]]:
    """Return a table's lines as dotted names with their values, tables within it opened."""
    if not isinstance(lines, dict):
        return [(prefix, lines)]
    found: list[tuple[str, Any]] = []
    for key, value in lines.items():
        found += _flat(f"{prefix}.{key}" if prefix else str(key), value)
    return found


def _shown_value(value: Any) -> str:
    """Return a value as a person reads it in a TOML file."""
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    return json.dumps(value, ensure_ascii=False)


def shown_lines(
    app: dict[str, Any], local: dict[str, Any], own: dict[str, Any] | None, name: str
) -> tuple[ShownLine, ...]:
    """Return the lines a repository's commands read, each with the file it came from.

    Outcomes: the app's lines, less a default SVD line the repository's file replaces; the
    repository's entry, its project and branch alone where it has a file; the file's lines
    but its policies; the local file's clone of the repository and certificate.
    """
    own_lines = _flat("", {k: v for k, v in (own or {}).items() if k != "branch_policies"})
    replaced = {line for line, _ in own_lines if line.startswith("svd.")}
    entry = app["repositories"][name]
    shared = {
        k: dict(v) if isinstance(v, dict) else v
        for k, v in app.items()
        if k not in ("repositories", "settings", "projects")
    }
    for section, held in app.get("projects", {}).get(str(entry["project"]).strip(), {}).items():
        shared.setdefault(section, {}).update(held)
    rows = [
        ShownLine(line, _shown_value(value), SETTINGS_FILE)
        for line, value in _flat("", shared)
        if line not in replaced
    ]
    kept = entry if own is None else {k: entry[k] for k in ("project", "integration_branch")}
    rows += [
        ShownLine(line, _shown_value(value), SETTINGS_FILE)
        for line, value in _flat(f"repositories.{name}", kept)
    ]
    rows += [ShownLine(line, _shown_value(value), REPOSITORY_FILE) for line, value in own_lines]
    near = {
        k: v
        for k, v in {
            "clones": {name: local["clones"][name]} if name in local.get("clones", {}) else {},
            "warehouse": local.get("warehouse", {}),
        }.items()
        if v
    }
    rows += [ShownLine(line, _shown_value(value), LOCAL_FILE) for line, value in _flat("", near)]
    return tuple(rows)
