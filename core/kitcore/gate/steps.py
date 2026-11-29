"""Running one gate step: its commands, its log, and its pass or fail."""

import json
import os
import shutil
import stat
import subprocess
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from kitcore.gate.lfs import lfs_hits
from kitcore.gate.secrets import gather
from kitcore.gate.settings import Step
from kitcore.gate.skips import skip_problem
from kitcore.gate.testarea import check_area, parse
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


def _masked(output: bytes, secrets: list[tuple[str, str]]) -> bytes:
    """Return a step's output with each secret's value replaced by <secret NAME>."""
    for name, value in sorted(secrets, key=lambda item: -len(item[1])):
        output = output.replace(value.encode("utf-8"), f"<secret {name}>".encode())
    return output


def _named_secrets(env: Mapping[str, str]) -> tuple[str, ...]:
    """Return the secrets the test area file names in TEST_SECRETS, or none without the file."""
    path = Path(env.get("CM_TEST_ENV", ""))
    if not env.get("CM_TEST_ENV") or not path.is_file():
        return ()
    return tuple(parse(path.read_text(encoding="utf-8")).get("TEST_SECRETS", "").split())


def _with_guard(words: list[str]) -> list[str]:
    """Return a pytest command with the gate's plugin loaded after the word pytest."""
    if "pytest" not in words:
        return words
    at = words.index("pytest") + 1
    return [*words[:at], "-p", "kitcore.gate.guard", *words[at:]]


def run_step(
    step: Step,
    python: str,
    folder: Path,
    logs: Path,
    environ: Mapping[str, str] | None = None,
    allowed: dict[str, str] | None = None,
    job: bool = False,
    package: str = "",
    writers: tuple[str, ...] = (),
) -> StepResult:
    """Run a step's commands in the repository folder and return its result."""
    env = {**(os.environ if environ is None else environ), **step.env}
    # the secrets the test area names reach only the integration step, and no log shows their values
    hidden = {name: env.pop(name) for name in _named_secrets(env) if env.get(name)}
    masks = list(hidden.items())
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / f"{step.name}.log"
    record = logs / f"{step.name}-skips.json"
    writes = logs / f"{step.name}-writes.json"
    if step.pytest:
        env["KIT_GATE_SKIPS"] = str(record)
        env["KIT_GATE_WRITES"] = str(writes)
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
    if step.kind == "integration":
        # the test area and its secrets are checked before any test runs, and fail by name
        area, problem = check_area(env)
        if area is not None:
            secrets, problem = gather(area.secret_names, {**env, **hidden}, job=job)
            env.update(area.variables)
            env.update(secrets)
            masks += list(secrets.items())
        if problem:
            log.write_text(problem + "\n", encoding="utf-8")
            return StepResult(step.name, "fail", problem, log)
    reason = ""
    code = 0
    output = b""
    # a temp folder of the step's own, since on Windows a pytest cannot remove the folders another
    # pytest of the same user is using in the shared one
    temproot = Path(tempfile.mkdtemp(prefix="kit-gate-")) if step.pytest else None
    if temproot is not None:
        env["PYTEST_DEBUG_TEMPROOT"] = str(temproot)
    try:
        for command in step.commands:
            words = [python if word == "{python}" else word for word in command]
            if step.pytest:
                words = _with_guard(words)
            done = subprocess.run(
                words, cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
            )
            output += done.stdout
            code = done.returncode
            if code != 0:
                reason = f"exit code {code}"
                break
    finally:
        if temproot is not None:
            # Git writes its object files read-only, and Windows refuses to delete a read-only
            # file, so the handler makes each one writable and deletes it again
            shutil.rmtree(temproot, onexc=_writable_again)
    if temproot is not None and temproot.exists():
        reason = reason or f"left its temp folder {temproot}"
        output += f"\n{reason}\n".encode()
    # the output is held in memory until each secret's value is masked, so none reaches the disk
    log.write_bytes(_masked(output, masks))
    if step.pytest and (code in (0, 5)):
        skips = json.loads(record.read_text(encoding="utf-8")) if record.is_file() else []
        reason = skip_problem(skips, allowed or {}, code) or reason
    if step.pytest and writes.is_file():
        reason = _workspace_write(json.loads(writes.read_text(encoding="utf-8"))) or reason
    return StepResult(step.name, "fail" if reason else "pass", reason, log)


def _writable_again(func: Callable[[str], object], path: str, _: BaseException) -> None:
    """Make a file writable and run the delete that failed on it once more."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def _workspace_write(found: list[dict[str, str]]) -> str:
    """Return the one-line reason a step fails for a write into a real workspace, or nothing."""
    if not found:
        return ""
    who = found[0]["test"] or "a process the tests started"
    return f"{who} wrote {found[0]['path']}, in a real workspace"
