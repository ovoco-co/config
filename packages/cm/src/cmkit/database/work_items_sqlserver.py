"""The work item facts in the CM database's facts schema: the SQL Server adapter of `WorkItems`.

Each statement names the collection the adapter was opened for, so one collection's facts
never answer for another's. The rows are written one statement each for now; a load large
enough to need it moves to a staging table and one MERGE when the loader moves to the
reporting revisions API (Phase 8).
"""

from dataclasses import fields as fields_of
from typing import Any

from kitcore import sqlserver

from cmkit.database import convert
from cmkit.database.work_items import (
    FILLED,
    FieldValue,
    Iteration,
    Revision,
    StateChange,
    under,
)

REVISION = tuple(f.name for f in fields_of(Revision))
STATE = tuple(f.name for f in fields_of(StateChange))
TIMES = ("created", "changed", "changed_at")
DAYS = ("start", "finish")


def _listed(names: tuple[str, ...]) -> str:
    return ", ".join(f"[{n}]" for n in names)


def _to(name: str, value: Any) -> Any:
    return convert.to_time(value) if name in TIMES else value


def _from(name: str, value: Any) -> Any:
    if name in DAYS:
        return value.date().isoformat() if value is not None else None
    return convert.from_instant(value) if name in TIMES else value


class SqlServerWorkItems:
    """The work item facts of one collection, over a unit of work's connection."""

    def __init__(self, connection: Any, collection: str) -> None:
        """Keep the connection and the collection every statement names."""
        self._connection = connection
        self._collection = collection

    def _read(
        self, sql: str, names: tuple[str, ...], values: tuple[Any, ...] = ()
    ) -> list[dict[str, Any]]:
        rows = sqlserver.query(self._connection, sql, (self._collection, *values))
        return [{n: _from(n, v) for n, v in zip(names, row, strict=True)} for row in rows]

    def revisions(self) -> list[Revision]:
        """Return every revision kept, by item and revision."""
        return [
            Revision(**row)
            for row in self._read(
                f"SELECT {_listed(REVISION)} FROM [facts].[work_item]"
                " WHERE [collection] = %s ORDER BY [id], [rev];",
                REVISION,
            )
        ]

    def latest(self) -> list[Revision]:
        """Return each item's latest revision, by item."""
        return [
            Revision(**row)
            for row in self._read(
                f"SELECT {', '.join(f'w.[{n}]' for n in REVISION)} FROM [facts].[work_item] w"
                " WHERE w.[collection] = %s AND w.[rev] = (SELECT MAX(m.[rev])"
                " FROM [facts].[work_item] m WHERE m.[collection] = w.[collection]"
                " AND m.[id] = w.[id]) ORDER BY w.[id];",
                REVISION,
            )
        ]

    def states(self) -> list[StateChange]:
        """Return every change of state kept, by item and revision."""
        return [
            StateChange(**row)
            for row in self._read(
                f"SELECT {_listed(STATE)} FROM [facts].[work_item_state]"
                " WHERE [collection] = %s ORDER BY [work_item_id], [rev];",
                STATE,
            )
        ]

    def fields(self, name: str | None = None) -> list[FieldValue]:
        """Return the field values kept, of one field where a name is given, by item."""
        names = ("work_item_id", "field", "value", "rev")
        where, values = ("", ()) if name is None else (" AND [field] = %s", (name,))
        return [
            FieldValue(**row)
            for row in self._read(
                f"SELECT {_listed(names)} FROM [facts].[work_item_field]"
                f" WHERE [collection] = %s{where} ORDER BY [work_item_id], [field];",
                names,
                values,
            )
        ]

    def categories(self) -> dict[tuple[str, str], str]:
        """Return the category of each state of each work item type."""
        rows = sqlserver.query(
            self._connection,
            "SELECT [type], [state], [category] FROM [facts].[work_item_state_category]"
            " WHERE [collection] = %s;",
            (self._collection,),
        )
        return {(str(t), str(s)): str(c) for t, s, c in rows}

    def iterations(self) -> list[Iteration]:
        """Return the iterations, by path."""
        names = ("path", "start", "finish")
        return [
            Iteration(**row)
            for row in self._read(
                f"SELECT {_listed(names)} FROM [facts].[iteration]"
                " WHERE [collection] = %s ORDER BY [path];",
                names,
            )
        ]

    def add(self, revisions: list[Revision], states: list[StateChange]) -> None:
        """Keep the revisions and changes of state not kept already."""
        for revision in revisions:
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [facts].[work_item] ([collection], {_listed(REVISION)})"
                f" SELECT %s, {', '.join(['%s'] * len(REVISION))} WHERE NOT EXISTS"
                " (SELECT 1 FROM [facts].[work_item] WHERE [collection] = %s"
                " AND [id] = %s AND [rev] = %s);",
                (
                    self._collection,
                    *(_to(n, getattr(revision, n)) for n in REVISION),
                    self._collection,
                    revision.id,
                    revision.rev,
                ),
            )
        for state in states:
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [facts].[work_item_state] ([collection], {_listed(STATE)})"
                f" SELECT %s, {', '.join(['%s'] * len(STATE))} WHERE NOT EXISTS"
                " (SELECT 1 FROM [facts].[work_item_state] WHERE [collection] = %s"
                " AND [work_item_id] = %s AND [rev] = %s);",
                (
                    self._collection,
                    *(_to(n, getattr(state, n)) for n in STATE),
                    self._collection,
                    state.work_item_id,
                    state.rev,
                ),
            )

    def fill(self, revisions: list[Revision], states: list[StateChange]) -> tuple[int, int]:
        """Fill kept revisions' values and states' accounts from a reload; return the counts."""
        kept = {(r.id, r.rev): r for r in self.revisions()}
        filled = accounts = 0
        for revision in revisions:
            had = kept.get((revision.id, revision.rev))
            if had is None or all(getattr(had, n) == getattr(revision, n) for n in FILLED):
                continue
            sets = ", ".join(f"[{n}] = %s" for n in FILLED)
            sqlserver.execute(
                self._connection,
                f"UPDATE [facts].[work_item] SET {sets}"
                " WHERE [collection] = %s AND [id] = %s AND [rev] = %s;",
                (
                    *(getattr(revision, n) for n in FILLED),
                    self._collection,
                    revision.id,
                    revision.rev,
                ),
            )
            filled += 1
        held = {(s.work_item_id, s.rev): s for s in self.states()}
        for state in states:
            had_state = held.get((state.work_item_id, state.rev))
            if had_state is None or had_state.changed_account or not state.changed_account:
                continue
            sqlserver.execute(
                self._connection,
                "UPDATE [facts].[work_item_state] SET [changed_account] = %s"
                " WHERE [collection] = %s AND [work_item_id] = %s AND [rev] = %s;",
                (state.changed_account, self._collection, state.work_item_id, state.rev),
            )
            accounts += 1
        return filled, accounts

    def fill_iteration_paths(self, latest: dict[tuple[int, int], str]) -> None:
        """Give each kept revision with no iteration path the path the listing gives it."""
        for (item, rev), path in latest.items():
            sqlserver.execute(
                self._connection,
                "UPDATE [facts].[work_item] SET [iteration_path] = %s WHERE [collection] = %s"
                " AND [id] = %s AND [rev] = %s AND [iteration_path] IS NULL;",
                (path, self._collection, item, rev),
            )

    def replace_fields(self, names: list[str], items: set[int], values: list[FieldValue]) -> None:
        """Make the named fields' values of the items those given."""
        for name in names:
            for item in sorted(items):
                sqlserver.execute(
                    self._connection,
                    "DELETE FROM [facts].[work_item_field] WHERE [collection] = %s"
                    " AND [field] = %s AND [work_item_id] = %s;",
                    (self._collection, name, item),
                )
        for value in values:
            sqlserver.execute(
                self._connection,
                "DELETE FROM [facts].[work_item_field] WHERE [collection] = %s"
                " AND [field] = %s AND [work_item_id] = %s;",
                (self._collection, value.field, value.work_item_id),
            )
            sqlserver.execute(
                self._connection,
                "INSERT INTO [facts].[work_item_field]"
                " ([collection], [work_item_id], [field], [value], [rev])"
                " VALUES (%s, %s, %s, %s, %s);",
                (self._collection, value.work_item_id, value.field, value.value, value.rev),
            )

    def put_categories(self, categories: dict[tuple[str, str], str]) -> None:
        """Keep each state's category, in place of one held."""
        for (kind, state), category in sorted(categories.items()):
            sqlserver.execute(
                self._connection,
                "DELETE FROM [facts].[work_item_state_category]"
                " WHERE [collection] = %s AND [type] = %s AND [state] = %s;",
                (self._collection, kind, state),
            )
            sqlserver.execute(
                self._connection,
                "INSERT INTO [facts].[work_item_state_category]"
                " ([collection], [type], [state], [category]) VALUES (%s, %s, %s, %s);",
                (self._collection, kind, state, category),
            )

    def replace_iterations(self, project: str, iterations: list[Iteration]) -> None:
        """Make the project's iterations those given: the project's path and those under it."""
        for held in self.iterations():
            if under(held.path, project):
                sqlserver.execute(
                    self._connection,
                    "DELETE FROM [facts].[iteration] WHERE [collection] = %s AND [path] = %s;",
                    (self._collection, held.path),
                )
        for iteration in iterations:
            sqlserver.execute(
                self._connection,
                "INSERT INTO [facts].[iteration] ([collection], [path], [start], [finish])"
                " VALUES (%s, %s, %s, %s);",
                (
                    self._collection,
                    iteration.path,
                    convert.to_time(iteration.start),
                    convert.to_time(iteration.finish),
                ),
            )
