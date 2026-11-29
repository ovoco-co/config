import shutil
import sys
from pathlib import Path

import pytest
from kitcore.gate.settings import Step
from kitcore.gate.steps import run_step


def step(*commands: tuple[str, ...], **fields: object) -> Step:
    return Step(name="probe", commands=commands, **fields)  # type: ignore[arg-type]


def test_exit_zero_passes(tmp_path: Path) -> None:
    result = run_step(step(("{python}", "-c", "pass")), sys.executable, tmp_path, tmp_path / "ev")
    assert (result.name, result.outcome, result.reason) == ("probe", "pass", "")


def test_nonzero_fails_with_code(tmp_path: Path) -> None:
    probe = step(("{python}", "-c", "import sys; sys.exit(3)"))
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev")
    assert (result.outcome, result.reason) == ("fail", "exit code 3")


def test_missing_tool_fails(tmp_path: Path) -> None:
    marker = tmp_path / "ran"
    probe = step(
        ("{python}", "-c", f"open(r'{marker}', 'w').close()"), tool="no-such-tool-for-the-gate"
    )
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev")
    assert (result.outcome, result.reason) == ("fail", "no-such-tool-for-the-gate is not installed")
    assert "no-such-tool-for-the-gate is not installed" in result.log.read_text(encoding="utf-8")
    assert not marker.exists()


def test_python_placeholder_only(tmp_path: Path) -> None:
    probe = step(("{python}", "-c", "import sys; print(sys.argv[1:])", "{python}x", "a{python}"))
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev")
    assert result.log.read_text(encoding="utf-8").strip() == "['{python}x', 'a{python}']"


def test_env_added(tmp_path: Path) -> None:
    probe = step(
        ("{python}", "-c", "import os; print(os.environ['GATE_PROBE'])"), env={"GATE_PROBE": "core"}
    )
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev")
    assert result.outcome == "pass"
    assert result.log.read_text(encoding="utf-8").strip() == "core"


def test_compare_equal_and_different(tmp_path: Path) -> None:
    (tmp_path / "Records.md").write_text("one\ntwo\n", encoding="utf-8")
    command = ("{python}", "-c", "print('one'); print('two')")
    same = step(command, kind="compare", compare_with="Records.md")
    assert run_step(same, sys.executable, tmp_path, tmp_path / "ev").outcome == "pass"
    (tmp_path / "Records.md").write_text("one\n", encoding="utf-8")
    result = run_step(same, sys.executable, tmp_path, tmp_path / "ev")
    assert (result.outcome, result.reason) == ("fail", "the output differs from Records.md")


def test_log_and_first_failure(tmp_path: Path) -> None:
    probe = step(
        ("{python}", "-c", "import sys; print('first'); sys.exit(2)"),
        ("{python}", "-c", "print('second')"),
    )
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev")
    assert result.log == tmp_path / "ev" / "probe.log"
    assert (result.outcome, result.reason) == ("fail", "exit code 2")
    assert result.log.read_text(encoding="utf-8").split() == ["first"]


def test_integration_checks_first(tmp_path: Path) -> None:
    marker = tmp_path / "ran"
    probe = step(
        ("{python}", "-c", f"open('{marker.as_posix()}', 'w').close()"), kind="integration"
    )
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev", environ={})
    assert result.outcome == "fail"
    assert result.reason == "CM_TEST_ENV is not set; it names the test area file"
    assert not marker.exists()
    area = tmp_path / "test.env"
    area.write_text('TEST_SECRETS="GATE_PROBE_SECRET"\nGATE_AREA_VALUE=from-the-area\n', "utf-8")
    shown = step(
        ("{python}", "-c", "import os; print(os.environ['GATE_AREA_VALUE'])"), kind="integration"
    )
    environ = {"CM_TEST_ENV": str(area), "GATE_PROBE_SECRET": "x", "PATH": ""}
    result = run_step(shown, sys.executable, tmp_path, tmp_path / "ev", environ=environ)
    assert result.outcome == "pass", result.log.read_text(encoding="utf-8")
    assert result.log.read_text(encoding="utf-8").strip() == "from-the-area"


def test_integration_log_masks_secrets(tmp_path: Path) -> None:
    area = tmp_path / "test.env"
    area.write_text('TEST_SECRETS="GATE_PROBE_SECRET"\n', encoding="utf-8")
    shown = step(
        ("{python}", "-c", "import os; print('value:', os.environ['GATE_PROBE_SECRET'])"),
        kind="integration",
    )
    environ = {"CM_TEST_ENV": str(area), "GATE_PROBE_SECRET": "made-up-probe-value", "PATH": ""}
    result = run_step(shown, sys.executable, tmp_path, tmp_path / "ev", environ=environ)
    text = result.log.read_text(encoding="utf-8")
    assert "made-up-probe-value" not in text
    assert text.strip() == "value: <secret GATE_PROBE_SECRET>"


def test_other_steps_get_no_secret(tmp_path: Path) -> None:
    area = tmp_path / "test.env"
    area.write_text('TEST_SECRETS="GATE_PROBE_SECRET"\n', encoding="utf-8")
    environ = {"CM_TEST_ENV": str(area), "GATE_PROBE_SECRET": "made-up-env-value", "PATH": ""}
    shown = step(
        ("{python}", "-c", "import os; print(os.environ.get('GATE_PROBE_SECRET', 'absent'))"),
        ("{python}", "-c", "print('echo made-up-env-value')"),
    )
    result = run_step(shown, sys.executable, tmp_path, tmp_path / "ev", environ=environ)
    assert result.log.read_text(encoding="utf-8").split() == [
        "absent",
        "echo",
        "<secret",
        "GATE_PROBE_SECRET>",
    ]


def test_pytest_step_checks_skips(tmp_path: Path) -> None:
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_probe.py").write_text(
        "import pytest\n\n\ndef test_seeded():\n    pytest.skip('seeded')\n", encoding="utf-8"
    )
    probe = step(("{python}", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"), pytest=True)
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev")
    assert result.outcome == "fail"
    assert result.reason == "tests/test_probe.py::test_seeded skipped: seeded, not in allowed-skips"
    allowed = {"tests/test_probe.py::test_seeded": "seeded on purpose"}
    assert run_step(probe, sys.executable, tmp_path, tmp_path / "ev", allowed=allowed).outcome == (
        "pass"
    )
    (tests / "test_probe.py").write_text("", encoding="utf-8")
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev")
    assert (result.outcome, result.reason) == ("fail", "no tests collected")


def test_a_pytest_step_has_a_temp_folder_of_its_own_and_removes_it_after(tmp_path: Path) -> None:
    tests = tmp_path / "tests"
    tests.mkdir()
    seen = tmp_path / "seen.txt"
    (tests / "test_probe.py").write_text(
        "from pathlib import Path\n\n\ndef test_where(tmp_path):\n"
        f"    Path(r'{seen}').write_text(str(tmp_path), encoding='utf-8')\n",
        encoding="utf-8",
    )
    probe = step(("{python}", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"), pytest=True)
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev")
    assert result.outcome == "pass", result.log.read_text(encoding="utf-8")
    where = Path(seen.read_text(encoding="utf-8"))
    roots = [folder for folder in where.parents if folder.name.startswith("kit-gate-")]
    assert len(roots) == 1
    assert not roots[0].exists()


def test_a_pytest_step_removes_a_read_only_file_its_tests_left(tmp_path: Path) -> None:
    tests = tmp_path / "tests"
    tests.mkdir()
    seen = tmp_path / "seen.txt"
    (tests / "test_probe.py").write_text(
        "import os, stat\nfrom pathlib import Path\n\n\ndef test_git_object(tmp_path):\n"
        "    kept = tmp_path / 'object'\n    kept.write_text('git', encoding='utf-8')\n"
        "    os.chmod(kept, stat.S_IREAD)\n"
        f"    Path(r'{seen}').write_text(str(tmp_path), encoding='utf-8')\n",
        encoding="utf-8",
    )
    probe = step(("{python}", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"), pytest=True)
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev")
    assert result.outcome == "pass", result.log.read_text(encoding="utf-8")
    where = Path(seen.read_text(encoding="utf-8"))
    roots = [folder for folder in where.parents if folder.name.startswith("kit-gate-")]
    assert not roots[0].exists()


def test_a_pytest_step_fails_naming_a_temp_folder_it_could_not_remove(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(shutil, "rmtree", lambda path, **_: None)
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_probe.py").write_text("def test_nothing():\n    pass\n", encoding="utf-8")
    probe = step(("{python}", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"), pytest=True)
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev")
    assert result.outcome == "fail"
    assert result.reason.startswith("left its temp folder ")
    assert "kit-gate-" in result.reason
    assert result.reason in result.log.read_text(encoding="utf-8")
    left = Path(result.reason.removeprefix("left its temp folder "))
    monkeypatch.undo()
    shutil.rmtree(left)
    assert not left.exists()


def test_a_writers_step_checks_its_own_package_against_its_own_list(tmp_path: Path) -> None:
    folder = tmp_path / "cmdb" / "cmdbkit"
    folder.mkdir(parents=True)
    write = 'import pytds\nSQL = "INSERT INTO t VALUES (1)"\n'
    (folder / "load.py").write_text(write, encoding="utf-8")
    (folder / "stray.py").write_text(write, encoding="utf-8")
    probe = Step(
        "cmdb-writers",
        (),
        kind="writers",
        package="cmdb/cmdbkit",
        writers=("cmdb/cmdbkit/load.py",),
    )
    result = run_step(probe, sys.executable, tmp_path, tmp_path / "ev", package="cmkit")
    assert result.outcome == "fail"
    assert "cmdb/cmdbkit/stray.py:2: INSERT" in result.log.read_text(encoding="utf-8")
    assert "load.py" not in result.log.read_text(encoding="utf-8")
