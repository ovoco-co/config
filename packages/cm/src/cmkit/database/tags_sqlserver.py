"""The tag facts in the CM database's facts schema: the SQL Server adapter of `Tags`.

The adapter is opened for one collection and the workspace's repositories: it reads, and
writes, only their tags, so a name is one tag within them, as the readers ask for it.
"""

from dataclasses import fields as fields_of
from typing import Any

from kitcore import sqlserver

from cmkit.database import convert
from cmkit.database.tags import Tag, WorkItemRelease

TAG = tuple(f.name for f in fields_of(Tag))
TIMES = {"tagged_at", "first_loaded_at"}


class SqlServerTags:
    """The tag facts of one collection's repositories, over a unit of work's connection."""

    def __init__(self, connection: Any, collection: str, repositories: tuple[str, ...]) -> None:
        """Keep the connection, the collection, and the repositories the workspace reads."""
        self._connection = connection
        self._collection = collection
        self._repositories = tuple(dict.fromkeys(repositories)) or ("",)

    def _ours(self, alias: str = "") -> tuple[str, tuple[Any, ...]]:
        marks = ", ".join(["%s"] * len(self._repositories))
        return (
            f"{alias}[collection] = %s AND {alias}[repository] IN ({marks})",
            (self._collection, *self._repositories),
        )

    def tags(self) -> list[Tag]:
        """Return the tags, by name."""
        where, values = self._ours()
        rows = sqlserver.query(
            self._connection,
            f"SELECT {', '.join(f'[{n}]' for n in TAG)} FROM [facts].[tag] WHERE {where}"
            " ORDER BY [name];",
            values,
        )
        found = []
        for row in rows:
            held: dict[str, Any] = {
                n: convert.from_instant(v) if n in TIMES else (int(v) if isinstance(v, bool) else v)
                for n, v in zip(TAG, row, strict=True)
            }
            found.append(Tag(**held))
        return found

    def get(self, name: str) -> Tag | None:
        """Return the tag of the name, or None."""
        return next((t for t in self.tags() if t.name == name), None)

    def reach(self) -> list[tuple[str, str]]:
        """Return each tag's reached commits, by tag and commit."""
        where, values = self._ours()
        rows = sqlserver.query(
            self._connection,
            f"SELECT DISTINCT [tag], [commit_id] FROM [facts].[tag_commit] WHERE {where}"
            " ORDER BY [tag], [commit_id];",
            values,
        )
        return [(str(t), str(c)) for t, c in rows]

    def releases(self) -> list[WorkItemRelease]:
        """Return the release that first delivered each work item, by work item."""
        where, values = self._ours()
        rows = sqlserver.query(
            self._connection,
            "SELECT [work_item_id], [tag], [repository], [tagged_at]"
            f" FROM [facts].[work_item_release] WHERE {where} ORDER BY [work_item_id];",
            values,
        )
        return [WorkItemRelease(int(i), t, r, convert.from_instant(at)) for i, t, r, at in rows]

    def respell(self, repository: str) -> None:
        """Write the settings' spelling of the repository on its tags."""
        for table in ("tag", "tag_commit", "work_item_release"):
            sqlserver.execute(
                self._connection,
                f"UPDATE [facts].[{table}] SET [repository] = %s WHERE [collection] = %s"
                " AND [repository] = %s AND [repository] COLLATE Latin1_General_BIN <> %s;",
                (repository, self._collection, repository, repository),
            )

    def move(self, name: str, repository: str) -> None:
        """Keep the tag, and what it reaches, under another repository."""
        where, values = self._ours()
        for table, column in (("tag", "name"), ("tag_commit", "tag")):
            sqlserver.execute(
                self._connection,
                f"UPDATE [facts].[{table}] SET [repository] = %s WHERE {where}"
                f" AND [{column}] = %s;",
                (repository, *values, name),
            )

    def remove(self, name: str) -> None:
        """Remove the tag and what it reaches."""
        where, values = self._ours()
        for table, column in (("tag", "name"), ("tag_commit", "tag")):
            sqlserver.execute(
                self._connection,
                f"DELETE FROM [facts].[{table}] WHERE {where} AND [{column}] = %s;",
                (*values, name),
            )

    def put(self, tag: Tag, reached: list[str]) -> int:
        """Keep a tag and the commits it reaches; return how many reached commits are new."""
        sqlserver.execute(
            self._connection,
            "DELETE FROM [facts].[tag] WHERE [collection] = %s AND [repository] = %s"
            " AND [name] = %s;",
            (self._collection, tag.repository, tag.name),
        )
        sqlserver.execute(
            self._connection,
            f"INSERT INTO [facts].[tag] ([collection], {', '.join(f'[{n}]' for n in TAG)})"
            f" VALUES (%s, {', '.join(['%s'] * len(TAG))});",
            (
                self._collection,
                *(convert.to_time(getattr(tag, n)) if n in TIMES else getattr(tag, n) for n in TAG),
            ),
        )
        new = 0
        for commit in dict.fromkeys(reached):
            held = sqlserver.query(
                self._connection,
                "SELECT COUNT(*) FROM [facts].[tag_commit] WHERE [collection] = %s"
                " AND [repository] = %s AND [tag] = %s AND [commit_id] = %s;",
                (self._collection, tag.repository, tag.name, commit),
            )
            if held[0][0]:
                continue
            sqlserver.execute(
                self._connection,
                "INSERT INTO [facts].[tag_commit] ([collection], [repository], [tag], [commit_id])"
                " VALUES (%s, %s, %s, %s);",
                (self._collection, tag.repository, tag.name, commit),
            )
            new += 1
        return new

    def replace_releases(self, releases: list[WorkItemRelease]) -> None:
        """Make the delivering releases of the workspace's repositories those given."""
        where, values = self._ours()
        sqlserver.execute(
            self._connection, f"DELETE FROM [facts].[work_item_release] WHERE {where};", values
        )
        for release in releases:
            sqlserver.execute(
                self._connection,
                "INSERT INTO [facts].[work_item_release] ([collection], [repository],"
                " [work_item_id], [tag], [tagged_at]) VALUES (%s, %s, %s, %s, %s);",
                (
                    self._collection,
                    release.repository or "",
                    release.work_item_id,
                    release.tag,
                    convert.to_time(release.tagged_at),
                ),
            )
