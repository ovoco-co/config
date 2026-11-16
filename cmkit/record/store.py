"""The record store: create, status, and connections."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Mapping
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from _typeshed import SupportsLenAndGetItem

from cmkit import workspace as workspace_module
from cmkit.record import types

STORE_FILE = workspace_module.STORE_FILE
_SQL_TYPES = {"integer": "INTEGER", "real": "REAL", "text": "TEXT"}


class NoStore(Exception):
    """The workspace folder has no record store."""


class NotAStore(Exception):
    """The file named record.db is not a store the kit made."""


class StoreBusy(Exception):
    """Another run has the store open for writing."""


class ScopedWrite(Exception):
    """A command wrote to a store shown for one project."""


@dataclass(frozen=True)
class Scope:
    """One project and its repositories, the records a report reads under --project."""

    project: str
    repositories: tuple[str, ...]


_SCOPE: list[Scope] = []


def scope(chosen: Scope | None) -> None:
    """Show each store opened from now on for the project chosen, or for every project."""
    _SCOPE.clear()
    if chosen is not None:
        _SCOPE.append(chosen)


def _quoted(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _under(column: str, project: str) -> str:
    """Return the condition that a path names the project or a path under it."""
    p = _quoted(project)
    return f"({column} = {p} OR substr({column}, 1, length({p}) + 1) = {p} || '\\')"


def _scope_filter(record_type: types.RecordType, chosen: Scope) -> str | None:
    """Return the condition on a record type's rows for the scope, or None for every row."""
    names = {f.name for f in record_type.fields}
    held = ", ".join(_quoted(r.casefold()) for r in chosen.repositories) or "''"
    of = f"lower({{}}) IN ({held})"
    if record_type.name == "managed_repository":
        return of.format("name")
    if record_type.name == "work_item":
        return f"(COALESCE(area_path, '') = '' OR {_under('area_path', chosen.project)})"
    if record_type.name == "iteration":
        return _under("path", chosen.project)
    if "repository" in names:
        return of.format("repository")
    if "tag" in names:
        return f"tag IN (SELECT name FROM main.tag WHERE {of.format('repository')})"
    if "pull_request_id" in names:
        return (
            f"pull_request_id IN (SELECT id FROM main.pull_request WHERE {of.format('repository')})"
        )
    if "work_item_id" in names:
        return (
            "work_item_id IN"
            " (SELECT id FROM main.work_item WHERE COALESCE(area_path, '') = ''"
            f" OR {_under('area_path', chosen.project)})"
        )
    if "folder" in names and record_type.name.startswith("atc_"):
        return f"folder IN (SELECT folder FROM main.atc_run WHERE {of.format('repository')})"
    if "commit_id" in names:
        return f'commit_id IN (SELECT id FROM main."commit" WHERE {of.format("repository")})'
    return None


def _show_scope(db: sqlite3.Connection, chosen: Scope) -> None:
    """Make a temporary view over each table the scope narrows, in the table's name."""
    present = {r[0] for r in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}
    for record_type in types.RECORD_TYPES:
        condition = _scope_filter(record_type, chosen)
        if condition is None or record_type.name not in present:
            continue
        db.execute(
            f'CREATE TEMP VIEW "{record_type.name}" AS'
            f' SELECT * FROM main."{record_type.name}" WHERE {condition}'
        )


@dataclass(frozen=True)
class Created:
    """The store was created with this many record types."""

    types: int


@dataclass(frozen=True)
class Existed:
    """The store existed; it counts the tables made, the columns added, and the keys changed."""

    added: int = 0
    columns: int = 0
    keys: int = 0


# The record types whose key an earlier kit's store has otherwise, and the number an earlier
# kit's row takes in a key field it lacked.
DECISIONS = (
    "control_change",
    "control_commit",
    "converted_commit",
    "commit_acceptance",
    "closed_release",
    "closed_commit",
    "commit_flag",
    "acceptance",
)
REKEYED = ("problem_declaration", "declared_problem", *DECISIONS)
FIRST = (("problem_declaration", "number"), ("declared_problem", "declaration"))


def _ddl(record_type: types.RecordType) -> str:
    columns = []
    for field in record_type.fields:
        if record_type.key == (field.name,) and field.type == "integer":
            columns.append(f"{field.name} INTEGER PRIMARY KEY")
        else:
            columns.append(f"{field.name} {_SQL_TYPES[field.type]}")
    single_integer = len(record_type.key) == 1 and any(
        f.name == record_type.key[0] and f.type == "integer" for f in record_type.fields
    )
    if not single_integer:
        columns.append(f"PRIMARY KEY ({', '.join(record_type.key)})")
    return f'CREATE TABLE IF NOT EXISTS "{record_type.name}" ({", ".join(columns)})'


def branch_owners(repositories: Iterable[tuple[str, str]]) -> dict[str, str]:
    """Return each integration branch that one repository alone has, with that repository."""
    found: dict[str, list[str]] = {}
    for repository, branch in repositories:
        found.setdefault(branch, []).append(repository)
    return {branch: names[0] for branch, names in found.items() if len(names) == 1}


def create(folder: Path, owners: Mapping[str, str] | None = None) -> Created | Existed:
    """Create record.db in the folder with one table per record type, or report it exists.

    On an existing store, adds each table and column it lacks, gives a record type whose
    key changed its later key, its rows kept, and gives a branch's decision with no
    repository the repository owners names for its branch, where owners names one.
    """
    path = workspace_module.store(folder)
    if path.exists():
        with closing(connect(folder)) as db:
            present = {
                r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            }
            missing = [t for t in types.RECORD_TYPES if t.name not in present]
            columns = 0
            for record_type in missing:
                db.execute(_ddl(record_type))
            for record_type in types.RECORD_TYPES:
                if record_type in missing:
                    continue
                have = {r[1] for r in db.execute(f'PRAGMA main.table_info("{record_type.name}")')}
                for field in record_type.fields:
                    if field.name not in have:
                        columns += 1
                        db.execute(
                            f'ALTER TABLE main."{record_type.name}"'
                            f" ADD COLUMN {field.name} {_SQL_TYPES[field.type]}"
                        )
            keys = sum(1 for name in REKEYED if rekey(db, name, keep=True))
            if keys:
                for name, column in FIRST:
                    db.execute(f'UPDATE main."{name}" SET {column} = 1 WHERE {column} IS NULL')
            for name in DECISIONS:
                for branch, repository in (owners or {}).items():
                    db.execute(
                        f'UPDATE main."{name}" SET repository = ? WHERE repository IS NULL'
                        " AND branch = ?",
                        (repository, branch),
                    )
                db.execute(
                    f'UPDATE main."{name}" SET repository = (SELECT MIN(c.repository)'
                    f' FROM main."commit" c WHERE c.branch = main."{name}".branch)'
                    " WHERE repository IS NULL AND (SELECT COUNT(DISTINCT c.repository)"
                    f' FROM main."commit" c WHERE c.branch = main."{name}".branch) = 1'
                )
            db.commit()
        return Existed(len(missing), columns, keys)
    with closing(sqlite3.connect(path)) as db:
        for record_type in types.RECORD_TYPES:
            db.execute(_ddl(record_type))
        db.execute("PRAGMA user_version = 1")
        db.commit()
    return Created(len(types.RECORD_TYPES))


def rekey(db: sqlite3.Connection, name: str, keep: bool = False) -> bool:
    """Make a table again where its primary key differs from its record type's.

    Outcomes: True, the table made again, empty, or with its rows where keep is given; False,
    its key matches and its rows are kept.
    """
    record_type = types.by_name(name)
    placed = sorted((r[5], r[1]) for r in db.execute(f'PRAGMA main.table_info("{name}")') if r[5])
    if tuple(column for _, column in placed) == record_type.key:
        return False
    old = f"{name}_before_rekey"
    db.execute(f'ALTER TABLE "{name}" RENAME TO "{old}"')
    db.execute(_ddl(record_type))
    if keep:
        columns = ", ".join(f.name for f in record_type.fields)
        db.execute(f'INSERT OR IGNORE INTO "{name}" ({columns}) SELECT {columns} FROM "{old}"')
    db.execute(f'DROP TABLE "{old}"')
    return True


def respell(db: sqlite3.Connection, table: str, repository: str) -> None:
    """Write the settings file's spelling on rows whose name differs only in capitals A to Z."""
    db.execute(
        f'UPDATE "{table}" SET repository = ? WHERE repository = ? COLLATE NOCASE'
        " AND repository <> ?",
        (repository, repository, repository),
    )


def connect(folder: Path, timeout: float = 30.0) -> sqlite3.Connection:
    """Open the store, raising NoStore, NotAStore, or StoreBusy."""
    path = workspace_module.store(folder)
    if path.is_dir():
        raise NotAStore(f"{path} is a folder; move it away, then run cm record create")
    if not path.is_file():
        raise NoStore(f"No record store: {path}; run cm record create")
    db = _Connection(path, timeout=timeout)
    try:
        version = db.execute("PRAGMA user_version").fetchone()[0]
    except sqlite3.DatabaseError as error:
        db.close()
        raise NotAStore(f"{path} is not a record store") from error
    if version != 1:
        db.close()
        raise NotAStore(f"{path} is not a record store")
    if _SCOPE:
        _show_scope(db, _SCOPE[0])
    return db


class _Connection(sqlite3.Connection):
    """A connection whose busy error is StoreBusy."""

    def execute(
        self,
        sql: str,
        parameters: SupportsLenAndGetItem[Any] | Mapping[str, Any] = (),
        /,
    ) -> sqlite3.Cursor:
        try:
            return super().execute(sql, parameters)
        except sqlite3.OperationalError as error:
            if "locked" in str(error) or "busy" in str(error):
                raise StoreBusy("record.db is in use by another run") from error
            if "because it is a view" in str(error):
                raise ScopedWrite(
                    "--project is for reports; this command writes the store, so run it"
                    " without --project"
                ) from error
            raise


def status(folder: Path) -> dict[str, int]:
    """Return the row count per record type."""
    with connect(folder) as db:
        return {
            t.name: db.execute(f'SELECT COUNT(*) FROM "{t.name}"').fetchone()[0]
            for t in types.RECORD_TYPES
        }
