"""The code facts in the CM database's facts schema: the SQL Server adapter of `Code`.

Every statement names the collection the adapter was opened for. Repository names compare in
any capitals, as the database's collation does. Rows are written one statement each for now,
as the work item facts are.
"""

from dataclasses import fields as fields_of
from typing import Any

from kitcore import sqlserver

from cmkit.database import convert
from cmkit.database.code import (
    LISTED,
    Commit,
    CommitFile,
    CommitScan,
    ManagedRepository,
    PullRequest,
    Vote,
)

TIMES = {
    "author_date",
    "committer_date",
    "created_at",
    "closed_at",
    "last_push_at",
    "voted_at",
    "scanned_at",
    "loaded_at",
}
COUNTED = (
    "commit",
    "pull_request",
    "pull_request_work_item",
    "pull_request_vote",
    "pull_request_commit",
)


def _names(record: type) -> tuple[str, ...]:
    return tuple(f.name for f in fields_of(record))


def _listed(names: tuple[str, ...]) -> str:
    return ", ".join(f"[{n}]" for n in names)


def _to(name: str, value: Any) -> Any:
    return convert.to_time(value) if name in TIMES else value


def _from(name: str, value: Any) -> Any:
    if name in TIMES:
        return convert.from_instant(value)
    if isinstance(value, bool):
        return int(value)
    return value


class SqlServerCode:
    """The code facts of one collection, over a unit of work's connection."""

    def __init__(self, connection: Any, collection: str) -> None:
        """Keep the connection and the collection every statement names."""
        self._connection = connection
        self._collection = collection

    def _read[T](
        self,
        record: type[T],
        table: str,
        where: str = "",
        values: tuple[Any, ...] = (),
        order: str = "",
    ) -> list[T]:
        names = _names(record)
        rows = sqlserver.query(
            self._connection,
            f"SELECT {_listed(names)} FROM [facts].[{table}] WHERE [collection] = %s{where}"
            f" ORDER BY {order};",
            (self._collection, *values),
        )
        return [record(**{n: _from(n, v) for n, v in zip(names, row, strict=True)}) for row in rows]

    def _insert(
        self, table: str, record: Any, where_absent: str = "", key: tuple[Any, ...] = ()
    ) -> None:
        names = _names(type(record))
        values = tuple(_to(n, getattr(record, n)) for n in names)
        absent = (
            f" WHERE NOT EXISTS (SELECT 1 FROM [facts].[{table}] WHERE [collection] = %s"
            f"{where_absent})"
            if where_absent
            else ""
        )
        sqlserver.execute(
            self._connection,
            f"INSERT INTO [facts].[{table}] ([collection], {_listed(names)})"
            f" SELECT %s, {', '.join(['%s'] * len(names))}{absent};",
            (self._collection, *values, *((self._collection, *key) if where_absent else ())),
        )

    def commits(self, repository: str | None = None, branch: str | None = None) -> list[Commit]:
        """Return the commits, of one repository and branch where given, by repository and id."""
        where = ""
        values: tuple[str, ...] = ()
        if repository is not None:
            where, values = where + " AND [repository] = %s", (*values, repository)
        if branch is not None:
            where, values = where + " AND [branch] = %s", (*values, branch)
        return self._read(Commit, "commit", where, values, "[repository], [id]")

    def pull_requests(self) -> list[PullRequest]:
        """Return the pull requests, by number."""
        return self._read(PullRequest, "pull_request", order="[id]")

    def pull_request_work_items(self) -> list[tuple[int, int]]:
        """Return each pull request's linked work items, by pull request and work item."""
        rows = sqlserver.query(
            self._connection,
            "SELECT [pull_request_id], [work_item_id] FROM [facts].[pull_request_work_item]"
            " WHERE [collection] = %s ORDER BY [pull_request_id], [work_item_id];",
            (self._collection,),
        )
        return [(int(p), int(w)) for p, w in rows]

    def pull_request_commits(self) -> list[tuple[int, str]]:
        """Return each pull request's commits, by pull request and commit."""
        rows = sqlserver.query(
            self._connection,
            "SELECT [pull_request_id], [commit_id] FROM [facts].[pull_request_commit]"
            " WHERE [collection] = %s ORDER BY [pull_request_id], [commit_id];",
            (self._collection,),
        )
        return [(int(p), str(c)) for p, c in rows]

    def votes(self) -> list[Vote]:
        """Return the votes, by pull request and reviewer."""
        return self._read(Vote, "pull_request_vote", order="[pull_request_id], [reviewer]")

    def files(self, commit: str | None = None) -> list[CommitFile]:
        """Return the changed files, of one commit where given, by commit and path."""
        where, values = ("", ()) if commit is None else (" AND [commit_id] = %s", (commit,))
        return self._read(CommitFile, "commit_file", where, values, "[commit_id], [path]")

    def scans(self) -> list[CommitScan]:
        """Return the commits whose files were read, by commit."""
        return self._read(CommitScan, "commit_scan", order="[commit_id]")

    def closed(self, repository: str, branch: str) -> list[str]:
        """Return the commits the branch's newest closed release reaches, by id."""
        rows = sqlserver.query(
            self._connection,
            "SELECT [commit_id] FROM [facts].[closed_commit] WHERE [collection] = %s"
            " AND [repository] = %s AND [branch] = %s ORDER BY [commit_id];",
            (self._collection, repository, branch),
        )
        return [str(r[0]) for r in rows]

    def repositories(self) -> list[ManagedRepository]:
        """Return the managed repositories, by name."""
        return self._read(ManagedRepository, "managed_repository", order="[name]")

    def all_closed(self) -> list[tuple[str, str, str]]:
        """Return every branch's closed commits: repository, branch, commit, in that order."""
        rows = sqlserver.query(
            self._connection,
            "SELECT [repository], [branch], [commit_id] FROM [facts].[closed_commit]"
            " WHERE [collection] = %s ORDER BY [repository], [branch], [commit_id];",
            (self._collection,),
        )
        return [(str(r), str(b), str(c)) for r, b, c in rows]

    def respell(self, repository: str) -> None:
        """Write the settings' spelling of the repository on commits and pull requests."""
        for table in ("commit", "pull_request"):
            sqlserver.execute(
                self._connection,
                f"UPDATE [facts].[{table}] SET [repository] = %s WHERE [collection] = %s"
                " AND [repository] = %s AND [repository] COLLATE Latin1_General_BIN <> %s;",
                (repository, self._collection, repository, repository),
            )

    def claim(self, repository: str, branch: str, ids: set[str]) -> None:
        """Keep each listed commit on the branch under this repository, not another's."""
        for commit in self.commits(branch=branch):
            if commit.id not in ids or commit.repository.casefold() == repository.casefold():
                continue
            held = self.commits(repository)
            if not any(c.id == commit.id for c in held):
                sqlserver.execute(
                    self._connection,
                    "UPDATE [facts].[commit] SET [repository] = %s WHERE [collection] = %s"
                    " AND [repository] = %s AND [id] = %s;",
                    (repository, self._collection, commit.repository, commit.id),
                )
            else:
                sqlserver.execute(
                    self._connection,
                    "DELETE FROM [facts].[commit] WHERE [collection] = %s AND [repository] = %s"
                    " AND [id] = %s;",
                    (self._collection, commit.repository, commit.id),
                )

    def put_commits(self, commits: list[Commit], keep_known: bool) -> None:
        """Keep the commits; a kept one takes the new branch unless keep_known is set."""
        for commit in commits:
            if not keep_known:
                sqlserver.execute(
                    self._connection,
                    "UPDATE [facts].[commit] SET [branch] = %s WHERE [collection] = %s"
                    " AND [repository] = %s AND [id] = %s;",
                    (commit.branch, self._collection, commit.repository, commit.id),
                )
            self._insert(
                "commit",
                commit,
                " AND [repository] = %s AND [id] = %s",
                (commit.repository, commit.id),
            )

    def put_pull_request(self, pull_request: PullRequest, listed: bool) -> None:
        """Keep the pull request; one read from the list alone changes only `LISTED` values."""
        names = LISTED if listed else tuple(n for n in _names(PullRequest) if n != "id")
        sets = ", ".join(f"[{n}] = %s" for n in names)
        sqlserver.execute(
            self._connection,
            f"UPDATE [facts].[pull_request] SET {sets} WHERE [collection] = %s AND [id] = %s;",
            (
                *(_to(n, getattr(pull_request, n)) for n in names),
                self._collection,
                pull_request.id,
            ),
        )
        self._insert("pull_request", pull_request, " AND [id] = %s", (pull_request.id,))

    def replace_links(self, pull_request: int, work_items: list[int], votes: list[Vote]) -> None:
        """Make the pull request's work items and votes those given."""
        for table in ("pull_request_work_item", "pull_request_vote"):
            sqlserver.execute(
                self._connection,
                f"DELETE FROM [facts].[{table}]"
                " WHERE [collection] = %s AND [pull_request_id] = %s;",
                (self._collection, pull_request),
            )
        for item in sorted(set(work_items)):
            sqlserver.execute(
                self._connection,
                "INSERT INTO [facts].[pull_request_work_item] ([collection], [pull_request_id],"
                " [work_item_id]) VALUES (%s, %s, %s);",
                (self._collection, pull_request, item),
            )
        for vote in votes:
            self._insert(
                "pull_request_vote",
                vote,
                " AND [pull_request_id] = %s AND [reviewer] = %s",
                (vote.pull_request_id, vote.reviewer),
            )

    def add_pull_request_commits(self, pull_request: int, commits: list[str]) -> None:
        """Keep the pull request's commits not kept already."""
        for commit in commits:
            sqlserver.execute(
                self._connection,
                "INSERT INTO [facts].[pull_request_commit] ([collection], [pull_request_id],"
                " [commit_id]) SELECT %s, %s, %s WHERE NOT EXISTS (SELECT 1 FROM"
                " [facts].[pull_request_commit] WHERE [collection] = %s AND [pull_request_id] = %s"
                " AND [commit_id] = %s);",
                (self._collection, pull_request, commit, self._collection, pull_request, commit),
            )

    def replace_closed(self, repository: str, branch: str, commits: list[str]) -> None:
        """Make the branch's closed commits those given."""
        sqlserver.execute(
            self._connection,
            "DELETE FROM [facts].[closed_commit] WHERE [collection] = %s AND [repository] = %s"
            " AND [branch] = %s;",
            (self._collection, repository, branch),
        )
        for commit in sorted(set(commits)):
            sqlserver.execute(
                self._connection,
                "INSERT INTO [facts].[closed_commit] ([collection], [repository], [branch],"
                " [commit_id]) VALUES (%s, %s, %s, %s);",
                (self._collection, repository, branch, commit),
            )

    def put_repositories(self, repositories: list[ManagedRepository]) -> None:
        """Keep the managed repositories, in place of those held by the same names."""
        for repository in repositories:
            sqlserver.execute(
                self._connection,
                "DELETE FROM [facts].[managed_repository] WHERE [collection] = %s AND [name] = %s;",
                (self._collection, repository.name),
            )
            self._insert("managed_repository", repository)

    def add_files(self, scan: CommitScan, files: list[CommitFile]) -> None:
        """Keep a commit's changed files not kept already, and its scan."""
        for found in files:
            self._insert(
                "commit_file",
                found,
                " AND [commit_id] = %s AND [path] = %s",
                (found.commit_id, found.path),
            )
        sqlserver.execute(
            self._connection,
            "DELETE FROM [facts].[commit_scan] WHERE [collection] = %s AND [commit_id] = %s;",
            (self._collection, scan.commit_id),
        )
        self._insert("commit_scan", scan)

    def count_lines(self, commit: str, lines: dict[str, tuple[int | None, int | None]]) -> None:
        """Give the commit's files their lines added and removed, and mark the commit counted."""
        for path, (added, removed) in lines.items():
            sqlserver.execute(
                self._connection,
                "UPDATE [facts].[commit_file] SET [lines_added] = %s, [lines_removed] = %s"
                " WHERE [collection] = %s AND [commit_id] = %s AND [path] = %s;",
                (added, removed, self._collection, commit, path),
            )
        sqlserver.execute(
            self._connection,
            "UPDATE [facts].[commit_scan] SET [counted] = 1 WHERE [collection] = %s"
            " AND [commit_id] = %s;",
            (self._collection, commit),
        )

    def counts(self) -> dict[str, int]:
        """Return how many rows each kind of code fact has."""
        found = {}
        for table in COUNTED:
            rows = sqlserver.query(
                self._connection,
                f"SELECT COUNT(*) FROM [facts].[{table}] WHERE [collection] = %s;",
                (self._collection,),
            )
            found[table] = int(rows[0][0])
        return found
