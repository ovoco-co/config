"""Running one gate step: its commands, its log, and its pass or fail."""

import os
import shutil
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from kitcore.gate.lfs import lfs_hits
from kitcore.gate.settings import Step
from kitcore.gate.writers import package_modules, writer_hits


@dataclass(frozen=True)
class StepResult:
    """A step's outcome, pass or fail, the one-line reason for a fail, and its log's path."""

    name: str
    outcome: str
    reason: str
    log: Path


def _compare(step: Step, python: str, folder: Path, env: dict[str, str], log: Path) -> StepResult:
    """Run a compare step's command and compare its output, line by line, with its file."""
    words = [python if word == "{python}" else word for word in step.commands[0]]
    done = subprocess.run(words, cwd=folder, env=env, capture_output=True, text=True)
    log.write_text(done.stdout + done.stderr, encoding="utf-8")
    if done.returncode != 0:
        return StepResult(step.name, "fail", f"exit code {done.returncode}", log)
    expected = (folder / step.compare_with).read_text(encoding="utf-8").splitlines()
    if done.stdout.splitlines() != expected:
        return StepResult(step.name, "fail", f"the output differs from {step.compare_with}", log)
    return StepResult(step.name, "pass", "", log)


def _tracked(folder: Path, size: int) -> dict[str, bytes]:
    """Return the start of each file git tracks in the folder, with .gitattributes files whole."""
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=folder, capture_output=True, check=True
    ).stdout.decode("utf-8")
    files: dict[str, bytes] = {}
    for path in filter(None, listed.split("\0")):
        whole = path.rsplit("/", 1)[-1] == ".gitattributes"
        with (folder / path).open("rb") as file:
            files[path] = file.read() if whole else file.read(size)
    return files


def _found(step: Step, hits: list[str], log: Path) -> StepResult:
    """Return a check step's result: a fail naming the first hit, with every hit in the log."""
    log.write_text("".join(f"{hit}\n" for hit in hits), encoding="utf-8")
    return StepResult(step.name, "fail" if hits else "pass", hits[0] if hits else "", log)


def run_step(
    step: Step,
    python: str,
    folder: Path,
    logs: Path,
    environ: Mapping[str, str] | None = None,
    package: str = "",
    writers: tuple[str, ...] = (),
) -> StepResult:
    """Run a step's commands in the repository folder and return its result."""
    env = {**(os.environ if environ is None else environ), **step.env}
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / f"{step.name}.log"
    if step.tool and shutil.which(step.tool) is None:
        reason = f"{step.tool} is not installed"
        log.write_text(reason + "\n", encoding="utf-8")
        return StepResult(step.name, "fail", reason, log)
    if step.kind == "compare":
        return _compare(step, python, folder, env, log)
    if step.kind == "lfs":
        return _found(step, lfs_hits(_tracked(folder, 512)), log)
    if step.kind == "writers":
        own = (step.package, step.writers) if step.package else (package, writers)
        return _found(step, writer_hits(package_modules(folder, own[0]), own[1]), log)
    reason = ""
    output = b""
    for command in step.commands:
        words = [python if word == "{python}" else word for word in command]
        done = subprocess.run(
            words, cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
        output += done.stdout
        if done.returncode != 0:
            reason = f"exit code {done.returncode}"
            break
    log.write_bytes(output)
    return StepResult(step.name, "fail" if reason else "pass", reason, log)
