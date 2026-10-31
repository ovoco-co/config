"""The policy check on policies the test makes on the server's integration branch."""

import json
import os
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from tests.integration.test_unit_test_audit import API, Repository, call

pytestmark = pytest.mark.integration

REVIEWERS = "fa4e907d-c16b-4a4c-9dfa-4906e5d171dd"
LINKING = "40e92b44-2fe1-4dd6-b3d8-74a9c21d0c6e"
BUILD = "0609b952-1397-4640-95ec-e00a01b2c241"
PIPELINE = "steps:\n- script: cm pipeline gate --commit $(Build.SourceVersion)\n"


class Server:
    """The repository, pipeline, and policies the test makes, with the calls that change them."""

    def __init__(self, folder: Path, found: settings_module.Settings, token: str) -> None:
        stamp = time.strftime("%Y%m%d%H%M%S")
        self.found, self.token = found, token
        self.base = f"{found.collection}/{found.project}/_apis"
        self.policies: list[int] = []
        self.definition: int | None = None
        self.repository = Repository(folder, found, token, f"cmkit-policies-{stamp}")
        self.pipeline = f"cmkit-policies-{stamp}"

    def make_pipeline(self, folder: Path) -> None:
        """Push a pipeline file named so the server makes no pipeline of its own, and make one."""
        (folder / "check.yml").write_text(PIPELINE)
        self.repository.git("add", "check.yml")
        self.repository.git(
            "-c",
            "user.name=Mara Vey",
            "-c",
            "user.email=mara@example.com",
            "commit",
            "-qm",
            "pipeline",
        )
        self.repository.push("develop")
        queues = call("GET", f"{self.base}/distributedtask/queues?{API}", self.token)["value"]
        made = call(
            "POST",
            f"{self.base}/build/definitions?{API}",
            self.token,
            {
                "name": self.pipeline,
                "repository": {
                    "id": self.repository.id,
                    "type": "TfsGit",
                    "name": self.repository.name,
                    "defaultBranch": "refs/heads/develop",
                },
                "process": {"type": 2, "yamlFilename": "check.yml"},
                "queue": {"id": queues[0]["id"]},
            },
        )
        self.definition = int(made["id"])

    def scope(self) -> list[dict[str, str]]:
        return [
            {
                "repositoryId": self.repository.id,
                "refName": "refs/heads/develop",
                "matchKind": "Exact",
            }
        ]

    def make(self, kind: str, settings: dict[str, Any]) -> int:
        body = {
            "isEnabled": True,
            "isBlocking": True,
            "type": {"id": kind},
            "settings": {**settings, "scope": self.scope()},
        }
        made = call("POST", f"{self.base}/policy/configurations?{API}", self.token, body)
        self.policies.append(int(made["id"]))
        return int(made["id"])

    def change(self, number: int, settings: dict[str, Any]) -> None:
        url = f"{self.base}/policy/configurations/{number}?{API}"
        found = call("GET", url, self.token)
        body = {
            "isEnabled": found["isEnabled"],
            "isBlocking": found["isBlocking"],
            "type": {"id": found["type"]["id"]},
            "settings": {**found["settings"], **settings},
        }
        call("PUT", url, self.token, body)

    def read(self) -> list[dict[str, Any]]:
        """Return the test's own policies as the server holds them."""
        return [
            call("GET", f"{self.base}/policy/configurations/{n}?{API}", self.token)
            for n in self.policies
        ]

    def scoped(self) -> list[int]:
        """Return the id of each policy on the server that names the test's repository."""
        found = call("GET", f"{self.base}/policy/configurations?{API}", self.token)["value"]
        return [
            int(p["id"])
            for p in found
            if any(
                e.get("repositoryId") == self.repository.id
                for e in p.get("settings", {}).get("scope", [])
            )
        ]

    def delete(self) -> None:
        for number in self.scoped():
            call("DELETE", f"{self.base}/policy/configurations/{number}?{API}", self.token)
        if self.definition is not None:
            call("DELETE", f"{self.base}/build/definitions/{self.definition}?{API}", self.token)
        self.repository.delete()


@pytest.fixture
def server(tmp_path: Path) -> Iterator[tuple[Path, Server]]:
    """Make a repository with a pipeline and a workspace that checks its branch, deleted after."""
    found = settings_module.load(Path(os.environ["CM_TEST_WORKSPACE"]))
    token = os.environ[found.token_variable]
    made = Server(tmp_path / "clone", found, token)
    try:
        made.make_pipeline(tmp_path / "clone")
        folder = tmp_path / "workspace"
        folder.mkdir()
        (folder / "settings.toml").write_text(
            "[workspace]\n"
            f'name = "{found.name}"\nnetwork = "{found.network}"\n'
            "[work_tracking]\n"
            f'collection = "{found.collection}"\nproject = "{found.project}"\n'
            f'token_variable = "{found.token_variable}"\n'
            "[code]\n"
            f'repository = "{made.repository.name}"\nintegration_branch = "develop"\n'
            "[policies]\n"
            f'build = "{made.pipeline}"\n'
        )
        yield folder, made
    finally:
        made.delete()


def checked(folder: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, dict[str, str]]:
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), "--json", "pipeline", "policies"])
    rows = json.loads(capsys.readouterr().out)["rows"]
    return code, {
        r["Policy"]: r["Result"] + (f": {r['Detail']}" if r["Detail"] else "") for r in rows
    }


def test_the_check_reads_the_policies_absent_then_present_then_different(
    server: tuple[Path, Server], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, made = server
    build = f"Build {made.pipeline}"
    code, rows = checked(folder, capsys)
    assert code == 1
    assert rows == {
        "Minimum number of reviewers": "absent",
        "Work item linking": "absent",
        build: "absent",
        "Gate step": f"present: {made.pipeline}, check.yml",
    }
    reviewers = made.make(
        REVIEWERS,
        {
            "minimumApproverCount": 1,
            "creatorVoteCounts": False,
            "resetOnSourcePush": True,
            "blockLastPusherVote": True,
        },
    )
    made.make(LINKING, {})
    made.make(
        BUILD,
        {
            "buildDefinitionId": made.definition,
            "queueOnSourceUpdateOnly": False,
            "manualQueueOnly": False,
            "displayName": None,
            "validDuration": 0,
        },
    )
    before = made.read()
    code, rows = checked(folder, capsys)
    assert (code, {v.split(":")[0] for v in rows.values()}) == (0, {"present"})
    assert made.read() == before
    made.change(reviewers, {"creatorVoteCounts": True})
    code, rows = checked(folder, capsys)
    assert code == 1
    assert rows["Minimum number of reviewers"] == (
        "different: creatorVoteCounts true on the server, false in the settings file"
    )


def written(folder: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, dict[str, str]]:
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), "--json", "pipeline", "policies", "--write"])
    rows = json.loads(capsys.readouterr().out)["rows"]
    return code, {r["Policy"]: r["Result"] for r in rows}


def test_the_write_adds_the_absent_policies_and_leaves_a_changed_one(
    server: tuple[Path, Server], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, made = server
    build = f"Build {made.pipeline}"
    made.make(
        BUILD,
        {
            "buildDefinitionId": made.definition,
            "queueOnSourceUpdateOnly": False,
            "manualQueueOnly": False,
            "displayName": None,
            "validDuration": 0,
        },
    )
    code, rows = written(folder, capsys)
    assert code == 0
    assert rows == {
        "Minimum number of reviewers": "added",
        "Work item linking": "added",
        build: "present",
        "Gate step": "present",
    }
    code, rows = checked(folder, capsys)
    assert (code, {v.split(":")[0] for v in rows.values()}) == (0, {"present"})
    reviewers = next(
        n
        for n in made.scoped()
        if call("GET", f"{made.base}/policy/configurations/{n}?{API}", made.token)["type"]["id"]
        == REVIEWERS
    )
    made.change(reviewers, {"creatorVoteCounts": True})
    code, rows = written(folder, capsys)
    assert (code, rows["Minimum number of reviewers"]) == (1, "different")
    kept = call("GET", f"{made.base}/policy/configurations/{reviewers}?{API}", made.token)
    assert kept["settings"]["creatorVoteCounts"] is True
    assert len(made.scoped()) == 3
