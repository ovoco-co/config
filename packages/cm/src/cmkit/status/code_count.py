"""A line's lines of code at the commits the lead chooses, as month and release entries.

The count reads the commit from Git through `record`, never the clone's working folder, so it
gives the same rows on any computer. The entry is written through `warehouse`, which owns the
table; this module only works out the rows.
"""

import json
import re
from collections.abc import Mapping
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from kitcore import account
from kitcore import sqlserver as database

from cmkit import table
from cmkit.errors import Failure
from cmkit.record import numstat
from cmkit.settings import TrackedFiles
from cmkit.status.lines import GENERATED, SOURCE, classed, language_of
from cmkit.warehouse import code_counts
from cmkit.warehouse.code_counts import Entry

MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
TOTAL = "Total"
BINARY_PROBE = 8000


class Store(Protocol):
    """Where a line's entries are kept: the warehouse, or a test's stand-in."""

    def previous_month(self, repository: str, branch: str, month: str) -> str | None:
        """Return the commit of the line's latest month entry before the month."""
        ...

    def write(self, entry: Entry, rows: list[dict[str, Any]]) -> None:
        """Replace the entry's rows."""
        ...


def lines_in(body: bytes) -> int:
    """Return a file's physical lines: its newlines, and one more where its last line has none.

    A file with a zero byte near its start is binary, as Git judges it, and has no lines.
    """
    if b"\0" in body[:BINARY_PROBE]:
        return 0
    return body.count(b"\n") + (1 if body and not body.endswith(b"\n") else 0)


def _kind(path: str, tracked: TrackedFiles) -> tuple[str, str] | None:
    """Return a file's class and language for the count, or None for a file it leaves out."""
    kind, language = classed(path, tracked)
    if kind == SOURCE and language:
        return SOURCE, language
    if kind == GENERATED:
        return GENERATED, language_of(path.rsplit("/", 1)[-1], tracked) or ""
    return None


def _size(clone: Path, commit: str, tracked: TrackedFiles) -> dict[tuple[str, str], list[int]]:
    listed = [
        (key, blob)
        for path, blob, _ in numstat.tree(clone, commit, tracked.folders)
        if (key := _kind(path, tracked))
    ]
    read = numstat.blobs(clone, sorted({blob for _, blob in listed}))
    found: dict[tuple[str, str], list[int]] = {(SOURCE, name): [0, 0] for name in tracked.languages}
    for key, blob in listed:
        held = found.setdefault(key, [0, 0])
        held[0] += 1
        held[1] += lines_in(read[blob])
    return found


def _change(
    clone: Path, start: str, commit: str, tracked: TrackedFiles
) -> dict[tuple[str, str], list[int]]:
    found: dict[tuple[str, str], list[int]] = {}
    for path, count in numstat.between(clone, start, commit, tracked.folders).items():
        if key := _kind(path, tracked):
            held = found.setdefault(key, [0, 0])
            held[0] += count.added or 0
            held[1] += count.removed or 0
    return found


def _churn(
    clone: Path, start: str, commit: str, tracked: TrackedFiles
) -> dict[tuple[str, str], list[int]]:
    """Return each merge's own lines added and removed, summed, for the merges on the line."""
    found: dict[tuple[str, str], list[int]] = {}
    for merge in numstat.merges(clone, start, commit):
        for path, count in numstat.between(clone, f"{merge}^1", merge, tracked.folders).items():
            if key := _kind(path, tracked):
                held = found.setdefault(key, [0, 0])
                held[0] += count.added or 0
                held[1] += count.removed or 0
    return found


def _modified(
    clone: Path, start: str, commit: str, tracked: TrackedFiles
) -> dict[tuple[str, str], list[int]]:
    """Return the estimate of modified lines: in each changed block, the fewer of its sides."""
    found: dict[tuple[str, str], list[int]] = {}
    for path, blocks in numstat.hunks(clone, start, commit, tracked.folders).items():
        if key := _kind(path, tracked):
            held = found.setdefault(key, [0])
            held[0] += sum(min(removed, added) for removed, added in blocks)
    return found


def rows(
    clone: Path,
    commit: str,
    start: str | None,
    tracked: TrackedFiles,
    churn: bool = False,
    modified: bool = False,
) -> list[dict[str, Any]]:
    """Return the entry's rows: each language's source, the source total, then generated files.

    Outcomes: a generated row for each language with generated files; files and lines at the
    commit; lines added and removed since `start`, or None for a line's first entry; with
    `churn` and `modified`, their columns, None for a first entry; a listed language with no
    files at 0.
    """
    sized = _size(clone, commit, tracked)
    changed = _change(clone, start, commit, tracked) if start else {}
    churned = _churn(clone, start, commit, tracked) if start and churn else {}
    paired = _modified(clone, start, commit, tracked) if start and modified else {}

    def summed(
        found: dict[tuple[str, str], list[int]], keys: list[tuple[str, str]], at: int
    ) -> int:
        return sum(found[k][at] for k in keys if k in found)

    def row(label: tuple[str, str], keys: list[tuple[str, str]]) -> dict[str, Any]:
        made: dict[str, Any] = {
            "class": label[0],
            "language": label[1],
            "files": summed(sized, keys, 0),
            "lines": summed(sized, keys, 1),
            "lines_added": summed(changed, keys, 0) if start else None,
            "lines_removed": summed(changed, keys, 1) if start else None,
        }
        if churn:
            made["churn_added"] = summed(churned, keys, 0) if start else None
            made["churn_removed"] = summed(churned, keys, 1) if start else None
        if modified:
            made["lines_modified"] = summed(paired, keys, 0) if start else None
        return made

    keys = sorted(set(sized) | set(changed), key=lambda k: (-sized.get(k, [0, 0])[1], k[1]))
    source = [k for k in keys if k[0] == SOURCE]
    return [
        *(row(k, [k]) for k in source),
        row((SOURCE, TOTAL), source),
        *(row(k, [k]) for k in keys if k[0] == GENERATED),
    ]


def clone_of(settings: Any) -> Path:
    """Return the clone the settings name, as a path; raise Failure where none is named."""
    if not settings.code_clone:
        raise Failure("Settings file names no clone for the repository; the count reads it")
    clone = Path(settings.code_clone)
    clone = clone if clone.is_absolute() else Path(settings.folder) / clone
    numstat.check(clone)
    return clone


def month(
    settings: Any,
    store: Store,
    name: str,
    commit: str | None,
    release: str | None,
    branch: str | None,
    *,
    churn: bool = False,
    modified: bool = False,
) -> tuple[Entry, list[dict[str, Any]]]:
    """Count a line's month at a commit, write the entry, and return it with its rows.

    Outcomes: the commit given, or the line's last month's commit with no change; the change
    from the line's previous month entry; the release given, or the repository's setting.
    Failure for a month not YYYY-MM, no commit and no earlier entry, or no release; Missing for
    a commit the clone lacks.
    """
    if not MONTH.match(name):
        raise Failure("--month has to be a month, YYYY-MM")
    tracked = settings.tracked_files
    if tracked is None:
        raise Failure("Settings file names no tracked_files section")
    repository = settings.require_repository()
    line = branch or settings.integration_branch
    toward = release or settings.release_of(repository)
    if not toward:
        raise Failure(f"Give --release, or set release on the repository {repository}")
    clone = clone_of(settings)
    start = store.previous_month(repository, line, name)
    if commit:
        counted = numstat.resolve(clone, commit)
    elif start:
        counted = start
    else:
        raise Failure(f"The line {repository} {line} has no month entry yet; give --commit")
    entry = Entry(repository, line, "month", name, toward, counted, start)
    made = rows(clone, counted, start, tracked, churn, modified)
    store.write(entry, made)
    return entry, made


def _branch_head(clone: Path, branch: str) -> str:
    """Return the branch's head, as the clone last fetched it, or as its local branch."""
    try:
        return numstat.resolve(clone, f"origin/{branch}")
    except numstat.Missing:
        return numstat.resolve(clone, branch)


def release_end(
    settings: Any,
    store: Store,
    tag: str,
    start: str | None,
    branch: str | None,
    *,
    churn: bool = False,
    modified: bool = False,
) -> tuple[Entry, list[dict[str, Any]]]:
    """Count a release's tag, write the entry, and return it with its rows.

    Outcomes: the change from `start`, or from the merge base of the tag and the repository's
    parent branch, the release's own work. Failure for a tag not on the branch, or for a tag and
    a parent branch that share no commit where `start` is not given.
    """
    tracked = settings.tracked_files
    if tracked is None:
        raise Failure("Settings file names no tracked_files section")
    repository = settings.require_repository()
    line = branch or settings.integration_branch
    clone = clone_of(settings)
    counted = numstat.resolve(clone, tag)
    if not numstat.is_ancestor(clone, counted, _branch_head(clone, line)):
        raise Failure(f"The tag {tag} is not on {line}")
    if start:
        fork = numstat.resolve(clone, start)
    else:
        parent = settings.parent_branch_of(repository)
        found = numstat.merge_base(clone, counted, _branch_head(clone, parent))
        if found is None:
            raise Failure(f"{tag} and {parent} share no commit; give --from")
        fork = found
    entry = Entry(repository, line, "release", tag, tag, counted, fork)
    made = rows(clone, counted, fork, tracked, churn, modified)
    store.write(entry, made)
    return entry, made


STATEMENT = (
    "Lines are physical lines of the files at the commit, read from Git; generated files are"
    " counted apart."
)


def modes(
    month: str | None,
    release_end: str | None,
    report: bool,
    release: str | None,
    period: str | None,
) -> str:
    """Return the one mode the options give, or raise Failure where they give none or several.

    `--release` with `--month` names the release the month is toward; alone, it is
    the count of the lines a release's tag changed.
    """
    given = [
        name
        for name, on in (
            ("month", month),
            ("release-end", release_end),
            ("report", report),
            ("release", release and not month),
            ("period", period),
        )
        if on
    ]
    if len(given) != 1:
        raise Failure("Give one of --month, --release-end, --report, --release, or --period")
    return given[0]


def shown(entry: Entry, made: list[dict[str, Any]], as_json: bool) -> str:
    """Return an entry and its rows as text, or as JSON."""
    if as_json:
        return json.dumps({"entry": asdict(entry), "rows": made}, indent=2)
    toward = f", release {entry.release}" if entry.kind == "month" else ""
    head = [
        f"{entry.repository} {entry.branch}, {entry.kind} {entry.name}{toward}",
        f"Commit {entry.commit[:8]}, counted from "
        + (entry.start[:8] if entry.start else "nothing: the line's first entry"),
    ]
    return "\n".join([*head, table.render(made), STATEMENT])


def command(
    settings: Any,
    mode: str,
    named: str,
    commit: str | None,
    release: str | None,
    branch: str | None,
    as_json: bool,
    environ: Mapping[str, str],
    *,
    churn: bool = False,
    modified: bool = False,
) -> tuple[int, str]:
    """Count a month or a release's tag, and write its entry to the warehouse.

    `named` is the month for `month` and the tag for `release-end`; `commit` is the month's
    commit, or the release's fork point.
    """
    settings.require_warehouse()
    with database.connect(
        settings.warehouse_place, settings.warehouse_database, environ, autocommit=False
    ) as connection:
        store = code_counts.Warehouse(
            connection,
            settings.warehouse_schema,
            settings.network,
            settings.name,
            account.signed_in(environ),
            datetime.now(UTC),
        )
        if mode == "month":
            entry, made = month(
                settings, store, named, commit, release, branch, churn=churn, modified=modified
            )
        else:
            entry, made = release_end(
                settings, store, named, commit, branch, churn=churn, modified=modified
            )
    return 0, shown(entry, made, as_json)
