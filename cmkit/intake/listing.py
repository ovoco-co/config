"""The change request list with each one's approval."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.record import store

QUERY = """
SELECT c.number, c.title, c.feature_id, s.state, s.changed_by, s.changed_at,
       COALESCE(c.requirement_id, '')
FROM change_request c
LEFT JOIN work_item_state s
  ON s.work_item_id = c.feature_id
 AND s.rev = (SELECT MAX(rev) FROM work_item_state WHERE work_item_id = c.feature_id)
ORDER BY c.number
"""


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
        for number, title, feature_id, state, _, _, requirement in db.execute(QUERY):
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
