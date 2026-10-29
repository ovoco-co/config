"""Check the service requests and changes against the register and the board."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.change import approval, listing
from cmkit.record import store
from cmkit.status import moment

COLUMNS = ["Id", "Kind", "Title", "Service", "State", "Decided by", "Decided at", "Finding"]


def finding(
    named: str, known: bool, kind: str, approved: bool, approver: str, board: list[str]
) -> str:
    """Return what a person should look at on a request or a change, or blank.

    Outcomes: no service named, for a request; unknown service; approved outside the board, for
    an approved change whose approver is not on a stated board; blank otherwise. A work item of
    the change type with no service named is no service change, and has no row.
    """
    if not named:
        return "no service named"
    if not known:
        return "unknown service"
    members = {sheet.key(name) for name in board}
    if kind == "change" and approved and members and sheet.key(approver) not in members:
        return "approved outside the board"
    return ""


def rows(settings: settings_module.Settings, folder: Path) -> list[dict[str, Any]]:
    """Return each service request and service change with its service and its finding."""
    settings.require_service()
    kinds = {
        sheet.key(settings.service_request_type): "request",
        sheet.key(settings.service_change_type): "change",
    }
    with store.connect(folder) as db:
        moment.of(db, "work-items")
        moment.of(db, "services")
        items, titles, _ = listing.facts(db)
        standing = approval.standing(db, settings.approved_state, settings.withdrawn_states)
        services = {
            str(key): str(name) for key, name in db.execute("SELECT service_key, name FROM service")
        }
        named: dict[str, dict[int, str]] = {}
        for item, name, value in db.execute(
            "SELECT work_item_id, field, value FROM work_item_field"
        ):
            named.setdefault(str(name), {})[int(item)] = str(value)
    fields = {
        "request": settings.service_field,
        "change": settings.service_change_field or settings.service_field,
    }
    result = []
    for item_id in sorted(items):
        item_kind, _, state = items[item_id]
        if sheet.key(item_kind or "") not in kinds:
            continue
        kind = kinds[sheet.key(item_kind or "")]
        service = named.get(fields[kind], {}).get(item_id, "").strip()
        if kind == "change" and not service:
            continue
        approved = kind == "change" and item_id in standing
        by, at = standing.get(item_id, ("", "")) if approved else ("", "")
        found = finding(
            service,
            sheet.key(service) in services,
            kind,
            approved,
            by or "",
            settings.service_board,
        )
        values = (
            item_id,
            kind,
            titles.get(item_id, ""),
            services.get(sheet.key(service), service),
            state,
            by or "",
            at or "",
            found,
        )
        result.append(dict(zip(COLUMNS, values, strict=True)))
    return result


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a row has a finding."""
    return any(r["Finding"] for r in rows)


def as_of(folder: Path) -> str:
    """Return the moment the list describes: the later of the work item and services loads."""
    with store.connect(folder) as db:
        return max(moment.of(db, "work-items"), moment.of(db, "services"))
