"""A line's lines of code entries in the warehouse's `fact_code_count`.

The count writes the table itself, with no record export between: an entry is one measurement,
so writing it again deletes its rows and inserts the new ones in one transaction.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from kitcore import sqlserver as database

from cmkit.warehouse import load

TABLE = "fact_code_count"
LOADER = "code_count"
ORIGIN = "observed"
COUNTED = (
    "class",
    "language",
    "files",
    "lines",
    "lines_added",
    "lines_removed",
    "churn_added",
    "churn_removed",
    "lines_modified",
)
READ = (
    "repository",
    "branch",
    "entry_kind",
    "entry_name",
    "release_name",
    "commit_id",
    "from_commit",
    "class",
    "language",
    "files",
    "lines",
    "lines_added",
    "lines_removed",
    "churn_added",
    "churn_removed",
    "lines_modified",
)
OF_ENTRY = (
    "[network] = %s AND [workspace] = %s AND [repository] = %s AND [branch] = %s"
    " AND [entry_kind] = %s AND [entry_name] = %s"
)


@dataclass(frozen=True)
class Entry:
    """One count of a line: its kind and name, the release, the commit, and the commit before."""

    repository: str
    branch: str
    kind: str
    name: str
    release: str
    commit: str
    start: str | None


def write(
    connection: Any,
    schema: str,
    entry: Entry,
    rows: list[dict[str, Any]],
    by: str,
    at: datetime,
    network: str,
    workspace: str,
) -> None:
    """Replace an entry's rows with these, and record the run, in one transaction."""
    table = load.named(schema, TABLE)
    named = (
        "repository",
        "branch",
        "entry_kind",
        "entry_name",
        "release_name",
        "commit_id",
        "from_commit",
        *COUNTED,
        "counted_by",
        "counted_at",
        "evidence_origin",
        "observed_in_run",
        "network",
        "workspace",
    )
    run = f"{LOADER} {entry.commit[:8]} {at.isoformat()}"
    entry_values = (entry.repository, entry.branch, entry.kind, entry.name)
    with database.transaction(connection):
        database.execute(
            connection,
            f"DELETE FROM {table} WHERE {OF_ENTRY}",
            (network, workspace, *entry_values),
        )
        for row in rows:
            database.execute(
                connection,
                f"INSERT INTO {table} ({load.listed(list(named))})"
                f" VALUES ({', '.join(['%s'] * len(named))})",
                (
                    *entry_values,
                    entry.release or None,
                    entry.commit,
                    entry.start,
                    *(row.get(column) for column in COUNTED),
                    by,
                    at,
                    ORIGIN,
                    run,
                    network,
                    workspace,
                ),
            )
        load.record_run(
            connection,
            schema,
            LOADER,
            at,
            entry.commit,
            f"{entry.repository} {entry.branch} {entry.kind} {entry.name}",
            network,
            workspace,
        )


def previous_month(
    connection: Any,
    schema: str,
    network: str,
    workspace: str,
    repository: str,
    branch: str,
    month: str,
) -> str | None:
    """Return the commit of the line's latest month entry before the month, or None."""
    found = database.query(
        connection,
        f"SELECT TOP 1 [commit_id] FROM {load.named(schema, TABLE)} WHERE [network] = %s"
        " AND [workspace] = %s AND [repository] = %s AND [branch] = %s"
        " AND [entry_kind] = 'month' AND [entry_name] < %s ORDER BY [entry_name] DESC",
        (network, workspace, repository, branch, month),
    )
    return str(found[0][0]).strip() if found else None


def entries(
    connection: Any,
    schema: str,
    network: str,
    workspace: str,
    repository: str | None = None,
    branch: str | None = None,
) -> list[dict[str, Any]]:
    """Return the rows of every entry of the workspace, or of one line, in the line's order."""
    where = "[network] = %s AND [workspace] = %s"
    values: tuple[Any, ...] = (network, workspace)
    if repository:
        where += " AND [repository] = %s"
        values += (repository,)
    if branch:
        where += " AND [branch] = %s"
        values += (branch,)
    found = database.query(
        connection,
        f"SELECT {load.listed(list(READ))} FROM {load.named(schema, TABLE)} WHERE {where}"
        " ORDER BY [repository], [branch], [entry_kind], [entry_name]",
        values,
    )
    return [dict(zip(READ, row, strict=True)) for row in found]


class Warehouse:
    """A workspace's entries in the warehouse, through one connection."""

    def __init__(
        self, connection: Any, schema: str, network: str, workspace: str, by: str, at: datetime
    ) -> None:
        """Keep the connection and what each write records."""
        self.connection = connection
        self.schema = schema
        self.network = network
        self.workspace = workspace
        self.by = by
        self.at = at

    def previous_month(self, repository: str, branch: str, month: str) -> str | None:
        """Return the commit of the line's latest month entry before the month."""
        return previous_month(
            self.connection, self.schema, self.network, self.workspace, repository, branch, month
        )

    def write(self, entry: Entry, rows: list[dict[str, Any]]) -> None:
        """Replace the entry's rows, and record the run."""
        write(
            self.connection,
            self.schema,
            entry,
            rows,
            self.by,
            self.at,
            self.network,
            self.workspace,
        )
