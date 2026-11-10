"""Another code repository's build on the test project: its link step and its gate."""

import base64
import json
import os
import subprocess
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from tests.integration.workspace_file import with_repository

pytestmark = pytest.mark.integration

# An approved Feature of the test project, so a pull request from its branch is authorized.
FEATURE = 217


def call(method: str, url: str, token: str, body: object = None, kind: str = "") -> Any:
    """Send one request to the server with the token, and return the JSON it sends back, or None."""
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Authorization", "Basic " + base64.b64encode(f":{token}".encode()).decode())
    if data is not None:
        request.add_header("Content-Type", kind or "application/json")
    with urllib.request.urlopen(request, timeout=60) as answer:
        text = answer.read()
    return json.loads(text) if text else None


def pushed(folder: Path, url: str, token: str) -> list[str]:
    """Make two commits on line-a and one more on the Feature's branch, push both, and return
    the three commits' ids.
    """

    def git(*argv: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(folder), *argv], check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    folder.mkdir()
    git("init", "-q", "-b", "line-a")
    made = []
    for n, branch in ((1, "line-a"), (2, "line-a"), (3, str(FEATURE))):
        if n == 3:
            git("checkout", "-q", "-b", branch)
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
        made.append(git("rev-parse", "HEAD"))
    header = "Authorization: Basic " + base64.b64encode(f":{token}".encode()).decode()
    git("-c", f"http.extraHeader={header}", "push", "-q", url, "line-a", str(FEATURE))
    return made


@pytest.fixture
def further(tmp_path: Path) -> Iterator[tuple[Path, str, int, list[str], str]]:
    """Make a repository with a pull request from the Feature's branch into line-a, and a
    workspace that names it; delete the repository and the Feature's link to it after the test.
    """
    source = Path(os.environ["CM_TEST_WORKSPACE"])
    found = settings_module.load(source)
    token = os.environ[found.token_variable]
    api = f"{found.collection}/{found.project}/_apis/git/repositories"
    name = f"cmkit-further-{time.strftime('%Y%m%d%H%M%S')}"
    repository_id = call("POST", f"{api}?api-version=7.0", token, {"name": name})["id"]
    try:
        commits = pushed(tmp_path / name, f"{found.collection}/{found.project}/_git/{name}", token)
        created = call(
            "POST",
            f"{api}/{repository_id}/pullrequests?api-version=7.0",
            token,
            {
                "sourceRefName": f"refs/heads/{FEATURE}",
                "targetRefName": "refs/heads/line-a",
                "title": "Further repository rehearsal",
            },
        )
        folder = tmp_path / "workspace"
        folder.mkdir()
        (folder / "settings.toml").write_text(
            with_repository((source / "settings.toml").read_text(), name, "line-a")
        )
        assert cli.main(["--workspace", str(folder), "record", "create"]) == 0
        assert cli.main(["--workspace", str(folder), "record", "load", "work-items"]) in (0, 1)
        yield folder, name, int(created["pullRequestId"]), commits, f"{api}/{repository_id}"
    finally:
        call("DELETE", f"{api}/{repository_id}?api-version=7.0", token)
        item = f"{found.collection}/_apis/wit/workitems/{FEATURE}"
        relations = call("GET", f"{item}?$expand=relations&api-version=7.0", token)["relations"]
        for index, relation in reversed(list(enumerate(relations or []))):
            if repository_id.lower() in str(relation.get("url", "")).lower():
                call(
                    "PATCH",
                    f"{item}?api-version=7.0",
                    token,
                    [{"op": "remove", "path": f"/relations/{index}"}],
                    "application/json-patch+json",
                )


def completed(api: str, token: str, pr: int, source: str) -> str:
    """Complete the pull request with a merge commit and return the merge commit's id.

    The server ignores a completion sent while its trial merge is still queued, so the request
    waits for the trial merge first.
    """
    url = f"{api}/pullrequests/{pr}?api-version=7.0"
    for _ in range(30):
        if call("GET", url, token).get("mergeStatus") == "succeeded":
            break
        time.sleep(2)
    call(
        "PATCH",
        url,
        token,
        {
            "status": "completed",
            "lastMergeSourceCommit": {"commitId": source},
            "completionOptions": {"mergeStrategy": "noFastForward"},
        },
    )
    for _ in range(30):
        answer = call("GET", url, token)
        if answer.get("status") == "completed" and answer.get("lastMergeCommit"):
            return str(answer["lastMergeCommit"]["commitId"])
        time.sleep(2)
    raise AssertionError(f"Pull request {pr} did not complete")


def test_a_further_repositorys_build_links_its_pull_request_and_its_gate_judges_its_branch(
    further: tuple[Path, str, int, list[str], str],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    folder, name, pr, commits, api = further
    token = os.environ[settings_module.load(folder).token_variable]
    workspace = ["--workspace", str(folder)]
    link = [*workspace, "pipeline", "link", "--pull-request", str(pr)]
    monkeypatch.delenv("TF_BUILD", raising=False)
    capsys.readouterr()
    assert cli.main(link) == 2
    monkeypatch.setenv("TF_BUILD", "True")
    monkeypatch.setenv("BUILD_REPOSITORY_NAME", name)
    assert cli.main(link) == 0
    assert capsys.readouterr().out.strip() == f"Pull request {pr} linked to {FEATURE} (Feature)"
    merge = completed(api, token, pr, commits[2])
    assert cli.main([*workspace, "record", "load", "code"]) == 0
    control = ["governance", "control", "--repository", name, "--commit", commits[1][:8]]
    assert cli.main([*workspace, *control, "--by", "Dana Lead", "--reason", "Start"]) == 0
    capsys.readouterr()
    assert cli.main([*workspace, "--json", "pipeline", "gate", "--commit", merge]) == 0
    verdict = json.loads(capsys.readouterr().out)
    assert (verdict["Status"], verdict["Change"], verdict["Flagged"]) == ("authorized", FEATURE, [])
    evidence = json.loads(Path(verdict["Evidence"]).read_text())
    assert evidence["repository"] == name
    assert evidence["loads"]["code"]["read"]["commit"] == 4
    monkeypatch.delenv("TF_BUILD")
    assert cli.main([*workspace, "pipeline", "gate", "--commit", merge, "--no-load"]) == 2
