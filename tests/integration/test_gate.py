import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

TOP = Path(__file__).resolve().parents[2]
PASS = '[[tool.kit-gate.steps]]\nname = "probe"\ncommands = [["{python}", "-c", "pass"]]\n'


def git(folder: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=True)
    return done.stdout.strip()


@pytest.fixture(scope="module")
def environment() -> Path:
    # the repository's own environment, which has pytest and kit-core for the steps to run
    return TOP / ".venv"


def repository(
    tmp_path: Path, environment: Path, steps: str, files: dict[str, str] | None = None
) -> Path:
    folder = tmp_path / "repository"
    folder.mkdir()
    git(folder, "init", "-q", "-b", "main")
    git(folder, "config", "user.email", "gate@example.com")
    git(folder, "config", "user.name", "Gate Test")
    (folder / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    (folder / "check.py").write_text((TOP / "check.py").read_text(encoding="utf-8"), "utf-8")
    (folder / "pyproject.toml").write_text(
        '[tool.kit-gate]\npackage = "probe"\n\n' + steps, encoding="utf-8"
    )
    for name, text in (files or {}).items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    _link(environment, folder / ".venv")
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", "start")
    return folder


def _link(source: Path, target: Path) -> None:
    # Windows makes a symbolic link only in Developer Mode, so a junction stands in there
    if sys.platform == "win32":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(target), str(source)], check=True, capture_output=True
        )
    else:
        target.symlink_to(source, target_is_directory=True)


def check(folder: Path, **extra: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(TOP / "core"), **extra}
    return subprocess.run(
        [sys.executable, "check.py"], cwd=folder, env=env, capture_output=True, text=True
    )


def runs(folder: Path) -> list[Path]:
    return sorted((folder / "evidence").glob("*")) if (folder / "evidence").exists() else []


def test_clean_commit_passes(tmp_path: Path, environment: Path) -> None:
    folder = repository(tmp_path, environment, PASS)
    done = check(folder)
    assert done.returncode == 0, done.stdout + done.stderr
    [run] = runs(folder)
    assert (run / "probe.log").is_file()


def test_uncommitted_change_refused(tmp_path: Path, environment: Path) -> None:
    folder = repository(tmp_path, environment, PASS)
    (folder / "pyproject.toml").write_text("changed\n", encoding="utf-8")
    done = check(folder)
    assert done.returncode == 2
    assert "pyproject.toml" in done.stdout + done.stderr
    assert runs(folder) == []


def test_missing_tool_fails_step(tmp_path: Path, environment: Path) -> None:
    steps = PASS.replace('name = "probe"', 'name = "probe"\ntool = "no-such-tool-for-the-gate"')
    folder = repository(tmp_path, environment, steps)
    done = check(folder)
    assert done.returncode == 1
    [run] = runs(folder)
    assert "no-such-tool-for-the-gate" in (run / "probe.log").read_text(encoding="utf-8")


def test_pass_is_committed_alone(tmp_path: Path, environment: Path) -> None:
    folder = repository(tmp_path, environment, PASS)
    assert check(folder).returncode == 0
    [run] = runs(folder)
    assert git(folder, "log", "-1", "--format=%s") == f"Gate run {run.name} of main: pass"
    changed = git(folder, "show", "--name-only", "--format=", "HEAD").splitlines()
    assert changed and all(path.startswith(f"evidence/{run.name}/") for path in changed)


def test_run_names_starting_commit(tmp_path: Path, environment: Path) -> None:
    steps = PASS + (
        '\n[[tool.kit-gate.steps]]\nname = "lands"\n'
        'commands = [["git", "commit", "-q", "--allow-empty", "-m", "landed"]]\n'
    )
    folder = repository(tmp_path, environment, steps)
    start = git(folder, "rev-parse", "--short", "HEAD")
    check(folder)
    [run] = runs(folder)
    assert f"commit: {start}" in (run / "run.txt").read_text(encoding="utf-8").splitlines()


def test_fail_is_committed_and_exits_1(tmp_path: Path, environment: Path) -> None:
    steps = PASS.replace('"-c", "pass"', '"-c", "import sys; sys.exit(3)"')
    folder = repository(tmp_path, environment, steps)
    done = check(folder)
    assert done.returncode == 1
    [run] = runs(folder)
    assert git(folder, "log", "-1", "--format=%s") == f"Gate run {run.name} of main: fail"


INTEGRATION = (
    '[[tool.kit-gate.steps]]\nname = "integration"\nkind = "integration"\n'
    'commands = [["{python}", "-c", "pass"]]\n'
)


def test_missing_test_area_fails(tmp_path: Path, environment: Path) -> None:
    folder = repository(tmp_path, environment, INTEGRATION)
    missing = tmp_path / "no-test-area.env"
    done = check(folder, CM_TEST_ENV=str(missing))
    assert done.returncode == 1
    assert f"no test area file at {missing}" in done.stdout


def test_unset_secret_fails_by_name(tmp_path: Path, environment: Path) -> None:
    folder = repository(tmp_path, environment, INTEGRATION)
    area = tmp_path / "test.env"
    area.write_text('TEST_SECRETS="GATE_PROBE_SECRET"\n', encoding="utf-8")
    done = check(folder, CM_TEST_ENV=str(area), GATE_PROBE_SECRET="")
    assert done.returncode == 1
    assert "secret GATE_PROBE_SECRET is not set" in done.stdout


SKIPPING = """
[[tool.kit-gate.steps]]
name = "unit"
commands = [["{python}", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]]
pytest = true
"""


def test_unlisted_skip_fails(tmp_path: Path, environment: Path) -> None:
    test = "import pytest\n\n\ndef test_seeded():\n    pytest.skip('seeded')\n"
    folder = repository(tmp_path, environment, SKIPPING, {"tests/test_probe.py": test})
    done = check(folder)
    assert done.returncode == 1
    assert "tests/test_probe.py::test_seeded skipped: seeded" in done.stdout


def test_empty_parameter_set_fails(tmp_path: Path, environment: Path) -> None:
    test = (
        "import pytest\n\n\n@pytest.mark.parametrize('case', [])\ndef test_none(case):\n    pass\n"
    )
    settings = '[tool.pytest.ini_options]\nempty_parameter_set_mark = "fail_at_collect"\n\n'
    folder = repository(tmp_path, environment, settings + SKIPPING, {"tests/test_probe.py": test})
    done = check(folder)
    assert done.returncode == 1
    [run] = runs(folder)
    assert "test_none" in (run / "unit.log").read_text(encoding="utf-8")


def test_windows_credential_reads_the_credential_manager() -> None:
    from kitcore.gate.secrets import windows_credential

    target = "kits-gate/GATE_PROBE_INTEGRATION"
    if sys.platform != "win32":
        assert windows_credential(target) is None
        return
    stored = subprocess.run(
        ["cmdkey", f"/generic:{target}", "/user:GATE_PROBE", "/pass:made-up-probe-value"],
        capture_output=True,
    )
    assert stored.returncode == 0
    try:
        assert windows_credential(target) == "made-up-probe-value"
    finally:
        subprocess.run(["cmdkey", f"/delete:{target}"], capture_output=True)
    assert windows_credential(target) is None


def test_workspace_write_fails(tmp_path: Path, environment: Path) -> None:
    workspace = tmp_path / "real-workspace"
    workspace.mkdir()
    test = (
        "from pathlib import Path\n\n\ndef test_writes_there():\n"
        f"    Path('{workspace.as_posix()}/record.db').write_text('x')\n"
    )
    folder = repository(tmp_path, environment, SKIPPING, {"tests/test_probe.py": test})
    done = check(folder, CM_WORKSPACE=str(workspace))
    assert done.returncode == 1
    assert "tests/test_probe.py::test_writes_there" in done.stdout
    assert "real-workspace" in done.stdout


WRITERS = '[[tool.kit-gate.steps]]\nname = "writers"\nkind = "writers"\ncommands = []\n'


def test_unlisted_writer_fails(tmp_path: Path, environment: Path) -> None:
    module = (
        "import pytds\n\n\n"
        'def load(cursor):\n    cursor.execute("INSERT INTO cm.part VALUES (1)")\n'
    )
    folder = repository(tmp_path, environment, WRITERS, {"probe/load.py": module})
    done = check(folder)
    assert done.returncode == 1
    assert "probe/load.py:5" in done.stdout


LFS = '[[tool.kit-gate.steps]]\nname = "lfs"\nkind = "lfs"\ncommands = []\n'


def test_lfs_rule_fails(tmp_path: Path, environment: Path) -> None:
    folder = repository(tmp_path, environment, LFS, {".gitattributes": "*.bin filter=lfs\n"})
    done = check(folder)
    assert done.returncode == 1
    assert "*.bin filter=lfs" in done.stdout
