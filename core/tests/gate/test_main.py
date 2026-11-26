import io
import json
from pathlib import Path

from kitcore.gate.__main__ import main

SETTINGS = """
[tool.kit-gate]
package = "probe"

[[tool.kit-gate.steps]]
name = "format"
commands = [["{python}", "-m", "ruff", "format", "--check", "probe"]]

[[tool.kit-gate.steps]]
name = "types"
commands = [["{python}", "-m", "mypy"], ["{python}", "-m", "mypy", "--strict", "internal"]]
"""


def fake_git(words: list[str]) -> str:
    """Stand in for git: the starting commit, the branch, and nothing for add and commit."""
    return {"rev-parse": "abc1234", "branch": "main"}.get(words[0], "")


def repository(folder: Path, text: str = SETTINGS) -> Path:
    (folder / "pyproject.toml").write_text(text, encoding="utf-8")
    return folder


def test_help_lists_steps(tmp_path: Path) -> None:
    out = io.StringIO()
    assert main(["--repository", str(repository(tmp_path)), "--help"], out=out) == 0
    lines = out.getvalue().splitlines()
    assert "  format       {python} -m ruff format --check probe" in lines
    assert "  types        {python} -m mypy ; {python} -m mypy --strict internal" in lines


PROBE = """
[tool.kit-gate]
package = "probe"

[[tool.kit-gate.steps]]
name = "probe"
commands = [["{python}", "-c", "print('hello from the step')"]]

[[tool.kit-gate.steps]]
name = "broken"
commands = [["{python}", "-c", "import sys; sys.exit(4)"]]
"""


def test_one_step_records_nothing(tmp_path: Path) -> None:
    out = io.StringIO()
    folder = repository(tmp_path, PROBE)
    assert main(["--repository", str(folder), "step", "probe"], out=out) == 0
    assert "hello from the step" in out.getvalue()
    assert not (folder / "evidence").exists()


def test_unknown_step_exit_2(tmp_path: Path) -> None:
    out = io.StringIO()
    folder = repository(tmp_path, PROBE)
    assert main(["--repository", str(folder), "step", "nothing"], out=out) == 2
    assert "no step named nothing; the steps are probe, broken" in out.getvalue()


def marker_steps(marker: Path) -> str:
    return (
        '[tool.kit-gate]\npackage = "probe"\n\n[[tool.kit-gate.steps]]\nname = "probe"\n'
        f'commands = [["{{python}}", "-c", "open(\'{marker.as_posix()}\', \'w\').close()"]]\n'
    )


def test_refused_tree_exit_2(tmp_path: Path) -> None:
    out = io.StringIO()
    marker = tmp_path / "ran"
    folder = repository(tmp_path, marker_steps(marker))
    code = main(["--repository", str(folder)], out=out, status=lambda _: " M cmkit/cli.py\n")
    assert code == 2
    assert "cmkit/cli.py" in out.getvalue()
    assert not marker.exists()


def two_markers(first: Path, second: Path, exit_code: int = 0) -> str:
    return (
        '[tool.kit-gate]\npackage = "probe"\n\n'
        '[[tool.kit-gate.steps]]\nname = "first"\n'
        f'commands = [["{{python}}", "-c", "open(\'{first.as_posix()}\', \'w\').close()"]]\n\n'
        '[[tool.kit-gate.steps]]\nname = "second"\n'
        f'commands = [["{{python}}", "-c", "open(\'{second.as_posix()}\', \'w\').close(); '
        f'import sys; sys.exit({exit_code})"]]\n'
    )


def test_all_pass_exit_0(tmp_path: Path) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    folder = repository(tmp_path, two_markers(first, second))
    assert (
        main(["--repository", str(folder)], out=io.StringIO(), status=lambda _: "", git=fake_git)
        == 0
    )
    assert first.exists() and second.exists()


def test_one_fail_exit_1(tmp_path: Path) -> None:
    out = io.StringIO()
    folder = repository(tmp_path, two_markers(tmp_path / "first", tmp_path / "second", 5))
    assert main(["--repository", str(folder)], out=out, status=lambda _: "", git=fake_git) == 1
    assert "FAIL: exit code 5" in out.getvalue()


def test_build_output_reported_before_the_steps(tmp_path: Path) -> None:
    out = io.StringIO()
    marker = tmp_path / "ran"
    text = marker_steps(marker).replace(
        'package = "probe"\n', 'package = "probe"\nbuild-output = ["build"]\n', 1
    )
    folder = repository(tmp_path, text)
    listed = "!! build/\n!! .venv/\n"
    code = main(
        ["--repository", str(folder)],
        out=out,
        status=lambda _: "",
        git=fake_git,
        ignored=lambda _: listed,
    )
    lines = out.getvalue().splitlines()
    assert code == 0 and marker.exists()
    assert lines[:2] == ["Build output a step would read, which no commit holds:", "  build"]
    assert lines[2] == "== probe"


def test_json_fields(tmp_path: Path) -> None:
    out = io.StringIO()
    folder = repository(tmp_path, two_markers(tmp_path / "first", tmp_path / "second", 5))
    assert (
        main(["--repository", str(folder), "--json"], out=out, status=lambda _: "", git=fake_git)
        == 1
    )
    run = json.loads(out.getvalue())
    assert (run["commit"], run["branch"]) == ("abc1234", "main")
    assert run["result"] == "fail"
    assert run["system"] in {"Windows", "Linux", "Darwin"}
    assert run["python"].count(".") == 2
    assert run["steps"] == [
        {"name": "first", "outcome": "pass", "reason": ""},
        {"name": "second", "outcome": "fail", "reason": "exit code 5"},
    ]


def test_console_encoding(tmp_path: Path) -> None:
    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    steps = (
        '[tool.kit-gate]\npackage = "probe"\n\n[[tool.kit-gate.steps]]\nname = "probe"\n'
        'commands = [["{python}", "-c", '
        "\"import sys; sys.stdout.buffer.write('\\u2714 ok'.encode())\"]]\n"
    )
    folder = repository(tmp_path, steps)
    assert main(["--repository", str(folder), "step", "probe"], out=out) == 0
    out.flush()
    assert out.buffer.getvalue().splitlines() == [b"? ok", b"== probe", b"   pass"]


def test_log_not_utf8(tmp_path: Path) -> None:
    out = io.StringIO()
    steps = (
        '[tool.kit-gate]\npackage = "probe"\n\n[[tool.kit-gate.steps]]\nname = "probe"\n'
        'commands = [["{python}", "-c", '
        "\"import sys; sys.stdout.buffer.write(bytes([0x92]) + b' quote')\"]]\n"
    )
    folder = repository(tmp_path, steps)
    assert main(["--repository", str(folder), "step", "probe"], out=out) == 0
    assert out.getvalue().splitlines() == ["� quote", "== probe", "   pass"]


def test_one_step_shows_its_result(tmp_path: Path) -> None:
    out = io.StringIO()
    folder = repository(tmp_path, PROBE)
    assert main(["--repository", str(folder), "step", "broken"], out=out) == 1
    assert out.getvalue().splitlines()[-2:] == ["== broken", "   FAIL: exit code 4"]


def test_push_job_runs_through_main(tmp_path: Path) -> None:
    out = io.StringIO()
    folder = repository(tmp_path)
    code = main(
        ["--repository", str(folder), "push-job", "--dry-run"],
        out=out,
        git=fake_git,
        service=lambda: "Running",
    )
    assert code == 0
    assert out.getvalue() == "dry run: would run git push ado source, which queues the job\n"
