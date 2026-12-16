"""Findings of a release audit: the port, its record, and the SQL Server adapter.

A finding is a commit the release audit flags, printed by its first 8 characters, or a design
finding's id (which has a `/`). People give it an owner and a due day, and may accept it with a
reason. The record is kept for the repository the settings name, the tag, and the finding, so
two repositories' releases with the same tag name don't meet in a CM database that teams share.
"""

from dataclasses import dataclass
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert


@dataclass
class Finding:
    """What people recorded about one finding of a release."""

    repository: str
    tag: str
    finding: str
    owner: str | None = None
    due: str | None = None
    accepted_by: str | None = None
    accepted_at: str | None = None
    reason: str | None = None
    updated_at: str | None = None
    assigned_account: str | None = None
    accepted_account: str | None = None


class Findings(Protocol):
    """What governance needs of the findings."""

    def get(self, repository: str, tag: str, finding: str) -> Finding | None:
        """Return the record of one finding, or None."""
        ...

    def of_release(self, repository: str, tag: str) -> list[Finding]:
        """Return the release's records, by finding."""
        ...

    def in_repository(self, repository: str) -> list[Finding]:
        """Return the repository's records, by tag and then finding."""
        ...

    def put(self, finding: Finding) -> None:
        """Keep the record, replacing the one held for the same finding."""
        ...


KEY = ("repository", "tag", "finding")
COLUMNS = (
    "owner",
    "due",
    "accepted_by",
    "accepted_at",
    "reason",
    "updated_at",
    "assigned_account",
    "accepted_account",
)
TIMES = ("accepted_at", "updated_at")


def _to_sql(name: str, value: Any) -> Any:
    if name in TIMES:
        return convert.to_time(value)
    if name == "due":
        return convert.to_day(value)
    return value


def _from_sql(name: str, value: Any) -> Any:
    if name in TIMES:
        return convert.from_time(value)
    if name == "due":
        return convert.from_day(value)
    return value


class SqlServerFindings:
    """The findings in the CM database's records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def _select(self, where: str, values: tuple[str, ...]) -> list[Finding]:
        names = (*KEY, *COLUMNS)
        rows = sqlserver.query(
            self._connection,
            f"SELECT {', '.join(f'[{c}]' for c in names)} FROM [records].[finding]"
            f" WHERE {where} ORDER BY [tag], [finding];",
            values,
        )
        return [
            Finding(**{n: _from_sql(n, v) for n, v in zip(names, row, strict=True)}) for row in rows
        ]

    def get(self, repository: str, tag: str, finding: str) -> Finding | None:
        """Return the record of one finding, or None."""
        found = self._select(
            "[repository] = %s AND [tag] = %s AND [finding] = %s", (repository, tag, finding)
        )
        return found[0] if found else None

    def of_release(self, repository: str, tag: str) -> list[Finding]:
        """Return the release's records, by finding."""
        return self._select("[repository] = %s AND [tag] = %s", (repository, tag))

    def in_repository(self, repository: str) -> list[Finding]:
        """Return the repository's records, by tag and then finding."""
        return self._select("[repository] = %s", (repository,))

    def put(self, finding: Finding) -> None:
        """Keep the record: change the held row, or add one."""
        values = tuple(_to_sql(c, getattr(finding, c)) for c in COLUMNS)
        key = (finding.repository, finding.tag, finding.finding)
        where = "[repository] = %s AND [tag] = %s AND [finding] = %s"
        sets = ", ".join(f"[{c}] = %s" for c in COLUMNS)
        sqlserver.execute(
            self._connection,
            f"UPDATE [records].[finding] SET {sets} WHERE {where};",
            (*values, *key),
        )
        held = sqlserver.query(
            self._connection, f"SELECT COUNT(*) FROM [records].[finding] WHERE {where};", key
        )
        if not held[0][0]:
            listed = ", ".join(f"[{c}]" for c in (*KEY, *COLUMNS))
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [records].[finding] ({listed})"
                f" VALUES ({', '.join(['%s'] * (len(KEY) + len(COLUMNS)))});",
                (*key, *values),
            )
