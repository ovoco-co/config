"""Run the install commands."""

import json
from dataclasses import asdict
from pathlib import Path

from cmkit import output, sheet, table
from cmkit import settings as settings_module
from cmkit.errors import Failure
from cmkit.install import compare, expected, reports
from cmkit.record import store
from cmkit.status import csvfile, moment

FAULTS = (sheet.NoFile, sheet.NoColumn, store.NoStore, store.NotAStore, store.StoreBusy)


def _ready(settings: settings_module.Settings) -> None:
    if (settings.folder / store.STORE_FILE).is_file():
        store.create(settings.folder)


def expect(
    settings: settings_module.Settings, file: str, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Load the sheet of what each site system should run; exit 1 when a row was skipped."""
    try:
        _ready(settings)
        output.ready(settings.output_folder, dry_run)
        report = expected.load(settings, Path(file), settings.folder, dry_run)
    except FAULTS as error:
        raise Failure(str(error)) from error
    body = json.dumps(asdict(report), indent=2)
    note = ""
    if not dry_run and not report.skipped:
        note = output.keep(settings.output_folder, report.loader, report.started, body)
    shown = body if as_json else output.with_note(expected.text(report), note)
    return (1 if report.flagged() else 0), shown


def installs(
    settings: settings_module.Settings, file: str, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Load a table of install reports; exit 1 when a row was skipped."""
    try:
        _ready(settings)
        output.ready(settings.output_folder, dry_run)
        report = reports.load(settings, Path(file), settings.folder, dry_run)
    except FAULTS as error:
        raise Failure(str(error)) from error
    body = json.dumps(asdict(report), indent=2)
    note = ""
    if not dry_run:
        note = output.keep(settings.output_folder, report.loader, report.started, body)
    shown = body if as_json else output.with_note(reports.text(report), note)
    return (1 if report.flagged() else 0), shown


def listing(settings: settings_module.Settings, site: str | None, as_json: bool) -> tuple[int, str]:
    """List the installs newest first."""
    try:
        rows = reports.rows(settings.folder, site)
    except FAULTS as error:
        raise Failure(str(error)) from error
    return 0, table.render(rows, as_json=as_json)


def comparison(settings: settings_module.Settings, every: bool, as_json: bool) -> tuple[int, str]:
    """Compare and write the CSV file; exit 1 when a site system differs."""
    try:
        report = compare.rows(settings, settings.folder, every)
    except (moment.NoLoad, *FAULTS) as error:
        raise Failure(str(error)) from error
    path = csvfile.write(
        settings.output_folder,
        "compare",
        compare.COLUMNS,
        report.rows,
        report.as_of,
        csvfile.stamp(expected.now()),
        kind="install",
    )
    code = 1 if compare.flagged(report.rows) else 0
    if as_json:
        body = {"as_of": report.as_of, "file": str(path), "rows": report.rows}
        return code, json.dumps(body, indent=2)
    lines = [f"As of {report.as_of}", table.render(report.rows), f"File: {path}"]
    return code, "\n".join(lines)
