"""Closed releases: the port, its record, the rule of which is newest, and the SQL Server adapter.

A closed release is the team's internal baseline of a release whose audit is decided: the tag,
the commit it marked when closed, who decided it, and the acceptance made of the findings
accepted at the audit. A close is withdrawn, never deleted. The temporal table keeps each
change.

The port is in layer 0 because the code loads (layer 1) read it as well as governance.
"""

from dataclasses import dataclass
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert


@dataclass
class ClosedRelease:
    """One close of a release on a repository's integration branch."""

    repository: str
    branch: str
    tag: str
    commit_id: str | None = None
    decided_by: str | None = None
    reason: str | None = None
    acceptance_id: str | None = None
    recorded_at: str | None = None
    withdrawn_by: str | None = None
    withdrawn_at: str | None = None
    decided_account: str | None = None
    withdrawn_account: str | None = None


class ClosedReleases(Protocol):
    """What governance and the loads need of the closed releases."""

    def get(self, repository: str, branch: str, tag: str) -> ClosedRelease | None:
        """Return the close of the tag on the branch, withdrawn or not, or None."""
        ...

    def on_branch(self, repository: str, branch: str) -> list[ClosedRelease]:
        """Return the branch's closes, withdrawn ones too, oldest first."""
        ...

    def in_repository(self, repository: str) -> list[ClosedRelease]:
        """Return the repository's closes on any branch, withdrawn ones too, oldest first."""
        ...

    def put(self, closed: ClosedRelease) -> None:
        """Keep the close, replacing the one held for the same branch and tag."""
        ...


def newest(closes: list[ClosedRelease]) -> ClosedRelease | None:
    """Return the newest close not withdrawn: the latest recorded, then the latest tag."""
    standing = [c for c in closes if not c.withdrawn_at]
    return max(standing, key=lambda c: (c.recorded_at or "", c.tag), default=None)


KEY = ("repository", "branch", "tag")
COLUMNS = (
    "commit_id",
    "decided_by",
    "reason",
    "acceptance_id",
    "recorded_at",
    "withdrawn_by",
    "withdrawn_at",
    "decided_account",
    "withdrawn_account",
)
TIMES = ("recorded_at", "withdrawn_at")


class SqlServerClosedReleases:
    """The closed releases in the CM database's records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def _select(self, where: str, values: tuple[str, ...]) -> list[ClosedRelease]:
        listed = ", ".join(f"[{c}]" for c in (*KEY, *COLUMNS))
        rows = sqlserver.query(
            self._connection,
            f"SELECT {listed} FROM [records].[closed_release] WHERE {where}"
            " ORDER BY [recorded_at], [tag];",
            values,
        )
        found = []
        for row in rows:
            values_of: dict[str, Any] = dict(zip((*KEY, *COLUMNS), row, strict=True))
            for name in TIMES:
                values_of[name] = convert.from_time(values_of[name])
            found.append(ClosedRelease(**values_of))
        return found

    def get(self, repository: str, branch: str, tag: str) -> ClosedRelease | None:
        """Return the close of the tag on the branch, withdrawn or not, or None."""
        found = self._select(
            "[repository] = %s AND [branch] = %s AND [tag] = %s", (repository, branch, tag)
        )
        return found[0] if found else None

    def on_branch(self, repository: str, branch: str) -> list[ClosedRelease]:
        """Return the branch's closes, withdrawn ones too, oldest first."""
        return self._select("[repository] = %s AND [branch] = %s", (repository, branch))

    def in_repository(self, repository: str) -> list[ClosedRelease]:
        """Return the repository's closes on any branch, withdrawn ones too, oldest first."""
        return self._select("[repository] = %s", (repository,))

    def put(self, closed: ClosedRelease) -> None:
        """Keep the close: change the held row, or add one."""
        values = tuple(
            convert.to_time(getattr(closed, c)) if c in TIMES else getattr(closed, c)
            for c in COLUMNS
        )
        key = (closed.repository, closed.branch, closed.tag)
        where = "[repository] = %s AND [branch] = %s AND [tag] = %s"
        sets = ", ".join(f"[{c}] = %s" for c in COLUMNS)
        sqlserver.execute(
            self._connection,
            f"UPDATE [records].[closed_release] SET {sets} WHERE {where};",
            (*values, *key),
        )
        held = sqlserver.query(
            self._connection, f"SELECT COUNT(*) FROM [records].[closed_release] WHERE {where};", key
        )
        if not held[0][0]:
            listed = ", ".join(f"[{c}]" for c in (*KEY, *COLUMNS))
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [records].[closed_release] ({listed})"
                f" VALUES ({', '.join(['%s'] * (len(KEY) + len(COLUMNS)))});",
                (*key, *values),
            )
