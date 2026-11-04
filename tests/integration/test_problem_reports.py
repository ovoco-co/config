"""Lists the problems of the pipeline test project, one fixed by a release the test tags."""

import base64
import json
import os
import re
import subprocess
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from tests.integration.test_further_repository_build import call, completed
from tests.integration.test_warehouse import build, create, drop
from tests.integration.workspace_file import with_repository

pytestmark = pytest.mark.integration

ZERO = "0" * 40


def run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = cli.main(argv)
    out, err = capsys.readouterr()
    return code, out, err


def pushed(folder: Path, url: str, token: str, branch: str) -> str:
    """Make a commit on line-a and one more on the branch, push both, and return the second."""

    def git(*argv: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(folder), *argv], check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    folder.mkdir()
    git("init", "-q", "-b", "line-a")
    for n, on in ((1, "line-a"), (2, branch)):
        if n == 2:
            git("checkout", "-q", "-b", on)
        (folder / "data.txt").write_text(f"{n}\n")
        git("add", "data.txt")
        git(
            "-c",
            "user.name=Mara Vey",
            "-c",
            "user.email=mara@example.com",
            "commit",
            "-qm",
            f"r{n}",
        )
    header = "Authorization: Basic " + base64.b64encode(f":{token}".encode()).decode()
    git("-c", f"http.extraHeader={header}", "push", "-q", url, "line-a", branch)
    return git("rev-parse", "HEAD")


@pytest.fixture
def made(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Iterator[dict[str, Any]]:
    """Make a repository, three Bugs, a pull request fixing the first, and a tag on its merge;
    yield a workspace over a CM database of its own; delete them after the test.
    """
    source = Path(os.environ["CM_TEST_WORKSPACE"])
    found = settings_module.load(source)
    token = os.environ[found.token_variable]
    collection, project = found.require_work_tracking()
    api = f"{collection}/{project}/_apis/git/repositories"
    stamp = uuid.uuid4().hex[:8]
    name, release, tag = f"cmkit-problems-{stamp}", f"R-{stamp}", f"cmkit-fix-{stamp}"
    repository_id = call("POST", f"{api}?api-version=7.0", token, {"name": name})["id"]
    bugs: list[int] = []
    cm = create("cmkit_cm")

    def bug(fields: dict[str, Any], relations: list[dict[str, Any]] | None = None) -> int:
        body = [{"op": "add", "path": f"/fields/{k}", "value": v} for k, v in fields.items()]
        body += [{"op": "add", "path": "/relations/-", "value": r} for r in relations or []]
        url = f"{collection}/{project}/_apis/wit/workitems/$Bug?api-version=7.0"
        number = int(call("POST", url, token, body, "application/json-patch+json")["id"])
        bugs.append(number)
        return number

    try:
        title = {"System.Title": "cm-kit problem reports test"}
        fixed = bug(
            {
                **title,
                found.cause_field: "Design",
                found.board_priority_field: "2",
                found.found_in_release_field: release,
            }
        )
        duplicate = bug(
            {**title, found.cause_field: "Design", found.found_in_release_field: release},
            [
                {
                    "rel": "System.LinkTypes.Duplicate-Reverse",
                    "url": f"{collection}/_apis/wit/workItems/{fixed}",
                }
            ],
        )
        bare = bug({**title, found.found_in_release_field: release})
        source_commit = pushed(
            tmp_path / name, f"{collection}/{project}/_git/{name}", token, str(fixed)
        )
        created = call(
            "POST",
            f"{api}/{repository_id}/pullrequests?api-version=7.0",
            token,
            {
                "sourceRefName": f"refs/heads/{fixed}",
                "targetRefName": "refs/heads/line-a",
                "title": "Problem reports rehearsal",
                "workItemRefs": [{"id": str(fixed)}],
            },
        )
        merge = completed(
            f"{api}/{repository_id}", token, int(created["pullRequestId"]), source_commit
        )
        call(
            "POST",
            f"{api}/{repository_id}/refs?api-version=7.0",
            token,
            [{"name": f"refs/tags/{tag}", "oldObjectId": ZERO, "newObjectId": merge}],
        )
        build(cm, "cm.sql")
        folder = tmp_path / "workspace"
        folder.mkdir()
        text = re.sub(
            r'(?m)^cm_database = ".*"$',
            f'cm_database = "{cm}"',
            (source / "settings.toml").read_text(),
        )
        (folder / "settings.toml").write_text(with_repository(text, name, "line-a"))
        assert run(["--workspace", str(folder), "record", "create"], capsys)[0] == 0
        assert run(["--workspace", str(folder), "warehouse", "tables", "apply"], capsys)[0] == 0
        yield {
            "folder": folder,
            "release": release,
            "tag": tag,
            "fixed": fixed,
            "duplicate": duplicate,
            "bare": bare,
        }
    finally:
        drop(cm)
        call("DELETE", f"{api}/{repository_id}?api-version=7.0", token)
        for number in bugs:
            call("DELETE", f"{collection}/_apis/wit/workitems/{number}?api-version=7.0", token)


def loaded(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Load the work items, the code, and the tags, export them, and load the facts."""
    workspace = ["--workspace", str(folder)]
    for loader in ("work-items", "code", "tags"):
        code, _, err = run([*workspace, "record", "load", loader], capsys)
        assert code in (0, 1), err
    types = ["work_item", "work_item_state", "install", "iteration", "work_item_release"]
    export = ["record", "export", *(a for t in types for a in ("--type", t))]
    assert run([*workspace, *export], capsys)[0] == 0
    records = str(folder / "output" / "records")
    facts = run([*workspace, "warehouse", "facts", "--from", records], capsys)
    assert facts[0] == 0, facts


def test_the_problems_name_their_fixed_in_release_duplicates_and_data_checks(
    made: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    folder = made["folder"]
    loaded(folder, capsys)
    workspace = ["--workspace", str(folder), "--json", "status"]
    code, out, err = run([*workspace, "problems"], capsys)
    assert code == 1, err
    body = json.loads(out)
    rows = {row["Problem"]: row for row in body["rows"]}
    fixed, bare = rows[made["fixed"]], rows[made["bare"]]
    assert (fixed["Fixed in"], fixed["Board priority"], fixed["Cause"]) == (
        made["tag"],
        "2",
        "Design",
    )
    assert (bare["Fixed in"], bare["Board priority"], bare["Cause"]) == ("", "", "")
    assert made["duplicate"] not in rows
    assert f"{made['duplicate']} (of {made['fixed']})" in body["named"][0]
    assert str(made["bare"]) in next(n for n in body["named"] if n.startswith("No Board Priority"))

    code, out, err = run([*workspace, "pareto", "--release", made["release"]], capsys)
    pareto = json.loads(out)
    assert (code, pareto["rows"]) == (
        1,
        [{"Cause": "Design", "Problems": 1, "Share": "1.000", "Running share": "1.000"}],
    )
    assert pareto["named"] == [f"No Cause, counted apart: {made['bare']}"]
