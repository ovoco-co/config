"""Loads the test project with two repositories the test makes."""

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
from cmkit.record import store
from tests.integration.workspace_file import with_repository

pytestmark = pytest.mark.integration


def call(method: str, url: str, token: str, body: dict[str, Any] | None = None) -> Any:
    """Send one request to the server with the token, and return the JSON it sends back, or None."""
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Authorization", "Basic " + base64.b64encode(f":{token}".encode()).decode())
    if data is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request) as answer:
        text = answer.read()
    return json.loads(text) if text else None


def pushed(folder: Path, url: str, token: str, branch: str, tag: str) -> None:
    """Make two commits on the branch, a tag on the first, and push both to the url."""

    def git(*argv: str) -> None:
        subprocess.run(["git", "-C", str(folder), *argv], check=True, capture_output=True)

    folder.mkdir()
    git("init", "-q", "-b", branch)
    for n in (1, 2):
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
        if n == 1:
            git("tag", tag)
    header = "Authorization: Basic " + base64.b64encode(f":{token}".encode()).decode()
    git("-c", f"http.extraHeader={header}", "push", "-q", url, branch, f"refs/tags/{tag}")


@pytest.fixture
def made(tmp_path: Path) -> Iterator[tuple[Path, str, str, str]]:
    """Copy the test workspace's settings file into a folder of its own and make two repositories,
    deleted after the test.
    """
    source = Path(os.environ["CM_TEST_WORKSPACE"])
    found = settings_module.load(source)
    token = os.environ[found.token_variable]
    api = f"{found.collection}/{found.project}/_apis/git/repositories"
    stamp = time.strftime("%Y%m%d%H%M%S")
    names = [f"cmkit-repos-{stamp}", f"cmkit-repos-other-{stamp}"]
    tag = f"cmkit-{stamp}"
    ids = []
    try:
        for name, branch in zip(names, ("line-a", "line-b"), strict=True):
            ids.append(call("POST", f"{api}?api-version=7.0", token, {"name": name})["id"])
            url = f"{found.collection}/{found.project}/_git/{name}"
            pushed(tmp_path / name, url, token, branch, tag)
        folder = tmp_path / "workspace"
        folder.mkdir()
        (folder / "settings.toml").write_text(
            with_repository((source / "settings.toml").read_text(), names[0], "line-a")
        )
        assert cli.main(["--workspace", str(folder), "record", "create"]) == 0
        assert cli.main(["--workspace", str(folder), "record", "load", "work-items"]) in (0, 1)
        yield folder, names[0], names[1], tag
    finally:
        for repository_id in ids:
            call("DELETE", f"{api}/{repository_id}?api-version=7.0", token)


def loaded(folder: Path, loader: str, capsys: pytest.CaptureFixture[str]) -> dict[str, Any]:
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), "--json", "record", "load", loader])
    out, err = capsys.readouterr()
    assert code in (0, 1), err
    report: dict[str, Any] = json.loads(out)
    return report


def test_both_loads_read_a_further_repository_and_the_tag_load_refuses_a_tag_two_have(
    made: tuple[Path, str, str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, first, other, tag = made
    main = settings_module.load(folder).repository
    code = loaded(folder, "code", capsys)
    assert code["read"].get(f"commit in {first}") == 2, code["read"]
    assert f"commit in {main}" in code["read"]
    assert set(loaded(folder, "code", capsys)["new"].values()) == {0}
    tags = loaded(folder, "tags", capsys)
    assert tags["read"].get(f"tag in {first}") == 1, tags["read"]
    assert set(loaded(folder, "tags", capsys)["new"].values()) == {0}
    with store.connect(folder) as db:
        held = db.execute("SELECT name, repository FROM tag WHERE name = ?", (tag,)).fetchall()
        before = db.execute("SELECT COUNT(*) FROM tag").fetchone()[0]
    assert held == [(tag, first)]
    workspace = folder / "settings.toml"
    workspace.write_text(with_repository(workspace.read_text(), other, "line-b"))
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "record", "load", "tags"]) == 2
    assert capsys.readouterr().err.strip() == (
        f"The tag {tag} is in {first} and in {other}; give the tag a name no other repository has"
    )
    with store.connect(folder) as db:
        assert db.execute("SELECT COUNT(*) FROM tag").fetchone()[0] == before


def test_the_audit_of_a_further_repositorys_release_judges_it_on_that_repositorys_branch(
    made: tuple[Path, str, str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, first, _, tag = made
    loaded(folder, "code", capsys)
    loaded(folder, "tags", capsys)
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), "--json", "release", "audit", tag])
    out, err = capsys.readouterr()
    report = json.loads(out)
    assert (code, report.get("repository"), report["off_branch"]) == (1, first, 0), err
    assert [row["Status"] for row in report["rows"]] == ["unauthorized"]
