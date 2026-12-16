"""The statements each warehouse load runs, and the rows it reads back."""

from datetime import datetime
from typing import Any

from kitcore import sqlserver as database

from cmkit.warehouse.facts import Changes as FactChanges
from cmkit.warehouse.history import UNKNOWN, Changes, Row, Version
from cmkit.warehouse.plan import Dimension
from cmkit.warehouse.sql import quote

FIRST = "0001-01-01"
OF_SOURCE = (
    "WHERE ([network] = %s OR [network] IS NULL) AND ([workspace] = %s OR [workspace] IS NULL)"
)


def named(schema: str, table: str) -> str:
    """Return a warehouse table's name with its schema, in brackets."""
    return f"{quote(schema)}.{quote(table)}"


def listed(columns: list[str]) -> str:
    """Return columns in brackets, separated by commas."""
    return ", ".join(quote(c) for c in columns)


def add_unknown(connection: Any, schema: str, table: str) -> None:
    """Add a dimension's unknown row, key -1, where it lacks one."""
    key = quote(f"{table}_key")
    name = named(schema, table)
    database.run(
        connection,
        [
            f"IF NOT EXISTS (SELECT 1 FROM {name} WHERE {key} = {UNKNOWN})\nBEGIN\n"
            f"SET IDENTITY_INSERT {name} ON;\n"
            f"INSERT INTO {name} ({key}, [natural_key], [name], [effective_from], "
            f"[is_current], [row_status]) VALUES ({UNKNOWN}, N'', N'Unknown', '{FIRST}', 0, "
            f"N'unknown');\nSET IDENTITY_INSERT {name} OFF;\nEND"
        ],
    )


def change_dimension(
    connection: Any,
    schema: str,
    dimension: Dimension,
    found: Changes,
    at: datetime,
    network: str | None = None,
    workspace: str | None = None,
) -> None:
    """Close, retire, and open a dimension's rows at one time; a scoped one's under its source."""
    key = quote(dimension.key)
    table = named(schema, dimension.table)
    for closed in found.closed:
        database.execute(
            connection,
            f"UPDATE {table} SET [effective_to] = %s, [is_current] = 0 WHERE {key} = %s",
            (at, closed),
        )
    for retired in found.retired:
        database.execute(
            connection,
            f"UPDATE {table} SET [effective_to] = %s, [is_current] = 0, "
            f"[row_status] = N'retired' WHERE {key} = %s",
            (at, retired),
        )
    stated = ["natural_key", "name", *(a.column for a in dimension.attributes)]
    source: tuple[str | None, ...] = (network, workspace) if dimension.scoped else ()
    columns = [*stated, *(["network", "workspace"] if dimension.scoped else [])]
    marks = ", ".join(["%s"] * len(columns))
    for row in found.opened:
        database.execute(
            connection,
            f"INSERT INTO {table} ({listed(columns)}, [effective_from], "
            f"[is_current], [row_status]) VALUES ({marks}, %s, 1, N'current')",
            (*(row[c] for c in stated), *source, at),
        )


def current_rows(
    connection: Any,
    schema: str,
    dimension: Dimension,
    network: str | None = None,
    workspace: str | None = None,
) -> dict[str, Row]:
    """Return a dimension's rows in effect now, keyed by natural key; a scoped one's of a source.

    Outcomes: a scoped dimension's rows of the network and workspace, or of none, so a load
    retires none of another workspace's rows.
    """
    columns = [dimension.key, "natural_key", "name", *(a.column for a in dimension.attributes)]
    text = f"SELECT {listed(columns)} FROM {named(schema, dimension.table)} WHERE [is_current] = 1"
    values: tuple[Any, ...] = ()
    if dimension.scoped:
        text += f" AND {OF_SOURCE.removeprefix('WHERE ')}"
        values = (network, workspace)
    rows = database.query(connection, text, values)
    return {str(row[1]): dict(zip(columns, row, strict=True)) for row in rows}


def versions(connection: Any, schema: str, table: str) -> list[Version]:
    """Return a dimension's rows a fact can join, the unknown row left out."""
    rows = database.query(
        connection,
        f"SELECT {quote(f'{table}_key')}, [natural_key], [effective_from], [effective_to] "
        f"FROM {named(schema, table)} WHERE [row_status] <> N'unknown'",
    )
    return [Version(int(k), str(n), f, t) for k, n, f, t in rows]


def record_run(
    connection: Any,
    schema: str,
    loader: str,
    at: datetime,
    watermark: str | None,
    message: str,
    network: str | None = None,
    workspace: str | None = None,
) -> None:
    """Record a loader's run in a workspace on a network in the load control table.

    The row is written in the transaction of the run. A row held with no network, or with no
    workspace, is the loader's in the workspace on the network that runs it first.
    """
    table = named(schema, "load_control")
    database.execute(
        connection,
        f"UPDATE {table} SET [network] = %s, [workspace] = %s, [last_run] = %s, [watermark] = %s,"
        f" [message] = %s WHERE [loader] = %s AND {OF_SOURCE.removeprefix('WHERE ')}",
        (network, workspace, at, watermark, message, loader, network, workspace),
    )
    database.execute(
        connection,
        f"IF NOT EXISTS (SELECT 1 FROM {table} WHERE [loader] = %s AND [network] = %s"
        " AND [workspace] = %s) "
        f"INSERT INTO {table} ([loader], [network], [workspace], [last_run], [watermark],"
        " [message]) VALUES (%s, %s, %s, %s, %s, %s)",
        (loader, network, workspace, loader, network, workspace, at, watermark, message),
    )


def held_facts(
    connection: Any,
    schema: str,
    table: str,
    columns: list[str],
    identity: tuple[str, ...],
    network: str | None = None,
    workspace: str | None = None,
) -> dict[tuple[Any, ...], Row]:
    """Return a fact table's rows of the export's network and workspace, or of none, by identity."""
    held = {}
    for found in database.query(
        connection,
        f"SELECT {listed(columns)} FROM {named(schema, table)} {OF_SOURCE}",
        (network, workspace),
    ):
        row = dict(zip(columns, found, strict=True))
        held[tuple(row[c] for c in identity)] = row
    return held


def change_facts(
    connection: Any,
    schema: str,
    table: str,
    found: FactChanges,
    identity: tuple[str, ...],
    network: str | None = None,
    workspace: str | None = None,
) -> None:
    """Add the fact rows a table lacks, change those whose values differ, and remove the rest.

    A row is changed or removed where it is of the export's network and workspace or of none, so
    a row held with none is given the export's, and another source's rows are never touched.
    """
    name = named(schema, table)
    for row in found.added:
        columns = list(row)
        database.execute(
            connection,
            f"INSERT INTO {name} ({listed(columns)}) VALUES ({', '.join(['%s'] * len(columns))})",
            tuple(row[c] for c in columns),
        )
    for row in found.changed:
        # the identity columns are set too, so a spelling the export changed is the one kept;
        # the WHERE still finds the row, since the columns compare without regard to case
        others = [c for c in row if c not in identity] + list(identity)
        database.execute(
            connection,
            f"UPDATE {name} SET {', '.join(f'{quote(c)} = %s' for c in others)} "
            f"WHERE {' AND '.join(f'{quote(c)} = %s' for c in identity)} "
            f"AND {OF_SOURCE.removeprefix('WHERE ')}",
            (*(row[c] for c in others), *(row[c] for c in identity), network, workspace),
        )
    for row in found.removed:
        database.execute(
            connection,
            f"DELETE FROM {name} "
            f"WHERE {' AND '.join(f'{quote(c)} = %s' for c in identity)} "
            f"AND {OF_SOURCE.removeprefix('WHERE ')}",
            (*(row[c] for c in identity), network, workspace),
        )
