"""The unit of work for the CMDB's writes: one transaction, and the last write stamped with it.

Every command that changes the cm tables (records load and add, sets amend, rebuild) wrote the
same lines: open a transaction, write, stamp the database's last write where anything ran, and
commit. `writing` holds those lines once (Phase 10, step 10.4). The stamp is in the same
transaction as the rows, so the backup guard never sees rows newer than the stamp says.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from cmdbkit import database
from cmdbkit.sets import guard


class Work:
    """One transaction's writes: the connection they run on and how many statements ran."""

    def __init__(self, connection: Any) -> None:
        self.connection = connection
        self.written = 0

    def wrote(self, count: int) -> int:
        """Count statements the caller ran on the connection; return the count, for its total."""
        self.written += count
        return count

    def execute(self, text: str, values: tuple[Any, ...] = ()) -> None:
        """Run one statement with its values, and count it."""
        database.execute(self.connection, text, values)
        self.written += 1


@contextmanager
def writing(connection: Any, always: bool = False) -> Iterator[Work]:
    """Yield the transaction's work; stamp the last write and commit, or roll back on a raise.

    Outcomes: where a statement ran, or `always` (a rebuild, whose tables are new), the stamp
    runs before the commit; where none ran, the transaction commits with no stamp; where the
    block raises, nothing is kept, the stamp included.
    """
    work = Work(connection)
    with database.transaction(connection):
        yield work
        if work.written or always:
            database.run(connection, [guard.stamp_statement()])
