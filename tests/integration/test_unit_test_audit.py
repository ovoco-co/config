"""The code load and the unit test audit on pull requests the test makes on the server."""

import base64
import json
import os
import subprocess
import time
import urllib.request
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from cmkit.ado import Client
from cmkit.record import store

pytestmark = pytest.mark.integration

API = "api-version=7.0"
DONE = "- [x] Reviewed\n- [x] Unit test evidence: plan p.md, run by the author, pass\n"


def call(method: str, url: str, token: str, body: Any = None) -> Any:
    """Send one request to the server with the token, and return the JSON it sends back, or None."""
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Authorization", "Basic " + base64.b64encode(f":{token}".encode()).decode())
    if data is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request) as answer:
        text = answer.read()
    return json.loads(text) if text else None


class Repository:
    """A repository the test makes in the test project, with a local clone to push from."""

    def __init__(self, folder: Path, found: settings_module.Settings, token: str, name: str):
        self.folder, self.token, self.name = folder, token, name
        self.api = f"{found.collection}/{found.project}/_apis/git/repositories"
        self.url = f"{found.collection}/{found.project}/_git/{name}"
        self.id = call("POST", f"{self.api}?{API}", token, {"name": name})["id"]
        self.header = "Authorization: Basic " + base64.b64encode(f":{token}".encode()).decode()
        folder.mkdir()
        self.git("init", "-q", "-b", "develop")
        self.commit("base")
        self.push("develop")

    def git(self, *argv: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(self.folder), *argv], check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    def commit(self, text: str) -> str:
        (self.folder / f"{text}.txt").write_text(f"{text}\n")
        self.git("add", f"{text}.txt")
        self.git(
            "-c", "user.name=Mara Vey", "-c", "user.email=mara@example.com", "commit", "-qm", text
        )
        return self.git("rev-parse", "HEAD")

    def push(self, branch: str) -> None:
        self.git("-c", f"http.extraHeader={self.header}", "push", "-q", self.url, branch)

    def branch(self, name: str) -> None:
        self.git("checkout", "-q", "-b", name, "develop")

    def pull_request(self, source: str, description: str) -> int:
        body = {
            "sourceRefName": f"refs/heads/{source}",
            "targetRefName": "refs/heads/develop",
            "title": source,
            "description": description,
        }
        return int(
            call("POST", f"{self.api}/{self.id}/pullrequests?{API}", self.token, body)[
                "pullRequestId"
            ]
        )

    def approve(self, pr: int, reviewer: str) -> None:
        url = f"{self.api}/{self.id}/pullRequests/{pr}/reviewers/{reviewer}?{API}"
        call("PUT", url, self.token, {"vote": 10})

    def complete(self, pr: int) -> None:
        """Complete the pull request once the server has worked out its merge."""
        url = f"{self.api}/{self.id}/pullrequests/{pr}?{API}"
        for _ in range(30):
            if call("GET", url, self.token).get("mergeStatus") not in (None, "queued"):
                break
            time.sleep(1)
        source = call("GET", url, self.token)["lastMergeSourceCommit"]
        call(
            "PATCH",
            url,
            self.token,
            {
                "status": "completed",
                "lastMergeSourceCommit": source,
                "completionOptions": {"mergeStrategy": "squash", "deleteSourceBranch": False},
            },
        )
        for _ in range(30):
            if call("GET", url, self.token)["status"] == "completed":
                return
            time.sleep(1)
        raise AssertionError(f"pull request {pr} did not complete")

    def delete(self) -> None:
        call("DELETE", f"{self.api}/{self.id}?{API}", self.token)


def instant(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


@pytest.fixture
def server(tmp_path: Path) -> Iterator[tuple[Path, dict[str, int], Repository, str, list[int]]]:
    """Make a repository with three completed pull requests and two Features, deleted after."""
    source = Path(os.environ["CM_TEST_WORKSPACE"])
    found = settings_module.load(source)
    token = os.environ[found.token_variable]
    assert found.collection and found.project
    client = Client(found.collection, token)
    me = call("GET", f"{found.collection}/_apis/connectionData", token)["authenticatedUser"]["id"]
    project_id = call("GET", f"{found.collection}/_apis/projects/{found.project}?{API}", token)[
        "id"
    ]
    stamp = time.strftime("%Y%m%d%H%M%S")
    features: list[int] = []
    repository = Repository(tmp_path / "clone", found, token, f"cmkit-audit-{stamp}")
    try:
        for n in (1, 2):
            features.append(
                client.create_work_item(
                    found.project, "Feature", {"System.Title": f"cm-kit audit test {stamp} {n}"}
                )
            )

        def linked(pr: int, items: list[int]) -> None:
            url = f"vstfs:///Git/PullRequestId/{project_id}%2F{repository.id}%2F{pr}"
            for item in items:
                client.add_relation(item, "ArtifactLink", url, "Pull Request")

        made: dict[str, int] = {}
        repository.branch("late")
        repository.commit("late-1")
        repository.push("late")
        made["late"] = repository.pull_request("late", DONE)
        linked(made["late"], features[:1])
        repository.approve(made["late"], me)
        time.sleep(2)
        repository.commit("late-2")
        repository.push("late")
        time.sleep(2)
        repository.branch("open")
        repository.commit("open-1")
        repository.push("open")
        made["open"] = repository.pull_request("open", DONE + "- [ ] Documented\n")
        linked(made["open"], features[:1])
        repository.branch("two")
        repository.commit("two-1")
        repository.push("two")
        made["two"] = repository.pull_request("two", DONE)
        linked(made["two"], features)
        for pr in made.values():
            repository.complete(pr)
        folder = tmp_path / "workspace"
        folder.mkdir()
        (folder / "settings.toml").write_text(
            "[workspace]\n"
            f'name = "{found.name}"\nnetwork = "{found.network}"\n'
            "[work_tracking]\n"
            f'collection = "{found.collection}"\nproject = "{found.project}"\n'
            f'token_variable = "{found.token_variable}"\n'
            "[code]\n"
            f'repository = "{repository.name}"\nintegration_branch = "develop"\n'
        )
        assert cli.main(["--workspace", str(folder), "record", "create"]) == 0
        yield folder, made, repository, me, features
    finally:
        repository.delete()
        for item in features:
            call("DELETE", f"{found.collection}/_apis/wit/workitems/{item}?{API}", token)


def test_the_code_load_keeps_what_the_audit_reads_and_the_audit_finds_it(
    server: tuple[Path, dict[str, int], Repository, str, list[int]],
    capsys: pytest.CaptureFixture[str],
) -> None:
    folder, made, _, _, features = server
    base = ["--workspace", str(folder)]
    assert cli.main([*base, "record", "load", "work-items"]) in (0, 1)
    assert cli.main([*base, "record", "load", "code"]) == 0
    with store.connect(folder) as db:
        late = db.execute(
            "SELECT p.last_push_at, v.voted_at, p.dod_checked, p.dod_open, p.dod_unit_test"
            " FROM pull_request p JOIN pull_request_vote v ON v.pull_request_id = p.id"
            " WHERE p.id = ?",
            (made["late"],),
        ).fetchone()
        opened = db.execute(
            "SELECT dod_checked, dod_open FROM pull_request WHERE id = ?", (made["open"],)
        ).fetchone()
    last_push, voted_at, checked, open_items, unit_test = late
    assert voted_at and last_push
    assert instant(voted_at) < instant(last_push)
    assert (checked, open_items, unit_test) == (2, 0, 1)
    assert opened == (2, 1)
    capsys.readouterr()
    assert cli.main([*base, "--json", "pipeline", "audit"]) == 1
    rows = {r["Pull request"]: r for r in json.loads(capsys.readouterr().out)["rows"]}
    assert rows[made["late"]]["Finding"] == (
        "self-approved; team lead approval missing; project lead approval missing"
    )
    assert "definition of done items open" in rows[made["open"]]["Finding"]
    prefix = "more than one change: "
    named = next(f for f in rows[made["two"]]["Finding"].split("; ") if f.startswith(prefix))
    assert sorted(int(n) for n in named.removeprefix(prefix).split(", ")) == sorted(features)
