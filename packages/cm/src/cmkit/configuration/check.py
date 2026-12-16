"""The drift audit of the app's settings and each repository's own file."""

import json
import re
import tomllib
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from datetime import date
from typing import Any, Protocol

from kitcore import formats as kitformats

from cmkit import layout, table
from cmkit import settings as settings_module
from cmkit.errors import Failure

__all__ = [
    "BadListing",
    "Facts",
    "Fault",
    "exit_code",
    "faults",
    "gate_types",
    "pipeline_ref",
    "read_facts",
    "text",
]

DIFFERENCE_LINES = ("repository", "line", "reason", "approval", "ends")
REF_LINE = re.compile(r"^\s*ref:\s*(refs/\S+)\s*$", re.MULTILINE)
GATE_LINE = re.compile(r"^\s*-?\s*gate_type:\s*([A-Za-z0-9_]+)")
TOP_LINE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\s*:")
APP = settings_module.SETTINGS_FILE


class BadListing(Failure):
    """A known difference in the app's file lacks a part or has a day that is no day."""


@dataclass(frozen=True)
class Fault:
    """One fault the audit found: the repository, its kind, the line, and what it is."""

    repository: str
    kind: str
    line: str
    detail: str
    expected: bool = False


@dataclass(frozen=True)
class Facts:
    """What the server gave the audit, read at the command's edge."""

    files: dict[str, str | None]
    unread: dict[str, str]
    atc_configs: dict[str, str | None]
    unlisted: list[str]
    group_matches: dict[str, list[str]]
    people: dict[str, int]
    builds: dict[str, list[tuple[int, str, str]]] = field(default_factory=dict)
    pipeline_refs: dict[str, str | None] = field(default_factory=dict)
    settings_ref: str | None = None


def gate_types(text: str) -> list[str]:
    """Return the gate types of the quality_gates section of an ATC configuration's text."""
    found: list[str] = []
    inside = False
    for line in text.splitlines():
        if TOP_LINE.match(line):
            inside = line.split(":", 1)[0].strip() == "quality_gates"
            continue
        matched = GATE_LINE.match(line) if inside else None
        if matched:
            found.append(matched.group(1))
    return found


def pipeline_ref(text: str) -> str | None:
    """Return the ref a pipeline file's settings resource names, or None where it names none."""
    matched = REF_LINE.search(text)
    return matched.group(1) if matched else None


def _differences(app: dict[str, Any]) -> list[dict[str, str]]:
    """Return the known differences the app's file lists; raise BadListing for a bad one."""
    listed = app.get("settings", {}).get("known_differences", [])
    for index, item in enumerate(listed, 1):
        for key in DIFFERENCE_LINES:
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise BadListing(f"settings.known_differences item {index} names no {key}")
        try:
            if not DAY.fullmatch(item["ends"]):
                raise ValueError(item["ends"])
            date.fromisoformat(item["ends"])
        except ValueError as error:
            raise BadListing(
                f"settings.known_differences item {index} ends on {item['ends']}; write YYYY-MM-DD"
            ) from error
    return list(listed)


# A day as YYYY-MM-DD alone: date.fromisoformat also takes 20261201 and week dates.
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def _reviewer_groups(app: dict[str, Any]) -> list[str]:
    """Return the reviewer groups the app's file requires, its project tables' after its own."""
    tables = [app, *app.get("projects", {}).values()]
    reviewers = [r for t in tables for r in t.get("policies", {}).get("required_reviewers", [])]
    return list(dict.fromkeys(str(r["group"]) for r in reviewers if r.get("group")))


def _repository(name: str, entry: dict[str, Any], facts: Facts, gates: list[str]) -> list[Fault]:
    """Return the faults of one listed repository: its file, its lines, and its gates."""
    if name in facts.unread:
        return [Fault(name, "Not checked", settings_module.REPOSITORY_FILE, facts.unread[name])]
    inline = [k for k in entry if k not in ("project", "integration_branch")]
    text = facts.files.get(name)
    if text is None:
        if inline:
            return [
                Fault(name, "Old layout", settings_module.REPOSITORY_FILE, "lines in settings.toml")
            ]
        return [
            Fault(
                name, "No file", settings_module.REPOSITORY_FILE, "none on the integration branch"
            )
        ]
    found = [
        Fault(
            name,
            "Wrong file",
            f"repositories.{name}.{k}",
            f"belongs in {settings_module.REPOSITORY_FILE}",
        )
        for k in inline
    ]
    try:
        own = tomllib.loads(text)
        layout.FORMATS.take(own, f"{settings_module.REPOSITORY_FILE} of {name}", "repository")
    except tomllib.TOMLDecodeError as error:
        return [*found, Fault(name, "Bad file", settings_module.REPOSITORY_FILE, str(error))]
    except kitformats.LaterFormat as error:
        return [*found, Fault(name, "Later format", settings_module.REPOSITORY_FILE, str(error))]
    except kitformats.BadFormat as error:
        return [*found, Fault(name, "Bad file", settings_module.REPOSITORY_FILE, str(error))]
    found += [
        Fault(name, "Wrong file", line, message)
        for line, message in settings_module.repository_placement(name, own)
    ]
    try:
        settings_module.branch_policies(name, own, str(entry["integration_branch"]))
    except settings_module.BadSettingsFile as error:
        found.append(Fault(name, "Bad file", "branch_policies", str(error)))
    runs = own.get("atc", {}).get("runs", True) if isinstance(own.get("atc"), dict) else True
    if gates and runs:
        config = facts.atc_configs.get(name)
        missing = [g for g in gates if config is None or g not in gate_types(config)]
        if config is None:
            found.append(
                Fault(
                    name,
                    "Fewer gates",
                    "quality_gates",
                    "no atc_config.yaml on the integration branch",
                )
            )
        elif missing:
            found.append(
                Fault(name, "Fewer gates", "quality_gates", "missing " + ", ".join(missing))
            )
    return found


def faults(app: dict[str, Any], facts: Facts, today: str) -> list[Fault]:
    """Return each fault of the app's settings and the repositories' files, as of a day.

    Outcomes: No file, Old layout, Not checked, Wrong file, Bad file, Unexpected repository,
    Fewer gates, Empty group, Ambiguous group, Changed pipeline, and Other settings ref; a fault a
    known difference lists reads expected up to its end day; BadListing for a bad listing.
    """
    listed = _differences(app)
    gates = _gates(app.get("atc"), "atc")
    by_project = {
        str(project).strip(): _gates(lines["atc"], f"projects.{project}.atc")
        for project, lines in (app.get("projects") or {}).items()
        if isinstance(lines, dict)
        and isinstance(lines.get("atc"), dict)
        and "minimum_gates" in lines["atc"]
    }
    found: list[Fault] = []
    for name, entry in products(app).items():
        project = str(entry.get("project", "")).strip()
        found += _repository(name, entry, facts, by_project.get(project, gates))
    found += [
        Fault(
            name,
            "Unexpected repository",
            settings_module.REPOSITORY_FILE,
            "not in the repositories section",
        )
        for name in facts.unlisted
    ]
    for group in _reviewer_groups(app):
        matches = facts.group_matches.get(group, [])
        if len(matches) > 1:
            found.append(
                Fault(
                    APP,
                    "Ambiguous group",
                    group,
                    ", ".join(matches) + "; name it as [<project>]\\<group>",
                )
            )
        elif matches and facts.people.get(matches[0], 0) == 0:
            found.append(Fault(APP, "Empty group", group, f"{matches[0]} has no person in it"))
        elif not matches:
            found.append(Fault(APP, "Empty group", group, "the server has no such group"))
    for name, runs in facts.builds.items():
        if len(runs) >= 2 and runs[0][1:] != runs[1][1:]:
            (new, new_definition, new_stage), (old, old_definition, old_stage) = runs[0], runs[1]
            found.append(
                Fault(
                    name,
                    "Changed pipeline",
                    "definition",
                    f"build {new}: definition {new_definition}, stage {new_stage};"
                    f" build {old}: definition {old_definition}, stage {old_stage}",
                )
            )
    for name, ref in facts.pipeline_refs.items():
        if facts.settings_ref and ref and ref != facts.settings_ref:
            found.append(
                Fault(name, "Other settings ref", "ref", f"{ref}, builds read {facts.settings_ref}")
            )
    return [_marked(f, listed, today) for f in found]


def _marked(fault: Fault, listed: list[dict[str, str]], today: str) -> Fault:
    """Return the fault, read expected where a listing covers it and has not ended."""
    for item in listed:
        if (
            item["repository"] == fault.repository
            and item["line"] == fault.line
            and date.fromisoformat(today) <= date.fromisoformat(item["ends"])
        ):
            return replace(
                fault,
                expected=True,
                detail=f"{fault.detail}; expected: {item['reason']}, {item['approval']},"
                f" until {item['ends']}",
            )
    return fault


def exit_code(found: list[Fault]) -> int:
    """Return 0 where each fault is expected or there is none, else 1."""
    return 1 if any(not f.expected for f in found) else 0


def text(found: list[Fault], as_json: bool = False) -> str:
    """Return the faults as a table, or as JSON, or the line that says there is none."""
    if as_json:
        return json.dumps(
            {"faults": [asdict(f) for f in found], "exit": exit_code(found)}, indent=2
        )
    if not found:
        return "No fault: each repository's settings agree with the app's"
    rows = [
        {
            "Repository": f.repository,
            "Fault": f.kind + (" (expected)" if f.expected else ""),
            "Line": f.line,
            "Detail": f.detail,
        }
        for f in found
    ]
    return table.render(rows)


class Reader(Protocol):
    """The server reads the audit makes."""

    def file_text(self, project: str, repository_id: str, path: str, branch: str) -> str | None: ...

    def repository_list(self, project: str) -> list[tuple[str, str]]: ...

    def groups_named(self, name: str) -> list[tuple[str, str]]: ...

    def people_in(self, group_id: str) -> int: ...

    def build_definition(self, project: str, name: str) -> dict[str, Any] | None: ...

    def branch_builds(self, project: str, definition: int, branch: str) -> list[int]: ...

    def gate_settings(self, project: str, build: int) -> dict[str, str] | None: ...


def products(app: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return the repositories whose builds run the kit: all but the settings repository.

    The settings repository has no `cm-repository.toml`, ATC gates, or pipeline file of its own,
    so the product checks leave it out where it is listed for the loads to trace.
    """
    settings_name = settings_module.folded(str(app.get("settings", {}).get("repository", "")))
    return {
        str(n): dict(e)
        for n, e in app["repositories"].items()
        if settings_module.folded(str(n)) != settings_name
    }


def _gates(section: Any, where: str) -> list[str]:
    """Return a section's minimum gates; BadListing where they are not a list of gate names."""
    if not isinstance(section, dict):
        return []
    named = section.get("minimum_gates", [])
    if not isinstance(named, list) or not all(isinstance(g, str) and g.strip() for g in named):
        raise BadListing(f"{where}.minimum_gates has to be a list of gate names")
    return [g.strip() for g in named]


def _build_name(own: str | None, entry: dict[str, Any]) -> str:
    """Return a repository's pipeline name, from its file or else from its inline lines."""
    if own is not None:
        try:
            data = tomllib.loads(own)
            layout.FORMATS.take(data, settings_module.REPOSITORY_FILE, "repository")
        except (tomllib.TOMLDecodeError, kitformats.FormatFault):
            return ""
        section = data.get("repository")
        found = section.get("build") if isinstance(section, dict) else None
        return str(found or "")
    return str(entry.get("build") or "")


def _stage(found: dict[str, str]) -> str:
    """Return the compliance stage a gate run read: its settings commit, else its settings tag."""
    return found.get("compliance_commit") or found.get("compliance_tag") or "none"


def read_facts(
    app: dict[str, Any], readers: Callable[[str], Reader], settings_ref: str | None
) -> Facts:
    """Read from the servers what the audit judges: files, gates, groups, builds, and refs.

    `readers` gives a repository's reader, of its own collection where its entry names one; a
    project's list of repositories is read from its first repository's, and the groups from
    the settings repository's.
    """
    path = "/" + settings_module.REPOSITORY_FILE
    files: dict[str, str | None] = {}
    unread: dict[str, str] = {}
    configs: dict[str, str | None] = {}
    builds: dict[str, list[tuple[int, str, str]]] = {}
    refs: dict[str, str | None] = {}
    entries = {str(n): dict(e) for n, e in app["repositories"].items()}
    for name, entry in products(app).items():
        project, branch = str(entry["project"]), str(entry["integration_branch"])
        reader = readers(name)
        try:
            own = reader.file_text(project, name, path, branch)
        except Exception as error:
            unread[name] = str(error)
            continue
        if own is not None:
            files[name] = own
            configs[name] = reader.file_text(project, name, "/atc_config.yaml", branch)
        definition = (
            reader.build_definition(project, _build_name(own, entry))
            if _build_name(own, entry)
            else None
        )
        if definition is None:
            continue
        yaml_file = str(definition.get("process", {}).get("yamlFilename", ""))
        if yaml_file:
            pipeline = reader.file_text(project, name, "/" + yaml_file.lstrip("/"), branch)
            refs[name] = pipeline_ref(pipeline) if pipeline else None
            if refs[name] is None:
                refs.pop(name)
        runs: list[tuple[int, str, str]] = []
        for build in reader.branch_builds(project, int(definition["id"]), branch):
            found = reader.gate_settings(project, build)
            if found:
                runs.append((build, found["definition_version"], _stage(found)))
            if len(runs) == 2:
                break
        if runs:
            builds[name] = runs
    listed = {settings_module.folded(n) for n in entries}
    settings_name = str(app.get("settings", {}).get("repository", ""))
    unlisted: list[str] = []
    for project in dict.fromkeys(str(e["project"]) for e in entries.values()):
        reader = readers(next(n for n, e in entries.items() if str(e["project"]) == project))
        for name, branch in reader.repository_list(project):
            if settings_module.folded(name) in listed | {settings_module.folded(settings_name)}:
                continue
            if reader.file_text(project, name, path, branch) is not None:
                unlisted.append(name)
    matches: dict[str, list[str]] = {}
    people: dict[str, int] = {}
    reader = readers(settings_name or next(iter(entries)))
    for group in _reviewer_groups(app):
        named = reader.groups_named(group)
        matches[group] = [full for full, _ in named]
        if len(named) == 1:
            people[named[0][0]] = reader.people_in(named[0][1])
    return Facts(files, unread, configs, unlisted, matches, people, builds, refs, settings_ref)
