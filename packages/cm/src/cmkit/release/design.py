"""A database's design read from SQL Server's catalog, kept as a reading, and compared."""

import json
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import asdict, astuple, dataclass, field, replace
from pathlib import Path
from typing import Any

from cmkit import output
from cmkit import settings as settings_module
from cmkit.api import csvfile
from cmkit.errors import Failure
from cmkit.release import audit, contents, history, scripts
from cmkit.store import store

KINDS = ("table", "column", "key", "function", "stored procedure")
BYTES_PER_CHARACTER = {
    "nchar": 2,
    "nvarchar": 2,
    "char": 1,
    "varchar": 1,
    "binary": 1,
    "varbinary": 1,
}
SCALED = ("datetime2", "time", "datetimeoffset")
PRECISE = ("decimal", "numeric")

# One row per object: kind, schema, name, the parent table's schema and name, and a column's type,
# max_length, precision, and scale. The system's own objects are left out.
CATALOG = """
SELECT N'table', s.name, o.name, NULL, NULL, NULL, NULL, NULL, NULL
  FROM sys.tables o JOIN sys.schemas s ON s.schema_id = o.schema_id WHERE o.is_ms_shipped = 0
UNION ALL
SELECT N'column', s.name, c.name, s.name, o.name, TYPE_NAME(c.user_type_id), c.max_length,
       c.precision, c.scale
  FROM sys.tables o JOIN sys.schemas s ON s.schema_id = o.schema_id
  JOIN sys.columns c ON c.object_id = o.object_id WHERE o.is_ms_shipped = 0
UNION ALL
SELECT N'key', s.name, k.name, s.name, o.name, NULL, NULL, NULL, NULL
  FROM (SELECT name, parent_object_id FROM sys.key_constraints
        UNION ALL SELECT name, parent_object_id FROM sys.foreign_keys) k
  JOIN sys.tables o ON o.object_id = k.parent_object_id
  JOIN sys.schemas s ON s.schema_id = o.schema_id WHERE o.is_ms_shipped = 0
UNION ALL
SELECT CASE WHEN o.type = 'P' THEN N'stored procedure' ELSE N'function' END, s.name, o.name,
       NULL, NULL, NULL, NULL, NULL, NULL
  FROM sys.objects o JOIN sys.schemas s ON s.schema_id = o.schema_id
  WHERE o.type IN ('P', 'FN', 'IF', 'TF') AND o.is_ms_shipped = 0
"""


class Refused(Failure):
    """A reading or a comparison cannot go on; the message says why."""


@dataclass(frozen=True)
class DesignObject:
    """One object of a database's design: its kind, its table, its name, and a column's type."""

    object_type: str
    parent_object: str
    object_name: str
    data_type: str


@dataclass(frozen=True)
class Difference:
    """An object on one side alone, or a column of two types: each side's type, present, or none."""

    object_type: str
    parent_object: str
    object_name: str
    designed: str
    delivered: str


def script_paths(folders: Sequence[str]) -> list[str]:
    """Return the Git paths of the script files under the folders.

    Outcomes: for each folder, the files under it at any depth whose names end in .sql,
    whatever the capitals of the ending; a file with another ending is no script.
    """
    return [f":(glob,icase){folder.strip('/')}/**/*.sql" for folder in folders]


def _named(schema: str | None, name: str | None) -> str:
    return "" if name is None else name if schema in (None, "dbo") else f"{schema}.{name}"


def declared(type_name: str, max_length: int, precision: int, scale: int) -> str:
    """Return a column's type as SQL Server declares it, such as nvarchar(64) or decimal(10,2).

    Outcomes: a character or binary type with its length in characters, `max` for -1; a decimal
    or numeric type with its precision and scale; a date or time type with its scale; any other
    type by its name alone.
    """
    if type_name in BYTES_PER_CHARACTER:
        length = "max" if max_length == -1 else str(max_length // BYTES_PER_CHARACTER[type_name])
        return f"{type_name}({length})"
    if type_name in PRECISE:
        return f"{type_name}({precision},{scale})"
    if type_name in SCALED:
        return f"{type_name}({scale})"
    return type_name


def objects(rows: Sequence[Sequence[Any]]) -> list[DesignObject]:
    """Return the design objects the catalog's rows state, in the rows' order."""
    found = []
    for kind, schema, name, parent_schema, parent, type_name, length, precision, scale in rows:
        typed = declared(type_name, length, precision, scale) if kind == "column" else ""
        if parent is None:
            found.append(DesignObject(kind, "", _named(schema, name), typed))
        else:
            found.append(DesignObject(kind, _named(parent_schema, parent), name, typed))
    return found


def reading_of(rows: Sequence[Sequence[Any]], database: str, server: str) -> list[DesignObject]:
    """Return the reading the catalog's rows state, or raise Refused where it has no table."""
    found = objects(rows)
    if not any(o.object_type == "table" for o in found):
        raise Refused(
            f"The design of {database} on {server} has no table. A login with no permission on"
            " the database's objects reads none and is told nothing; grant it VIEW DEFINITION"
        )
    return found


def tally(found: Sequence[DesignObject]) -> dict[str, int]:
    """Return the count of each kind of object, in the order a design states them."""
    counted = Counter(o.object_type for o in found)
    return {kind: counted[kind] for kind in KINDS}


def counts(found: Sequence[DesignObject]) -> str:
    """Return the count of each kind of object as a line, in the order a design states them."""
    return ", ".join(f"{n} {kind}" for kind, n in tally(found).items())


def keep(
    folder: Path,
    database: str,
    side: str,
    tag: str,
    found: Sequence[DesignObject],
    at: str,
    dry_run: bool,
) -> bool:
    """Keep a reading in place of an earlier one of its three, and say whether one was there."""
    reading = (database, side, tag)
    where = "database = ? AND side = ? AND release = ?"
    with store.connect(folder) as db:
        _require_tag(db, tag)
        earlier = db.execute(f"SELECT 1 FROM design_object WHERE {where}", reading).fetchone()
        if not dry_run:
            db.execute(f"DELETE FROM design_object WHERE {where}", reading)
            db.executemany(
                "INSERT INTO design_object VALUES (?,?,?,?,?,?,?,?)",
                [(*reading, *astuple(o), at) for o in found],
            )
    return earlier is not None


def _require_tag(db: Any, tag: str) -> None:
    if not db.execute("SELECT 1 FROM tag WHERE name = ?", (tag,)).fetchone():
        raise history.NoTag(f"Tag {tag} is not in the store; run cm record load tags")


def require_tag(folder: Path, tag: str) -> None:
    """Raise NoTag where the store has no tag of the name, before a database is read for it."""
    with store.connect(folder) as db:
        _require_tag(db, tag)


def kept(folder: Path, database: str, side: str, tag: str) -> list[DesignObject]:
    """Return the reading kept for a database, a side, and a tag, in the order it was read."""
    with store.connect(folder) as db:
        rows = db.execute(
            "SELECT object_type, parent_object, object_name, data_type FROM design_object"
            " WHERE database = ? AND side = ? AND release = ? ORDER BY rowid",
            (database, side, tag),
        ).fetchall()
    return [DesignObject(*row) for row in rows]


def _side(found: DesignObject | None) -> str:
    if found is None:
        return ""
    return found.data_type if found.object_type == "column" else "present"


def differences(
    designed: Sequence[DesignObject], delivered: Sequence[DesignObject]
) -> list[Difference]:
    """Return each object on one side alone, and each column whose declared type differs.

    Outcomes: none where the two readings hold the same objects and types; an object on one side
    alone, with that side; a column on both sides with two declared types, with both; sorted by
    kind, table, and name.
    """
    left, right = _keyed(designed), _keyed(delivered)
    found = []
    for key in sorted(left.keys() | right.keys()):
        one, other = left.get(key), right.get(key)
        if one is None or other is None or one.data_type != other.data_type:
            shown = one if one is not None else other
            assert shown is not None
            found.append(
                Difference(
                    shown.object_type,
                    shown.parent_object,
                    shown.object_name,
                    _side(one),
                    _side(other),
                )
            )
    return found


def _key(object_type: str, parent: str, name: str) -> tuple[str, str, str]:
    """Return an object's key, its names folded as SQL Server's default collation reads them."""
    return object_type, parent.casefold(), name.casefold()


def _keyed(reading: Sequence[DesignObject]) -> dict[tuple[str, str, str], DesignObject]:
    return {_key(o.object_type, o.parent_object, o.object_name): o for o in reading}


def reading(folder: Path, database: str, side: str, tag: str) -> list[DesignObject]:
    """Return the reading kept for a database, side, and tag, or raise Refused naming it missing."""
    found = kept(folder, database, side, tag)
    if not found:
        raise Refused(
            f"No {side} reading of {database} at {tag}; run"
            f" cm release design {tag} --database {database} --side {side}"
        )
    return found


def compare(folder: Path, database: str, tag: str) -> list[Difference]:
    """Return the differences between the kept readings, or raise Refused naming one missing."""
    designed = reading(folder, database, "designed", tag)
    return differences(designed, reading(folder, database, "delivered", tag))


def evidence(out: Path, database: str, tag: str, found: Sequence[Difference], ran_at: str) -> Path:
    """Write the comparison's evidence file under the output folder, and return its path."""
    folder = output.folder(out) / "evidence"
    folder.mkdir(exist_ok=True)
    marked = f"{output.file_safe(database)}-{output.file_safe(tag)}"
    name = f"design-check-{marked}-{csvfile.stamp(ran_at)}.json"
    path = folder / name
    body = {
        "database": database,
        "release": tag,
        "ran_at": ran_at,
        "result": "differ" if found else "same",
        "differences": [asdict(d) for d in found],
    }
    path.write_text(json.dumps(body, indent=2), encoding="utf-8", newline="\n")
    return path


ACTIONS = {"added": "add", "removed": "delete", "retyped": "update"}


@dataclass(frozen=True)
class DesignChange:
    """An object a later reading added, removed, or retyped, with the changes that asked for it."""

    kind: str
    object_type: str
    parent_object: str
    object_name: str
    before: str
    after: str
    requested_by: tuple[str, ...]


@dataclass(frozen=True)
class Credited:
    """A design change a commit's script asked for, with the change the commit was made for."""

    request: scripts.Request
    change: str
    commit: str


@dataclass(frozen=True)
class DataChange:
    """A script a commit changed that asks for no design change and adds a data statement."""

    change: str
    commit: str
    file: str


@dataclass
class Audit:
    """The design changes of a release with their credit, and the requests apart from them."""

    changes: list[DesignChange] = field(default_factory=list)
    not_shown: list[Credited] = field(default_factory=list)
    unlinked: list[Credited] = field(default_factory=list)
    data: list[DataChange] = field(default_factory=list)

    @property
    def exit(self) -> int:
        """Return 1 where a change is not requested or a request is not shown, else 0."""
        unrequested = any(not c.requested_by for c in self.changes)
        return 1 if unrequested or self.not_shown else 0


def changes_between(
    before: Sequence[DesignObject], after: Sequence[DesignObject]
) -> list[DesignChange]:
    """Return what the later reading added, removed, and retyped, by kind, type, table, and name."""
    found = []
    for d in differences(before, after):
        kind = "added" if not d.designed else "removed" if not d.delivered else "retyped"
        typed = d.object_type == "column"
        found.append(
            DesignChange(
                kind,
                d.object_type,
                d.parent_object,
                d.object_name,
                d.designed if typed else "",
                d.delivered if typed else "",
                (),
            )
        )
    return sorted(found, key=lambda c: (c.kind, c.object_type, c.parent_object, c.object_name))


def audited(
    before: Sequence[DesignObject],
    after: Sequence[DesignObject],
    asked: Sequence[Credited],
    data: Sequence[DataChange],
) -> Audit:
    """Return the design changes credited to the changes whose scripts asked for them.

    Outcomes: a change credited to each change whose request names its object and action, the
    names matched with their case folded; a change no request names, not requested; a request no
    change shows, not shown; a request to delete a key the earlier reading never had, such as a
    default or check constraint dropped, nothing; a request of a commit made for no change, apart
    and crediting nothing; a data change, apart.
    """
    keys = _keyed(before).keys()

    def asked_key(a: Credited) -> tuple[str, str, str]:
        return _key(a.request.object_type, a.request.parent_object, a.request.object_name)

    def never_a_key(a: Credited) -> bool:
        return (
            a.request.action == "delete"
            and a.request.object_type == "key"
            and asked_key(a) not in keys
        )

    linked = [a for a in asked if a.change and not never_a_key(a)]
    matched: set[Credited] = set()
    changes = []
    for c in changes_between(before, after):
        by = [
            a
            for a in linked
            if asked_key(a) == _key(c.object_type, c.parent_object, c.object_name)
            and a.request.action == ACTIONS[c.kind]
        ]
        matched.update(by)
        changes.append(replace(c, requested_by=tuple(sorted({a.change for a in by}))))
    not_shown = [a for a in linked if a not in matched]
    return Audit(changes, not_shown, [a for a in asked if not a.change], list(data))


def release_commits(
    settings: settings_module.Settings, folder: Path, tag: str, since: str | None
) -> tuple[str | None, list[tuple[str, str]]]:
    """Return the release before, and the whole id and change of each commit audited on branch."""
    report = audit.rows(settings, folder, tag, since)
    with store.connect(folder) as db:
        _, added = contents.span(db, tag, report.since)
    whole = {commit[:8]: commit for commit in added}
    return report.since, [
        (whole[str(r["Commit"])], str(r["Change"]))
        for r in report.rows
        if r["Status"] != audit.OFF_BRANCH
    ]


def requested(
    commits: Sequence[tuple[str, str]], show: Callable[[str], str | None]
) -> tuple[list[Credited], list[DataChange]]:
    """Return what each commit's scripts asked for, with its change, and its data changes apart.

    Outcomes: a request for each design change a commit's diff asks for, with the commit's
    change, or none; a data change for each script that asks for none and adds a data statement;
    Refused for a commit the clone cannot give.
    """
    asked: list[Credited] = []
    data: list[DataChange] = []
    for commit, change in commits:
        diff = show(commit)
        if diff is None:
            raise Refused(
                f"The clone cannot give commit {commit} or its first parent;"
                " fetch it and audit again"
            )
        asked += [Credited(r, change, commit[:8]) for r in scripts.requests(diff)]
        data += [DataChange(change, commit[:8], f) for f in scripts.data_files(diff)]
    return asked, data


def _asked(found: Credited) -> dict[str, str]:
    return {"change": found.change, "commit": found.commit, **asdict(found.request)}


def audit_evidence(
    out: Path, database: str, tag: str, since: str | None, found: Audit, ran_at: str
) -> Path:
    """Write the audit's evidence file under the output folder, and return its path."""
    folder = output.folder(out) / "evidence"
    folder.mkdir(exist_ok=True)
    marked = f"{output.file_safe(database)}-{output.file_safe(tag)}"
    name = f"design-audit-{marked}-{csvfile.stamp(ran_at)}.json"
    path = folder / name
    body = {
        "database": database,
        "release": tag,
        "since": since,
        "ran_at": ran_at,
        "result": "fail" if found.exit else "pass",
        "changes": [asdict(c) for c in found.changes],
        "not_shown": [_asked(a) for a in found.not_shown],
        "unlinked": [_asked(a) for a in found.unlinked],
        "data": [asdict(d) for d in found.data],
    }
    path.write_text(json.dumps(body, indent=2), encoding="utf-8", newline="\n")
    return path


@dataclass(frozen=True, order=True)
class Finding:
    """A finding of the release: its id, what was found, and a change where one asked."""

    id: str
    detail: str
    change: str


def _finding_id(*parts: str) -> str:
    return "/".join(part.replace(" ", "-") for part in parts)


def _object(parent: str, name: str) -> str:
    return f"{parent}.{name}" if parent else name


def audit_findings(database: str, found: Audit) -> list[Finding]:
    """Return each change not requested, and once each object asked for and not shown."""
    unrequested = [
        Finding(
            _finding_id(
                database, "audit", c.kind, c.object_type, _object(c.parent_object, c.object_name)
            ),
            "not requested",
            "",
        )
        for c in found.changes
        if not c.requested_by
    ]
    changes: dict[str, set[str]] = {}
    for a in found.not_shown:
        request = a.request
        named = _finding_id(
            database,
            "audit",
            "not-shown",
            request.action,
            request.object_type,
            _object(request.parent_object, request.object_name),
        )
        changes.setdefault(named, set()).add(a.change)
    unshown = [Finding(named, "not shown", ", ".join(sorted(c))) for named, c in changes.items()]
    return sorted(unrequested + unshown)


def check_findings(database: str, found: Sequence[Difference]) -> list[Finding]:
    """Return a finding for each difference of the design check, with the side that has it."""

    def detail(d: Difference) -> str:
        if not d.delivered:
            return "on the designed side alone"
        if not d.designed:
            return "on the delivered side alone"
        return "the two types differ"

    return sorted(
        Finding(
            _finding_id(database, "check", d.object_type, _object(d.parent_object, d.object_name)),
            detail(d),
            "",
        )
        for d in found
    )


def keep_findings(
    folder: Path, tag: str, database: str, source: str, found: Sequence[Finding], at: str
) -> None:
    """Keep a run's findings in place of the earlier ones of its tag, database, and source."""
    with store.connect(folder) as db:
        db.execute(
            "DELETE FROM design_finding WHERE tag = ? AND database = ? AND source = ?",
            (tag, database, source),
        )
        db.executemany(
            "INSERT INTO design_finding VALUES (?,?,?,?,?,?,?)",
            [(tag, database, source, f.id, f.detail, f.change, at) for f in found],
        )


def found_at_of(folder: Path, tag: str) -> dict[str, str]:
    """Return when each design finding kept for a tag was last found, by its id."""
    with store.connect(folder) as db:
        rows = db.execute(
            "SELECT finding, found_at FROM design_finding WHERE tag = ?", (tag,)
        ).fetchall()
    return {str(finding): str(at) for finding, at in rows}


def findings_of(folder: Path, tag: str) -> list[Finding]:
    """Return the design findings kept for a tag, in id order."""
    with store.connect(folder) as db:
        rows = db.execute(
            "SELECT finding, detail, change FROM design_finding WHERE tag = ? ORDER BY finding",
            (tag,),
        ).fetchall()
    return [Finding(*row) for row in rows]
