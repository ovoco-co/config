"""The cmdb command: it reads the arguments, calls a module's command, and returns its code."""

import argparse
import os
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from kitcore.lock import LockTimeout, WorkspaceLock
from kitcore.messages import message_of

from cmdbkit import (
    attest_commands,
    commands,
    database,
    library_commands,
    manual_commands,
    model_upgrade,
    settings,
    start,
    trial_commands,
    uaf_mapping,
    walk_commands,
    wave_commands,
)
from cmdbkit.exchange import commands as exchange
from cmdbkit.records import commands as records
from cmdbkit.records.files import Unreadable
from cmdbkit.records.rows import Cycle
from cmdbkit.report import FAILED, OK, show
from cmdbkit.schema import commands as schema
from cmdbkit.sets import commands as sets
from cmdbkit.sources import commands as sources
from cmdbkit.tables import commands as tables
from cmdbkit.workbooks import commands as workbooks


def parser() -> argparse.ArgumentParser:
    """Return the command's arguments."""
    top = argparse.ArgumentParser(prog="cmdb", description="The CM database and its records.")
    commands.add_options(top)
    commands.add_nouns(top.add_subparsers(dest="noun", required=True))
    return top


def dispatch(arguments: argparse.Namespace, environ: Mapping[str, str]) -> int:
    """Run the command the arguments name."""
    if arguments.noun == "start":
        return run_start(arguments)
    folder = settings.workspace_folder(arguments.workspace, environ, Path.cwd())
    if arguments.noun == "resume":
        return walk_commands.resume(folder, arguments.run, environ, arguments.json, main)
    if arguments.noun == "restart":
        return walk_commands.restart(
            folder, arguments.yes, arguments.dry_run, environ, arguments.json, input
        )
    if arguments.noun == "manual" and not (folder / settings.FILE).is_file():
        unstarted = settings.unstarted(folder.absolute(), kit_manual_lines())
        return manual_commands.fill_manual(unstarted, Path(arguments.docs), arguments.json, False)
    found = settings.load(folder)
    noun, verb, as_json = arguments.noun, getattr(arguments, "verb", None), arguments.json
    source = Path(arguments.source) if getattr(arguments, "source", None) else None
    if noun == "tables":
        if verb == "plan":
            return tables.show_plan(found, as_json)
        if verb == "script":
            return tables.write_script(found, arguments.empty, environ, as_json)
        if verb == "check":
            return tables.check(found, environ, as_json)
        return tables.apply(found, arguments.dry_run, environ, as_json)
    if noun == "records":
        if verb == "check":
            return records.check_records(found, source, as_json, arguments.grades)
        if verb == "measures":
            return records.show_measures(found, source, as_json)
        if verb == "approvals":
            return records.show_approvals(
                found, source, arguments.expiring, arguments.missing, arguments.today, as_json
            )
        if verb == "move":
            return records.move_records(
                found, Path(arguments.model), Path(arguments.out), arguments.dry_run, as_json
            )
        if verb == "add":
            return records.add_records(
                found, Path(arguments.source), arguments.dry_run, environ, as_json
            )
        return records.load_records(found, arguments.dry_run, environ, as_json)
    if noun == "sets":
        if verb == "export":
            return sets.export_set(found, Path(arguments.out), environ, as_json)
        if verb == "amend":
            return sets.amend(
                found, source, arguments.dry_run, not arguments.no_backup_check, environ, as_json
            )
        if verb == "reconcile":
            assert source is not None
            return sets.reconcile_set(found, source, environ, as_json)
        return sets.round_trip(
            found, Path(arguments.out), not arguments.no_backup_check, environ, as_json
        )
    if noun == "cutover":
        return sets.cutover(
            found,
            verb,
            getattr(arguments, "by", None),
            getattr(arguments, "note", None),
            getattr(arguments, "confirm", None),
            environ,
            as_json,
        )
    if noun == "attest":
        return attest_commands.list_due(found, arguments.team, arguments.types, source, as_json)
    if noun == "wave":
        if verb == "sample":
            return wave_commands.draw_sample(
                found,
                arguments.team,
                arguments.types,
                arguments.name,
                Path(arguments.out),
                source,
                arguments.limit,
                arguments.confidence,
                arguments.seed,
                as_json,
            )
        into = Path(arguments.into) if arguments.into else None
        return wave_commands.check_sample(found, Path(arguments.workbook), into, as_json)
    if noun == "workbooks":
        if verb == "teams":
            return workbooks.show_teams(found, as_json)
        if verb == "write":
            return workbooks.write_workbook(
                found,
                arguments.team,
                Path(arguments.out),
                source,
                as_json,
                arguments.types,
                arguments.attest,
            )
        into = Path(arguments.into) if arguments.into else None
        return workbooks.read_workbook(
            found, Path(arguments.workbook), into, arguments.dry_run, as_json
        )
    if noun == "trial":
        if verb == "text":
            return sources.write_text(found, as_json)
        if verb == "tables":
            return sources.write_tables(found, arguments.team, arguments.types, as_json)
        if verb == "rows":
            return sources.make_rows(found, as_json)
        if verb == "check":
            return sources.check_values(found, as_json)
        if verb == "prompt":
            return sources.write_prompt(
                found,
                arguments.file,
                arguments.team,
                arguments.types,
                as_json,
                arguments.second,
                arguments.lines,
                not arguments.no_examples,
            )
        if verb == "alike":
            return sources.list_alike(found, arguments.types, as_json)
        if verb == "take":
            return sources.take_answer(found, arguments.file, as_json)
        return trial_commands.show_gaps(found, Path(arguments.source), arguments.types, as_json)
    if noun == "model":
        if verb == "check":
            return schema.check_model(found, as_json)
        if verb == "mapping":
            return uaf_mapping.show(found)
        if verb == "upgrade":
            return model_upgrade.upgrade_model(found, arguments.dry_run, as_json)
        return schema.describe_types(found, arguments.types, Path(arguments.out), as_json)
    if noun == "exchange" and verb == "people":
        return exchange.propose_people(
            found, Path(arguments.folder), Path(arguments.out), source, as_json
        )
    if noun == "exchange" and verb == "reviews":
        into = Path(arguments.into) if arguments.into else None
        return exchange.load_reviews(found, Path(arguments.sheet), into, arguments.dry_run, as_json)
    if noun == "exchange":
        return exchange.write_exchange(found, Path(arguments.out), source, as_json)
    if noun == "library":
        if verb == "media":
            return library_commands.media(
                found,
                arguments.item,
                Path(arguments.listing),
                Path(arguments.sums),
                arguments.zip,
                arguments.version,
                arguments.location,
                arguments.dry_run,
                as_json,
            )
        return library_commands.receipt(
            found,
            arguments.reference,
            Path(arguments.receipts),
            Path(arguments.items),
            arguments.item,
            arguments.type,
            arguments.version,
            arguments.location,
            arguments.dry_run,
            as_json,
        )
    if noun == "manual":
        return manual_commands.fill_manual(found, Path(arguments.docs), as_json)
    if noun == "backup":
        return sets.backup(found, environ, as_json)
    return sets.rebuild_database(found, arguments.confirm, environ, as_json)


def start_values(
    arguments: argparse.Namespace, folder: Path, kit: Path
) -> tuple[dict[str, Any], dict[str, tuple[object, str]]]:
    """Return start's values and each one's source: given, the folder's file, or the default.

    A new folder takes the defaults; a started one takes the values its settings file states.
    """
    names = ("name", "network", "server", "database", "port", "user")
    chosen: dict[str, Any] = {n: getattr(arguments, n) for n in names if getattr(arguments, n)}
    sources: dict[str, tuple[object, str]] = {n: (v, "given") for n, v in chosen.items()}
    path = folder / settings.FILE
    if path.exists():
        raw = settings.read(path)
        held = {
            "name": raw.get("workspace", {}).get("name"),
            "network": raw.get("workspace", {}).get("network"),
            "server": raw.get("database", {}).get("server"),
            "database": raw.get("database", {}).get("name"),
            "port": raw.get("database", {}).get("port"),
            "user": raw.get("database", {}).get("user"),
        }
        for n, value in held.items():
            if n not in chosen and value:
                chosen[n] = value
        chosen["model"] = arguments.model or str(folder / start.MODEL)
        return chosen, sources
    own = kit / "schema" / "uaf"
    defaults: dict[str, tuple[object, str]] = {
        "name": (folder.name, "the folder's name"),
        "network": ("local", "the default"),
        "server": ("localhost", "the default"),
        "database": ("CM", "the default"),
    }
    for n, (value, source) in defaults.items():
        if n not in chosen:
            chosen[n], sources[n] = value, (value, source)
    chosen["model"] = arguments.model or (
        str(own) if (own / start.MODEL_FILES[0]).is_file() else None
    )
    order = ("name", "network", "server", "database", "port", "user")
    return chosen, {n: sources[n] for n in order if n in sources}


def kit_manual_lines() -> dict[str, str]:
    """Return the manual lines for the kit's folder and its docs, where the kit has its manual."""
    places = start.kit_places()
    kit = start.kit_folder(places) or places[0]
    if not (kit / "docs" / "Manual.md").is_file():
        return {}
    return {"kit-folder": str(kit), "docs-folder": str(kit / "docs")}


def run_start(arguments: argparse.Namespace) -> int:
    """Make a workspace, or write its agent rules, and print what it did."""
    if arguments.agents:
        path = start.write_agents(Path(arguments.folder))
        show(arguments.json, {"file": str(path)}, [f"Wrote {path}"])
        return OK
    folder = Path(arguments.folder)
    places = start.kit_places()
    kit = start.kit_folder(places) or places[0]
    chosen, sources = start_values(arguments, folder, kit)
    lacking = [
        f"--{n}" for n in ("model", "name", "network", "server", "database") if not chosen.get(n)
    ]
    if lacking:
        raise settings.Refused(f"cmdb start needs {', '.join(lacking)}")
    new = not (folder / settings.FILE).exists()
    manual = kit_manual_lines() if new else {}
    made = start.start(
        Path(chosen["model"]),
        folder,
        chosen["name"],
        chosen["network"],
        chosen["server"],
        chosen["database"],
        chosen.get("port"),
        chosen.get("user") or "",
        manual,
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


LOCK_WAIT = 30.0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command and return its exit code, holding the workspace's lock as cm cmdb does.

    A command that only reads takes the lock shared, and each other takes it alone. start, and a
    folder with no settings file, take none.
    """
    arguments = parser().parse_args(argv)
    folder = settings.workspace_folder(arguments.workspace, os.environ, Path.cwd())
    if arguments.noun == "start" or not (folder / settings.FILE).is_file():
        return run(arguments)
    shared = commands.reads(
        arguments.noun, getattr(arguments, "verb", None), getattr(arguments, "run", False)
    )
    try:
        with WorkspaceLock(commands.lock_file(folder), timeout=LOCK_WAIT, shared=shared):
            return run(arguments)
    except LockTimeout as error:
        print(str(error), file=sys.stderr)
        return FAILED


def dispatch_module(args: argparse.Namespace) -> tuple[int, str]:
    """Run a cm cmdb command as the cmdb command runs it; it prints its own output.

    Inside cm, the CMDB's noun is cm's verb, and its verb is cmdb_verb.
    """
    found = vars(args)
    arguments = argparse.Namespace(
        **{**found, "noun": found["verb"], "verb": found.get("cmdb_verb")}
    )
    return run(arguments), ""


if __name__ == "__main__":
    sys.exit(main())
