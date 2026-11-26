from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

from kitcore.gate.record import commit_run, run_text, stamp_of
from kitcore.gate.steps import StepResult


def result(name: str, outcome: str = "pass", reason: str = "") -> StepResult:
    return StepResult(name, outcome, reason, Path(f"{name}.log"))


def test_run_txt_fields() -> None:
    text = run_text(
        "3c982b0b",
        "source",
        "20261123-052618",
        "Windows",
        "3.14.3",
        [result("format"), result("unit")],
    )
    assert text.splitlines() == [
        "commit: 3c982b0b",
        "branch: source",
        "when: 20261123-052618",
        "result: pass",
        "system: Windows",
        "python: 3.14.3",
        "steps: format pass, unit pass",
    ]


def test_fail_line() -> None:
    results = [result("format"), result("unit", "fail", "exit code 1")]
    text = run_text("3c982b0b", "source", "20261123-052618", "Windows", "3.14.3", results)
    assert text.splitlines()[3] == "result: fail"
    assert text.splitlines()[-1] == "fail unit: exit code 1"


def test_stamp_form() -> None:
    assert stamp_of(datetime(2026, 11, 23, 5, 26, 18, tzinfo=UTC)) == "20261123-052618"
    eastern = timezone(timedelta(hours=-5))
    assert stamp_of(datetime(2026, 11, 23, 0, 26, 18, tzinfo=eastern)) == "20261123-052618"


def test_commit_paths_and_message() -> None:
    calls: list[list[str]] = []
    trailer = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
    commit_run("20261123-052618", "source", True, [trailer], calls.append)
    assert calls == [
        ["add", "--", "evidence/20261123-052618"],
        [
            "commit",
            "-q",
            "-m",
            "Gate run 20261123-052618 of source: pass",
            "--trailer",
            trailer,
            "--",
            "evidence/20261123-052618",
        ],
    ]
    calls.clear()
    commit_run("20261123-052618", "source", False, [], calls.append)
    assert calls[1][3] == "Gate run 20261123-052618 of source: fail"


def test_job_no_commit() -> None:
    calls: list[list[str]] = []
    commit_run("20261123-052618", "source", True, [], calls.append, job=True)
    assert calls == []
