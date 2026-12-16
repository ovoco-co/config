"""Excerpt marks: the port, its record, and the SQL Server adapter.

A person marks a component, or an interface, as not affected by a change, with the reason, and
the change's component list shows it so. A mark is kept for the Azure DevOps collection the
change is in, since work item numbers are unique only within one. A component is matched in
any capitals.
"""

from dataclasses import dataclass
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert


@dataclass
class ExcerptMark:
    """One component marked as not affected by one change."""

    collection: str
    change_id: int
    component: str
    reason: str | None = None
    marked_by: str | None = None
    marked_at: str | None = None
    marked_account: str | None = None


class ExcerptMarks(Protocol):
    """What the excerpt commands need of the marks."""

    def on_change(self, collection: str, change_id: int) -> list[ExcerptMark]:
        """Return the change's marks, by component."""
        ...

    def put(self, mark: ExcerptMark) -> None:
        """Keep the mark, replacing one held for the component in any capitals."""
        ...

    def remove(self, collection: str, change_id: int, component: str) -> bool:
        """Remove the component's mark, in any capitals; return whether there was one."""
        ...


def collection_of(address: str) -> str:
    """Return a collection's address as marks are kept: with no trailing slash."""
    return address.rstrip("/")


COLUMNS = ("component", "reason", "marked_by", "marked_at", "marked_account")
WHERE = "[collection] = %s AND [change_id] = %s"


class SqlServerExcerptMarks:
    """The marks in the CM database's records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def on_change(self, collection: str, change_id: int) -> list[ExcerptMark]:
        """Return the change's marks, by component."""
        rows = sqlserver.query(
            self._connection,
            f"SELECT [collection], {', '.join(f'[{c}]' for c in COLUMNS)}"
            f" FROM [records].[excerpt_mark] WHERE {WHERE} ORDER BY [component];",
            (collection, change_id),
        )
        found = []
        for stored, *rest in rows:
            held: dict[str, Any] = dict(zip(COLUMNS, rest, strict=True))
            held["marked_at"] = convert.from_time(held["marked_at"])
            found.append(ExcerptMark(str(stored), change_id, **held))
        return found

    def put(self, mark: ExcerptMark) -> None:
        """Keep the mark: change the held row, in any capitals, or add one."""
        values = (
            mark.component,
            mark.reason,
            mark.marked_by,
            convert.to_time(mark.marked_at),
            mark.marked_account,
        )
        key = (mark.collection, mark.change_id, mark.component)
        sets = ", ".join(f"[{c}] = %s" for c in COLUMNS)
        sqlserver.execute(
            self._connection,
            f"UPDATE [records].[excerpt_mark] SET {sets}"
            f" WHERE {WHERE} AND LOWER([component]) = LOWER(%s);",
            (*values, *key),
        )
        held = sqlserver.query(
            self._connection,
            f"SELECT COUNT(*) FROM [records].[excerpt_mark]"
            f" WHERE {WHERE} AND LOWER([component]) = LOWER(%s);",
            key,
        )
        if not held[0][0]:
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [records].[excerpt_mark] ([collection], [change_id],"
                f" {', '.join(f'[{c}]' for c in COLUMNS)})"
                f" VALUES ({', '.join(['%s'] * (2 + len(COLUMNS)))});",
                (mark.collection, mark.change_id, *values),
            )

    def remove(self, collection: str, change_id: int, component: str) -> bool:
        """Remove the component's mark, in any capitals; return whether there was one."""
        key = (collection, change_id, component)
        held = sqlserver.query(
            self._connection,
            f"SELECT COUNT(*) FROM [records].[excerpt_mark]"
            f" WHERE {WHERE} AND LOWER([component]) = LOWER(%s);",
            key,
        )
        if not held[0][0]:
            return False
        sqlserver.execute(
            self._connection,
            f"DELETE FROM [records].[excerpt_mark]"
            f" WHERE {WHERE} AND LOWER([component]) = LOWER(%s);",
            key,
        )
        return True
