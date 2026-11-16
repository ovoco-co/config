"""Run the excerpt commands."""

import json
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from cmkit import output, sheet, table
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.change import show
from cmkit.errors import Failure
from cmkit.excerpt import components, sheets
from cmkit.record import store
from cmkit.release import history
from cmkit.status import moment

FAULTS = (
    sheet.NoFile,
    sheet.NoColumn,
    moment.NoLoad,
    show.NotAChange,
    show.NotInStore,
    history.NoTag,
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


def loads(
    settings: settings_module.Settings, which: str, file: str, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Load the map or the interfaces sheet; exit 1 for a skipped row."""
    loader = sheets.load_map if which == "map" else sheets.load_interfaces
    output.ready(settings.output_folder, dry_run)
    report = _guard(settings, lambda: loader(settings, Path(file), settings.folder, dry_run))
    body = json.dumps(asdict(report), indent=2)
    note = ""
    if not dry_run and not report.skipped:
        note = output.keep(settings.output_folder, report.loader, report.started, body)
    shown = body if as_json else output.with_note(sheets.text(report), note)
    return (1 if report.flagged() else 0), shown


def lists(settings: settings_module.Settings, change_id: int, as_json: bool) -> tuple[int, str]:
    """Print a change's component list and write its names.

    Outcomes: exit 1 for an unmapped file, or for a commit whose files are not read, each named.
    """
    listed = _guard(settings, lambda: components.rows(settings, settings.folder, change_id))
    path = components.produce(settings, settings.folder, listed, sheets.now())
    code = 1 if listed.unmapped or listed.unread else 0
    if as_json:
        body = {
            "change": listed.change,
            "rows": listed.rows,
            "names": listed.names(),
            "unmapped": listed.unmapped,
            "unread": listed.unread,
            "file": str(path),
        }
        return code, json.dumps(body, indent=2)
    lines = [
        f"Change {listed.change}",
        table.render(listed.rows),
        f"Unmapped files: {', '.join(listed.unmapped) or 'none'}",
        *(f"Files not read for commit {c[:8]}; run cm record load files" for c in listed.unread),
        f"File: {path}",
    ]
    return code, "\n".join(lines)


def marks(
    settings: settings_module.Settings,
    change_id: int,
    component: str,
    reason: str | None,
    by: str | None,
    clear: bool,
) -> tuple[int, str]:
    """Mark a component or an interface as not affected by a change, or clear its mark."""
    if clear:
        if not _guard(settings, lambda: components.clear(settings.folder, change_id, component)):
            raise Failure(f"{component} has no mark on change {change_id}")
        return 0, f"Mark cleared for {component} on change {change_id}"
    if not reason or not by:
        raise Failure("Give --reason and --by, or --clear")
    try:
        show.change(settings, settings.folder, change_id)
    except (show.NotInStore, show.NotAChange) as error:
        raise Failure(str(error)) from error
    named = _guard(settings, lambda: components.spelled(settings.folder, component))
    if named is None:
        raise Failure(
            f"{component} is not a component of the map or an interface of the interfaces sheet"
        )
    component = named
    replaced = _guard(
        settings,
        lambda: components.mark(settings.folder, change_id, component, reason, by, sheets.now()),
    )
    line = f"{component} marked as not affected by change {change_id}"
    if replaced:
        line += f", in place of the mark by {replaced[0]}: {replaced[1]}"
    return 0, line


def checks(
    settings: settings_module.Settings, tag: str, since: str | None, as_json: bool
) -> tuple[int, str]:
    """Check each installed change's component list; exit 1 when one is missing or unmapped."""
    rows = _guard(settings, lambda: components.check(settings, settings.folder, tag, since))
    code = 1 if components.flagged(rows) else 0
    return code, table.render(rows, as_json=as_json, limits={"Title": 40})
