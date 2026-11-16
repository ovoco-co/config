"""Run the service commands."""

import json
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from cmkit import output, sheet, table
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.record import store
from cmkit.service import impact, register, requests
from cmkit.status import csvfile, moment

FAULTS = (
    sheet.NoFile,
    sheet.NoColumn,
    moment.NoLoad,
    impact.NoService,
    settings_module.SettingMissing,
    store.NoStore,
    store.NotAStore,
    store.StoreBusy,
)


def _guard[Built](settings: settings_module.Settings, build: Callable[[], Built]) -> Built:
    try:
        if workspace_module.store(settings.folder).is_file():
            store.create(settings.folder)
        return build()
    except FAULTS as error:
        raise Failure(str(error)) from error


def registers(
    settings: settings_module.Settings, file: str, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Load the services sheet; exit 1 for a skipped row or an unknown dependency."""
    output.ready(settings.output_folder, dry_run)
    report = _guard(settings, lambda: register.load(settings, Path(file), settings.folder, dry_run))
    body = json.dumps(asdict(report), indent=2)
    note = ""
    if not dry_run and not report.skipped:
        note = output.keep(settings.output_folder, report.loader, report.started, body)
    shown = body if as_json else output.with_note(register.text(report), note)
    return (1 if report.flagged() else 0), shown


def lists(settings: settings_module.Settings, as_json: bool) -> tuple[int, str]:
    """List the services by name."""
    rows = _guard(settings, lambda: register.rows(settings.folder))
    return 0, table.render(rows, as_json=as_json)


def supports(settings: settings_module.Settings, days: int, as_json: bool) -> tuple[int, str]:
    """List the services whose support ended or ends soon; exit 1 when it lists one."""
    if days < 0:
        raise Failure("--days takes a count of days, 0 or more")
    report = _guard(settings, lambda: register.ending(settings.folder, days))
    code = 1 if report.rows else 0
    if as_json:
        return code, json.dumps({"as_of": report.as_of, "rows": report.rows}, indent=2)
    return code, f"As of {report.as_of}\n" + table.render(report.rows)


def impacts(settings: settings_module.Settings, service: str, as_json: bool) -> tuple[int, str]:
    """List the services a change to the service reaches."""
    rows = _guard(settings, lambda: impact.rows(settings.folder, service))
    return 0, table.render(rows, as_json=as_json)


def asks(settings: settings_module.Settings, as_json: bool) -> tuple[int, str]:
    """List the service requests and changes with their findings; exit 1 when one has one."""
    rows = _guard(settings, lambda: requests.rows(settings, settings.folder))
    as_of = _guard(settings, lambda: requests.as_of(settings.folder))
    path = csvfile.write(
        settings.output_folder,
        "requests",
        requests.COLUMNS,
        rows,
        as_of,
        csvfile.stamp(register.now()),
        kind="service",
    )
    code = 1 if requests.flagged(rows) else 0
    if as_json:
        return code, json.dumps({"as_of": as_of, "file": str(path), "rows": rows}, indent=2)
    lines = [f"As of {as_of}", table.render(rows, limits={"Title": 40}), f"File: {path}"]
    return code, "\n".join(lines)
