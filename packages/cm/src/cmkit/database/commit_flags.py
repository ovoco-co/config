"""Commit flags: when each commit on an integration branch was first judged flagged, and passed.

The kit notes a commit the first time the change rule flags it, and notes when it first passes
after that. The release's measures read how long commits took to settle. The commit is kept as
the rule prints it, by its first 8 characters.
"""

from dataclasses import dataclass
from typing import Any, Protocol

from kitcore import sqlserver

from cmkit.database import convert


@dataclass
class CommitFlag:
    """One commit's flag on a branch: when it was first flagged, and when it settled."""

    repository: str
    branch: str
    commit_id: str
    first_flagged_at: str | None = None
    first_status: str | None = None
    settled_at: str | None = None
    settled_as: str | None = None


class CommitFlags(Protocol):
    """What the change listing and the measures need of the commit flags."""

    def on_branch(self, repository: str, branch: str) -> list[CommitFlag]:
        """Return the branch's flags, by commit."""
        ...

    def put(self, flag: CommitFlag) -> None:
        """Keep the flag, replacing the one held for the same commit on the branch."""
        ...


KEY = ("repository", "branch", "commit_id")
COLUMNS = ("first_flagged_at", "first_status", "settled_at", "settled_as")
TIMES = ("first_flagged_at", "settled_at")


class SqlServerCommitFlags:
    """The commit flags in the CM database's records schema, over a unit of work's connection."""

    def __init__(self, connection: Any) -> None:
        """Keep the connection; the unit of work that opened it commits or rolls back."""
        self._connection = connection

    def on_branch(self, repository: str, branch: str) -> list[CommitFlag]:
        """Return the branch's flags, by commit."""
        names = (*KEY, *COLUMNS)
        rows = sqlserver.query(
            self._connection,
            f"SELECT {', '.join(f'[{c}]' for c in names)} FROM [records].[commit_flag]"
            " WHERE [repository] = %s AND [branch] = %s ORDER BY [commit_id];",
            (repository, branch),
        )
        found = []
        for row in rows:
            values: dict[str, Any] = dict(zip(names, row, strict=True))
            for name in TIMES:
                values[name] = convert.from_time(values[name])
            found.append(CommitFlag(**values))
        return found

    def put(self, flag: CommitFlag) -> None:
        """Keep the flag: change the held row, or add one."""
        values = tuple(
            convert.to_time(getattr(flag, c)) if c in TIMES else getattr(flag, c) for c in COLUMNS
        )
        key = (flag.repository, flag.branch, flag.commit_id)
        where = "[repository] = %s AND [branch] = %s AND [commit_id] = %s"
        sets = ", ".join(f"[{c}] = %s" for c in COLUMNS)
        sqlserver.execute(
            self._connection,
            f"UPDATE [records].[commit_flag] SET {sets} WHERE {where};",
            (*values, *key),
        )
        held = sqlserver.query(
            self._connection, f"SELECT COUNT(*) FROM [records].[commit_flag] WHERE {where};", key
        )
        if not held[0][0]:
            listed = ", ".join(f"[{c}]" for c in (*KEY, *COLUMNS))
            sqlserver.execute(
                self._connection,
                f"INSERT INTO [records].[commit_flag] ({listed})"
                f" VALUES ({', '.join(['%s'] * (len(KEY) + len(COLUMNS)))});",
                (*key, *values),
            )
