"""cm cmdb: it reads the parsed arguments, calls a command of the module, and returns its code."""

import argparse
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from kitcore.messages import message_of

from cmdbkit import (
    adopt,
    attest_commands,
    batch_commands,
    database,
    library_commands,
    model_upgrade,
    settings,
    start,
    trial_commands,
    uaf_mapping,
)
from cmdbkit.exchange import commands as exchange
from cmdbkit.records import commands as records
from cmdbkit.records.files import Unreadable
from cmdbkit.records.rows import Cycle
from cmdbkit.report import FAILED, OK, show
from cmdbkit.schema import commands as schema
from cmdbkit.sets import commands as sets
from cmdbkit.sets import guard
from cmdbkit.sources import commands as sources
from cmdbkit.tables import commands as tables
from cmdbkit.workbooks import commands as workbooks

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
    if arguments.noun == "adopt":
        done = adopt.adopt(folder, Path(arguments.old), arguments.dry_run)
        show(arguments.json, done.__dict__, adopt.lines_of(done))
        return OK
    found = settings.load(folder)
    noun, verb, as_json = arguments.noun, getattr(arguments, "verb", None), arguments.json
    source = Path(arguments.source) if getattr(arguments, "source", None) else None
    if source is None and (noun, verb) in READERS:
        stale(found, (noun, verb), environ)
    if noun == "tables":
        if verb == "plan":
            return tables.show_plan(found, as_json)
        if verb == "script":
            return tables.write_script(found, arguments.empty, environ, as_json)
        if verb == "check":
            return tables.check(found, environ, as_json)
        return tables.apply(
            found, arguments.dry_run, environ, as_json, not arguments.no_backup_check
        )
    if noun == "records":
        if verb == "check":
            return records.check_records(found, source, as_json, arguments.grades)
        if verb == "measures":
            return records.show_measures(found, source, as_json)
        if verb == "approvals":
            return records.show_approvals(
                found, source, arguments.expiring, arguments.missing, arguments.today, as_json
            )
        if verb == "add":
            return records.add_records(
                found,
                Path(arguments.source),
                arguments.dry_run,
                environ,
                as_json,
                not arguments.no_backup_check,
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
    if noun == "batch":
        if verb == "sample":
            return batch_commands.draw_sample(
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
        return batch_commands.check_sample(found, Path(arguments.workbook), into, as_json)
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
        return exchange.load_reviews(
            found, Path(arguments.sheet), into, arguments.dry_run, as_json, environ
        )
    if noun == "exchange":
        return exchange.write_exchange(found, Path(arguments.out), source, as_json, environ)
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
    if noun == "backup":
        return sets.backup(found, environ, as_json)
    return sets.rebuild_database(found, arguments.confirm, environ, as_json)


def start_values(
    arguments: argparse.Namespace, workspace: Path, kit: Path
) -> tuple[dict[str, Any], dict[str, tuple[object, str]]]:
    """Return start's values and each one's source: given, the section, or the default.

    A workspace without the section takes the defaults; one with it takes the values it states.
    """
    names = ("server", "database", "port", "user", "authentication")
    chosen: dict[str, Any] = {n: getattr(arguments, n) for n in names if getattr(arguments, n)}
    sources: dict[str, tuple[object, str]] = {n: (v, "given") for n, v in chosen.items()}
    held = settings.section_of(workspace)
    if held is not None:
        for n in names:
            if n not in chosen and held.get(n):
                chosen[n] = held[n]
        chosen["model"] = arguments.model or str(settings.module_folder(workspace) / start.MODEL)
        return chosen, sources
    own = kit / "schema" / "uaf"
    defaults: dict[str, tuple[object, str]] = {
        "server": ("localhost", "the default"),
        "database": ("CM", "the default"),
    }
    for n, (value, source) in defaults.items():
        if n not in chosen:
            chosen[n], sources[n] = value, (value, source)
    chosen["model"] = arguments.model or (
        str(own) if (own / start.MODEL_FILES[0]).is_file() else None
    )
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
        chosen["server"],
        chosen["database"],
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
