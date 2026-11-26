"""The record of a gate run: its run.txt and the commit that holds the run's folder alone."""

from collections.abc import Callable
from datetime import UTC, datetime

from kitcore.gate.steps import StepResult


def stamp_of(now: datetime) -> str:
    """Return a run's stamp, the UTC time as YYYYMMDD-HHMMSS, as the earlier runs are named."""
    return now.astimezone(UTC).strftime("%Y%m%d-%H%M%S")


def run_text(
    commit: str, branch: str, stamp: str, system: str, python: str, results: list[StepResult]
) -> str:
    """Return the text of a run's run.txt, in the order the run record's contract gives."""
    passed = all(result.outcome == "pass" for result in results)
    steps = ", ".join(f"{result.name} {result.outcome}" for result in results)
    lines = [
        f"commit: {commit}",
        f"branch: {branch}",
        f"when: {stamp}",
        f"result: {'pass' if passed else 'fail'}",
        f"system: {system}",
        f"python: {python}",
        f"steps: {steps}",
    ]
    lines += [f"fail {r.name}: {r.reason}" for r in results if r.outcome != "pass"]
    return "\n".join(lines) + "\n"


def commit_run(
    stamp: str,
    branch: str,
    passed: bool,
    trailers: list[str],
    git: Callable[[list[str]], object],
    job: bool = False,
) -> None:
    """Commit the run's folder alone, with the message the earlier gate runs were committed with."""
    if job:  # the pipeline job's run is kept by the pipeline, not committed
        return
    folder = f"evidence/{stamp}"
    message = f"Gate run {stamp} of {branch}: {'pass' if passed else 'fail'}"
    git(["add", "--", folder])
    extra = [word for trailer in trailers for word in ("--trailer", trailer)]
    git(["commit", "-q", "-m", message, *extra, "--", folder])
