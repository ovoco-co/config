"""The component list of a change, the mark, and the release check."""

import csv
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

from kitcore import account

from cmkit import output, sheet
from cmkit import settings as settings_module
from cmkit.api import csvfile, moment
from cmkit.change import show
from cmkit.database import cmdb, excerpt_marks, records
from cmkit.database.excerpt_marks import ExcerptMark
from cmkit.release import contents
from cmkit.store import store

COLUMNS = ["Kind", "Name", "Files", "Note"]
CHECK_COLUMNS = ["Change", "Type", "Title", "Excerpt", "Produced at"]
PRODUCED = "produced"


@dataclass
class Listed:
    """A change's components, interfaces, and unmapped files."""

    change: int
    rows: list[dict[str, Any]] = field(default_factory=list)
    unmapped: list[str] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)

    def names(self) -> list[tuple[str, str]]:
        """Return the kinds and names that go in the written file: the unmarked rows."""
        return [(r["Kind"], r["Name"]) for r in self.rows if not r["Note"]]


def component_of(path: str, lines: Sequence[tuple[str, ...]], repository: str = "") -> str | None:
    """Return the component of the first line that fits the path, or None for none.

    Outcomes: a line with a repository fits a file of that repository alone, its name matched
    without regard to capitals; a line with none fits a file of each repository.
    """
    for pattern, component, *rest in lines:
        named = rest[0] if rest else ""
        if named and named.casefold() != repository.casefold():
            continue
        if fnmatchcase(path, pattern):
            return component
    return None


def _map(db: Any) -> list[tuple[str, str, str]]:
    """Return the map's lines in the sheet's order, each with its repository or a blank."""
    try:
        found = db.execute(
            "SELECT pattern, component, repository FROM component_map ORDER BY position"
        ).fetchall()
    except sqlite3.OperationalError:
        found = [
            (p, c, "")
            for p, c in db.execute("SELECT pattern, component FROM component_map ORDER BY position")
        ]
    return [(str(p), str(c), str(r or "")) for p, c, r in found]


def interfaces_of(found: set[str], known: list[tuple[str, str, str]]) -> list[str]:
    """Return the names of the interfaces with a found component on either side, in order."""
    return sorted(name for name, a, b in known if a in found or b in found)


def rows(settings: settings_module.Settings, folder: Path, change_id: int) -> Listed:
    """Return the components and interfaces of a change, with the files that fit no pattern.

    Outcomes per file: counted for its component, or named as unmapped. A marked component is
    shown with its reason and brings in no interface. A marked interface is shown with its reason.
    A commit of the change whose files the files load has not read is named as unread.
    """
    with store.connect(folder) as db:
        moment.of(db, "files")
        moment.of(db, "map")
        lines = _map(db)
    known = _interfaces()
    marks = {
        m.component: f"not affected: {m.reason} ({m.marked_by})"
        for m in records.current().excerpt_marks.on_change(_collection(settings), change_id)
    }
    change = show.change(settings, folder, change_id)
    commits = {
        commit for pr in change.pull_requests if pr.status == "completed" for commit in pr.commits
    }
    with store.connect(folder) as db:
        _, unread = show.files_of(db, sorted(commits))
        files = sorted(
            {
                (str(repository or ""), str(path))
                for commit in commits
                for repository, path in db.execute(
                    'SELECT c.repository, f.path FROM commit_file f LEFT JOIN "commit" c'
                    " ON c.id = f.commit_id WHERE f.commit_id = ?",
                    (commit,),
                )
            }
        )
    counts: dict[str, int] = {}
    listed = Listed(change_id, unread=unread)
    for repository, path in files:
        component = component_of(path, lines, repository)
        if component is None:
            if path not in listed.unmapped:
                listed.unmapped.append(path)
        else:
            counts[component] = counts.get(component, 0) + 1
    for component in sorted(counts):
        note = marks.get(component, "")
        listed.rows.append(
            dict(zip(COLUMNS, ("component", component, counts[component], note), strict=True))
        )
    affected = {c for c in counts if c not in marks}
    for name in interfaces_of(affected, known):
        note = marks.get(name, "")
        listed.rows.append(dict(zip(COLUMNS, ("interface", name, "", note), strict=True)))
    return listed


def produce(settings: settings_module.Settings, folder: Path, listed: Listed, at: str) -> Path:
    """Write the names file for a change and the excerpt row, and return the file's path."""
    reports = settings.output_folder / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    path = reports / f"excerpt-{listed.change}-{csvfile.stamp(at)}.csv"
    count = 1
    while path.exists():
        count += 1
        path = reports / f"excerpt-{listed.change}-{csvfile.stamp(at)}-{count}.csv"
    names = listed.names()
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Kind", "Name"])
        writer.writerows(names)
    with store.connect(folder) as db:
        db.execute(
            "INSERT INTO excerpt (change_id, produced_at, components, interfaces, unmapped, file)"
            " VALUES (?,?,?,?,?,?)",
            (
                listed.change,
                at,
                sum(1 for kind, _ in names if kind == "component"),
                sum(1 for kind, _ in names if kind == "interface"),
                len(listed.unmapped),
                output.shown(path, folder),
            ),
        )
    return path


def spelled(folder: Path, component: str) -> str | None:
    """Return a component of the map or an interface of the sheet as spelled there, or None."""
    with store.connect(folder) as db:
        names = [*db.execute("SELECT DISTINCT component FROM component_map")]
    names += [(name,) for name, _, _ in _interfaces()]
    for (name,) in names:
        if sheet.key(str(name)) == sheet.key(component):
            return str(name)
    return None


def _interfaces() -> list[tuple[str, str, str]]:
    """Return each interface the CMDB keeps, with its two sides."""
    return [
        (row["Interface"], row["Side A"], row["Side B"])
        for row in records.current().cmdb.sheet(cmdb.INTERFACES)
    ]


def _collection(settings: settings_module.Settings) -> str:
    """Return the collection the settings' changes are in, as marks are kept."""
    return excerpt_marks.collection_of(settings.require_work_tracking()[0])


def mark(
    settings: settings_module.Settings,
    change_id: int,
    component: str,
    reason: str,
    by: str,
    at: str,
) -> tuple[str, str] | None:
    """Record, or replace, a component's or an interface's mark as not affected by a change.

    Returns who made the mark it replaced and its reason, or None where there was none.
    """
    session = records.current()
    collection = _collection(settings)
    before = next(
        (
            m
            for m in session.excerpt_marks.on_change(collection, change_id)
            if m.component.casefold() == component.casefold()
        ),
        None,
    )
    session.excerpt_marks.put(
        ExcerptMark(collection, change_id, component, reason, by, at, account.signed_in())
    )
    session.commit()
    return (str(before.marked_by), str(before.reason)) if before else None


def clear(settings: settings_module.Settings, change_id: int, component: str) -> bool:
    """Remove a component's mark for a change, and return whether it had one."""
    session = records.current()
    gone = session.excerpt_marks.remove(_collection(settings), change_id, component)
    session.commit()
    return gone


def check(
    settings: settings_module.Settings, folder: Path, tag: str, since: str | None
) -> list[dict[str, Any]]:
    """Return each change a release installs with the state of its latest component list.

    Outcomes per change: produced; unmapped files, when its latest list named one; not produced.
    """
    installed = contents.rows(settings, folder, tag, since)
    with store.connect(folder) as db:
        latest = {
            int(change): (str(at), int(unmapped))
            for change, at, unmapped in db.execute(
                "SELECT change_id, produced_at, unmapped FROM excerpt ORDER BY id"
            )
        }
    result = []
    for row in installed.rows:
        at, unmapped = latest.get(int(row["Change"]), ("", 0))
        state = "not produced" if not at else "unmapped files" if unmapped else PRODUCED
        values = (row["Change"], row["Type"], row["Title"], state, at)
        result.append(dict(zip(CHECK_COLUMNS, values, strict=True)))
    return result


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a change's component list is missing or names an unmapped file."""
    return any(r["Excerpt"] != PRODUCED for r in rows)
