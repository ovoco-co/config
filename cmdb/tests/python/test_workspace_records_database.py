"""A workspace's records, from a started folder through a workbook into SQL Server 2022."""

import os
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from cmdbkit import cli
from cmdbkit.workbooks import xlsx

ROOT = Path(__file__).resolve().parents[2]
SERVER = os.environ.get("CMDB_TEST_SERVER")
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not SERVER, reason="CMDB_TEST_SERVER names no SQL Server"),
]


def admin() -> Any:
    import pytds

    return pytds.connect(
        dsn=SERVER,
        port=int(os.environ["CMDB_TEST_PORT"]),
        user=os.environ["CMDB_TEST_USER"],
        password=os.environ["CMDB_TEST_PASSWORD"],
        autocommit=True,
    )


@pytest.fixture
def started(tmp_path: Path) -> Iterator[tuple[Path, str]]:
    """A workspace started from the kit's model, naming a new database."""
    name = f"cmdbkit_workspace_{uuid.uuid4().hex[:8]}"
    connection = admin()
    connection.cursor().execute(f"CREATE DATABASE [{name}]")
    folder = tmp_path / "workspace"
    arguments = ["start", str(folder), "--model", str(ROOT / "schema" / "uaf")]
    arguments += ["--name", "Test", "--network", "unclassified"]
    assert cli.main([*arguments, "--server", str(SERVER), "--database", name]) == 0
    text = (
        (folder / "settings.toml")
        .read_text()
        .replace(
            f'name = "{name}"\n',
            f'name = "{name}"\nuser = "{os.environ["CMDB_TEST_USER"]}"\n'
            f'password_variable = "CMDB_TEST_PASSWORD"\nport = {os.environ["CMDB_TEST_PORT"]}\n',
        )
    )
    (folder / "settings.toml").write_text(text)
    yield folder, name
    connection.cursor().execute(
        f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{name}]"
    )
    connection.close()


def count(name: str, table: str) -> int:
    cursor = admin().cursor()
    cursor.execute(f"SELECT COUNT(*) FROM [{name}].[cm].[{table}]")
    return int(cursor.fetchone()[0])


def test_a_started_folder_filled_through_a_workbook_loads_the_workspace_s_records_alone(
    started: tuple[Path, str], tmp_path: Path
) -> None:
    folder, name = started
    workspace = ["--workspace", str(folder)]
    book = tmp_path / "records.xlsx"
    types = ["Actual Organization", "System"]
    assert cli.main([*workspace, "workbooks", "write", "--types", *types, "--out", str(book)]) == 0
    rows = {
        "Actual Organization": [
            {"Name": "Example Solutions", "Source": "Orgs.xlsx, row 2"},
            {"Name": "Planning Team", "organizationType": "Team", "parent": "Example Solutions"},
        ],
        "System": [
            {"Name": "Kestrel", "developedBy": "Example Solutions"},
            {"Name": "Osprey", "developedBy": "Example Solutions"},
        ],
    }
    sheets = xlsx.read(book)
    for sheet in sheets:
        for values in rows.get(sheet.name, []):
            sheet.rows.append([values.get(str(head)) for head in sheet.rows[0]])
    xlsx.write(book, sheets)
    assert cli.main([*workspace, "workbooks", "read", str(book)]) == 0
    assert cli.main([*workspace, "tables", "apply"]) == 0
    assert cli.main([*workspace, "records", "load"]) == 0
    assert (count(name, "actual_organization"), count(name, "system")) == (2, 2)
    assert count(name, "information") == 0 and count(name, "version_status") > 0
