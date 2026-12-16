"""The rest of the facts, by record type: one port for them all, its memory and SQL Server adapters.

The work item, code and tag facts each have a port of their own. The rest, the facts loaded
from sheets, files and the kit's own runs (ATC records, install reports, document reviews,
submissions, the release's media, scans and bills of materials, and the like), are each read
in a place or two, so they share this one: rows of a record type, as the record type in
`cmkit.database.types` states them. They are the workspace's own, so the port is opened for one
workspace and answers for it alone. Values are kept as the kit writes them; the warehouse
types them.

A type keyed by an id the store numbered is numbered here too: a row added with no id takes
the next one within the workspace. Rows are read in the order they were kept, as record.db's
readers read them by rowid; a reader that wants another order sorts them.

A command's `--project` shows the facts as it showed record.db: `ScopedFactRows` keeps the
rows of the project's repositories, of their tags, and of their ATC runs.
"""

from collections.abc import Callable
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database.types import RECORD_TYPES, RecordType

Row = dict[str, Any]
KINDS = {kind.name: kind for kind in RECORD_TYPES}
# The types whose loaders and readers have moved to this port, family by family (Phase 9, 4d on).
MOVED = {
    "pi_objective",
    "account",
    "group_member",
    "change_request",
    "gate_run",
    "gate_step",
    "atc_run",
    "atc_evidence",
    "atc_verification",
    "atc_design",
    "atc_test_total",
    "atc_source_trace",
    "atc_implementation",
    "atc_authorship",
    "atc_requirement_parent",
    "atc_measure",
    "release_audit",
    "release_media",
    "release_scan",
    "design_object",
    "design_finding",
    "release_sbom",
    "release_package",
    "release_sbom_file",
    "release_advisory",
    "install",
    "document_review",
    "submission",
    "delivery_bundle",
    "component_map",
    "excerpt",
}


def kind_of(name: str) -> RecordType:
    """Return the record type of the name."""
    return KINDS[name]


def numbered(kind: RecordType) -> bool:
    """Return whether the type is keyed by an id the store numbers."""
    return kind.key == ("id",) and next(f for f in kind.fields if f.name == "id").type == "integer"


def _key(kind: RecordType, row: Row) -> tuple[Any, ...]:
    """Return the row's key as SQL Server compares it: text without regard to case."""
    return tuple(v.casefold() if isinstance(v, str) else v for v in (row.get(k) for k in kind.key))


class FactRows(Protocol):
    """The workspace's facts of the remaining record types."""

    def rows(self, kind: str, where: Row | None = None) -> list[Row]:
        """Return the type's rows, those whose fields equal `where` where given, as kept."""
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
        """Return the type's rows, those whose fields equal `where` where given, as kept."""
        kind_of(kind)
        return [dict(r) for r in self._matching(kind, where)]

    def add(self, kind: str, rows: list[Row]) -> int:
        """Keep the rows whose key isn't held; return how many were added."""
        made = kind_of(kind)
        held = self.held.setdefault(kind, [])
        added = 0
        for row in rows:
            row = {f.name: row.get(f.name) for f in made.fields}
            if numbered(made) and row.get("id") is None:
                row["id"] = max((r["id"] for r in held), default=0) + 1
            if any(_key(made, r) == _key(made, row) for r in held):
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
        """Return the type's rows, those whose fields equal `where` where given, as kept."""
        made = kind_of(kind)
        names = [f.name for f in made.fields]
        clause, values = self._where(where)
        found = sqlserver.query(
            self._connection,
            f"SELECT {', '.join(f'[{n}]' for n in names)} FROM [facts].[{kind}] WHERE {clause}"
            " ORDER BY [row_id];",
            values,
        )
        return [dict(zip(names, row, strict=True)) for row in found]

    def add(self, kind: str, rows: list[Row]) -> int:
        """Keep the rows whose key isn't held; return how many were added."""
        made = kind_of(kind)
        names = [f.name for f in made.fields]
        if not rows:
            return 0
        keys = ", ".join(f"[{k}]" for k in made.key)
        held = {
            _key(made, dict(zip(made.key, found, strict=True)))
            for found in sqlserver.query(
                self._connection,
                f"SELECT {keys} FROM [facts].[{kind}] WHERE [workspace] = %s;",
                (self._workspace,),
            )
        }
        top = 0
        if numbered(made):
            found = sqlserver.query(
                self._connection,
                f"SELECT MAX([id]) FROM [facts].[{kind}] WHERE [workspace] = %s;",
                (self._workspace,),
            )
            top = int(found[0][0] or 0)
        kept: list[tuple[Any, ...]] = []
        for given in rows:
            row = {n: given.get(n) for n in names}
            if numbered(made) and row.get("id") is None:
                top += 1
                row["id"] = top
            if _key(made, row) in held:
                continue
            held.add(_key(made, row))
            kept.append((self._workspace, *(row[n] for n in names)))
        sqlserver.execute_many(
            self._connection,
            f"INSERT INTO [facts].[{kind}] ([workspace], {', '.join(f'[{n}]' for n in names)})"
            f" VALUES (%s, {', '.join(['%s'] * len(names))});",
            kept,
        )
        return len(kept)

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


class ScopedFactRows:
    """The facts as a report shown for one project reads them; writing goes through as it is.

    A row of a type with a repository is shown for the project's repositories; a row of a type
    with a tag, for their tags; an ATC row, for their ATC runs; any other row, as it is.
    """

    def __init__(
        self, inner: FactRows, repositories: tuple[str, ...], tags: Callable[[], set[str]]
    ) -> None:
        """Keep the facts, the repositories they are shown for, and how to read their tags."""
        self._inner = inner
        self._names = {r.casefold() for r in repositories} or {""}
        self._tags = tags

    def _shown(self, kind: str) -> Callable[[Row], bool] | None:
        names = {f.name for f in kind_of(kind).fields}
        if "repository" in names:
            return lambda r: str(r.get("repository") or "").casefold() in self._names
        if "tag" in names:
            tags = self._tags()
            return lambda r: r.get("tag") in tags
        if "folder" in names and kind.startswith("atc_"):
            runs = {r["folder"] for r in self.rows("atc_run")}
            return lambda r: r.get("folder") in runs
        return None

    def rows(self, kind: str, where: Row | None = None) -> list[Row]:
        """Return the type's rows the project is shown, as kept."""
        found = self._inner.rows(kind, where)
        shown = self._shown(kind)
        return found if shown is None else [r for r in found if shown(r)]

    def add(self, kind: str, rows: list[Row]) -> int:
        """Keep the rows whose key isn't held; return how many were added."""
        return self._inner.add(kind, rows)

    def replace(self, kind: str, rows: list[Row], where: Row | None = None) -> None:
        """Remove the type's rows matching `where` (or all of them), then keep the rows given."""
        self._inner.replace(kind, rows, where)

    def update(self, kind: str, where: Row, values: Row) -> int:
        """Give the rows matching `where` the values; return how many were changed."""
        return self._inner.update(kind, where, values)
