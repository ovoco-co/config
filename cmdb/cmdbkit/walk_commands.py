"""The `cmdb resume` and `cmdb restart` commands: the walk's database steps, its lines, and runs."""

import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

from cmdbkit import database, settings, walk
from cmdbkit.records import commands as records
from cmdbkit.report import FAILED, FOUND, OK, show
from cmdbkit.sets import guard
from cmdbkit.tables import commands as tables
from cmdbkit.tables import compare
from cmdbkit.walk import Outcome, Step

BUILD = Step(
    "CM Database",
    "CM Tables",
    "cmdb tables apply",
    ("tables", "apply"),
    manual=walk.CM_KIT,
    was="Build The CM Tables",
)
LOAD = Step(
    "Records",
    "Records Load",
    "cmdb records load",
    ("records", "load"),
    task="Load",
    was="Load The Records",
)
UNREADABLE = (settings.Refused, database.Unreachable, database.Refusal)


def tables_outcome(found: settings.Settings, environ: Mapping[str, str]) -> Outcome:
    """Return whether the CM database has every table the plan needs, as cmdb tables check reads."""
    try:
        held = tables.read_listing(found, environ)
    except UNREADABLE as error:
        return Outcome(False, f"not checked: {error}")
    found_plan = tables.planned(found)
    lacking = compare.lacking(found_plan, held)
    differing = compare.differences(found_plan, held)
    if lacking or differing:
        return Outcome(
            False,
            f"cmdb tables check finds {walk.counted(len(lacking), 'statement')} lacking "
            f"and {walk.counted(len(differing), 'column')} typed otherwise",
        )
    return Outcome(True, f"cmdb tables check reads {found.database}: ready")


def load_outcome(found: settings.Settings, environ: Mapping[str, str]) -> Outcome:
    """Return whether the CM database has the records, as a load's dry run reads, or its cutover."""
    try:
        found_model, found_records = records.checked_records(found)
        with database.connect(found, found.database, environ, autocommit=False) as connection:
            cutover = guard.read_cutover(connection)
            if cutover:
                return Outcome(True, f"{found.database} passed {cutover}")
            changes = records.prepare(connection, found, found_model, found_records).changes
    except UNREADABLE as error:
        return Outcome(False, f"not checked: {error}")
    if changes.empty:
        return Outcome(True, f"cmdb records load --dry-run reads {found.database}: no change")
    rows = sum(len(v) for v in changes.added.values()) + sum(
        len(v) for v in changes.changed.values()
    )
    return Outcome(False, f"cmdb records load --dry-run finds {walk.counted(rows, 'row')} to load")


def steps(folder: Path, environ: Mapping[str, str]) -> Iterator[tuple[Step, Outcome]]:
    """Return every step of the walk, reading the database only once the folder steps are done."""
    yield from walk.folder_steps(walk.seen(folder))
    found = settings.load(folder)
    yield BUILD, tables_outcome(found, environ)
    yield LOAD, load_outcome(found, environ)


def step_result(pair: tuple[Step, Outcome]) -> dict[str, Any]:
    """Return a step and its outcome for JSON."""
    step, outcome = pair
    return {
        "manual": step.manual or "cmdb-kit",
        "page": step.page,
        "task": step.task,
        "section": step.section,
        "was": step.was,
        "shown": outcome.shown,
        "command": step.command,
        "runs": bool(step.words),
    }


def walk_lines(found: walk.Walked) -> list[str]:
    """Return a line per step done or left out, then the next step and its command."""
    lines = [
        f"Done: {s.where}, {s.section}: {o.shown}"
        if o.done
        else f"Left out: {s.where}: {o.shown}; walk it where an assistant is allowed"
        for s, o in found.passed
    ]
    if found.next is None:
        return [*lines, "Every step is done"]
    step, outcome = found.next
    lines.append(f"Next: {step.where}, under {step.section}: {outcome.shown}")
    lines.append(f"  {step.command}" if step.command else "  Walk that section of the manual")
    return lines


def walk_result(found: walk.Walked) -> dict[str, Any]:
    """Return the walk for JSON."""
    return {
        "done": [step_result(p) for p in found.done],
        "left_out": [step_result(p) for p in found.left_out],
        "next": step_result(found.next) if found.next else None,
    }


def resume(
    folder: Path,
    run: bool,
    environ: Mapping[str, str],
    as_json: bool,
    runner: Callable[[Sequence[str]], int],
) -> int:
    """Print the steps done and the next one, and with run, run it where it is one command."""
    found = walk.walked(steps(folder, environ))
    show(as_json, walk_result(found), walk_lines(found))
    if found.next is None:
        return OK
    step, _ = found.next
    if not run:
        return FOUND
    if not step.words:
        sys.stdout.flush()
        raise settings.Refused(
            f"This step is not one cmdb command; walk {step.where}, under {step.section}"
        )
    print(f"Running: {walk.command_line(step.words)}", flush=True)
    return runner(["--workspace", str(folder), *step.words])


def relative(folder: Path, paths: list[Path]) -> list[str]:
    """Return each path from the workspace, as a person reads it."""
    return [p.relative_to(folder).as_posix() for p in paths]


def restart(
    folder: Path,
    yes: bool,
    dry_run: bool,
    environ: Mapping[str, str],
    as_json: bool,
    ask: Callable[[], str],
) -> int:
    """Empty what the steps made in the workspace, after a yes, and print the next step."""
    emptying = walk.to_empty(settings.load(folder))
    left = [f"Left {p}: it is outside the workspace" for p in emptying.left]
    named = relative(folder, emptying.paths)
    if emptying.paths and (dry_run or not yes):
        listing = ["Would empty:", *(f"  {p}" for p in named), *left]
        if dry_run:
            show(as_json, {"would_empty": named, "left": [str(p) for p in emptying.left]}, listing)
            return OK
        if not as_json:
            print("\n".join(listing), flush=True)
        print("Type yes to empty these: ", end="", file=sys.stderr, flush=True)
        try:
            answer = ask()
        except EOFError:
            answer = ""
        if answer.strip() != "yes":
            print("Not emptied: the answer was not yes", file=sys.stderr)
            return FAILED
    walk.empty(emptying.paths)
    lines = (
        ["Emptied:", *(f"  {p}" for p in named)]
        if named
        else [f"{folder} is as cmdb start left it, with no step's results to empty"]
    )
    found = walk.walked(steps(folder, environ))
    next_lines = walk_lines(found)[len(found.passed) :]
    result = {"emptied": named, "left": [str(p) for p in emptying.left]}
    show(as_json, result | {"next": walk_result(found)["next"]}, [*lines, *left, *next_lines])
    return OK
