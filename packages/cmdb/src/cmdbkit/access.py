"""The CMDB's reads of its tables, for the other modules of the CM tool: a protocol and adapter.

`Access` names what cm-kit and the platform read of the CMDB, so they type their reads against
it (Phase 10, step 10.5). `SqlServerAccess` reads on a connection the caller opened to the CM
database with `kitcore.sqlserver.connect`, with SELECT alone. A table or column name not of the
form the CMDB's tables use is refused before any SQL runs.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from kitcore import sqlserver, sqlserver_tables

from cmdbkit import model, settings
from cmdbkit.exchange import sheets
from cmdbkit.records import held
from cmdbkit.sets import export
from cmdbkit.tables import plan
from cmdbkit.tables.plan import SCHEMA

NAME = re.compile(r"^[a-z][a-z0-9_]*$")


class Refused(ValueError):
    """A read the CMDB will not run; the message names the table or column."""


@dataclass(frozen=True)
class BaselineRow:
    """One baseline: its name, system, status, version, the baseline it supersedes, and decision."""

    name: str
    product: str | None
    status: str | None
    version: str | None
    supersedes: str | None
    board_decision: str | None


@dataclass(frozen=True)
class Link:
    """One entry of a baseline's list: the baseline's name, and the name it lists."""

    source: str
    target: str


@dataclass(frozen=True)
class VersionRow:
    """One version: its name, the system, software, or hardware model it is of, and its number."""

    name: str
    of: str | None
    number: str | None


@dataclass(frozen=True)
class Baselines:
    """The baselines, their components and documents in each one's order, and the versions."""

    baselines: tuple[BaselineRow, ...]
    components: tuple[Link, ...]
    documents: tuple[Link, ...]
    versions: tuple[VersionRow, ...]


BASELINES = (
    "SELECT b.name, s.name, st.name, v.name, p.name, d.name FROM [cm].[baseline] b"
    " LEFT JOIN [cm].[system] s ON s.id = b.product_id"
    " LEFT JOIN [cm].[baseline_status] st ON st.id = b.status_id"
    " LEFT JOIN [cm].[version] v ON v.id = b.version_id"
    " LEFT JOIN [cm].[baseline] p ON p.id = b.supersedes_id"
    " LEFT JOIN [cm].[board_decision] d ON d.id = b.board_decision_id"
)
COMPONENTS = (
    "SELECT b.name, t.name FROM [cm].[baseline__component_instances] l"
    " JOIN [cm].[baseline] b ON b.id = l.source_id"
    " JOIN [cm].[version] t ON t.id = l.target_id ORDER BY b.name, l.position"
)
DOCUMENTS = (
    "SELECT b.name, t.name FROM [cm].[baseline__documents] l"
    " JOIN [cm].[baseline] b ON b.id = l.source_id"
    " JOIN [cm].[information] t ON t.id = l.target_id ORDER BY b.name, l.position"
)
VERSIONS = (
    "SELECT v.name, COALESCE(sy.name, so.name, hm.name), v.version_number FROM [cm].[version] v"
    " LEFT JOIN [cm].[system] sy ON sy.id = v.of_system_id"
    " LEFT JOIN [cm].[software] so ON so.id = v.of_software_id"
    " LEFT JOIN [cm].[hardware_model] hm ON hm.id = v.of_hardware_model_id"
)


def _table(table: str) -> str:
    if not NAME.match(table):
        raise Refused(f"{table!r} is not the name of a CMDB table")
    return f"[{SCHEMA}].[{table}]"


Sheet = list[dict[str, str]]


def sheets_of(connection: Any, model_folder: Path, library: str | None) -> dict[str, Sheet]:
    """Return each sheet cm-kit reads, made from the database's records under the model."""
    found_model = model.load(model_folder)
    rows = held.read(connection, plan.plan(found_model)).rows
    records = export.records_of(found_model, rows)
    made = [
        sheets.installs(records),
        sheets.services(records),
        sheets.interfaces(records),
        sheets.revisions(records, library),
        sheets.cdrls(records),
        sheets.release_values(records),
    ]
    return {
        sheet.file: [dict(zip(sheet.header, row, strict=True)) for row in sheet.rows]
        for sheet in made
    }


class Access(Protocol):
    """What the other modules read of the CMDB's tables."""

    def tables(self) -> sqlserver_tables.Listing:
        """Return the `cm` schema's tables, each with its columns and references."""
        ...

    def names(self, table: str) -> dict[int, str]:
        """Return a table's names by id."""
        ...

    def rows(self, table: str, columns: list[str]) -> list[dict[str, Any]]:
        """Return the columns asked of each of one table's rows, by column."""
        ...

    def baselines(self) -> Baselines:
        """Return the baselines, their components and documents in order, and the versions."""
        ...

    def exchange(self, workspace: Path) -> dict[str, Sheet]:
        """Return each sheet cm-kit reads of the CMDB, made from its records."""
        ...


class SqlServerAccess:
    """The reads, on one connection to the CM database."""

    def __init__(self, connection: Any) -> None:
        self.connection = connection

    def tables(self) -> sqlserver_tables.Listing:
        """Return the `cm` schema's tables, each with its columns and references."""
        return sqlserver_tables.read(self.connection, SCHEMA)

    def names(self, table: str) -> dict[int, str]:
        """Return a table's names by id."""
        return dict(sqlserver.query(self.connection, f"SELECT [id], [name] FROM {_table(table)}"))

    def rows(self, table: str, columns: list[str]) -> list[dict[str, Any]]:
        """Return the columns asked of each of one table's rows, by column.

        Outcomes: the rows; Refused for a table or column name not of the CMDB's form, or no
        column.
        """
        qualified = _table(table)
        if not columns:
            raise Refused(f"The read of the rows of {table} asks for no column")
        for column in columns:
            if not NAME.match(column):
                raise Refused(f"{column} is not the name of a CMDB column")
        listed = ", ".join(f"[{column}]" for column in columns)
        return [
            dict(zip(columns, row, strict=True))
            for row in sqlserver.query(self.connection, f"SELECT {listed} FROM {qualified}")
        ]

    def baselines(self) -> Baselines:
        """Return the baselines, their components and documents in order, and the versions."""
        query = sqlserver.query
        return Baselines(
            tuple(BaselineRow(*row) for row in query(self.connection, BASELINES)),
            tuple(Link(str(a), str(b)) for a, b in query(self.connection, COMPONENTS)),
            tuple(Link(str(a), str(b)) for a, b in query(self.connection, DOCUMENTS)),
            tuple(VersionRow(*row) for row in query(self.connection, VERSIONS)),
        )

    def exchange(self, workspace: Path) -> dict[str, Sheet]:
        """Return each sheet cm-kit reads of the CMDB, made from the CM database's records.

        The sheets are those `cm cmdb exchange write` writes (install-expected.csv,
        services.csv, interfaces.csv, document-revisions.csv, cdrls.csv, release-values.csv),
        each a list of rows by column, read straight from the database rather than from files.

        Outcomes: the sheets; settings.Refused where the workspace has no cmdb section.
        """
        found = settings.load(workspace)
        return sheets_of(self.connection, found.model_folder, found.library_folder)
