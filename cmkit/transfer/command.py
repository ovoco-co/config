"""Run the transfer commands."""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from cmkit import settings as settings_module
from cmkit import table
from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.record import store
from cmkit.transfer import book, manifest, receipts

DRY = "Dry run: nothing written"
FAULTS = (book.Refused, manifest.NoItems, store.NoStore, store.NotAStore, store.StoreBusy)


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _guard[Built](settings: settings_module.Settings, build: Callable[[], Built]) -> Built:
    try:
        if workspace_module.store(settings.folder).is_file():
            store.create(settings.folder)
        return build()
    except FAULTS as error:
        raise Failure(str(error)) from error


def requests(
    settings: settings_module.Settings,
    folder: str,
    facts: dict[str, str],
    dry_run: bool,
    as_json: bool,
) -> tuple[int, str]:
    """Request a transfer of a folder's files and print its items and its manifest."""
    made = _guard(settings, lambda: book.request(settings, Path(folder), facts, _now(), dry_run))
    if as_json:
        body = {"reference": made.reference, "manifest": str(made.manifest), "items": made.items}
        return 0, json.dumps(body, indent=2)
    rows = [{"Item": i["path"], "Size": i["size"], "Hash": i["sha256"]} for i in made.items]
    lines = [
        f"Transfer {made.reference} {'to request' if dry_run else 'requested'}",
        *([DRY] if dry_run else []),
    ]
    last = [] if dry_run else [f"Manifest: {made.manifest}"]
    return 0, "\n".join([*lines, table.render(rows), *last])


def approves(
    settings: settings_module.Settings, reference: str, agent: str, dry_run: bool
) -> tuple[int, str]:
    """Approve a requested transfer's batch."""
    path = _guard(settings, lambda: book.approve(settings, reference, agent, _now(), dry_run))
    done = "to approve" if dry_run else "approved"
    lines = [f"Transfer {reference} {done} by {agent}", *([DRY] if dry_run else [])]
    return 0, "\n".join([*lines, f"Manifest: {path}"])


def receives(
    settings: settings_module.Settings,
    manifest_file: str,
    folder: str,
    dry_run: bool,
    as_json: bool,
    received_by: str = "",
) -> tuple[int, str]:
    """Check the arrived items against the manifest; exit 1 unless the result is intact."""
    got = _guard(
        settings,
        lambda: book.receive(
            settings, Path(manifest_file), Path(folder), _now(), dry_run, received_by
        ),
    )
    code = 0 if got.result == "intact" else 1
    if as_json:
        body = {"reference": got.reference, "result": got.result, "rows": got.rows}
        return code, json.dumps(body, indent=2)
    lines = [
        f"Transfer {got.reference} {'checked' if dry_run else 'received'}",
        *([DRY] if dry_run else []),
    ]
    return code, "\n".join([*lines, table.render(got.rows), f"Result: {got.result}"])


def lists(settings: settings_module.Settings, as_json: bool) -> tuple[int, str]:
    """List the transfers, newest first."""
    rows = _guard(settings, lambda: book.rows(settings.folder))
    return 0, table.render(rows, as_json=as_json)


def shows(settings: settings_module.Settings, reference: str, as_json: bool) -> tuple[int, str]:
    """Show one transfer's facts and its items with both hashes."""
    shown = _guard(settings, lambda: book.show(settings.folder, reference))
    if as_json:
        return 0, json.dumps({"facts": shown.facts, "items": shown.items}, indent=2)
    facts = [f"{name}: {value}" for name, value in shown.facts.items()]
    return 0, "\n".join([*facts, table.render(shown.items)])


def receipt(
    settings: settings_module.Settings,
    folder: str,
    facts: dict[str, object],
    dry_run: bool,
    as_json: bool,
) -> tuple[int, str]:
    """Record a receipt of software from another organization, each file with its hash."""
    made = _guard(settings, lambda: receipts.record(settings, Path(folder), facts, _now(), dry_run))
    if as_json:
        return 0, json.dumps({"reference": made.reference, "items": made.items}, indent=2)
    rows = [{"Item": i["path"], "Size": i["size"], "Hash": i["sha256"]} for i in made.items]
    first = f"Receipt {made.reference} {'to record' if dry_run else 'recorded'}"
    return 0, "\n".join([first, *([DRY] if dry_run else []), table.render(rows)])


def received(
    settings: settings_module.Settings, reference: str | None, as_json: bool
) -> tuple[int, str]:
    """List the receipts, or one receipt's files with their hashes."""
    if reference:
        rows = _guard(settings, lambda: receipts.items(settings.folder, reference))
    else:
        rows = _guard(settings, lambda: receipts.rows(settings.folder))
    return 0, table.render(rows, as_json=as_json)
