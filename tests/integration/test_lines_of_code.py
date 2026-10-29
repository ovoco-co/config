"""The line counts of a pull request the test completes on the evaluation server."""

import base64
import json
import os
import subprocess
import time
from pathlib import Path

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from cmkit.record import store
from tests.integration.test_unit_test_audit import Repository

pytestmark = pytest.mark.integration


def test_the_files_load_counts_a_merge_commit_as_git_does(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    found = settings_module.load(Path(os.environ["CM_TEST_WORKSPACE"]))
    token = os.environ[found.token_variable]
    repository = Repository(
        tmp_path / "work", found, token, f"cmkit-lines-{time.strftime('%Y%m%d%H%M%S')}"
    )
    try:
        repository.branch("change")
        (tmp_path / "work" / "src").mkdir()
        (tmp_path / "work" / "src" / "route.py").write_text("".join(f"{n}\n" for n in range(12)))
        (tmp_path / "work" / "base.txt").write_text("base\nmore\n")
        repository.git("add", "src", "base.txt")
        repository.commit("route")
        repository.push("change")
        pull_request = repository.pull_request("change", "lines of code test")
        repository.complete(pull_request)
        clone = tmp_path / "clone"
        header = "Authorization: Basic " + base64.b64encode(f":{token}".encode()).decode()
        subprocess.run(
            [
                "git",
                "-c",
                f"http.extraHeader={header}",
                "clone",
                "-q",
                "--depth",
                "1",
                "--branch",
                "develop",
                repository.url,
                str(clone),
            ],
            check=True,
        )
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
            f'clone = "{clone.as_posix()}"\n'
            '[tracked_files]\nfolders = ["src"]\n[tracked_files.languages]\n"Python" = [".py"]\n'
        )
        base = ["--workspace", str(folder)]
        assert cli.main([*base, "record", "create"]) == 0
        assert cli.main([*base, "record", "load", "code"]) == 0
        assert cli.main([*base, "record", "load", "files"]) == 0
        with store.connect(folder) as db:
            merge = str(
                db.execute(
                    "SELECT merge_commit FROM pull_request WHERE id = ?", (pull_request,)
                ).fetchone()[0]
            )
            kept = dict(
                (str(path), (added, removed))
                for path, added, removed in db.execute(
                    "SELECT path, lines_added, lines_removed FROM commit_file WHERE commit_id = ?",
                    (merge,),
                )
            )
        repository.git(
            "-c", f"http.extraHeader={repository.header}", "fetch", "-q", repository.url, "develop"
        )
        shown = repository.git("show", "--numstat", "--format=", merge)
        by_git = {
            path: (int(added), int(removed))
            for added, removed, path in (line.split("\t") for line in shown.split("\n") if line)
        }
        assert kept == by_git
        assert kept["src/route.py"] == (12, 0) and kept["base.txt"] == (1, 0)
        capsys.readouterr()
        today = time.strftime("%Y-%m-%d", time.gmtime())
        code = cli.main([*base, "--json", "status", "lines", "--period", f"{today}:{today}"])
        rows = json.loads(capsys.readouterr().out)["rows"]
        assert code == 0
        assert {
            "Class": "source",
            "Language": "Python",
            "Files": 1,
            "Added": 12,
            "Removed": 0,
        } in rows
        assert {"Class": "outside", "Language": "", "Files": 2, "Added": "", "Removed": ""} in rows
    finally:
        repository.delete()
