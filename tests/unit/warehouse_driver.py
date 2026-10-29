"""A stand-in for the `pytds` driver's connection and cursor, for the warehouse tests."""

from typing import Any


class Connection:
    """Stands in for a `pytds` connection, which is its own cursor.

    It records each statement with its values in `ran`, each commit and rollback in `ended`,
    and whether it was closed. A test's stand-in overrides `answer` to give the rows a statement
    reads, or to refuse it, and `nextset` where the statement has further results.
    """

    def __init__(self) -> None:
        self.ran: list[tuple[str, tuple[Any, ...]]] = []
        self.ended: list[str] = []
        self.closed = False
        self.rows: list[list[Any]] = []
        self.description: tuple[str, ...] | None = None

    def answer(self, text: str, values: tuple[Any, ...]) -> list[list[Any]]:
        """Return the rows a statement reads: none, unless a test's stand-in says otherwise."""
        return []

    def cursor(self) -> "Connection":
        return self

    def execute(self, text: str, values: tuple[Any, ...] = ()) -> None:
        self.rows = self.answer(text, tuple(values))
        self.ran.append((text, tuple(values)))
        self.description = ("column",) if self.rows else None

    def fetchall(self) -> list[list[Any]]:
        return self.rows

    def fetchone(self) -> list[Any] | None:
        return self.rows[0] if self.rows else None

    def nextset(self) -> bool:
        return False

    def commit(self) -> None:
        self.ended.append("commit")

    def rollback(self) -> None:
        self.ended.append("rollback")

    def close(self) -> None:
        self.closed = True

    def texts(self) -> list[str]:
        """Return the text of each statement run, in order."""
        return [text for text, _ in self.ran]
