"""The working set, cutover, backup, and rebuild commands."""

import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from kitcore import account

from cmdbkit import database, model, settings
from cmdbkit.names import name_of, quote
from cmdbkit.records import held, load, store
from cmdbkit.records import run as records
from cmdbkit.report import FOUND, OK, show
from cmdbkit.sets import approved, export, guard, manifest, rebuild, reconcile, remove, work
from cmdbkit.tables import compare, listing, plan


def export_set(
    found: settings.Settings, out: Path, environ: Mapping[str, str], as_json: bool
) -> int:
    """Write the CM database's records and the manifest into a new working set."""
    refused = export.refusal(out, found.model_folder)
    if refused:
        raise settings.Refused(refused)
    found_model = model.load(found.model_folder)
    found_plan = plan.plan(found_model)
    with database.connect(found, found.database, environ) as connection:
        if compare.lacking(found_plan, listing.read(connection, plan.SCHEMA)):
            raise settings.Refused(
                f"{found.database} lacks part of the table plan; run cm cmdb tables check"
            )
        now, server, collation = database.query(
            connection,
            "SELECT SYSUTCDATETIME(), @@SERVERNAME, "
            "CONVERT(nvarchar(128), DATABASEPROPERTYEX(DB_NAME(), 'Collation'));",
        )[0]
        have = held.read(connection, found_plan)
    found_records = export.records_of(found_model, have.rows)
    export.write(out, found_records)
    counts = {t: len(listed) for t, listed in found_records.items()}
    manifest.write(
        out,
        manifest.Manifest(
            found.name, found.database, str(server), str(collation), now.isoformat(), counts
        ),
    )
    total = sum(counts.values())
    show(
        as_json,
        {"folder": str(out), "records": total, "types": len(counts)},
        [f"Wrote {out}: {total} records of {len(counts)} types"],
    )
    return OK


def amend(
    found: settings.Settings,
    source: Path | None,
    dry_run: bool,
    backup_check: bool,
    environ: Mapping[str, str],
    as_json: bool,
) -> int:
    """Bring the CM database to a working set, or to the data files before cutover."""
    stated = manifest.read(source) if source else None
    found_model, found_records = records.checked_records(found, source)
    with database.connect(found, found.database, environ, autocommit=False) as connection:
        reads = store.SqlServerReads(connection)
        prepared = records.prepare(reads, found, found_model, found_records)
        found_changes = prepared.changes
        changing = not found_changes.empty or bool(found_changes.unrecorded)
        refused = guard.amend_refusal(
            found.database,
            reads.cutover(),
            stated,
            reads.times(prepared.plan, found.database),
            changing,
            backup_check,
        )
        refused = refused or approved.refusal(
            approved.changed(
                export.records_of(found_model, prepared.held.rows), found_records.records
            )
        )
        if refused:
            raise settings.Refused(refused)
        ran = 0
        if not dry_run:
            removal = remove.statements(
                found_model, prepared.plan, prepared.held, found_changes.unrecorded
            )
            with work.writing(connection) as writes:
                writes.wrote(
                    load.apply(
                        connection, found_model, prepared.wanted, prepared.held, found_changes
                    )
                )
                for text, values in removal:
                    writes.execute(text, values)
                ran = writes.written
    lines = records.change_lines(found.database, prepared, removing=True)
    show(
        as_json,
        records.result_of(found.database, dry_run, ran, found_changes),
        ["Would change:", *lines] if dry_run else lines,
    )
    return OK


def reconcile_set(
    found: settings.Settings, source: Path, environ: Mapping[str, str], as_json: bool
) -> int:
    """Compare each type's count in a working set with the CM database's."""
    taken = manifest.read(source)
    if taken.database != found.database:
        raise settings.Refused(
            f"The working set was taken from {taken.database}, and the settings file names "
            f"{found.database}"
        )
    found_model, found_records, _ = records.read_records(found, source)
    set_counts = {t: len(found_records.records.get(t, [])) for t in found_model.types()}
    counted = " UNION ALL ".join(
        f"SELECT {i}, COUNT(*) FROM {quote(plan.SCHEMA)}.{quote(name_of(t))}"
        for i, t in enumerate(found_model.types())
    )
    with database.connect(found, found.database, environ) as connection:
        found_counts = database.query(connection, counted + ";")
    held_counts = {found_model.types()[i]: count for i, count in found_counts}
    differ = reconcile.differences(set_counts, held_counts)
    lines = [f"{t}: {a} in the working set, {b} in {found.database}" for t, a, b in differ]
    show(
        as_json,
        {"database": found.database, "differences": differ},
        lines or [f"{found.database}: {len(set_counts)} types agree"],
    )
    return FOUND if differ else OK


def round_trip(
    found: settings.Settings,
    out: Path,
    backup_check: bool,
    environ: Mapping[str, str],
    as_json: bool,
) -> int:
    """Export, check, amend from, and reconcile a working set, stopping at the first fault."""
    steps: list[tuple[str, Callable[[], int]]] = [
        ("Export", lambda: export_set(found, out, environ, as_json)),
        ("Check", lambda: records.check_records(found, out, as_json)),
        ("Amend", lambda: amend(found, out, False, backup_check, environ, as_json)),
        ("Reconcile", lambda: reconcile_set(found, out, environ, as_json)),
    ]
    for step, run in steps:
        print(step)
        try:
            code = run()
        except Exception:
            sys.stdout.flush()
            print(f"Stopped at {step}", file=sys.stderr)
            raise
        if code != OK:
            sys.stdout.flush()
            print(f"Stopped at {step}", file=sys.stderr)
            return code
    return OK


def confirmed(found: settings.Settings, confirm: str | None) -> None:
    """Refuse unless the database's name was typed back."""
    if confirm != found.database:
        raise settings.Refused(
            f"--confirm names {confirm}, and the settings file names "
            f"{found.database}; type the database's name back to go on"
        )


def cutover(
    found: settings.Settings,
    verb: str | None,
    by: str | None,
    note: str | None,
    confirm: str | None,
    environ: Mapping[str, str],
    as_json: bool,
) -> int:
    """Read, record, or clear the CM database's cutover."""
    if verb in ("record", "clear"):
        confirmed(found, confirm)
    with database.connect(found, found.database, environ) as connection:
        stated = guard.read_cutover(connection)
        if verb == "record":
            if stated:
                raise settings.Refused(f"{found.database} already passed {stated}")
            now = database.query(connection, "SELECT SYSUTCDATETIME();")[0][0]
            stated = guard.Cutover(
                now.date().isoformat(), by, note, now.isoformat(), account.signed_in(environ)
            )
            database.run(connection, [guard.record_statement(stated)])
        elif verb == "clear" and stated:
            database.run(connection, [guard.clear_statement()])
            stated = None
    line = f"{found.database}: {stated}" if stated else f"{found.database}: no cutover"
    line += f", account {stated.account}" if stated and stated.account else ""
    line += f": {stated.note}" if stated and stated.note else ""
    show(
        as_json,
        {"database": found.database, "cutover": stated.__dict__ if stated else None},
        [line],
    )
    return OK


def take_backup(connection: Any, found: settings.Settings) -> str:
    """Back up the CM database, verify the backup, and return its path."""
    folder, stamp = database.query(
        connection,
        "SELECT CONVERT(nvarchar(4000), SERVERPROPERTY('InstanceDefaultBackupPath')), "
        "FORMAT(SYSUTCDATETIME(), 'yyyyMMddTHHmmss');",
    )[0]
    folder = found.backup_folder or str(folder)
    separator = "\\" if "\\" in folder else "/"
    path, backup, verify = rebuild.backup_statements(found.database, folder, stamp, separator)
    database.run(connection, [backup, verify])
    return path


def backup(found: settings.Settings, environ: Mapping[str, str], as_json: bool) -> int:
    """Back up the CM database and verify the backup."""
    with database.connect(settings.rebuilding(found), found.database, environ) as connection:
        path = take_backup(connection, found)
    show(
        as_json,
        {"database": found.database, "backup": path, "verified": True},
        [f"{found.database}: backed up to {path}, verified"],
    )
    return OK


def rebuild_database(
    found: settings.Settings, confirm: str | None, environ: Mapping[str, str], as_json: bool
) -> int:
    """Back up and show the backup's path, then drop, build, and load the `cm` tables."""
    if not found.rebuildable:
        raise settings.Refused(
            f"The settings file does not mark {found.database} rebuildable; "
            "a rebuild drops every table in cm"
        )
    confirmed(found, confirm)
    found_model, found_records = records.checked_records(found)
    found_plan = plan.plan(found_model)
    signed = settings.rebuilding(found)
    with database.connect(signed, found.database, environ) as connection:
        stated = guard.read_cutover(connection)
        if stated:
            raise settings.Refused(
                f"{found.database} passed {stated}; a rebuild would lose the records entered since"
            )
        path = take_backup(connection, found)
        # Shown before the drop, so a rebuild that stops later names the file to restore.
        print(
            f"{found.database}: backed up to {path}, verified",
            file=sys.stderr if as_json else sys.stdout,
            flush=True,
        )
        dropped = database.run(
            connection, rebuild.drop_statements(listing.read(connection, plan.SCHEMA))
        )
        built = database.run(
            connection, compare.lacking(found_plan, listing.read(connection, plan.SCHEMA))
        )
    with database.connect(signed, found.database, environ, autocommit=False) as connection:
        reads = store.SqlServerReads(connection)
        prepared = records.prepare(reads, found, found_model, found_records)
        with work.writing(connection, always=True) as writes:
            writes.wrote(
                load.apply(
                    connection, found_model, prepared.wanted, prepared.held, prepared.changes
                )
            )
    lines = [
        f"{found.database}: dropped with {dropped} statements, built with {built}",
        *records.change_lines(found.database, prepared),
    ]
    show(
        as_json,
        {"database": found.database, "backup": path, "dropped": dropped, "built": built},
        lines,
    )
    return OK
