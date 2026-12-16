"""The change request list with each one's approval."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.database import records
from cmkit.store import store

QUERY = (
    "SELECT number, title, feature_id, COALESCE(requirement_id, '') FROM change_request"
    " ORDER BY number"
)


def _file(settings: settings_module.Settings, folder: Path, number: str) -> Path:
    """Return where ATC's requirement file of the change request is, by its requirement's id."""
    where = Path(settings.atc_requirements)
    return (where if where.is_absolute() else folder / where) / f"{number}.req.md"


def rows(settings: settings_module.Settings, folder: Path) -> list[dict[str, Any]]:
    """Return one row per change request with its Feature and approval.

    With atc.requirements each row also says whether ATC's requirement file is there.
    """
    with store.connect(folder) as db:
        approvals = listing.approved(db, settings)
        result = []
        # a Feature's state is the work item facts', joined here until change requests move
        states = {r.id: r.state for r in records.current().work_items.latest()}
        for number, title, feature_id, requirement in db.execute(QUERY):
            state = states.get(int(feature_id)) if feature_id is not None else None
            by, at = (
                approvals.get(int(feature_id), ("", "")) if feature_id is not None else ("", "")
            )
            row = {
                "Number": number,
                "Title": title,
                "Feature": feature_id if feature_id is not None else "",
                "State": state or "",
                "Approved by": by,
                "Approved at": at,
            }
            if settings.atc_requirements:
                found = _file(settings, folder, requirement or number).is_file()
                row["Requirement file"] = "found" if found else "missing"
            result.append(row)
        return result
