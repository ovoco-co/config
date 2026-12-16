"""The row counts of the CM database's records and facts, for one workspace.

A table with a workspace column is counted for the workspace; one without, such as a decision
table, which a repository or a collection keys, is counted whole.
"""

from typing import Any

from kitcore import sqlserver

SCHEMAS = ("records", "facts")


def counts(connection: Any, workspace: str) -> dict[str, int]:
    """Return each table's rows, by schema and table, the workspace's where the table has one."""
    tables = sqlserver.query(
        connection,
        "SELECT s.name, t.name,"
        " CASE WHEN EXISTS (SELECT 1 FROM sys.columns c"
        " WHERE c.object_id = t.object_id AND c.name = 'workspace') THEN 1 ELSE 0 END"
        " FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id"
        " WHERE s.name IN ('records', 'facts') AND t.name <> 'schema_migration'"
        " AND t.temporal_type <> 1"
        " ORDER BY s.name, t.name;",
    )
    found: dict[str, int] = {}
    for schema_name, table, scoped in tables:
        where, values = (" WHERE [workspace] = %s", (workspace,)) if scoped else ("", ())
        rows = sqlserver.query(
            connection, f"SELECT COUNT(*) FROM [{schema_name}].[{table}]{where};", values
        )
        found[f"{schema_name}.{table}"] = int(rows[0][0])
    return found
