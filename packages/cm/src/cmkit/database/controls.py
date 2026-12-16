"""Control days: the port, its record, and the SQL Server adapter.

A control day is a person's decision that, from a given day, the rule governs a repository's
integration branch: commits before it pass as before control. There's at most one for each
branch, and recording another replaces it. The temporal table keeps every earlier one.

The port is in layer 0 because the change listing (layer 2) reads it as well as governance.
"""

from dataclasses import dataclass
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert


@dataclass
class Control:
    """The control day of one repository's integration branch, and who decided it."""

    repository: str
    branch: str
    controlled_from: str
    decided_by: str | None = None
    reason: str | None = None
    recorded_at: str | None = None
    plan: str | None = None
    decided_account: str | None = None


class Controls(Protocol):
    """What governance and the change listing need of the control days."""

    def get(self, repository: str, branch: str) -> Control | None:
        """Return the branch's control day, or None."""
        ...

    def put(self, control: Control) -> None:
        """Keep the branch's control day, replacing any earlier one."""
        ...


COLUMNS = (
    "controlled_from",
    "decided_by",
    "reason",
    "recorded_at",
    "plan",
    "decided_account",
)


class SqlServerControls:
    """The control days in the CM database's records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def get(self, repository: str, branch: str) -> Control | None:
        """Return the branch's control day, or None."""
        listed = ", ".join(f"[{c}]" for c in COLUMNS)
        rows = sqlserver.query(
            self._connection,
            f"SELECT [repository], [branch], {listed} FROM [records].[control_change]"
            " WHERE [repository] = %s AND [branch] = %s;",
            (repository, branch),
        )
        if not rows:
            return None
        values = dict(zip(("repository", "branch", *COLUMNS), rows[0], strict=True))
        values["controlled_from"] = convert.from_day(values["controlled_from"])
        values["recorded_at"] = convert.from_time(values["recorded_at"])
        return Control(**values)

    def put(self, control: Control) -> None:
        """Keep the branch's control day: change the held row, or add one."""
        values = (
            convert.to_day(control.controlled_from),
            control.decided_by,
            control.reason,
            convert.to_time(control.recorded_at),
            control.plan,
            control.decided_account,
        )
        sets = ", ".join(f"[{c}] = %s" for c in COLUMNS)
        sqlserver.execute(
            self._connection,
            f"UPDATE [records].[control_change] SET {sets}"
            " WHERE [repository] = %s AND [branch] = %s;",
            (*values, control.repository, control.branch),
        )
        held = sqlserver.query(
            self._connection,
            "SELECT COUNT(*) FROM [records].[control_change]"
            " WHERE [repository] = %s AND [branch] = %s;",
            (control.repository, control.branch),
        )
        if not held[0][0]:
            listed = ", ".join(f"[{c}]" for c in ("repository", "branch", *COLUMNS))
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [records].[control_change] ({listed})"
                f" VALUES ({', '.join(['%s'] * (2 + len(COLUMNS)))});",
                (control.repository, control.branch, *values),
            )
