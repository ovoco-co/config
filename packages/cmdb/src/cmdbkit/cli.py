"""cm cmdb: it reads the parsed arguments, calls a command of the module, and returns its code."""

import argparse
import importlib
import os
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from kitcore.messages import message_of

from cmdbkit import (
    database,
    settings,
    start,
)
from cmdbkit.records.files import Unreadable
from cmdbkit.records.rows import Cycle
from cmdbkit.report import FAILED, OK, show
from cmdbkit.sets import guard

# The commands that read the data files unless --from names a working set. Those that hand the
# records to someone else refuse after the cutover; those that show them warn and go on.
HANDED = {("workbooks", "write"), ("batch", "sample")}
SHOWN = {
    ("records", "check"),
    ("records", "measures"),
    ("records", "approvals"),
    ("attest", "list"),
    ("exchange", "people"),
}
READERS = HANDED | SHOWN
# The nouns moved into subpackages of their own (Phase 10, step 10.2): each one's handler,
# imported when it runs, as cm-kit's modules name theirs.
HANDLERS = {
    "attest": "cmdbkit.attest.handlers:run",
    "backup": "cmdbkit.sets.handlers:backup",
    "batch": "cmdbkit.batch.handlers:run",
    "cutover": "cmdbkit.sets.handlers:cutover",
    "exchange": "cmdbkit.exchange.handlers:run",
    "library": "cmdbkit.library.handlers:run",
    "model": "cmdbkit.schema.handlers:model",
    "rebuild": "cmdbkit.sets.handlers:rebuild",
    "records": "cmdbkit.records.handlers:run",
    "sets": "cmdbkit.sets.handlers:run",
    "tables": "cmdbkit.tables.handlers:run",
    "trial": "cmdbkit.trial.handlers:run",
    "workbooks": "cmdbkit.workbooks.handlers:run",
}


def stale(
    found: settings.Settings, command: tuple[str, str | None], environ: Mapping[str, str]
) -> None:
    """Refuse or warn where a command would read the data files after the database's cutover."""
    cutover, _ = guard.cutover_if_read(found, environ)
    refusal = guard.stale_refusal(found.database, cutover, None)
    if refusal is None:
        return
    if command in HANDED:
        raise settings.Refused(refusal)
    print(f"Warning: {refusal}", file=sys.stderr)


def dispatch(arguments: argparse.Namespace, environ: Mapping[str, str]) -> int:
    """Run the command the arguments name."""
    folder = settings.workspace_folder(getattr(arguments, "workspace", None), environ, Path.cwd())
    if arguments.noun == "start":
        return run_start(arguments, folder)
    found = settings.load(folder)
    noun, verb = arguments.noun, getattr(arguments, "verb", None)
    source = Path(arguments.source) if getattr(arguments, "source", None) else None
    if source is None and (noun, verb) in READERS:
        stale(found, (noun, verb), environ)
    if noun in HANDLERS:
        module, name = HANDLERS[noun].split(":")
        handler: Callable[..., int] = getattr(importlib.import_module(module), name)
        return handler(found, arguments, environ, source)
    raise settings.Refused(f"cm cmdb has no noun {noun}")


def start_values(
    arguments: argparse.Namespace, workspace: Path, kit: Path
) -> tuple[dict[str, Any], dict[str, tuple[object, str]]]:
    """Return start's values and each one's source: given, or the section's.

    A workspace without the section writes only what's given: the connection is the
    workspace's database section; one with the section takes the values it states. The model
    copied is the one given, else the workspace's own where it has one, else the kit's, as a
    workspace whose section is kept elsewhere (a job's, from a ConfigMap) starts with none.
    """
    names = ("server", "database", "port", "user", "authentication")
    chosen: dict[str, Any] = {n: getattr(arguments, n) for n in names if getattr(arguments, n)}
    sources: dict[str, tuple[object, str]] = {n: (v, "given") for n, v in chosen.items()}
    own = kit / "schema" / "uaf"
    kits = str(own) if (own / start.MODEL_FILES[0]).is_file() else None
    held = settings.section_of(workspace)
    if held is not None:
        for n in names:
            if n not in chosen and held.get(n):
                chosen[n] = held[n]
        kept = settings.module_folder(workspace) / start.MODEL
        chosen["model"] = arguments.model or (
            str(kept) if (kept / start.MODEL_FILES[0]).is_file() else kits
        )
        return chosen, sources
    chosen["model"] = arguments.model or kits
    return chosen, {n: sources[n] for n in names if n in sources}


def run_start(arguments: argparse.Namespace, workspace: Path) -> int:
    """Add the cmdb section and the kit's model to cm-kit's workspace, and print what it did."""
    places = start.kit_places()
    kit = start.kit_folder(places) or places[0]
    chosen, sources = start_values(arguments, workspace, kit)
    if not chosen.get("model"):
        raise settings.Refused("cm cmdb start needs --model, the kit's model folder")
    made = start.start(
        Path(chosen["model"]),
        workspace,
        chosen.get("server"),
        chosen.get("database"),
        chosen.get("port"),
        chosen.get("user") or "",
        chosen.get("authentication"),
    )
    made.sources = sources
    show(arguments.json, made.__dict__ | {"folder": str(made.folder)}, start.lines_of(made))
    return OK


def run(arguments: argparse.Namespace) -> int:
    """Run the parsed command, print a refusal or a fault on standard error, and return the code."""
    try:
        return dispatch(arguments, os.environ)
    except (
        settings.Refused,
        Unreadable,
        Cycle,
        database.Refused,
        database.Unreachable,
        database.Refusal,
    ) as error:
        print(str(error), file=sys.stderr)
        return FAILED
    except BrokenPipeError:
        sys.stdout = open(os.devnull, "w")  # noqa: SIM115
        return OK
    except (OSError, ValueError) as error:
        print(f"Could not finish: {message_of(error)}", file=sys.stderr)
        return FAILED


def dispatch_module(args: argparse.Namespace) -> tuple[int, str]:
    """Run a cm cmdb command; it prints its own output.

    Inside cm, the CMDB's noun is cm's verb, and its verb is cmdb_verb.
    """
    found = vars(args)
    arguments = argparse.Namespace(
        **{**found, "noun": found["verb"], "verb": found.get("cmdb_verb")}
    )
    return run(arguments), ""
