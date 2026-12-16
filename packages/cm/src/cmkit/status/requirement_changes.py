"""A release's requirement changes, each with the change request it was made under."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.database import records
from cmkit.release import contents, history
from cmkit.status import matrix, traces
from cmkit.status.traces import Table, Trace
from cmkit.store import store

ENDING = ".req.md"
FILE_COLUMNS = ["File", "Commits", "Changes", "Change requests", "Status"]
REQUEST_COLUMNS = [
    "Change request",
    "Change",
    "Category",
    "Requirement reference",
    "Parents",
    "Status",
]
UNDER = "under a change request"
NONE = "no change request"
IN_RUN = "in the run"
NOT_IN_RUN = "not in the run"
FLAGGED = {NONE, NOT_IN_RUN}


def _many(count: int, one: str, more: str) -> str:
    return f"{count} {one if count == 1 else more}"


def _join(values: list[Any]) -> str:
    return ", ".join(str(value) for value in dict.fromkeys(values) if value not in ("", None))


def _files(db: Any, added: set[str], made: dict[str, matrix.Change]) -> list[dict[str, Any]]:
    """Return a row for each requirement file the commits changed, in path order."""
    found: dict[str, list[str]] = {}
    for commit, path in sorted(
        ((f.commit_id, f.path) for f in records.current().code.files()), key=lambda f: f[1]
    ):
        if commit in added and str(path).lower().endswith(ENDING):
            found.setdefault(str(path), []).append(str(commit))
    rows = []
    for path, commits in found.items():
        under = [made.get(commit) for commit in sorted(commits)]
        status = NONE if any(c is None or not c.number for c in under) else UNDER
        rows.append(
            {
                "File": path,
                "Commits": _join([commit[:8] for commit in sorted(commits)]),
                "Changes": _join(sorted({c.id for c in under if c is not None})),
                "Change requests": _join(sorted({c.number for c in under if c and c.number})),
                "Status": status,
            }
        )
    return rows


def _requests(
    changes: list[matrix.Change],
    references: dict[str, str],
    parents: dict[str, list[str]] | None,
) -> list[dict[str, Any]]:
    """Return a row for each change request the release installs, with its requirement's parents."""
    rows = []
    for change in (c for c in changes if c.number):
        named = None if parents is None else parents.get(sheet.key(change.number))
        status = NOT_IN_RUN if named is None else IN_RUN
        reference = references.get(change.number, "")
        values = (change.number, change.id, change.category, reference, _join(named or []), status)
        rows.append(dict(zip(REQUEST_COLUMNS, values, strict=True)))
    return rows


def changes(settings: settings_module.Settings, folder: Path, tag: str) -> Trace:
    """Return the requirement files a release changed and the change requests it installs.

    Outcomes per requirement file a commit of the release changed: `no change request` where a
    commit ties to no change or to a change with no change request, else `under a change
    request`, with every change request that changed it. Outcomes per change request: `in the
    run` where the latest run of the tag's commit has its requirement, with the parents it names,
    and `not in the run` where the run lacks it or none is loaded. Flagged when a file reads `no
    change request`, a change request reads `not in the run`, a commit of the release is not
    scanned, or no run is loaded; NoLoad; NoTag.
    """
    with store.connect(folder) as db:
        as_of = history.as_of(db, traces.LOADS)
        earlier, added = contents.span(db, tag, None)
        _, installed = matrix.changes(db, settings, tag)
        made = {commit: change for change in installed for commit in change.commits}
        scanned = {s.commit_id for s in records.current().code.scans()}
        references = {
            str(number): str(reference or "")
            for number, reference in (
                (r["number"], r["reference"])
                for r in records.current().facts.rows("change_request")
            )
        }
        files = _files(db, added, made)
        runs = traces.release_runs(tag)
        parents: dict[str, list[str]] | None = None
        if runs:
            parents = {}
            for name, parent in (
                (r["requirement"], r["parent"])
                for r in records.current().facts.rows(
                    "atc_requirement_parent", {"folder": runs[-1].folder}
                )
            ):
                listed = parents.setdefault(sheet.key(str(name)), [])
                if parent and str(parent) not in listed:
                    listed.append(str(parent))
    requests = _requests(installed, references, parents)
    unscanned = len(added - scanned)
    none = sum(1 for row in files if row["Status"] == NONE)
    missing = sum(1 for row in requests if row["Status"] == NOT_IN_RUN)
    since = f" since {earlier}" if earlier else ""
    parts = [
        f"{tag}{since}: {_many(len(files), 'requirement file', 'requirement files')} changed,"
        f" {none} under no change request;"
        f" {_many(len(requests), 'change request', 'change requests')},"
        f" {missing} not in the run."
    ]
    if unscanned:
        parts.append(
            f"{_many(unscanned, 'commit of the release is', 'commits of the release are')}"
            " not scanned; run cm record load files."
        )
    if not runs:
        parts.append(f"No build of {tag} has been loaded, so no change request's parents are read.")
    file_table = Table("files", "Requirement Files Changed", FILE_COLUMNS)
    file_table.rows = files
    request_table = Table("requests", "Change Requests Of The Release", REQUEST_COLUMNS)
    request_table.rows = requests
    flagged = (
        bool(unscanned) or not runs or any(row["Status"] in FLAGGED for row in [*files, *requests])
    )
    return Trace(as_of, traces.LOADED, " ".join(parts), [file_table, request_table], flagged)
