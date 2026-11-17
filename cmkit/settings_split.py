"""Split a single settings file into the app's file, the local file, and repository files."""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module

BARE = re.compile(r"^[A-Za-z0-9_-]+$")
SETTINGS_REPOSITORY = "CM-Settings"
MOVED_LINES = ("release_branch", "build", "approvers", "area")


@dataclass(frozen=True)
class Split:
    """The three kinds of file a single settings file splits into, with the pull requests."""

    app: str
    local: str
    repositories: dict[str, str]
    pull_requests: list[str]


def _key(name: str) -> str:
    """Return a TOML key, bare where it can be, else in quotation marks."""
    return name if BARE.match(name) else json.dumps(name, ensure_ascii=False)


def _value(value: Any) -> str:
    """Return a TOML value: true or false, a number, text, or a list of them."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(_value(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def toml_text(data: dict[str, Any], within: str = "") -> str:
    """Return the TOML text of tables of lines, tables within tables, and lists of tables."""
    lines: list[str] = []
    tables: list[tuple[str, dict[str, Any]]] = []
    arrays: list[tuple[str, list[dict[str, Any]]]] = []
    for name, value in data.items():
        if isinstance(value, dict):
            tables.append((name, value))
        elif isinstance(value, list) and value and all(isinstance(v, dict) for v in value):
            arrays.append((name, value))
        else:
            lines.append(f"{_key(name)} = {_value(value)}\n")
    parts = ["".join(lines)] if lines else []
    for name, table in tables:
        path = f"{within}.{_key(name)}" if within else _key(name)
        own = {k: v for k, v in table.items() if not isinstance(v, dict) and not _array(v)}
        rest = {k: v for k, v in table.items() if isinstance(v, dict) or _array(v)}
        if own or not rest:
            parts.append(f"[{path}]\n" + toml_text(own, path))
        if rest:
            parts.append(toml_text(rest, path))
    for name, items in arrays:
        path = f"{within}.{_key(name)}" if within else _key(name)
        for item in items:
            parts.append(f"[[{path}]]\n" + toml_text(item, path))
    return "\n".join(part.rstrip("\n") + "\n" for part in parts if part)


def _array(value: Any) -> bool:
    """Return whether a value is a list of tables."""
    return isinstance(value, list) and bool(value) and all(isinstance(v, dict) for v in value)


def _draft_policy() -> dict[str, Any]:
    """Return a branch policy whose lines are left for the team to write."""
    draft = settings_module.DRAFT
    return {
        "work": draft,
        "changes": draft,
        "owner": draft,
        "takes_from": [draft],
        "sends_to": [draft],
        "retires": draft,
    }


def _repositories(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return each repository's table, in either form the code section has."""
    code = data.get("code", {})
    listed = code.get("repositories", {})
    if any(isinstance(v, dict) for v in listed.values()):
        return {str(n): dict(v) for n, v in listed.items()}
    found: dict[str, dict[str, Any]] = {}
    if code.get("repository"):
        own = {k: code[k] for k in ("integration_branch", "release_branch", "clone") if k in code}
        build = data.get("policies", {}).get("build")
        if build:
            own["build"] = build
        found[str(code["repository"])] = own
    for name, branch in listed.items():
        found[str(name)] = {"integration_branch": branch}
    return found


def split(text: str, wanted: str | None = None, kept: dict[str, Any] | None = None) -> Split:
    """Return the app's file, the local file, and each repository's file a single file makes.

    Outcomes: the app's file with each repository's project, integration branch, and its
    lines inline, so a repository not yet moved keeps working; the local file with the clones,
    the manual lines, the certificate, and the wheel folder and workspaces of the local file
    given; one repository file each, with its lines and a draft
    policy for its integration branch, its release branches, and its feature branches; the
    pull requests to make. SplitRefused for the app's file or a repository the file lacks.
    """
    data = settings_module._formatted(
        settings_module._toml(text, Path(settings_module.SETTINGS_FILE)),
        settings_module.SETTINGS_FILE,
        "settings",
    )
    if isinstance(data.get("repositories"), dict):
        raise SplitRefused("settings.toml is already the app's file; nothing to split")
    tables = _repositories(data)
    if not tables:
        raise SplitRefused("Settings file names no repository")
    if wanted is not None:
        match = next(
            (n for n in tables if settings_module.folded(n) == settings_module.folded(wanted)), None
        )
        if match is None:
            raise SplitRefused(f"Settings file names no repository {wanted}")
        wanted = match
    app = {k: dict(v) if isinstance(v, dict) else v for k, v in data.items()}
    tracking = app.get("work_tracking", {})
    project = str(tracking.pop("project", "<project>"))
    project_approvers = tracking.pop("approvers", None)
    code = app.setdefault("code", {})
    for line in ("repository", "integration_branch", "release_branch", "clone", "repositories"):
        code.pop(line, None)
    policies = app.get("policies", {})
    policies.pop("build", None)
    policies.pop("builds", None)
    builds = data.get("policies", {}).get("builds", {})
    atc = app.get("atc", {})
    requirements = atc.pop("requirements", None)
    branching = app.pop("branching", {})
    local: dict[str, Any] = {}
    manual = app.pop("manual", None)
    certificate = app.get("warehouse", {}).pop("certificate", None)
    clones = {n: t["clone"] for n, t in tables.items() if t.get("clone")}
    if clones:
        local["clones"] = clones
    if manual:
        local["manual"] = manual
    if certificate:
        local["warehouse"] = {"certificate": certificate}
    for section in ("kit", "workspaces"):
        if isinstance((kept or {}).get(section), dict):
            local[section] = dict((kept or {})[section])
    for section in [s for s, v in app.items() if isinstance(v, dict) and not v]:
        app.pop(section)
    default = code.get("default") or next(iter(tables))
    entries: dict[str, Any] = {}
    files: dict[str, str] = {}
    for name, table in tables.items():
        entry: dict[str, Any] = {
            "project": project,
            "integration_branch": table["integration_branch"],
        }
        own: dict[str, Any] = {}
        repository = {k: table[k] for k in MOVED_LINES if k in table}
        if name in builds and "build" not in repository:
            repository["build"] = builds[name]
        if project_approvers and "approvers" not in repository:
            repository["approvers"] = project_approvers
        entry.update(repository)
        scheme = {
            k: table.get(k, branching.get(k))
            for k in ("release_branches", "protected_branches")
            if table.get(k, branching.get(k))
        }
        for k, v in scheme.items():
            entry[k] = v
        if "atc" in table:
            entry["atc"] = table["atc"]
        if repository:
            own["repository"] = repository
        if branching.get("work_item_in_branch"):
            scheme["work_item_in_branch"] = branching["work_item_in_branch"]
        if scheme:
            own["branching"] = scheme
        runs = {"runs": table["atc"]} if "atc" in table else {}
        if requirements and name == default:
            runs["requirements"] = requirements
        if runs:
            own["atc"] = runs
        releases = [table["release_branch"]] if table.get("release_branch") else []
        releases += list(scheme.get("release_branches") or [])
        policy_names = [table["integration_branch"], *releases, "feature/*"]
        own["branch_policies"] = {p: _draft_policy() for p in dict.fromkeys(policy_names)}
        entries[name] = entry
        if wanted is None or name == wanted:
            files[name] = toml_text({"format": 1, **own})
    app["settings"] = {"repository": SETTINGS_REPOSITORY}
    app["repositories"] = entries
    pull_requests = [
        f"{SETTINGS_REPOSITORY}: add settings.toml on its integration branch, and tag it",
        *(
            f"{name}: add cm-repository.toml on {tables[name]['integration_branch']},"
            " with its branch policies written by the team, and the pipeline's second checkout;"
            f" then delete {name}'s inline lines from settings.toml"
            for name in files
        ),
    ]
    return Split(
        toml_text({"format": 2, **app}), toml_text({"format": 1, **local}), files, pull_requests
    )


class SplitRefused(Exception):
    """The settings file cannot be split; the message names why."""
