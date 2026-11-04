"""Run a status report from the command: write its file and render it."""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from cmkit import settings as settings_module
from cmkit import table
from cmkit.errors import Failure
from cmkit.record import store
from cmkit.status import csvfile, moment
from cmkit.status.changes import Report, UnknownIteration
from cmkit.status.design import NotRead

LIMITS = {"Title": 40}


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(
    settings: settings_module.Settings,
    name: str,
    columns: list[str],
    build: Callable[[], Report],
    flagged: Callable[[list[dict[str, Any]]], bool],
    as_json: bool,
    kind: str = "status",
) -> tuple[int, str]:
    """Build the report, write its CSV file, and return the exit code and the text to print."""
    try:
        report = build()
    except (
        moment.NoLoad,
        store.NoStore,
        store.NotAStore,
        store.StoreBusy,
        UnknownIteration,
        settings_module.SettingMissing,
        NotRead,
    ) as error:
        raise Failure(str(error)) from error
    path = csvfile.write(
        settings.output_folder,
        name,
        columns,
        report.rows,
        report.as_of,
        csvfile.stamp(_now()),
        kind=kind,
    )
    code = 1 if flagged(report.rows) else 0
    if as_json:
        body = {"as_of": report.as_of, "load": report.load, "file": str(path), "rows": report.rows}
        if report.notes:
            body["notes"] = report.notes
        return code, json.dumps(body, indent=2)
    lines = [
        f"As of {report.as_of} ({report.load} load)",
        table.render(report.rows, limits=LIMITS),
        *report.notes,
        f"File: {path}",
    ]
    return code, "\n".join(lines)
