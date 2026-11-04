"""The Features that name no design document."""

import json
from pathlib import Path

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.record import store
from cmkit.status import moment
from cmkit.status.changes import Report

COLUMNS = ["Feature", "Title", "State"]
LOADER = "work-items"


class NotRead(Exception):
    """The latest work item load did not read the design document field."""


def features(settings: settings_module.Settings, folder: Path) -> Report:
    """Return each Feature, not withdrawn, that names no design document, in id order.

    Outcomes: a Feature with a design document has no row; one with none, or spaces alone, has
    a row with its title and state now; a withdrawn Feature, and a work item of another type,
    have none; SettingMissing with no design document line; NotRead where the latest work item
    load did not read the field; NoLoad with no work item load.
    """
    field = settings.design_document_field
    if not field:
        raise settings_module.SettingMissing(
            "Settings file names no work_tracking.design_document_field"
        )
    withdrawn = {sheet.key(state) for state in settings.withdrawn_states}
    with store.connect(folder) as db:
        as_of = moment.of(db, LOADER)
        counts = db.execute(
            "SELECT counts FROM load_run WHERE loader = ? AND dry_run = 0"
            " ORDER BY finished DESC, id DESC LIMIT 1",
            (LOADER,),
        ).fetchone()[0]
        if field not in json.loads(counts or "{}").get("fields", []):
            raise NotRead(
                f"The latest work-items load did not read {field}; run cm record load work-items"
            )
        named = {
            int(number)
            for number, value in db.execute(
                "SELECT work_item_id, value FROM work_item_field WHERE field = ?", (field,)
            )
            if str(value).strip()
        }
        current = db.execute(
            "SELECT w.id, w.type, w.title, w.state FROM work_item w"
            " JOIN (SELECT id, MAX(rev) AS rev FROM work_item GROUP BY id) m"
            " ON w.id = m.id AND w.rev = m.rev ORDER BY w.id"
        ).fetchall()
    rows: list[dict[str, object]] = [
        {"Feature": int(number), "Title": title, "State": state}
        for number, kind, title, state in current
        if kind == settings.feature_type
        and sheet.key(str(state)) not in withdrawn
        and int(number) not in named
    ]
    return Report(as_of, LOADER, rows)
