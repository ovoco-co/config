"""The pull request pipeline made on a repository the test makes, with its pool's grant."""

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


@pytest.fixture
def server(tmp_path: Path) -> Iterator[tuple[Path, str, str, str]]:
    """Push a pipeline file naming the project's first pool; drop the pipeline and repository."""
    found = settings_module.load(Path(os.environ["CM_TEST_WORKSPACE"]))
    token = os.environ[found.token_variable]
    base = f"{found.collection}/{found.project}/_apis"
    stamp = time.strftime("%Y%m%d%H%M%S")
    pool = call("GET", f"{base}/distributedtask/queues?{API}", token)["value"][0]["name"]
    repository = Repository(tmp_path / "clone", found, token, f"cmkit-create-{stamp}")
    name = f"cmkit-create-{stamp}"
    try:
        repository.git("checkout", "-q", "-b", "cm")
        (tmp_path / "clone" / "cm-pipeline.yml").write_text(
            f"trigger: none\n\npool:\n  name: {pool}\n\nsteps:\n  - script: echo checked\n"
        )
        repository.git("add", "cm-pipeline.yml")
        repository.git(
            "-c",
            "user.name=Mara Vey",
            "-c",
            "user.email=mara@example.com",
            "commit",
            "-qm",
            "pipeline",
        )
        repository.push("cm")
        folder = tmp_path / "workspace"
        folder.mkdir()
        (folder / "settings.toml").write_text(
            '[workspace]\nname = "Create"\nnetwork = "office"\n'
            f'[work_tracking]\ncollection = "{found.collection}"\nproject = "{found.project}"\n'
            f'token_variable = "{found.token_variable}"\n'
            f'[code]\nrepository = "{repository.name}"\nintegration_branch = "develop"\n'
            f'[policies]\nbuild = "{name}"\n'
        )
        yield folder, name, base, token
    finally:
        made = call("GET", f"{base}/build/definitions?name={name}&{API}", token)["value"]
        for definition in made:
            call("DELETE", f"{base}/build/definitions/{definition['id']}?{API}", token)
        repository.delete()


def rows(folder: Path, capsys: pytest.CaptureFixture[str], *more: str) -> tuple[int, list[Any]]:
    capsys.readouterr()
    code = cli.main(
        ["--workspace", str(folder), "--json", "pipeline", "create", "--branch", "cm", *more]
    )
    return code, [r["result"] for r in json.loads(capsys.readouterr().out)["rows"]]


def test_the_pipeline_its_trigger_and_its_grant_read_absent_then_added_then_present(
    server: tuple[Path, str, str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, name, base, token = server
    assert rows(folder, capsys) == (1, ["absent", "absent", "absent"])
    assert call("GET", f"{base}/build/definitions?name={name}&{API}", token)["value"] == []
    assert rows(folder, capsys, "--write") == (0, ["added", "added", "added"])
    assert rows(folder, capsys, "--write") == (0, ["present", "present", "present"])
    made = call("GET", f"{base}/build/definitions?name={name}&{API}", token)["value"]
    definition = call("GET", f"{base}/build/definitions/{made[0]['id']}?{API}", token)
    assert definition["process"]["yamlFilename"] == "/cm-pipeline.yml"
    # The server reads the file's trigger only through a trigger of source 2 on the pipeline.
    assert [(t["triggerType"], t["settingsSourceType"]) for t in definition["triggers"]] == [
        ("continuousIntegration", 2)
    ]
