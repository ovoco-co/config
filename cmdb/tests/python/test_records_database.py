"""The Records commands against a real SQL Server 2022."""

import json
import os
import shutil
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from toml_text import toml_string

from cmdbkit import cli

ROOT = Path(__file__).resolve().parents[2]
SERVER = os.environ.get("CMDB_TEST_SERVER")
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not SERVER, reason="CMDB_TEST_SERVER names no SQL Server"),
]
ROWS = (
    "SELECT COALESCE(SUM(p.rows), 0) FROM sys.partitions p JOIN sys.tables t "
    "ON t.object_id = p.object_id WHERE SCHEMA_NAME(t.schema_id) = 'cm' "
    "AND p.index_id IN (0, 1) AND t.name {} LIKE '%[_][_]%'"
)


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
def folder(tmp_path: Path) -> Iterator[Path]:
    """A workspace with a copy of the data, naming a database with the tables applied."""
    name = f"cmdbkit_records_{uuid.uuid4().hex[:8]}"
    connection = admin()
    connection.cursor().execute(f"CREATE DATABASE [{name}]")
    shutil.copytree(ROOT / "schema" / "uaf" / "data", tmp_path / "data")
    (tmp_path / "settings.toml").write_text(f"""
[workspace]
name = "Test"
network = "unclassified"

[database]
server = "{SERVER}"
port = {os.environ["CMDB_TEST_PORT"]}
name = "{name}"
user = "{os.environ["CMDB_TEST_USER"]}"
password_variable = "CMDB_TEST_PASSWORD"

[model]
folder = {toml_string(ROOT / "schema" / "uaf")}
data = "data"
""")
    assert run(tmp_path, "tables", "apply") == 0
    yield tmp_path
    cursor = connection.cursor()
    cursor.execute(f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
    cursor.execute(f"DROP DATABASE [{name}]")
    connection.close()


def run(folder: Path, *words: str) -> int:
    return cli.main(["--workspace", str(folder), *words])


def query(folder: Path, statement: str) -> list[Any]:
    name = (folder / "settings.toml").read_text().split('name = "cmdbkit_records_')[1].split('"')[0]
    connection = admin()
    cursor = connection.cursor()
    cursor.execute(f"USE [cmdbkit_records_{name}]; {statement}")
    found = cursor.fetchall() if cursor.description else []
    connection.close()
    return list(found)


def links_in_files() -> int:
    total = 0
    for path in (ROOT / "schema" / "uaf" / "data").glob("*.json"):
        total += sum(
            len(v) for r in json.loads(path.read_text()) for v in r.values() if isinstance(v, list)
        )
    return total


def test_the_records_load_and_every_reference_is_the_id_of_its_record(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "records", "load") == 0
    assert query(folder, ROWS.format("NOT"))[0][0] == 3188
    assert query(folder, ROWS.format(""))[0][0] == links_in_files()
    found = query(
        folder,
        "SELECT s.name FROM cm.version v JOIN cm.software s "
        "ON s.id = v.of_software_id WHERE v.name = "
        "N'Workflow Control 6.0.0 build 1305'",
    )
    assert found == [("Workflow Control",)]


def test_a_second_load_changes_no_row(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(folder, "records", "load") == 0
    capsys.readouterr()
    assert run(folder, "records", "load") == 0
    assert capsys.readouterr().out.strip().endswith(": no change")


def test_a_dry_run_prints_the_changes_and_leaves_the_database_unchanged(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "records", "load", "--dry-run") == 0
    out = capsys.readouterr().out
    assert "Would change" in out and "version: added" in out
    assert query(folder, ROWS.format("NOT"))[0][0] == 0


def test_a_changed_record_changes_its_row_alone_and_moves_its_updated_at(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "records", "load") == 0
    # the first load sets a reference to a row added after it with an update, so a row's
    # updated_at can pass its created_at before any change; compare across the second load
    stamps = "SELECT name, updated_at FROM cm.version"
    before = dict(query(folder, stamps))
    path = folder / "data" / "version.json"
    records = json.loads(path.read_text())
    records[0]["description"] = "Rebuilt"
    path.write_text(json.dumps(records))
    capsys.readouterr()
    assert run(folder, "records", "load") == 0
    assert "version: added 0, changed 1, links 0" in capsys.readouterr().out
    after = dict(query(folder, stamps))
    assert [n for n in after if after[n] != before[n]] == [records[0]["Name"]]
    assert after[records[0]["Name"]] > before[records[0]["Name"]]


def test_a_refused_statement_leaves_no_row_of_the_load(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    query(folder, "ALTER TABLE cm.actual_resource_role ADD CONSTRAINT ck_refuse CHECK (1 = 0)")
    assert run(folder, "records", "load") == 2
    assert "actual_resource_role" in capsys.readouterr().err
    assert query(folder, ROWS.format("NOT"))[0][0] == 0


def test_a_database_that_lacks_a_table_refuses_the_load(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    query(folder, "DROP TABLE cm.software__depends_on")
    assert run(folder, "records", "load") == 2
    assert "run cmdb tables check" in capsys.readouterr().err


def test_a_changed_list_of_references_moves_its_record_s_updated_at(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "records", "load") == 0
    path = folder / "data" / "version.json"
    records = json.loads(path.read_text())
    listed = next(r for r in records if any(isinstance(v, list) and len(v) > 1 for v in r.values()))
    attribute = next(k for k, v in listed.items() if isinstance(v, list) and len(v) > 1)
    listed[attribute] = list(reversed(listed[attribute]))
    path.write_text(json.dumps(records))
    capsys.readouterr()
    assert run(folder, "records", "load") == 0
    assert "version: added 0, changed 0, links 1" in capsys.readouterr().out
    moved = query(folder, "SELECT name FROM cm.version WHERE updated_at > created_at")
    assert moved == [(listed["Name"],)]


def test_a_load_into_a_new_database_stamps_each_row_written_and_changed_at_once(
    folder: Path,
) -> None:
    assert run(folder, "records", "load") == 0
    tables = query(
        folder,
        "SELECT t.name FROM sys.tables t JOIN sys.columns c ON c.object_id = t.object_id "
        "WHERE SCHEMA_NAME(t.schema_id) = 'cm' AND c.name = 'updated_at'",
    )
    differ = [
        (table, count)
        for (table,) in tables
        for (count,) in query(
            folder, f"SELECT COUNT(*) FROM cm.[{table}] WHERE updated_at <> created_at"
        )
        if count
    ]
    assert differ == []
