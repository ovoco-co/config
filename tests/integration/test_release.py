"""Tags the rehearsal branch twice, loads the tags, and runs the release commands."""

import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli, settings
from cmkit.ado import ZERO, Client
from tests.integration.default_repository import default_repository

pytestmark = pytest.mark.integration

EARLY = "Itest-1.0.0-ER-B1"
LATE = "Itest-1.0.0-FR-B2"
STRAY = "itest-stray"
FORMS = '\n[release.types]\n"Engineering" = "Itest-.*-ER-B[0-9]+"\n"Post" = "Itest-.*-FR-B[0-9]+"\n'


def refs(client: Client, base: str, updates: list[dict[str, str]]) -> None:
    client._call(f"{base}/refs?api-version=7.0", updates)


@pytest.fixture
def workspace(tmp_path: Path) -> Iterator[Path]:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    # The test's own forms take the place of any the workspace's settings file states.
    text = re.sub(r"\n\[release\.types\]\n(?:[^\[\n][^\n]*\n|\n)*", "\n", source.read_text())
    (tmp_path / "settings.toml").write_text(text + FORMS)
    s = settings.load(tmp_path)
    collection, project = s.require_work_tracking()
    client = Client(collection, os.environ[s.token_variable])
    repository_id, _ = client.repository(project, s.require_repository())
    base = client._repo(project, repository_id)
    commits = client.commits(project, repository_id, s.integration_branch)
    head, first = commits[0]["commitId"], commits[-1]["commitId"]
    merge = next(c["commitId"] for c in commits if c["comment"].startswith("Merge pull request 37"))
    made = {EARLY: merge, STRAY: first}
    refs(
        client,
        base,
        [
            {"name": f"refs/tags/{n}", "oldObjectId": ZERO, "newObjectId": c}
            for n, c in made.items()
        ],
    )
    tag = client._call(
        f"{base}/annotatedtags?api-version=7.0",
        {"name": LATE, "taggedObject": {"objectId": head}, "message": "Integration test release"},
    )
    made[LATE] = tag["objectId"]
    try:
        assert cli.main(["--workspace", str(tmp_path), "record", "create"]) == 0
        assert cli.main(["--workspace", str(tmp_path), "record", "load", "work-items"]) in (0, 1)
        assert cli.main(["--workspace", str(tmp_path), "record", "load", "code"]) == 0
        yield tmp_path
    finally:
        refs(
            client,
            base,
            [
                {"name": f"refs/tags/{n}", "oldObjectId": c, "newObjectId": ZERO}
                for n, c in made.items()
            ],
        )


def out(capsys: pytest.CaptureFixture[str], workspace: Path, *argv: str) -> tuple[int, Any]:
    capsys.readouterr()
    code = cli.main(["--workspace", str(workspace), "--json", *argv])
    return code, json.loads(capsys.readouterr().out)


def test_the_tags_load_once_and_the_release_commands_agree_with_the_branch_list(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, first = out(capsys, workspace, "record", "load", "tags")
    assert code == 0 and first["new"]["tag"] >= 3 and first["moved"] == []
    code, again = out(capsys, workspace, "record", "load", "tags")
    assert again["new"] == {"tag": 0, "tag_commit": 0}

    code, releases = out(capsys, workspace, "release", "list")
    rows = {r["Tag"]: r for r in releases["rows"]}
    assert code == 1, "the stray tag matches no form"
    assert (rows[EARLY]["Type"], rows[LATE]["Type"], rows[STRAY]["Type"]) == (
        "Engineering",
        "Post",
        "",
    )
    # A release tag the walks left on the branch can sit between the test's own two tags.
    nearer = rows[rows[LATE]["Previous"]]
    assert nearer["Commits"] >= rows[EARLY]["Commits"] and rows[EARLY]["Previous"] == STRAY
    assert rows[LATE]["Tagged by"] and rows[LATE]["Tagged at"] and rows[EARLY]["Tagged at"]

    _, branch = out(capsys, workspace, "change", "list", *default_repository(workspace))
    code, late = out(capsys, workspace, "release", "audit", LATE, "--since", EARLY)
    assert late["since"] == EARLY and late["off_branch"] == 0
    assert late["commits"] + rows[EARLY]["Commits"] == len(branch)
    by_commit = {r["Commit"]: r["Status"] for r in branch}
    assert all(by_commit[r["Commit"]] == r["Status"] for r in late["rows"])
    assert code == 1 and late["result"] == "fail"
    assert Path(late["evidence"]).is_file()

    code, early = out(capsys, workspace, "release", "audit", EARLY)
    assert code == 0 and early["result"] == "pass" and early["commits"] > 0

    code, contents = out(capsys, workspace, "release", "contents", LATE, "--since", EARLY)
    assert code == 0 and contents["since"] == EARLY
    changes = {r["Change"] for r in late["rows"] if r["Change"]}
    assert {r["Change"] for r in contents["rows"]} == changes
    assert Path(contents["file"]).is_file()
