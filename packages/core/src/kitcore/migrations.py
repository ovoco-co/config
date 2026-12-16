"""Numbered migrations of a kit's SQLite store, each run once, in order, in one transaction."""

import sqlite3
from collections.abc import Callable, Sequence
from dataclasses import dataclass

TABLE = "kit_migration"
_TABLE_DDL = (
    f"CREATE TABLE IF NOT EXISTS {TABLE}"
    " (number INTEGER PRIMARY KEY, name TEXT, kit TEXT, applied TEXT)"
)


@dataclass(frozen=True)
class Migration[T]:
    """One numbered change to a store's tables, its name, and whether it only adds."""

    number: int
    name: str
    adds_only: bool
    run: Callable[[sqlite3.Connection, T], None]
    needed: Callable[[sqlite3.Connection], bool] | None = None
    counted: str = ""
    counted_one: str = ""


class Migrations[T]:
    """A kit's migrations, numbered 1, 2, 3 and so on, with the kit's name and version."""

    def __init__(self, items: Sequence[Migration[T]], kit: str, version: str) -> None:
        """Keep the migrations, refusing a list whose numbers are not 1, 2, 3 and so on."""
        if [m.number for m in items] != list(range(1, len(items) + 1)):
            raise ValueError("Migrations have to be numbered 1, 2, 3 and so on, in order")
        self.items = tuple(items)
        self.kit = f"{kit} {version}"

    @property
    def latest(self) -> int:
        """Return the store format the last migration gives."""
        return len(self.items)

    @staticmethod
    def format_of(db: sqlite3.Connection) -> int:
        """Return a store's format, its `user_version`."""
        return int(db.execute("PRAGMA user_version").fetchone()[0])

    def pending(self, db: sqlite3.Connection) -> list[Migration[T]]:
        """Return the migrations a store has not had, in order."""
        return list(self.items[self.format_of(db) :])

    def waiting(self, db: sqlite3.Connection) -> list[Migration[T]]:
        """Return the pending migrations that do more than add and would change this store."""
        return [
            m for m in self.pending(db) if not m.adds_only and (m.needed is None or m.needed(db))
        ]

    def _record(self, db: sqlite3.Connection, migration: Migration[T], at: str) -> None:
        db.execute(
            f"INSERT OR REPLACE INTO {TABLE} (number, name, kit, applied) VALUES (?, ?, ?, ?)",
            (migration.number, migration.name, self.kit, at),
        )
        db.execute(f"PRAGMA user_version = {migration.number}")

    def _table(self, db: sqlite3.Connection) -> None:
        """Make the migration table, listing the migrations a store had before it, unrecorded."""
        db.execute(_TABLE_DDL)
        for migration in self.items[: self.format_of(db)]:
            db.execute(
                f"INSERT OR IGNORE INTO {TABLE} (number, name) VALUES (?, ?)",
                (migration.number, migration.name),
            )

    def apply(
        self, db: sqlite3.Connection, context: T, at: str, own_transactions: bool = True
    ) -> list[Migration[T]]:
        """Run each pending migration and return those run.

        With its own transactions, each migration runs in one, a migration that raises is
        rolled back, and the migrations before it stay. Without, the migrations run in the
        caller's transaction, and the caller commits or rolls back.
        """
        ran: list[Migration[T]] = []
        if own_transactions:
            db.commit()
        for migration in self.pending(db):
            if own_transactions:
                db.execute("BEGIN IMMEDIATE")
            try:
                self._table(db)
                migration.run(db, context)
                self._record(db, migration, at)
            except BaseException:
                if own_transactions:
                    db.rollback()
                raise
            if own_transactions:
                db.commit()
            ran.append(migration)
        return ran

    def record_all(self, db: sqlite3.Connection, at: str) -> None:
        """Mark a new store, made at the latest format, as having had each migration."""
        db.execute(_TABLE_DDL)
        for migration in self.items:
            self._record(db, migration, at)
        db.commit()
