"""The walk's database steps against a real SQL Server 2022."""

import os
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmdbkit import cli, start

ROOT = Path(__file__).resolve().parents[2]
SERVER = os.environ.get("CMDB_TEST_SERVER")
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not SERVER, reason="CMDB_TEST_SERVER names no SQL Server"),
]


def admin() -> object:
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
    """A workspace walked to its database steps, naming an empty database."""
    name = f"cmdbkit_walk_{uuid.uuid4().hex[:8]}"
    connection = admin()
    connection.cursor().execute(f"CREATE DATABASE [{name}]")  # type: ignore[attr-defined]
    made = tmp_path / "workspace"
    start.start(
        ROOT / "schema" / "uaf",
        made,
        "Test",
        "unclassified",
        str(SERVER),
        name,
        int(os.environ["CMDB_TEST_PORT"]),
        os.environ["CMDB_TEST_USER"],
    )
    for path, text in (
        ("trial/files/systems.csv", "site\n"),
        ("trial/types.md", "x"),
        ("trial/data/actual-location.json", "[]"),
        ("trial/findings.md", "x"),
        ("model/data/actual-organization.json", '[{"Name": "Example Solutions"}]'),
        ("output/manual/Manual.md", "x"),
    ):
        (made / path).parent.mkdir(parents=True, exist_ok=True)
        (made / path).write_text(text)
    monkeypatch.setenv("CMDB_PASSWORD", os.environ["CMDB_TEST_PASSWORD"])
    yield made
    cursor = connection.cursor()  # type: ignore[attr-defined]
    cursor.execute(f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
    cursor.execute(f"DROP DATABASE [{name}]")
    connection.close()  # type: ignore[attr-defined]


def resume(folder: Path, *words: str) -> int:
    return cli.main(["--workspace", str(folder), "resume", *words])


def test_resume_walks_the_database_steps_and_runs_each_until_every_step_is_done(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    capsys.readouterr()
    assert resume(folder) == 1
    out = capsys.readouterr().out.splitlines()
    assert out[-2].startswith(
        "Next: cm-kit's manual, CM Database, under CM Tables: cmdb tables check finds"
    )
    assert resume(folder, "--run") == 0
    assert "Running: cmdb tables apply" in capsys.readouterr().out
    assert resume(folder) == 1
    out = capsys.readouterr().out.splitlines()
    assert out[-3].startswith(
        "Done: cm-kit's manual, CM Database, CM Tables: cmdb tables check reads"
    )
    assert out[-2].startswith(
        "Next: Records, Load, under Records Load: cmdb records load --dry-run"
    )
    assert resume(folder, "--run") == 0
    capsys.readouterr()
    assert resume(folder) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[-2].endswith(": no change") and out[-1] == "Every step is done"
    assert resume(folder, "--run") == 0


def test_a_database_past_its_cutover_counts_the_load_as_done(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["--workspace", str(folder), "tables", "apply"]) == 0
    database = (folder / "settings.toml").read_text().split('name = "cmdbkit_walk_')[1]
    database = "cmdbkit_walk_" + database.split('"')[0]
    arguments = ["cutover", "record", "--by", "CM Lead", "--confirm", database]
    assert cli.main(["--workspace", str(folder), *arguments]) == 0
    capsys.readouterr()
    assert resume(folder) == 0
    assert "passed" in capsys.readouterr().out.splitlines()[-2]
