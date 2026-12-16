"""The CMDB's sheets, read straight from the CM database: the port and its adapters.

cm-kit once loaded six sheets the CMDB wrote (`cm cmdb exchange write`) into `record.db`:
expected installs, services, interfaces, document revisions, contract deliverables and release
values. They were copies of records the CMDB keeps, so they could disagree with it. Now each
module asks the CMDB for the sheet, which the CMDB makes from its records in the CM database
when asked. The rows are as the sheet files had them: a dict by column header.
"""

from pathlib import Path
from typing import Any, Protocol

from cmdbkit import access
from cmdbkit import settings as cmdb_settings

from cmkit.errors import Failure

INSTALLS = "install-expected.csv"
SERVICES = "services.csv"
INTERFACES = "interfaces.csv"
REVISIONS = "document-revisions.csv"
CDRLS = "cdrls.csv"
RELEASE_VALUES = "release-values.csv"

Rows = list[dict[str, str]]


class Cmdb(Protocol):
    """The CMDB's sheets cm-kit reads."""

    def sheet(self, name: str) -> Rows:
        """Return the sheet's rows, by column header."""
        ...


class SqlServerCmdb:
    """The sheets made from the CMDB's records in the CM database, read once per command."""

    def __init__(self, connection: Any, workspace: Path) -> None:
        """Keep the connection and the workspace whose cmdb section names the CMDB's model."""
        self._connection = connection
        self._workspace = workspace
        self._sheets: dict[str, Rows] | None = None

    def sheet(self, name: str) -> Rows:
        """Return the sheet's rows, reading every sheet from the CMDB the first time."""
        if self._sheets is None:
            try:
                self._sheets = access.SqlServerAccess(self._connection).exchange(self._workspace)
            except cmdb_settings.Refused as error:
                raise Failure(str(error)) from error
        return list(self._sheets.get(name, []))


class NoCmdb:
    """A build's CMDB: no sheet, since a build reads the CM database not at all."""

    def sheet(self, name: str) -> Rows:
        """Return no rows."""
        return []
