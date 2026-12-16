"""Run the document commands."""

import json
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

from cmkit import layout, output, sheet, table
from cmkit import settings as settings_module
from cmkit.api import csvfile, moment
from cmkit.document import bundle, cdrls, listing, register, reviews, submissions
from cmkit.errors import Failure
from cmkit.store import store

FAULTS = (
    bundle.Refused,
    sheet.NoFile,
    sheet.NoColumn,
    moment.NoLoad,
    store.NoStore,
    store.NotAStore,
    store.StoreBusy,
)


def _guard[Built](build: Callable[[], Built]) -> Built:
    try:
        return build()
    except FAULTS as error:
        raise Failure(str(error)) from error


def _load(
    settings: settings_module.Settings,
    file: str,
    dry_run: bool,
    as_json: bool,
    loader: Callable[[settings_module.Settings, Path, Path, bool], Any],
    render: Callable[[Any], str],
    equal: bool = False,
) -> tuple[int, str]:
    def run() -> Any:
        if layout.store(settings.folder).is_file():
            store.create(settings.folder)
        output.ready(settings.output_folder, dry_run)
        return loader(settings, Path(file), settings.folder, dry_run)

    report = _guard(run)
    body = json.dumps(asdict(report), indent=2)
    note = ""
    if not dry_run and not (equal and report.skipped):
        note = output.keep(settings.output_folder, report.loader, report.started, body)
    shown = body if as_json else output.with_note(render(report), note)
    return (1 if report.flagged() else 0), shown


def registers(settings: settings_module.Settings, dry_run: bool, as_json: bool) -> tuple[int, str]:
    """Register the CMDB's approved revisions; exit 1 for a missing file or a changed revision."""
    report = _guard(lambda: register.load(settings, dry_run))
    body = json.dumps(asdict(report), indent=2)
    note = ""
    if not dry_run:
        output.ready(settings.output_folder, dry_run)
        note = output.keep(settings.output_folder, report.loader, report.started, body)
    shown = body if as_json else output.with_note(register.text(report), note)
    return (1 if report.flagged() else 0), shown


def reviewed(
    settings: settings_module.Settings, file: str, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Load the reviews in a sheet; exit 1 for a skipped row."""
    return _load(
        settings,
        file,
        dry_run,
        as_json,
        reviews.load,
        lambda report: register.text(report, have="Already loaded", changed=False),
    )


def listed(
    settings: settings_module.Settings, file: str, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Load the CDRL list; exit 1 for a skipped row."""
    return _load(settings, file, dry_run, as_json, cdrls.load, cdrls.text, equal=True)


def submitted(
    settings: settings_module.Settings, file: str, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Load the submissions sheet; exit 1 for a skipped row."""
    return _load(settings, file, dry_run, as_json, submissions.load, submissions.text, equal=True)


def verifies(settings: settings_module.Settings, as_json: bool) -> tuple[int, str]:
    """Check each registered file against its checksum; exit 1 unless each is intact."""
    rows = _guard(lambda: register.verify())
    return (1 if register.flagged(rows) else 0), table.render(rows, as_json=as_json)


def lists(settings: settings_module.Settings, latest: bool, as_json: bool) -> tuple[int, str]:
    """List the revisions with their review state; exit 1 when one is flagged."""
    rows = _guard(lambda: listing.rows(settings, settings.folder, latest))
    return (1 if listing.flagged(rows) else 0), table.render(rows, as_json=as_json)


def delivers(
    settings: settings_module.Settings, option: str | None, as_json: bool
) -> tuple[int, str]:
    """Report and write the deliveries of a contract or all; exit 1 if overdue or disapproved."""
    contract = submissions.chosen(settings.document_contract, option)
    report = _guard(lambda: submissions.deliveries(settings, settings.folder, contract))
    path = csvfile.write(
        settings.output_folder,
        "deliveries",
        submissions.COLUMNS,
        report.rows,
        report.as_of,
        csvfile.stamp(register.now()),
        kind="document",
    )
    code = 1 if submissions.flagged(report.rows) else 0
    if as_json:
        body = {"as_of": report.as_of, "contract": contract, "file": str(path), "rows": report.rows}
        return code, json.dumps(body, indent=2)
    lines = [
        f"As of {report.as_of}, day {moment.day(report.as_of)} on this computer's clock",
        f"Contract: {contract or submissions.ALL}",
        table.render(report.rows),
        f"File: {path}",
    ]
    return code, "\n".join(lines)


def bundles(
    settings: settings_module.Settings, tag: str, repository: str, dry_run: bool
) -> tuple[int, str]:
    """Build a Git bundle of a release tag from a clone and record its checksum."""

    def run() -> bundle.Built:
        if layout.store(settings.folder).is_file():
            store.create(settings.folder)
        return bundle.build(settings, tag, Path(repository), register.now(), dry_run)

    built = _guard(run)
    count = len(built.large)
    outside = [
        f"Outside the bundle: {count} file{'' if count == 1 else 's'}"
        " kept with Git Large File Storage",
        *(f"  {path}" for path in built.large),
    ]
    lines = (
        [f"Bundle of {tag} to build", "Dry run: nothing written", f"File: {built.file}"]
        if dry_run
        else [f"Bundle of {tag} built", f"File: {built.file}", f"SHA-256: {built.sha256}"]
    )
    return 0, "\n".join([*lines, *(outside if built.large else [])])


def bundled(settings: settings_module.Settings, as_json: bool) -> tuple[int, str]:
    """List the bundles with the state of each file; exit 1 unless each is intact."""
    rows = _guard(lambda: bundle.rows(settings.folder))
    return (1 if bundle.flagged(rows) else 0), table.render(rows, as_json=as_json)
