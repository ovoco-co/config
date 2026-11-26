"""The Round Trip commands against a real SQL Server 2022."""

import json
import os
import shutil
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from backups import remove_backups
from toml_text import toml_string

from cmdbkit import cli

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "schema" / "uaf" / "data"
SERVER = os.environ.get("CMDB_TEST_SERVER")
# the test area's backup folder, where SQL Server writes a test database's backups
BACKUPS = Path(os.environ.get("CMDB_TEST_BACKUPS", ""))
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not SERVER, reason="CMDB_TEST_SERVER names no SQL Server"),
]
ROWS = (
    "SELECT COALESCE(SUM(p.rows), 0) FROM sys.partitions p JOIN sys.tables t "
    "ON t.object_id = p.object_id WHERE SCHEMA_NAME(t.schema_id) = 'cm' "
    "AND p.index_id IN (0, 1) AND t.name NOT LIKE '%[_][_]%'"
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


def run(folder: Path, *words: str) -> int:
    return cli.main(["--workspace", str(folder), *words])


@pytest.fixture
def folder(tmp_path: Path) -> Iterator[Path]:
    """A workspace, rebuildable, naming a database with the tables and the records loaded."""
    name = f"cmdbkit_sets_{uuid.uuid4().hex[:8]}"
    connection = admin()
    connection.cursor().execute(f"CREATE DATABASE [{name}]")
    shutil.copytree(DATA, tmp_path / "data")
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
rebuildable = true
backup_folder = {toml_string(BACKUPS)}

[model]
folder = {toml_string(ROOT / "schema" / "uaf")}
data = "data"
""")
    assert run(tmp_path, "tables", "apply") == 0
    assert run(tmp_path, "records", "load") == 0
    yield tmp_path
    cursor = connection.cursor()
    cursor.execute(f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
    cursor.execute(f"DROP DATABASE [{name}]")
    connection.close()
    remove_backups(BACKUPS, name)


def database_of(folder: Path) -> str:
    return (
        "cmdbkit_sets_"
        + (folder / "settings.toml").read_text().split('name = "cmdbkit_sets_')[1].split('"')[0]
    )


def query(folder: Path, statement: str) -> list[Any]:
    connection = admin()
    cursor = connection.cursor()
    cursor.execute(f"USE [{database_of(folder)}]; {statement}")
    found = cursor.fetchall() if cursor.description else []
    connection.close()
    return list(found)


def normal(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: v for k, v in r.items() if v is not None and v != []} for r in records]


def unnamed_origin() -> str:
    """A component origin no other record names, so a working set can drop it."""
    names = [r["Name"] for r in json.loads((DATA / "component-origin.json").read_text())]
    text = "".join(p.read_text() for p in DATA.glob("*.json") if p.name != "component-origin.json")
    return next(n for n in names if f'"{n}"' not in text)


def test_an_export_reads_back_equal_to_the_data_files(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "set"
    assert run(folder, "sets", "export", "--out", str(out)) == 0
    for path in DATA.glob("*.json"):
        stated = normal(json.loads(path.read_text()))
        if stated:
            assert json.loads((out / path.name).read_text()) == stated
        else:
            assert not (out / path.name).exists()
    found = json.loads((out / "manifest.json").read_text())
    assert found["database"] == database_of(folder)
    assert sum(found["counts"].values()) == 3188


def test_an_amend_from_an_unchanged_working_set_changes_no_row(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "set"
    assert run(folder, "sets", "export", "--out", str(out)) == 0
    capsys.readouterr()
    assert run(folder, "sets", "amend", "--from", str(out)) == 0
    assert capsys.readouterr().out.strip().endswith(": no change")


def test_an_amend_makes_a_change_an_addition_and_a_removal_alone(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "set"
    assert run(folder, "sets", "export", "--out", str(out)) == 0
    path = out / "component-origin.json"
    gone = unnamed_origin()
    records = [r for r in json.loads(path.read_text()) if r["Name"] != gone]
    records[0]["description"] = "Changed in the working set"
    records.append({"Name": "Salvaged", "description": "Recovered from a retired system"})
    path.write_text(json.dumps(records))
    capsys.readouterr()
    assert run(folder, "sets", "amend", "--from", str(out), "--no-backup-check") == 0
    assert f"component_origin {gone}: removed" in capsys.readouterr().out
    names = {r[0] for r in query(folder, "SELECT name FROM cm.component_origin")}
    assert "Salvaged" in names and gone not in names
    moved = query(folder, "SELECT name FROM cm.component_origin WHERE updated_at > created_at")
    assert moved == [(records[0]["Name"],)]


def test_an_amend_with_no_backup_since_the_last_write_refuses_and_runs_after_one(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "set"
    assert run(folder, "sets", "export", "--out", str(out)) == 0
    path = out / "component-origin.json"
    records = json.loads(path.read_text())
    records[0]["description"] = "Changed"
    path.write_text(json.dumps(records))
    capsys.readouterr()
    assert run(folder, "sets", "amend", "--from", str(out)) == 2
    assert "back up the database first" in capsys.readouterr().err
    assert run(folder, "backup") == 0
    assert "verified" in capsys.readouterr().out
    assert run(folder, "sets", "amend", "--from", str(out)) == 0


def test_the_cutover_is_recorded_read_and_cleared_and_guards_the_loads(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    database = database_of(folder)
    assert run(folder, "cutover", "record", "--by", "Jo", "--confirm", database) == 0
    capsys.readouterr()
    assert run(folder, "cutover") == 0
    assert "recorded by Jo" in capsys.readouterr().out
    assert run(folder, "cutover", "record", "--by", "Jo", "--confirm", database) == 2
    assert run(folder, "records", "load") == 2
    assert run(folder, "sets", "amend", "--no-backup-check") == 2
    assert "passed cutover" in capsys.readouterr().err
    out = tmp_path / "set"
    assert run(folder, "sets", "export", "--out", str(out)) == 0
    assert run(folder, "sets", "amend", "--from", str(out), "--no-backup-check") == 0
    assert run(folder, "cutover", "clear", "--confirm", database) == 0
    capsys.readouterr()
    assert run(folder, "cutover") == 0
    assert "no cutover" in capsys.readouterr().out


def test_the_cutover_shows_its_note(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    database = database_of(folder)
    words = ["cutover", "record", "--by", "Jo", "--note", "At the board", "--confirm", database]
    assert run(folder, *words) == 0
    assert capsys.readouterr().out.strip().endswith("recorded by Jo: At the board")


def test_a_load_past_the_cutover_names_the_amend_with_its_folder(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "cutover", "record", "--by", "Jo", "--confirm", database_of(folder)) == 0
    capsys.readouterr()
    assert run(folder, "records", "load") == 2
    assert (
        capsys.readouterr()
        .err.strip()
        .endswith("Amend from a working set with cmdb sets amend --from <working-set-folder>")
    )


def test_a_working_set_taken_earlier_on_the_cutover_day_is_refused(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "set"
    assert run(folder, "sets", "export", "--out", str(out)) == 0
    assert run(folder, "cutover", "record", "--by", "Jo", "--confirm", database_of(folder)) == 0
    capsys.readouterr()
    assert run(folder, "sets", "amend", "--from", str(out), "--no-backup-check") == 2
    assert "before the cutover" in capsys.readouterr().err


def test_past_cutover_an_amend_that_only_removes_makes_an_older_working_set_stale(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    query(folder, "INSERT INTO cm.component_origin (name) VALUES (N'By Hand')")
    assert run(folder, "cutover", "record", "--by", "Jo", "--confirm", database_of(folder)) == 0
    older, newer = tmp_path / "older", tmp_path / "newer"
    assert run(folder, "sets", "export", "--out", str(older)) == 0
    assert run(folder, "sets", "export", "--out", str(newer)) == 0
    origins = newer / "component-origin.json"
    kept = [r for r in json.loads(origins.read_text()) if r["Name"] != "By Hand"]
    origins.write_text(json.dumps(kept))
    assert run(folder, "sets", "amend", "--from", str(newer), "--no-backup-check") == 0
    capsys.readouterr()
    words = ["sets", "amend", "--from", str(older), "--no-backup-check", "--dry-run"]
    assert run(folder, *words) == 2
    assert "was written after it" in capsys.readouterr().err


def test_the_reconcile_agrees_after_an_amend_and_names_a_type_with_a_row_added_by_hand(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "set"
    assert run(folder, "sets", "export", "--out", str(out)) == 0
    assert run(folder, "sets", "reconcile", "--from", str(out)) == 0
    query(folder, "INSERT INTO cm.component_origin (name) VALUES (N'By Hand')")
    capsys.readouterr()
    assert run(folder, "sets", "reconcile", "--from", str(out)) == 1
    assert "Component Origin: 5 in the working set, 6 in" in capsys.readouterr().out


def test_the_rebuild_backs_up_verifies_and_builds_again_and_refuses_past_cutover(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    database = database_of(folder)
    query(folder, "INSERT INTO cm.component_origin (name) VALUES (N'By Hand')")
    capsys.readouterr()
    assert run(folder, "rebuild", "--confirm", database) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith(f"{database}: backed up to ") and lines[0].endswith(", verified")
    assert sum("backed up to" in line for line in lines) == 1
    assert lines[1].startswith(f"{database}: dropped with ")
    assert query(folder, ROWS)[0][0] == 3188
    assert run(folder, "cutover", "record", "--by", "Jo", "--confirm", database) == 0
    capsys.readouterr()
    assert run(folder, "rebuild", "--confirm", database) == 2
    assert "passed cutover" in capsys.readouterr().err


def test_the_round_trip_runs_each_step_and_leaves_the_database_unchanged(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        run(folder, "sets", "round-trip", "--out", str(tmp_path / "set"), "--no-backup-check") == 0
    )
    out = capsys.readouterr().out
    for step in ("Export", "Check", "Amend", "Reconcile"):
        assert step in out
    assert ": no change" in out and "types agree" in out


SEVERAL = {
    "Copy": {
        "of": {"type": 1, "referenceType": ["Status", "Site"], "description": "What it copies"},
        "places": {"type": 1, "referenceType": ["Status", "Site"], "max": -1},
    },
    "Status": {},
    "Site": {},
}


def test_a_reference_to_several_types_and_a_typed_value_load_and_export_with_no_loss(
    tmp_path: Path,
) -> None:
    name = f"cmdbkit_sets_{uuid.uuid4().hex[:8]}"
    connection = admin()
    connection.cursor().execute(f"CREATE DATABASE [{name}]")
    model = tmp_path / "model"
    (model / "data").mkdir(parents=True)
    (model / "schema-structure.json").write_text(
        json.dumps([{"name": n, "description": f"{n} records"} for n in SEVERAL])
    )
    (model / "schema-attributes.json").write_text(json.dumps(SEVERAL))
    records = {
        "status": [{"Name": "Shared"}],
        "site": [{"Name": "Shared"}, {"Name": "Site A"}],
        "copy": [
            {"Name": "C1", "of": "Site A", "places": ["Site: Shared", "Status: Shared"]},
            {"Name": "C2", "of": "Status: Shared"},
        ],
    }
    for file, rows in records.items():
        (model / "data" / f"{file}.json").write_text(json.dumps(rows))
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
folder = "model"
""")
    try:
        assert run(tmp_path, "records", "check") == 0
        assert run(tmp_path, "tables", "apply") == 0
        assert run(tmp_path, "records", "load") == 0
        out = tmp_path / "set"
        assert run(tmp_path, "sets", "export", "--out", str(out)) == 0
        assert json.loads((out / "copy.json").read_text()) == records["copy"]
    finally:
        cursor = connection.cursor()
        cursor.execute(f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
        cursor.execute(f"DROP DATABASE [{name}]")
        connection.close()
