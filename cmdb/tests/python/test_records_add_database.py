"""`cmdb records add` against a real SQL Server 2022, before the cutover and after it."""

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
DATA = ROOT / "schema" / "uaf" / "data"
SERVER = os.environ.get("CMDB_TEST_SERVER")
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not SERVER, reason="CMDB_TEST_SERVER names no SQL Server"),
]
ACCOUNT = "EXAMPLE\\aiden.abernathy"
RECORDED = "2026-11-19T14:05:00+00:00"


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


def settings_text(name: str, port: str) -> str:
    return f"""
[workspace]
name = "Test"
network = "unclassified"

[database]
server = "{SERVER}"
port = {port}
name = "{name}"
user = "{os.environ["CMDB_TEST_USER"]}"
password_variable = "CMDB_TEST_PASSWORD"
rebuildable = true

[model]
folder = {toml_string(ROOT / "schema" / "uaf")}
data = "data"
"""


@pytest.fixture
def folder(tmp_path: Path) -> Iterator[Path]:
    """A workspace naming a database with the tables and the kit's records, and an account for
    one of its people."""
    name = f"cmdbkit_add_{uuid.uuid4().hex[:8]}"
    connection = admin()
    connection.cursor().execute(f"CREATE DATABASE [{name}]")
    workspace = tmp_path / "workspace"
    shutil.copytree(DATA, workspace / "data")
    accounts = workspace / "data" / "account-access.json"
    held = json.loads(accounts.read_text())
    held.append(
        {
            "Name": "aiden.abernathy on EXAMPLE",
            "accountFor": "Aiden Abernathy",
            "domain": "EXAMPLE",
            "accountName": "aiden.abernathy",
            "accountType": held[0]["accountType"],
        }
    )
    accounts.write_text(json.dumps(held, indent=2))
    (workspace / "settings.toml").write_text(settings_text(name, os.environ["CMDB_TEST_PORT"]))
    assert run(workspace, "tables", "apply") == 0
    assert run(workspace, "records", "load") == 0
    yield workspace
    cursor = connection.cursor()
    cursor.execute(f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
    cursor.execute(f"DROP DATABASE [{name}]")
    connection.close()


def database_of(folder: Path) -> str:
    text = (folder / "settings.toml").read_text()
    return "cmdbkit_add_" + text.split('name = "cmdbkit_add_')[1].split('"')[0]


def query(folder: Path, statement: str) -> list[Any]:
    connection = admin()
    cursor = connection.cursor()
    cursor.execute(f"USE [{database_of(folder)}]; {statement}")
    found = cursor.fetchall() if cursor.description else []
    connection.close()
    return list(found)


def write(
    decisions: Path, name: str, type_name: str, items: list[Any] | None = None, **attributes: Any
) -> None:
    decisions.mkdir(exist_ok=True)
    stated: dict[str, Any] = {
        "name": name,
        "type": type_name,
        "recorded": RECORDED,
        "recordedBy": ACCOUNT,
        "attributes": attributes,
    }
    if items:
        stated["items"] = items
    (decisions / f"{name}.json").write_text(json.dumps(stated, indent=2))


def one_of_each(decisions: Path) -> None:
    """Write one decision file for each type a decision file reaches."""
    branch: dict[str, Any] = {"branchAsWritten": "Planning/Planning/main"}
    write(
        decisions,
        "acceptance-planning-1",
        "Acceptance",
        acceptanceNumber="A-1",
        acceptanceClass="Minor",
        decision="Proposed",
        proposedByAsWritten=ACCOUNT,
        **branch,
    )
    write(
        decisions,
        "commit-planning-1",
        "Accepted Commit",
        commitHash="3f2a9c41d0be",
        acceptance="acceptance-planning-1",
        acceptedByAsWritten=ACCOUNT,
        **branch,
    )
    write(
        decisions,
        "declaration-planning-1",
        "Problem Declaration",
        releaseAsWritten="PLN 6.0.0",
        declaredOn="2026-11-18",
        declaredOnSource="Tagged",
    )
    write(
        decisions,
        "excerpt-planning-1",
        "Excerpt Mark",
        changeId="4512",
        markedByAsWritten=ACCOUNT,
        description="Not in this release",
    )
    write(
        decisions,
        "control-planning-1",
        "Control Change",
        controlKind="Day",
        changeDate="2026-11-01",
        decidedByAsWritten=ACCOUNT,
        **branch,
    )
    write(
        decisions,
        "closed-planning-1",
        "Release State History",
        toState="Closed",
        releaseAsWritten="PLN 6.0.0",
        changedByAsWritten=ACCOUNT,
        **branch,
    )
    write(
        decisions,
        "finding-planning-1",
        "Audit Action Item",
        releaseAsWritten="PLN 6.0.0",
        findingSubject="A design finding",
        acceptedByAsWritten=ACCOUNT,
    )
    write(
        decisions,
        "promoted-planning-1",
        "Board Decision",
        releaseAsWritten="PLN 6.0.0",
        releaseDecisionKind="Promoted",
        decision="Approved",
        decidedByAsWritten=ACCOUNT,
    )
    write(
        decisions,
        "transfer-settings-1",
        "Transfer",
        reference="T-1",
        transferState="Received",
        receivedByAsWritten=ACCOUNT,
        items=[
            {
                "path": "baseline.zip",
                "size": 2048,
                "sourceHash": "ab",
                "destinationHash": "ab",
                "result": "intact",
            }
        ],
    )


def count(folder: Path, table: str) -> int:
    return int(query(folder, f"SELECT COUNT(*) FROM cm.{table}")[0][0])


def test_before_the_cutover_the_add_writes_the_data_files_and_the_load_brings_them_in(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    decisions = tmp_path / "cm-decisions"
    one_of_each(decisions)
    assert run(folder, "records", "add", "--from", str(decisions)) == 0
    held = json.loads((folder / "data" / "acceptance.json").read_text())
    assert [(r["Name"], r["proposedBy"], r["branch"]) for r in held] == [
        ("acceptance-planning-1", "Aiden Abernathy", "Planning/Planning main")
    ]
    assert count(folder, "acceptance") == 0
    assert run(folder, "records", "load") == 0
    assert count(folder, "acceptance") == 1
    assert count(folder, "transfer_verification") == 1
    capsys.readouterr()
    assert run(folder, "records", "add", "--from", str(decisions)) == 0
    assert "added 0, unchanged 9" in capsys.readouterr().out


def test_after_the_cutover_the_add_inserts_rows_changes_none_and_a_second_run_writes_nothing(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "cutover", "record", "--by", "Jo", "--confirm", database_of(folder)) == 0
    before = tmp_path / "before"
    assert run(folder, "sets", "export", "--out", str(before)) == 0
    decisions = tmp_path / "cm-decisions"
    one_of_each(decisions)
    capsys.readouterr()
    assert run(folder, "records", "add", "--from", str(decisions)) == 0
    assert "added 9, unchanged 0" in capsys.readouterr().out
    for table in (
        "acceptance",
        "accepted_commit",
        "problem_declaration",
        "excerpt_mark",
        "transfer_item",
        "transfer_verification",
    ):
        assert count(folder, table) == 1, table
    after = tmp_path / "after"
    assert run(folder, "sets", "export", "--out", str(after)) == 0
    for path in before.glob("*.json"):
        if path.name == "manifest.json":
            continue
        earlier = json.loads(path.read_text())
        now = {r["Name"]: r for r in json.loads((after / path.name).read_text())}
        assert [r for r in earlier if now.get(r["Name"]) != r] == [], path.name
    stamped = query(
        folder, "SELECT value FROM sys.extended_properties WHERE name = 'cm_last_write'"
    )
    capsys.readouterr()
    assert run(folder, "records", "add", "--from", str(decisions)) == 0
    assert "added 0, unchanged 9" in capsys.readouterr().out
    assert (
        query(folder, "SELECT value FROM sys.extended_properties WHERE name = 'cm_last_write'")
        == stamped
    )


def test_after_the_add_an_amend_from_a_working_set_taken_before_it_refuses(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "cutover", "record", "--by", "Jo", "--confirm", database_of(folder)) == 0
    older = tmp_path / "older"
    assert run(folder, "sets", "export", "--out", str(older)) == 0
    decisions = tmp_path / "cm-decisions"
    write(
        decisions, "excerpt-planning-1", "Excerpt Mark", changeId="4512", markedByAsWritten=ACCOUNT
    )
    assert run(folder, "records", "add", "--from", str(decisions)) == 0
    capsys.readouterr()
    words = ["sets", "amend", "--from", str(older), "--no-backup-check", "--dry-run"]
    assert run(folder, *words) == 2
    assert "was written after it" in capsys.readouterr().err


def test_a_dry_run_after_the_cutover_shows_the_additions_and_makes_none(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "cutover", "record", "--by", "Jo", "--confirm", database_of(folder)) == 0
    decisions = tmp_path / "cm-decisions"
    one_of_each(decisions)
    capsys.readouterr()
    assert run(folder, "records", "add", "--from", str(decisions), "--dry-run") == 0
    out = capsys.readouterr().out
    assert out.startswith("Would add:") and "acceptance-planning-1" in out
    assert count(folder, "acceptance") == 0


def test_an_account_no_access_record_names_goes_in_as_text_and_exits_1(
    folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "cutover", "record", "--by", "Jo", "--confirm", database_of(folder)) == 0
    decisions = tmp_path / "cm-decisions"
    write(
        decisions,
        "excerpt-planning-1",
        "Excerpt Mark",
        changeId="4512",
        markedByAsWritten="EXAMPLE\\nobody",
    )
    assert run(folder, "records", "add", "--from", str(decisions)) == 1
    assert "EXAMPLE\\nobody" in capsys.readouterr().out
    assert query(folder, "SELECT marked_by_as_written, marked_by_id FROM cm.excerpt_mark") == [
        ("EXAMPLE\\nobody", None)
    ]


def test_the_database_unreached_the_add_exits_2_and_writes_nothing(
    folder: Path, tmp_path: Path
) -> None:
    (folder / "settings.toml").write_text(settings_text(database_of(folder), "1"))
    decisions = tmp_path / "cm-decisions"
    one_of_each(decisions)
    before = (folder / "data" / "acceptance.json").read_text()
    assert run(folder, "records", "add", "--from", str(decisions)) == 2
    assert (folder / "data" / "acceptance.json").read_text() == before
