"""Audits a release's database design from a Git clone and two SQL Server readings it makes."""

import json
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit import cli
from cmkit.release import design
from tests.integration.test_warehouse import admin, create, drop, section
from tests.unit.status_store import FR, WORKSPACE, loaded

pytestmark = pytest.mark.integration

EARLIER = "Release-1.0.0-ER-B1"
NAME = ["-c", "user.name=Mara Vey", "-c", "user.email=mara@example.com"]


def git(folder: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(folder), *args], check=True, capture_output=True, text=True
    )
    return done.stdout.strip()


def committed(folder: Path, files: dict[str, str]) -> str:
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text)
    git(folder, "add", "-A")
    git(folder, *NAME, "commit", "-qm", "scripts")
    return git(folder, "rev-parse", "HEAD")


@pytest.fixture
def databases() -> Iterator[tuple[str, str]]:
    before, after = create("cmkit_before"), create("cmkit_after")
    try:
        with admin(before) as connection:
            connection.cursor().execute("CREATE TABLE dbo.Orders (Id int NOT NULL)")
        with admin(after) as connection:
            cursor = connection.cursor()
            cursor.execute("CREATE TABLE dbo.Orders (Id int NOT NULL, Region varchar(8) NULL)")
            cursor.execute("CREATE TABLE dbo.Log (At datetime2(7) NOT NULL)")
        yield before, after
    finally:
        drop(before)
        drop(after)


def settings_text(delivered: str) -> str:
    found = section()
    variable = found.get("password_variable", "CM_WAREHOUSE_PASSWORD")
    return WORKSPACE.replace(
        'integration_branch = "DevMaster"\n', 'integration_branch = "DevMaster"\nclone = "clone"\n'
    ) + "\n".join(
        [
            "[designs.Planner]",
            f'server = "{found["server"]}"',
            f"port = {int(found.get('port', 1433))}",
            f'user = "{found["user"]}"',
            f'password_variable = "{variable}"',
            'designed = "unused"',
            f'delivered = "{delivered}"',
            'folders = ["db"]',
            "",
        ]
    )


def test_an_audit_credits_the_scripted_column_and_names_the_table_no_script_asked_for(
    tmp_path: Path,
    databases: tuple[str, str],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    before, after = databases
    clone = tmp_path / "clone"
    clone.mkdir()
    git(clone, "init", "-q", "-b", "main")
    committed(clone, {"db/001.sql": "CREATE TABLE dbo.Orders (Id int NOT NULL);\n"})
    scripted = committed(
        clone,
        {
            "db/002.sql": "ALTER TABLE dbo.Orders ADD Region varchar(8) NULL;\n",
            "db/data/regions.sql": "INSERT INTO dbo.Orders (Id) VALUES (1);\n",
            "README.md": "Scripts for the planner database.\n",
        },
    )
    loaded(tmp_path, tags=True, workspace=settings_text(before))
    argv = ["--workspace", str(tmp_path), "release", "design"]
    assert cli.main([*argv, EARLIER, "--database", "Planner", "--side", "delivered"]) == 0
    (tmp_path / "settings.toml").write_text(settings_text(after))
    assert cli.main([*argv, FR, "--database", "Planner", "--side", "delivered"]) == 0
    capsys.readouterr()
    monkeypatch.setattr(design, "release_commits", lambda *_: (EARLIER, [(scripted, "217")]))

    code = cli.main(
        ["--workspace", str(tmp_path), "release", "design-audit", FR, "--database", "Planner"]
    )
    out = capsys.readouterr().out
    assert code == 1
    assert out.splitlines()[0] == (
        f"Planner from {EARLIER} to {FR}: 3 changes, 2 not requested, 0 not shown"
    )
    evidence = json.loads(Path(out.splitlines()[-1].removeprefix("Evidence: ")).read_text())
    assert [
        (c["object_type"], c["parent_object"], c["object_name"], c["requested_by"])
        for c in evidence["changes"]
    ] == [
        ("column", "Log", "At", []),
        ("column", "Orders", "Region", ["217"]),
        ("table", "", "Log", []),
    ]
    assert evidence["data"] == [
        {"change": "217", "commit": scripted[:8], "file": "db/data/regions.sql"}
    ]

    governed = ["--workspace", str(tmp_path), "governance"]
    assert cli.main([*governed, "findings", FR]) == 1
    listed = capsys.readouterr().out
    assert "Planner/audit/added/column/Log.At" in listed
    assert "Planner/audit/added/table/Log" in listed
    assert "Orders.Region" not in listed
    for finding in (
        "Planner/audit/added/column/Log.At",
        "Planner/audit/added/table/Log",
    ):
        accepted = [*governed, "accept", FR, finding, "--by", "Jem", "--reason", "Added by hand"]
        assert cli.main(accepted) == 0
    capsys.readouterr()
    cli.main(["--workspace", str(tmp_path), "--json", "governance", "findings", FR])
    rows = json.loads(capsys.readouterr().out)["rows"]
    designed = {r["Commit"]: r["Disposition"] for r in rows if "/" in str(r["Commit"])}
    assert designed == {
        "Planner/audit/added/column/Log.At": "accepted",
        "Planner/audit/added/table/Log": "accepted",
    }
