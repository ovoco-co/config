"""The Tables commands against a real SQL Server 2022."""

import os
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
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """A workspace naming an empty database, removed after the test."""
    name = f"cmdbkit_tables_{uuid.uuid4().hex[:8]}"
    connection = admin()
    connection.cursor().execute(f"CREATE DATABASE [{name}]")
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
""")
    yield tmp_path
    cursor = connection.cursor()
    cursor.execute(f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
    cursor.execute(f"DROP DATABASE [{name}]")
    connection.close()


def run(folder: Path, *words: str) -> int:
    return cli.main(["--workspace", str(folder), *words])


def database_of(folder: Path) -> str:
    text = (folder / "settings.toml").read_text()
    return text.split('name = "cmdbkit_tables_')[1].split('"')[0]


def execute(folder: Path, statement: str) -> None:
    connection = admin()
    connection.cursor().execute(f"USE [cmdbkit_tables_{database_of(folder)}]; {statement}")
    connection.close()


def test_an_empty_database_takes_the_apply_and_the_check_then_exits_0(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "tables", "apply") == 0
    capsys.readouterr()
    assert run(folder, "tables", "check") == 0
    assert capsys.readouterr().out.strip().endswith(": ready")


def test_a_second_apply_runs_no_statement(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(folder, "tables", "apply") == 0
    capsys.readouterr()
    assert run(folder, "tables", "apply") == 0
    assert "ran 0 statements" in capsys.readouterr().out


def test_a_dry_run_leaves_the_database_unchanged(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "tables", "apply", "--dry-run") == 0
    assert "CREATE TABLE [cm].[software]" in capsys.readouterr().out
    assert run(folder, "tables", "check") == 1


def test_a_dropped_table_makes_the_check_exit_1_naming_it(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "tables", "apply") == 0
    execute(folder, "DROP TABLE [cm].[software__depends_on]")
    capsys.readouterr()
    assert run(folder, "tables", "check") == 1
    assert "software__depends_on" in capsys.readouterr().out


def test_a_changed_description_is_rewritten_by_the_apply(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(folder, "tables", "apply") == 0
    execute(
        folder,
        "EXEC sp_updateextendedproperty @name = N'MS_Description', "
        "@value = N'Old words', @level0type = N'SCHEMA', @level0name = N'cm', "
        "@level1type = N'TABLE', @level1name = N'software'",
    )
    capsys.readouterr()
    assert run(folder, "tables", "check") == 1
    assert run(folder, "tables", "apply") == 0
    assert "ran 1 statements" in capsys.readouterr().out
