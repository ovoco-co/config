"""Run the install commands."""

import json
from dataclasses import asdict
from pathlib import Path

from kitcore.messages import message_of

from cmkit import output, sheet, table
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.api import csvfile, moment
from cmkit.errors import Failure
from cmkit.install import compare, expected, reports
from cmkit.store import store

FAULTS = (sheet.NoFile, sheet.NoColumn, store.NoStore, store.NotAStore, store.StoreBusy)


def _ready(settings: settings_module.Settings) -> None:
    if workspace_module.store(settings.folder).is_file():
        store.create(settings.folder)


def expect(
    settings: settings_module.Settings, file: str, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Load the sheet of what each site system should run, with its report file.

    Outcomes: exit 0 with the store and the report file written; exit 1 when a row was skipped,
    with neither written; Failure where the report file cannot be written, with the store as
    it was.
    """
    kept: list[Path] = []

    def keep(report: expected.Report) -> None:
        """Write the load's report file, or raise Failure where it cannot be written."""
        try:
            kept.append(output.report_path(settings.output_folder, report.loader, report.started))
            kept[-1].write_text(
                json.dumps(asdict(report), indent=2), encoding="utf-8", newline="\n"
            )
        except OSError as error:
            raise Failure(
                "The report file could not be written, so the load wrote nothing: "
                f"{message_of(error)}"
            ) from error

    try:
        _ready(settings)
        output.ready(settings.output_folder, dry_run)
        report = expected.load(settings, Path(file), settings.folder, dry_run, keep)
    except BaseException as error:
        for path in kept:
            path.unlink(missing_ok=True)
        if isinstance(error, FAULTS):
            raise Failure(str(error)) from error
        raise
    shown = json.dumps(asdict(report), indent=2) if as_json else expected.text(report)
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
