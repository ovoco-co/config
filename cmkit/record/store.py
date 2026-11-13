"""The record store: create, status, and connections."""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from _typeshed import SupportsLenAndGetItem

from cmkit.record import types

STORE_FILE = "record.db"
_SQL_TYPES = {"integer": "INTEGER", "real": "REAL", "text": "TEXT"}


class NoStore(Exception):
    """The workspace folder has no record store."""


class NotAStore(Exception):
    """The file named record.db is not a store the kit made."""


class StoreBusy(Exception):
    """Another run has the store open for writing."""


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
REKEYED = ("problem_declaration", "declared_problem", "control_commit")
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


def create(folder: Path) -> Created | Existed:
    """Create record.db in the folder with one table per record type, or report it exists.

    On an existing store, adds each table and column it lacks, and gives a record type whose
    key changed its later key, its rows kept.
    """
    path = folder / STORE_FILE
    if path.exists():
        with connect(folder) as db:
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
                have = {r[1] for r in db.execute(f'PRAGMA table_info("{record_type.name}")')}
                for field in record_type.fields:
                    if field.name not in have:
                        columns += 1
                        db.execute(
                            f'ALTER TABLE "{record_type.name}"'
                            f" ADD COLUMN {field.name} {_SQL_TYPES[field.type]}"
                        )
            keys = sum(1 for name in REKEYED if rekey(db, name, keep=True))
            if keys:
                for name, column in FIRST:
                    db.execute(f'UPDATE "{name}" SET {column} = 1 WHERE {column} IS NULL')
            db.commit()
        return Existed(len(missing), columns, keys)
    with sqlite3.connect(path) as db:
        for record_type in types.RECORD_TYPES:
            db.execute(_ddl(record_type))
        db.execute("PRAGMA user_version = 1")
    return Created(len(types.RECORD_TYPES))


def rekey(db: sqlite3.Connection, name: str, keep: bool = False) -> bool:
    """Make a table again where its primary key differs from its record type's.

    Outcomes: True, the table made again, empty, or with its rows where keep is given; False,
    its key matches and its rows are kept.
    """
    record_type = types.by_name(name)
    placed = sorted((r[5], r[1]) for r in db.execute(f'PRAGMA table_info("{name}")') if r[5])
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
    path = folder / STORE_FILE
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
            raise


def status(folder: Path) -> dict[str, int]:
    """Return the row count per record type."""
    with connect(folder) as db:
        return {
            t.name: db.execute(f'SELECT COUNT(*) FROM "{t.name}"').fetchone()[0]
            for t in types.RECORD_TYPES
        }
