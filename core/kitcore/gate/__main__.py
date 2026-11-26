"""The gate's command line: it reads the arguments, calls the gate's functions, and prints."""

import argparse
import io
import json
import platform
import subprocess
import sys
import tempfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO

from kitcore.gate.job import push_job, windows_service
from kitcore.gate.record import commit_run, run_text, stamp_of
from kitcore.gate.settings import GateSettings, find, read
from kitcore.gate.steps import run_step
from kitcore.gate.tree import build_output, uncommitted

USAGE = "usage: check.py [step <name> | push-job [--dry-run]] [--json] [--job]"


def _help(settings: GateSettings) -> str:
    """Return the help text: the usage line and each step with the single-part commands it runs."""
    lines = [USAGE, "", "steps:"]
    for step in settings.steps:
        commands = " ; ".join(" ".join(command) for command in step.commands)
        lines.append(f"  {step.name:<12} {commands}")
    return "\n".join(lines) + "\n"


def _status(repository: Path) -> str:
    """Return the repository's `git status --porcelain` listing."""
    done = subprocess.run(
        ["git", "status", "--porcelain"], cwd=repository, capture_output=True, text=True
    )
    return done.stdout


def _ignored(repository: Path) -> str:
    """Return the repository's `git status --porcelain --ignored` listing."""
    done = subprocess.run(
        ["git", "status", "--porcelain", "--ignored"],
        cwd=repository,
        capture_output=True,
        text=True,
    )
    return done.stdout


def _git(repository: Path) -> Callable[[list[str]], str]:
    """Return the function that runs a git command in the repository and returns its output."""

    def run(words: list[str]) -> str:
        done = subprocess.run(
            ["git", *words], cwd=repository, capture_output=True, text=True, check=True
        )
        return done.stdout.strip()

    return run


def main(
    argv: list[str],
    out: TextIO = sys.stdout,
    status: Callable[[Path], str] = _status,
    git: Callable[[list[str]], str] | None = None,
    service: Callable[[], str] = windows_service,
    ignored: Callable[[Path], str] = _ignored,
) -> int:
    """Run the gate command the arguments name and return its exit code."""
    parser = argparse.ArgumentParser(prog="check.py", add_help=False)
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--help", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--job", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--trailer", action="append", default=[])
    parser.add_argument("command", nargs="*")
    args = parser.parse_args(argv)
    if isinstance(out, io.TextIOWrapper):
        # a step's log may hold characters the console's encoding cannot show, such as cp1252's
        out.reconfigure(errors="replace")
    gate_run = not args.help and not args.command
    if gate_run:
        # the tree is checked before the settings are read, which may be among the changes
        changes = uncommitted(status(args.repository))
        if changes:
            out.write("The tree has changes no commit holds; commit them, then run the gate:\n")
            out.writelines(f"  {path}\n" for path in changes)
            return 2
    settings = read(find(args.repository), args.repository)
    if args.help:
        out.write(_help(settings))
        return 0
    if args.command[:1] == ["step"]:
        return _one_step(settings, args.command[1], args.repository, out)
    git = git or _git(args.repository)
    if args.command[:1] == ["push-job"]:
        return push_job(service, git, out, dry_run=args.dry_run)
    # stale build output a step would read is named before the steps run, as a report, not a fault
    stale = build_output(ignored(args.repository), settings.build_output)
    if stale:
        out.write("Build output a step would read, which no commit holds:\n")
        out.writelines(f"  {path}\n" for path in stale)
    # the run is of the commit it starts on, read before any step runs
    commit = git(["rev-parse", "--short", "HEAD"])
    branch = git(["branch", "--show-current"])
    stamp = stamp_of(datetime.now(UTC))
    logs = args.repository / "evidence" / stamp
    results = []
    for step in settings.steps:
        result = run_step(
            step,
            sys.executable,
            args.repository,
            logs,
            allowed=settings.allowed_skips,
            job=args.job,
            package=settings.package,
            writers=settings.database_writers,
        )
        results.append(result)
        shown = "pass" if result.outcome == "pass" else f"FAIL: {result.reason} (see {result.log})"
        if not args.json:
            out.write(f"== {result.name}\n   {shown}\n")
    passed = all(result.outcome == "pass" for result in results)
    system, python = platform.system(), platform.python_version()
    logs.mkdir(parents=True, exist_ok=True)
    text = run_text(commit, branch, stamp, system, python, results)
    (logs / "run.txt").write_text(text, encoding="utf-8")
    commit_run(stamp, branch, passed, args.trailer, git, job=args.job)
    if args.json:
        run = {
            "commit": commit,
            "branch": branch,
            "when": stamp,
            "result": "pass" if passed else "fail",
            "system": system,
            "python": python,
            "steps": [{"name": r.name, "outcome": r.outcome, "reason": r.reason} for r in results],
        }
        out.write(json.dumps(run, indent=2) + "\n")
    else:
        out.write(f"== recorded under evidence/{stamp}: {'pass' if passed else 'fail'}\n")
    return 0 if passed else 1


def _one_step(settings: GateSettings, name: str, repository: Path, out: TextIO) -> int:
    """Run one step alone, print its log, and record nothing."""
    found = [step for step in settings.steps if step.name == name]
    if not found:
        names = ", ".join(step.name for step in settings.steps)
        out.write(f"no step named {name}; the steps are {names}\n")
        return 2
    [step] = found
    with tempfile.TemporaryDirectory() as logs:
        result = run_step(
            step,
            sys.executable,
            repository,
            Path(logs),
            allowed=settings.allowed_skips,
            package=settings.package,
            writers=settings.database_writers,
        )
        text = result.log.read_text(encoding="utf-8", errors="replace")
        out.write(text if not text or text.endswith("\n") else text + "\n")
    shown = "pass" if result.outcome == "pass" else f"FAIL: {result.reason}"
    out.write(f"== {result.name}\n   {shown}\n")
    return 0 if result.outcome == "pass" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
