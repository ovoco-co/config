"""Release decisions: the port, its record, and the SQL Server adapter.

A release decision is a named person's decision about a release: its promotion, an exception
to its scans, or the confirmation of its baseline, with the commit the tag named then. A release
has at most one of each kind, and a later one replaces it; the temporal table keeps each. The
record is kept for the tag's repository.
"""

from dataclasses import dataclass
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert

PROMOTION = "promotion"
SCAN_EXCEPTION = "scan exception"
BASELINE_CONFIRMED = "baseline confirmed"
KINDS = (PROMOTION, SCAN_EXCEPTION, BASELINE_CONFIRMED)


@dataclass
class ReleaseDecision:
    """One decision about one release."""

    repository: str
    tag: str
    kind: str
    decided_by: str | None = None
    text: str | None = None
    decided_at: str | None = None
    commit_id: str | None = None
    decided_account: str | None = None


class ReleaseDecisions(Protocol):
    """What the release module and governance need of the release decisions."""

    def of_release(self, repository: str, tag: str) -> list[ReleaseDecision]:
        """Return the release's decisions, by kind."""
        ...

    def in_repository(self, repository: str) -> list[ReleaseDecision]:
        """Return the repository's decisions, by tag and then kind."""
        ...

    def put(self, decision: ReleaseDecision) -> None:
        """Keep the decision, replacing the release's earlier one of its kind."""
        ...


def of_kind(decisions: list[ReleaseDecision], kind: str) -> ReleaseDecision | None:
    """Return the decision of the kind, or None."""
    return next((d for d in decisions if d.kind == kind), None)


KEY = ("repository", "tag", "kind")
COLUMNS = ("decided_by", "text", "decided_at", "commit_id", "decided_account")


class SqlServerReleaseDecisions:
    """The release decisions in the records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def _select(self, where: str, values: tuple[str, ...]) -> list[ReleaseDecision]:
        names = (*KEY, *COLUMNS)
        rows = sqlserver.query(
            self._connection,
            f"SELECT {', '.join(f'[{c}]' for c in names)} FROM [records].[release_decision]"
            f" WHERE {where} ORDER BY [tag], [kind];",
            values,
        )
        found = []
        for row in rows:
            held: dict[str, Any] = dict(zip(names, row, strict=True))
            held["decided_at"] = convert.from_time(held["decided_at"])
            found.append(ReleaseDecision(**held))
        return found

    def of_release(self, repository: str, tag: str) -> list[ReleaseDecision]:
        """Return the release's decisions, by kind."""
        return self._select("[repository] = %s AND [tag] = %s", (repository, tag))

    def in_repository(self, repository: str) -> list[ReleaseDecision]:
        """Return the repository's decisions, by tag and then kind."""
        return self._select("[repository] = %s", (repository,))

    def put(self, decision: ReleaseDecision) -> None:
        """Keep the decision: change the held row, or add one."""
        values = (
            decision.decided_by,
            decision.text,
            convert.to_time(decision.decided_at),
            decision.commit_id,
            decision.decided_account,
        )
        key = (decision.repository, decision.tag, decision.kind)
        where = "[repository] = %s AND [tag] = %s AND [kind] = %s"
        sets = ", ".join(f"[{c}] = %s" for c in COLUMNS)
        sqlserver.execute(
            self._connection,
            f"UPDATE [records].[release_decision] SET {sets} WHERE {where};",
            (*values, *key),
        )
        held = sqlserver.query(
            self._connection,
            f"SELECT COUNT(*) FROM [records].[release_decision] WHERE {where};",
            key,
        )
        if not held[0][0]:
            listed = ", ".join(f"[{c}]" for c in (*KEY, *COLUMNS))
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [records].[release_decision] ({listed})"
                f" VALUES ({', '.join(['%s'] * (len(KEY) + len(COLUMNS)))});",
                (*key, *values),
            )
