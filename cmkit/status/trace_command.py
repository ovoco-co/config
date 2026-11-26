"""Run a trace report from the command: write a file for each table and render."""

import json
from collections.abc import Callable
from datetime import UTC, datetime

from cmkit import output, table
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.api import csvfile, moment
from cmkit.errors import Failure
from cmkit.release import history
from cmkit.status.traces import Trace
from cmkit.store import store

LIMITS = {"Title": 40}


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(
    settings: settings_module.Settings,
    name: str,
    tag: str,
    build: Callable[[], Trace],
    as_json: bool,
) -> tuple[int, str]:
    """Build the report, write a CSV file for each table, and return the exit code and text."""
    try:
        if workspace_module.store(settings.folder).is_file():
            store.create(settings.folder)
        trace = build()
    except (
        moment.NoLoad,
        history.NoTag,
        store.NoStore,
        store.NotAStore,
        store.StoreBusy,
    ) as error:
        raise Failure(str(error)) from error
    time = csvfile.stamp(_now())
    files = [
        csvfile.write(
            settings.output_folder,
            "-".join(output.file_safe(part) for part in (name, one.name, tag) if part),
            one.columns,
            one.rows,
            trace.as_of,
            time,
        )
        for one in trace.tables
    ]
    code = 1 if trace.flagged else 0
    if as_json:
        body = {
            "as_of": trace.as_of,
            "load": trace.load,
            "statement": trace.statement,
            "tables": [
                {"name": one.name, "title": one.title, "file": str(path), "rows": one.rows}
                for one, path in zip(trace.tables, files, strict=True)
            ],
        }
        return code, json.dumps(body, indent=2)
    lines = [f"As of {trace.as_of} ({trace.load})", trace.statement]
    for one, path in zip(trace.tables, files, strict=True):
        lines += ["", one.title, table.render(one.rows, limits=LIMITS), f"File: {path}"]
    return code, "\n".join(lines)
