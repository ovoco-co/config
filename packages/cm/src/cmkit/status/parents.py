"""Each requirement's parent paragraph, from one build of the repository."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.api import moment
from cmkit.atc import atc
from cmkit.database import records
from cmkit.release import history
from cmkit.status import traces
from cmkit.status.traces import Table, Trace
from cmkit.store import store

LOADED = "collect load"
COLUMNS = ["Requirement", "Paragraph", "Parent", "Verification method"]
SYSTEM = "system"
OUTSIDE_COLUMNS = ["Requirement", "Parent", "Parent is a requirement"]


def paragraph(parent: str, prefixes: list[str]) -> str:
    """Return the paragraph a parent names: the parent without its prefix and one divider."""
    name = sheet.key(parent)
    fitting = [p for p in prefixes if name.startswith(sheet.key(p))]
    if not fitting:
        return parent
    rest = parent.strip()[len(max(fitting, key=len).strip()) :]
    return rest[1:] if rest[:1] in ("-", " ", ".") else rest


def _run(runs: list[traces.Run]) -> tuple[Any, ...] | None:
    """Return the run of the latest build among the runs, with what the statement names."""
    if not runs:
        return None
    found = records.current().facts.rows("atc_run", {"folder": runs[-1].folder})
    if not found:
        return None
    r = found[0]
    return r["folder"], r["build_id"], r["repository"], r["branch"], r["stored_at"]


def _outside(stated: list[Any]) -> list[dict[str, Any]]:
    """Return each parent that belongs to no listed specification, with its requirement."""
    known = {sheet.key(str(row[0])) for row in stated}
    rows = [
        (name, parent, "yes" if sheet.key(str(parent)) in known else "")
        for name, parent, _, _, belongs in stated
        if parent and not belongs
    ]
    rows.sort(key=lambda row: sheet.key(str(row[0])))
    return [dict(zip(OUTSIDE_COLUMNS, row, strict=True)) for row in rows]


def parents(settings: settings_module.Settings, folder: Path, tag: str = "") -> Trace:
    """Return each specification's requirements with their paragraphs, from one build.

    With a tag, the run read is that of the latest build of the commit the tag marks. Without
    one, it is that of the latest build of a branch of the settings file's repository.
    Outcomes per requirement below the system level: a row on the table of each
    specification it names a paragraph of; a row in `lacking`, with the reason, when a parent
    names a specification and no paragraph or when it states no parent. Outcomes per parent
    that belongs to no listed specification: a row in `no-specification`, which says whether
    the parent is a requirement of the run. Outcomes for the report: flagged when `lacking`
    has a row; nothing listed, and flagged, when no such build is loaded or the run has no
    requirements; NoLoad; NoTag; SettingMissing.
    """
    repository = "" if tag else settings.require_repository()
    with store.connect(folder) as db:
        as_of = history.as_of(db, traces.LOADS) if tag else moment.of(db, atc.LOADER)
        runs = traces.release_runs(tag) if tag else traces.repository_runs(repository)
        run = _run(runs)
        stated = (
            [
                (
                    r["requirement"],
                    r["parent"],
                    r["level"],
                    r["verification_method"],
                    r["specification"],
                )
                for r in records.current().facts.rows("atc_requirement_parent", {"folder": run[0]})
            ]
            if run
            else []
        )
    loaded = traces.LOADED if tag else LOADED
    if run is None:
        of = tag or f"a branch of {repository}"
        statement = f"No build of {of} has been loaded, so the report lists nothing."
        return Trace(as_of, loaded, statement, flagged=True)
    read = f"un of build {run[1]} of {run[2]} on {atc.branch(str(run[3]))}, stored {run[4]}"
    read = f"{tag}, r{read}" if tag else f"R{read}"
    if not stated:
        statement = f"{read}, has no requirements, so the report lists nothing."
        return Trace(as_of, loaded, statement, flagged=True)
    tables = {name: Table(name, name, COLUMNS) for name in settings.atc_specifications}
    lacking: dict[str, dict[str, Any]] = {}
    placed: set[str] = set()
    below = [row for row in stated if sheet.key(str(row[2])) != SYSTEM]
    for name, parent, _, method, belongs in sorted(below, key=lambda row: sheet.key(str(row[0]))):
        key = sheet.key(str(name))
        if belongs in tables:
            where = paragraph(str(parent), settings.atc_specifications[belongs])
            if where:
                values = (name, where, parent, method)
                tables[belongs].rows.append(dict(zip(COLUMNS, values, strict=True)))
                placed.add(key)
            else:
                reason = f"names {belongs} and no paragraph"
                lacking[key] = {"Requirement": name, "Reason": reason}
    for name in dict.fromkeys(str(row[0]) for row in below):
        own = [row for row in below if row[0] == name]
        key = sheet.key(name)
        if key not in placed and key not in lacking and not any(row[1] for row in own):
            lacking[key] = {"Requirement": name, "Reason": "states no parent"}
    listed = [lacking[key] for key in sorted(lacking)]
    statement = (
        f"{read}: {len(placed)} requirements with a parent paragraph, {len(listed)} lacking one."
    )
    last = Table("lacking", "Requirements Lacking A Parent Paragraph", ["Requirement", "Reason"])
    last.rows = listed
    outside = Table(
        "no-specification", "Parents That Name No Listed Specification", OUTSIDE_COLUMNS
    )
    outside.rows = _outside(stated)
    return Trace(as_of, loaded, statement, [*tables.values(), last, outside], bool(listed))
