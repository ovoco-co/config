"""An in-memory Cmdb: the sheets a test gives it, by name."""

from cmkit.database.cmdb import Rows


class FakeCmdb:
    """Sheets kept by name; a sheet not given has no rows."""

    def __init__(self) -> None:
        self.sheets: dict[str, Rows] = {}

    def sheet(self, name: str) -> Rows:
        return [dict(row) for row in self.sheets.get(name, [])]
