"""The rest of the facts, by record type: one port for them all, its memory and SQL Server adapters.

The work item, code and tag facts each have a port of their own. The rest, the facts loaded
from sheets, files and the kit's own runs (ATC records, install reports, document reviews,
submissions, the release's media, scans and bills of materials, and the like), are each read
in a place or two, so they share this one: rows of a record type, as the record type in
`cmkit.store.types` states them. They are the workspace's own, so the port is opened for one
workspace and answers for it alone. Values are kept as the kit writes them; the warehouse
types them.

A type keyed by an id the store numbered is numbered here too: a row added with no id takes
the next one within the workspace.
"""

from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.store.types import RECORD_TYPES, RecordType

Row = dict[str, Any]
KINDS = {kind.name: kind for kind in RECORD_TYPES}
# The types whose loaders and readers have moved to this port, family by family (Phase 9, 4d on).
MOVED = {"pi_objective", "account", "group_member", "change_request", "gate_run", "gate_step"}


def kind_of(name: str) -> RecordType:
    """Return the record type of the name."""
    return KINDS[name]


def numbered(kind: RecordType) -> bool:
    """Return whether the type is keyed by an id the store numbers."""
    return kind.key == ("id",) and next(f for f in kind.fields if f.name == "id").type == "integer"


def _ordered(kind: RecordType, rows: list[Row]) -> list[Row]:
    return sorted(rows, key=lambda r: tuple((r.get(k) is None, str(r.get(k))) for k in kind.key))


class FactRows(Protocol):
    """The workspace's facts of the remaining record types."""

    def rows(self, kind: str, where: Row | None = None) -> list[Row]:
        """Return the type's rows, those whose fields equal `where` where given, by key."""
        ...

    def add(self, kind: str, rows: list[Row]) -> int:
        """Keep the rows whose key isn't held; return how many were added."""
        ...

    def replace(self, kind: str, rows: list[Row], where: Row | None = None) -> None:
        """Remove the type's rows matching `where` (or all of them), then keep the rows given."""
        ...

    def update(self, kind: str, where: Row, values: Row) -> int:
        """Give the rows matching `where` the values; return how many were changed."""
        ...


class MemoryFactRows:
    """The facts held for one command: a build's, and the unit tests'."""

    def __init__(self) -> None:
        """Hold no rows yet."""
        self.held: dict[str, list[Row]] = {}

    def _matching(self, kind: str, where: Row | None) -> list[Row]:
        return [
            r
            for r in self.held.get(kind, [])
            if all(r.get(k) == v for k, v in (where or {}).items())
        ]

    def rows(self, kind: str, where: Row | None = None) -> list[Row]:
        """Return the type's rows, those whose fields equal `where` where given, by key."""
        return [dict(r) for r in _ordered(kind_of(kind), self._matching(kind, where))]

    def add(self, kind: str, rows: list[Row]) -> int:
        """Keep the rows whose key isn't held; return how many were added."""
        made = kind_of(kind)
        held = self.held.setdefault(kind, [])
        added = 0
        for row in rows:
            row = {f.name: row.get(f.name) for f in made.fields}
            if numbered(made) and row.get("id") is None:
                row["id"] = max((r["id"] for r in held), default=0) + 1
            key = tuple(row.get(k) for k in made.key)
            if any(tuple(r.get(k) for k in made.key) == key for r in held):
                continue
            held.append(row)
            added += 1
        return added

    def replace(self, kind: str, rows: list[Row], where: Row | None = None) -> None:
        """Remove the type's rows matching `where` (or all of them), then keep the rows given."""
        gone = self._matching(kind, where)
        self.held[kind] = [r for r in self.held.get(kind, []) if r not in gone]
        self.add(kind, rows)

    def update(self, kind: str, where: Row, values: Row) -> int:
        """Give the rows matching `where` the values; return how many were changed."""
        matching = self._matching(kind, where)
        for row in matching:
            row.update(values)
        return len(matching)


class SqlServerFactRows:
    """The workspace's facts in the CM database's facts schema, over a unit of work's connection."""

    def __init__(self, connection: Any, workspace: str) -> None:
        """Keep the connection and the workspace whose facts these are."""
        self._connection = connection
        self._workspace = workspace

    def _where(self, where: Row | None) -> tuple[str, tuple[Any, ...]]:
        parts, values = ["[workspace] = %s"], [self._workspace]
        for name, value in (where or {}).items():
            if value is None:
                parts.append(f"[{name}] IS NULL")
            else:
                parts.append(f"[{name}] = %s")
                values.append(value)
        return " AND ".join(parts), tuple(values)

    def rows(self, kind: str, where: Row | None = None) -> list[Row]:
        """Return the type's rows, those whose fields equal `where` where given, by key."""
        made = kind_of(kind)
        names = [f.name for f in made.fields]
        clause, values = self._where(where)
        found = sqlserver.query(
            self._connection,
            f"SELECT {', '.join(f'[{n}]' for n in names)} FROM [facts].[{kind}] WHERE {clause}"
            f" ORDER BY {', '.join(f'[{k}]' for k in made.key)};",
            values,
        )
        return [dict(zip(names, row, strict=True)) for row in found]

    def add(self, kind: str, rows: list[Row]) -> int:
        """Keep the rows whose key isn't held; return how many were added."""
        made = kind_of(kind)
        names = [f.name for f in made.fields]
        added = 0
        for row in rows:
            row = {n: row.get(n) for n in names}
            if numbered(made) and row.get("id") is None:
                top = sqlserver.query(
                    self._connection,
                    f"SELECT MAX([id]) FROM [facts].[{kind}] WHERE [workspace] = %s;",
                    (self._workspace,),
                )
                row["id"] = int(top[0][0] or 0) + 1
            clause, values = self._where({k: row.get(k) for k in made.key})
            held = sqlserver.query(
                self._connection, f"SELECT COUNT(*) FROM [facts].[{kind}] WHERE {clause};", values
            )
            if held[0][0]:
                continue
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [facts].[{kind}] ([workspace], {', '.join(f'[{n}]' for n in names)})"
                f" VALUES (%s, {', '.join(['%s'] * len(names))});",
                (self._workspace, *(row[n] for n in names)),
            )
            added += 1
        return added

    def replace(self, kind: str, rows: list[Row], where: Row | None = None) -> None:
        """Remove the type's rows matching `where` (or all of them), then keep the rows given."""
        clause, values = self._where(where)
        sqlserver.execute(self._connection, f"DELETE FROM [facts].[{kind}] WHERE {clause};", values)
        self.add(kind, rows)

    def update(self, kind: str, where: Row, values: Row) -> int:
        """Give the rows matching `where` the values; return how many were changed."""
        changed = len(self.rows(kind, where))
        clause, matching = self._where(where)
        sets = ", ".join(f"[{n}] = %s" for n in values)
        sqlserver.execute(
            self._connection,
            f"UPDATE [facts].[{kind}] SET {sets} WHERE {clause};",
            (*values.values(), *matching),
        )
        return changed
