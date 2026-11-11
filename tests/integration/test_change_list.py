"""Lists the rehearsal branch, which has a commit of each kind, from the evaluation collection."""

import json
import os
from pathlib import Path

import pytest

from cmkit import cli
from tests.integration.default_repository import default_repository

pytestmark = pytest.mark.integration


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    (tmp_path / "settings.toml").write_text(source.read_text())
    assert cli.main(["--workspace", str(tmp_path), "record", "create"]) == 0
    assert cli.main(["--workspace", str(tmp_path), "record", "load", "work-items"]) in (0, 1)
    assert cli.main(["--workspace", str(tmp_path), "record", "load", "code"]) == 0
    return tmp_path


def test_each_kind_is_present_and_classified_and_a_second_load_adds_zero(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    capsys.readouterr()
    code = cli.main(
        ["--workspace", str(workspace), "--json", "change", "list", *default_repository(workspace)]
    )
    rows = json.loads(capsys.readouterr().out)
    assert code == 1
    statuses = {r["Status"] for r in rows}
    assert {"authorized", "unapproved", "unlinked", "unauthorized"} <= statuses
    for row in rows:
        if row["Status"] == "authorized":
            assert row["Pull request"] and row["Change"] and row["Approved by"]
            assert row["Type"] in ("Feature", "Bug")
        if row["Status"] == "unapproved":
            assert row["Change"] and row["State"] != "Approved"
        if row["Status"] == "unlinked":
            assert row["Pull request"] and not row["Change"]
        if row["Status"] == "unauthorized":
            assert not row["Pull request"]
    direct = [
        r for r in rows if r["Status"] == "unauthorized" and r["Commit"] != rows[-1]["Commit"]
    ]
    assert direct, "a commit pushed with no pull request is expected on the branch"
    assert cli.main(["--workspace", str(workspace), "--json", "record", "load", "code"]) == 0
    again = json.loads(capsys.readouterr().out)
    assert all(v == 0 for v in again["new"].values())
    feature = next(
        r["Change"] for r in rows if r["Status"] == "authorized" and r["Type"] == "Feature"
    )
    assert cli.main(["--workspace", str(workspace), "change", "show", str(feature)]) == 0
    assert "Pull request" in capsys.readouterr().out
