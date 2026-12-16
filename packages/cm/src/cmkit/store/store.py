"""The record store: create, its format and migrations, upgrade, status, and connections."""

from __future__ import annotations

import shutil
import sqlite3
from collections.abc import Iterable, Mapping
from contextlib import closing
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from kitcore import backup as backup_module
from kitcore import pin as kitpin
from kitcore.formats import Formats, LaterFormat
from kitcore.lock import WorkspaceLock
from kitcore.migrations import Migration, Migrations

if TYPE_CHECKING:
    from types import TracebackType

    from _typeshed import SupportsLenAndGetItem

from cmkit import __version__, layout
from cmkit.errors import Failure
from cmkit.store import types

STORE_FILE = layout.STORE_FILE
_SQL_TYPES = {"integer": "INTEGER", "real": "REAL", "text": "TEXT"}


class NoStore(Failure):
    """The workspace folder has no record store."""


class NotAStore(Failure):
    """The file named record.db is not a store the kit made."""


class LaterStore(NotAStore):
    """The store is of a later format than this kit reads; the message names the kit."""


class StoreBusy(Failure):
    """Another run has the store open for writing."""


class ScopedWrite(Failure):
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


def chosen_scope() -> Scope | None:
    """Return the project each store opened now is shown for, or None for every project."""
    return _SCOPE[0] if _SCOPE else None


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
    present = _tables(db)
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
    """The store existed; it counts the tables made and the columns added, and names the backup.

    The backup is None where nothing changed. Waiting is True where a migration that would change
    a key waits for cm workspace upgrade.
    """

    added: int = 0
    columns: int = 0
    backup: Path | None = None
    waiting: bool = False


@dataclass(frozen=True)
class Upgrade:
    """What cm workspace upgrade did, or in a dry run would do, to a store."""

    before: int
    migrations: tuple[Migration[dict[int, int]], ...] = ()
    counts: dict[int, int] = field(default_factory=dict)
    tables: tuple[str, ...] = ()
    columns: tuple[str, ...] = ()
    backup: Path | None = None
    dry_run: bool = False
    after: int = 0
    pin: str = ""
    pin_from: str = ""
    pin_modules: tuple[str, ...] = ()

    @property
    def pending(self) -> tuple[str, ...]:
        """Return each migration run, or to run, as its number and name."""
        return tuple(f"{m.number}, {m.name}" for m in self.migrations)

    @property
    def nothing(self) -> bool:
        """Return whether the store was at the latest format with every column, and pinned."""
        return not (self.migrations or self.tables or self.columns or self.pin)


def _ddl(record_type: types.RecordType) -> str:
    columns = []
    for one in record_type.fields:
        if record_type.key == (one.name,) and one.type == "integer":
            columns.append(f"{one.name} INTEGER PRIMARY KEY")
        else:
            columns.append(f"{one.name} {_SQL_TYPES[one.type]}")
    single_integer = len(record_type.key) == 1 and any(
        f.name == record_type.key[0] and f.type == "integer" for f in record_type.fields
    )
    if not single_integer:
        columns.append(f"PRIMARY KEY ({', '.join(record_type.key)})")
    return f'CREATE TABLE IF NOT EXISTS "{record_type.name}" ({", ".join(columns)})'


def _record_tables(db: sqlite3.Connection, _: dict[int, int]) -> None:
    """Migration 1: make the table of each record type."""
    for record_type in types.RECORD_TYPES:
        db.execute(_ddl(record_type))


def _tables(db: sqlite3.Connection) -> set[str]:
    return {r[0] for r in db.execute("SELECT name FROM main.sqlite_master WHERE type='table'")}


MIGRATIONS: Migrations[dict[int, int]] = Migrations(
    [
        Migration(1, "record tables", True, _record_tables),
    ],
    "cm-kit",
    __version__,
)
FORMATS = Formats("cm-kit", __version__, {"store": MIGRATIONS.latest})


def _missing(db: sqlite3.Connection) -> tuple[list[types.RecordType], list[tuple[str, str]]]:
    """Return the record types whose table the store lacks, and each column a table lacks."""
    present = _tables(db)
    tables = [t for t in types.RECORD_TYPES if t.name not in present]
    columns = []
    for record_type in types.RECORD_TYPES:
        if record_type in tables:
            continue
        have = {r[1] for r in db.execute(f'PRAGMA main.table_info("{record_type.name}")')}
        columns += [(record_type.name, f.name) for f in record_type.fields if f.name not in have]
    return tables, columns


def _add(
    db: sqlite3.Connection, tables: list[types.RecordType], columns: list[tuple[str, str]]
) -> None:
    for record_type in tables:
        db.execute(_ddl(record_type))
    for name, column in columns:
        kind = _SQL_TYPES[next(f.type for f in types.by_name(name).fields if f.name == column)]
        db.execute(f'ALTER TABLE main."{name}" ADD COLUMN {column} {kind}')


def _has_work(db: sqlite3.Connection) -> bool:
    tables, columns = _missing(db)
    return bool(MIGRATIONS.pending(db) or tables or columns)


def _bring_forward(db: sqlite3.Connection, at: str, own_transactions: bool = True) -> Upgrade:
    """Run the pending migrations, then add each missing table and column; return what ran."""
    before = MIGRATIONS.format_of(db)
    counts: dict[int, int] = {}
    ran = MIGRATIONS.apply(db, counts, at, own_transactions)
    if own_transactions:
        db.execute("BEGIN IMMEDIATE")
    try:
        tables, columns = _missing(db)
        _add(db, tables, columns)
    except BaseException:
        if own_transactions:
            db.rollback()
        raise
    if own_transactions:
        db.commit()
    return Upgrade(
        before,
        tuple(ran),
        {n: c for n, c in counts.items() if c},
        tuple(t.name for t in tables),
        tuple(f"{name}.{column}" for name, column in columns),
        after=MIGRATIONS.format_of(db),
    )


def _now() -> datetime:
    return datetime.now(UTC)


def _stamp(at: datetime) -> str:
    return at.strftime("%Y-%m-%dT%H:%M:%SZ")


def _backup(folder: Path, at: datetime) -> Path:
    """Copy the store and the settings files into a new folder under backups; return it."""
    return backup_module.backup(
        layout.store(folder),
        [
            layout.settings_file(folder),
            layout.local_file(folder),
            layout.workspace_file(folder),
        ],
        layout.backups(folder),
        at.astimezone(),
    )


def create(folder: Path) -> Created | Existed:
    """Create record.db in the folder at the latest format, or bring an existing one forward.

    On an existing store, in one write transaction, it checks what the store needs, copies the
    store into the backups folder, runs the pending migrations, and adds each table and column
    the store lacks. Where a pending migration would change a key the store has, it adds the
    tables and columns alone and leaves the migrations to cm workspace upgrade.
    Outcomes: Created; Existed, naming the backup where the store changed, and saying whether a
    migration waits. A change that fails leaves the store and the backups folder as they were.
    """
    path = layout.store(folder)
    if not path.exists():
        with closing(sqlite3.connect(path)) as db:
            _record_tables(db, {})
            MIGRATIONS.record_all(db, _stamp(_now()))
        if not layout.workspace_file(folder).exists():
            _write_pin(folder)
        return Created(len(types.RECORD_TYPES))
    with closing(connect(folder)) as db:
        made = None
        added = (0, 0)
        db.commit()
        db.execute("BEGIN IMMEDIATE")
        try:
            waiting = bool(MIGRATIONS.waiting(db))
            tables, columns = _missing(db)
            moving = not waiting and bool(MIGRATIONS.pending(db))
            if moving or tables or columns:
                at = _now()
                made = _backup(folder, at)
                if moving:
                    MIGRATIONS.apply(db, {}, _stamp(at), own_transactions=False)
                    tables, columns = _missing(db)
                _add(db, tables, columns)
                added = (len(tables), len(columns))
        except BaseException:
            db.rollback()
            if made is not None:
                shutil.rmtree(made, ignore_errors=True)
            raise
        db.commit()
    return Existed(added[0], added[1], made, waiting)


def bring_copy_forward(folder: Path) -> None:
    """Bring a private copy of a store to the latest format, with no backup and no lock."""
    with closing(connect(folder)) as db:
        _bring_forward(db, _stamp(_now()))


def upgrade(folder: Path, dry_run: bool, wait: float = 30.0) -> Upgrade:
    """Move the store to the latest format: wait for the lock, back up, run the migrations.

    The lock is taken alone, so the upgrade starts when no other command runs in the
    workspace. The migrations and additions run in one transaction: where one fails, the store
    keeps the format it had, and the pin goes back to the kit that reads it. A dry run brings a
    copy in memory forward to report each change, and leaves the workspace as it was. Outcomes:
    the Upgrade; NoStore or NotAStore; LockTimeout where another run kept the lock past the wait.
    """
    pin, pin_from = _pin_change(folder)
    if dry_run:
        with closing(connect(folder)) as db, closing(sqlite3.connect(":memory:")) as copy:
            db.backup(copy)
            moved = replace(_bring_forward(copy, ""), dry_run=True)
            return replace(moved, pin=pin, pin_from=pin_from, pin_modules=_named(pin))
    with (
        closing(connect(folder)) as db,
        WorkspaceLock(layout.lock_file(folder), timeout=wait),
    ):
        work = _has_work(db)
        version = MIGRATIONS.format_of(db)
        if not work and not pin:
            return Upgrade(version, after=version)
        at = _now()
        made = _backup(folder, at)
        if pin:
            _write_pin(folder)
        try:
            if work:
                # one transaction for every migration and addition: a failure leaves the store
                # at the format it had, which the pin put back still reads
                db.commit()
                db.execute("BEGIN IMMEDIATE")
                try:
                    moved = _bring_forward(db, _stamp(at), own_transactions=False)
                except BaseException:
                    db.rollback()
                    raise
                db.commit()
            else:
                moved = Upgrade(version, after=version)
        except BaseException:
            if pin:
                _put_pin_back(folder, made)
            raise
        return replace(moved, backup=made, pin=pin, pin_from=pin_from, pin_modules=_named(pin))


def _named(pin: str) -> tuple[str, ...]:
    """Return each module package the pin names, with its version, where the upgrade pins."""
    return tuple(f"{name} {number}" for name, number in sorted(_modules().items())) if pin else ()


class PinFault(Failure):
    """The workspace's pin names another kit or a later version; the message says which."""


def _modules() -> dict[str, str]:
    from cmkit import pin as pin_module

    return pin_module.module_versions()


def _write_pin(folder: Path) -> None:
    kitpin.write(
        layout.workspace_file(folder),
        kitpin.Pin("cm-kit", __version__, _modules()),
        layout.FORMATS,
    )


def _put_pin_back(folder: Path, made: Path) -> None:
    """Put back the pin the backup copied, or remove the pin where the workspace had none."""
    copied = layout.workspace_file(made)
    target = layout.workspace_file(folder)
    if copied.is_file():
        shutil.copy2(copied, target)
    else:
        target.unlink(missing_ok=True)


def _pin_change(folder: Path) -> tuple[str, str]:
    """Return the version the upgrade pins, "" where the pin is this kit's, and the pin before.

    A pin of this kit's version is written again where its modules differ from those installed
    beside the kit, with no version before.

    Outcomes: the change; PinFault for a pin of another kit or of a later cm-kit; BadPin or a
    format fault for a pin that cannot be read.
    """
    current = kitpin.read(layout.workspace_file(folder), layout.FORMATS)
    if current is None:
        return __version__, ""
    if current.kit != "cm-kit":
        raise PinFault(f"{folder} runs {current.kit}, not cm-kit, by its workspace.toml")
    if kitpin.same_version(current.version, __version__):
        return (__version__, "") if current.modules != _modules() else ("", "")
    if kitpin.version_key(current.version) > kitpin.version_key(__version__):
        raise PinFault(
            f"{folder} runs cm-kit {current.version}, later than this kit, {__version__}"
        )
    return __version__, current.version


def upgrade_text(path: Path, result: Upgrade) -> str:
    """Return what cm workspace upgrade prints for the store at the path."""
    name = path.name
    if result.nothing:
        return f"{name} is format {result.after}, the latest; nothing to upgrade"
    lines = []
    if result.dry_run:
        lines.append(f"{name} is format {result.before}; cm-kit writes format {result.after}")
        for m in result.migrations:
            does = "only adds" if m.adds_only else "changes tables"
            lines.append(f"Would run migration {m.number}, {m.name}, which {does}")
        lines += [f"Would add table {t}" for t in result.tables]
        lines += [f"Would add column {c}" for c in result.columns]
        if result.pin:
            lines.append(f"Would pin {_pinned(result)} in workspace.toml{_from(result)}")
        lines.append("Dry run: nothing changed. Run cm workspace upgrade to make these changes")
        return "\n".join(lines)
    lines.append(f"Backed up to {result.backup}")
    for m in result.migrations:
        count = result.counts.get(m.number)
        counted = m.counted_one if count == 1 and m.counted_one else m.counted
        said = f": {count} {counted}" if count and counted else ""
        lines.append(f"Ran migration {m.number}, {m.name}{said}")
    lines += [f"Added table {t}" for t in result.tables]
    lines += [f"Added column {c}" for c in result.columns]
    lines.append(f"{name} is format {result.after}")
    if result.pin:
        lines.append(f"Pinned {_pinned(result)} in workspace.toml{_from(result)}")
    return "\n".join(lines)


def _pinned(result: Upgrade) -> str:
    modules = f" with {', '.join(result.pin_modules)}" if result.pin_modules else ""
    return f"cm-kit {result.pin}{modules}"


def _from(result: Upgrade) -> str:
    return f", from {result.pin_from}" if result.pin_from else ""


def respell(db: sqlite3.Connection, table: str, repository: str) -> None:
    """Write the settings file's spelling on rows whose name differs only in capitals A to Z."""
    db.execute(
        f'UPDATE "{table}" SET repository = ? WHERE repository = ? COLLATE NOCASE'
        " AND repository <> ?",
        (repository, repository, repository),
    )


def connect(folder: Path, timeout: float = 30.0) -> sqlite3.Connection:
    """Open the store, raising NoStore, NotAStore, or StoreBusy."""
    path = layout.store(folder)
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
    if not isinstance(version, int) or version < 1:
        db.close()
        raise NotAStore(f"{path} is not a record store")
    try:
        FORMATS.take({"format": version}, str(path), "store")
    except LaterFormat as error:
        db.close()
        raise LaterStore(str(error)) from error
    if _SCOPE:
        _show_scope(db, _SCOPE[0])
    return db


class _Connection(sqlite3.Connection):
    """A connection whose busy error is StoreBusy, and which a with block closes as it ends."""

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> Literal[False]:
        # sqlite3 commits or rolls back here and leaves the file open, which Windows will not delete
        super().__exit__(kind, error, trace)
        self.close()
        return False

    def execute(
        self,
        sql: str,
        parameters: SupportsLenAndGetItem[Any] | Mapping[str, Any] = (),
        /,
    ) -> sqlite3.Cursor:
        try:
            return super().execute(sql, parameters)
        except sqlite3.OperationalError as error:
            found = _translated(error)
            if found is error:
                raise
            raise found from error

    def executemany(
        self,
        sql: str,
        parameters: Iterable[SupportsLenAndGetItem[Any] | Mapping[str, Any]],
        /,
    ) -> sqlite3.Cursor:
        try:
            return super().executemany(sql, parameters)
        except sqlite3.OperationalError as error:
            found = _translated(error)
            if found is error:
                raise
            raise found from error


def _translated(error: sqlite3.OperationalError) -> Exception:
    """Return the store's error for a busy store or a write through a scope, else the error."""
    if "locked" in str(error) or "busy" in str(error):
        return StoreBusy("record.db is in use by another run")
    if "because it is a view" in str(error):
        return ScopedWrite(
            "--project is for reports; this command writes the store, so run it without --project"
        )
    return error


def status(folder: Path) -> dict[str, int]:
    """Return the row count per record type."""
    with connect(folder) as db:
        return {
            t.name: db.execute(f'SELECT COUNT(*) FROM "{t.name}"').fetchone()[0]
            for t in types.RECORD_TYPES
        }
