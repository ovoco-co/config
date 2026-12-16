"""The unit of work: one command's writes to the CM database commit together, or not at all.

The pattern is the one *Architecture Patterns with Python* teaches: the code that changes
records asks a unit of work for its repositories, does its work, and calls `commit`. Leaving
the unit of work without a commit, or by an error, rolls everything back. The unit of work owns
the transaction; nothing it hands out commits on its own.
"""

from collections.abc import Callable
from contextlib import AbstractContextManager, ExitStack
from types import TracebackType
from typing import Any, Protocol, Self


class UnitOfWork(Protocol):
    """What the code that changes records needs: a scope it commits, or that rolls back."""

    def __enter__(self) -> Self:
        """Begin the unit of work."""
        ...

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        """End the unit of work, rolling back whatever was not committed."""
        ...

    def commit(self) -> None:
        """Keep every change made in the unit of work."""
        ...

    def rollback(self) -> None:
        """Drop every change made since the last commit."""
        ...


Opener = Callable[[], AbstractContextManager[Any]]


class SqlServerUnitOfWork:
    """A unit of work over one connection to the CM database, its statements waiting to commit.

    `opener` returns the connection as a context manager that closes it, such as
    `kitcore.sqlserver.connect(place, database, environ, autocommit=False)`. Repositories read
    and write through `connection`.
    """

    def __init__(self, opener: Opener) -> None:
        """Keep the opener; the connection opens when the unit of work begins."""
        self._opener = opener
        self._stack: ExitStack | None = None
        self.connection: Any = None

    def __enter__(self) -> Self:
        """Open the connection."""
        self._stack = ExitStack()
        self.connection = self._stack.enter_context(self._opener())
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        """Roll back what was not committed, then close the connection."""
        try:
            if self.connection is not None:
                self.rollback()
        finally:
            if self._stack is not None:
                self._stack.close()
            self._stack = None
            self.connection = None

    def commit(self) -> None:
        """Commit the connection's open transaction."""
        self.connection.commit()

    def rollback(self) -> None:
        """Roll back the connection's open transaction."""
        self.connection.rollback()
