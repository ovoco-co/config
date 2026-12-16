"""The warehouse reads the CMDB's tables through its access protocol: a fake stands in for SQL."""

from pathlib import Path
from typing import Any

from cmdbkit import access

from cmkit.warehouse import plan
from cmkit.warehouse.run import records_from


class MemoryAccess:
    """The CMDB's access, from tables a test states, recording each table read."""

    def __init__(self, tables: dict[str, list[dict[str, Any]]]) -> None:
        self.stated = tables
        self.read: list[str] = []

    def tables(self) -> Any:
        raise NotImplementedError

    def baselines(self) -> access.Baselines:
        raise NotImplementedError

    def exchange(self, workspace: Path) -> dict[str, access.Sheet]:
        raise NotImplementedError

    def names(self, table: str) -> dict[int, str]:
        self.read.append(f"names {table}")
        return {row["id"]: row["name"] for row in self.stated[table]}

    def rows(self, table: str, columns: list[str]) -> list[dict[str, Any]]:
        self.read.append(f"rows {table}")
        return [{c: row.get(c) for c in columns} for row in self.stated[table]]


def test_a_dimension_s_records_name_what_their_references_point_at() -> None:
    fake = MemoryAccess(
        {
            "system": [{"id": 1, "name": "Billing"}],
            "version": [
                {"id": 7, "name": "Billing 2.1", "version_number": "2.1", "of_system_id": 1}
            ],
        }
    )
    dimension = plan.Dimension(
        "dim_version",
        "version",
        (
            plan.Attribute("version_number", "plain", "version_number"),
            plan.Attribute("of", "reference", "of", (("of_system_id", "system"),)),
        ),
    )
    found = records_from(fake, plan.Plan(dimensions=[dimension]))
    assert found == {
        "dim_version": [{"Name": "Billing 2.1", "version_number": "2.1", "of": "Billing"}]
    }
    assert fake.read == ["names system", "rows version"]


def test_the_sql_server_access_meets_the_protocol() -> None:
    reads: access.Access = access.SqlServerAccess(connection=None)
    assert callable(reads.baselines)
