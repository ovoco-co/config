"""The list of releases: one row per tag with its type."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.api import Report
from cmkit.database import records
from cmkit.record import kinds
from cmkit.release import history, load_tags
from cmkit.store import store

LOAD = "tags"
COLUMNS = ["Tag", "Type", "Commit", "Tagged by", "Tagged at", "Commits", "Previous", "Inside"]


def rows(settings: settings_module.Settings, folder: Path) -> Report:
    """Return one row per tag, newest first by the commits it reaches.

    Outcomes: Previous is the release before the tag, made before it; Inside names a tag made
    before it that already holds its commit, which a tag on an older commit has.
    """
    with store.connect(folder) as db:
        as_of = history.as_of(db, (LOAD,))
        reach, marks = history.read()
        times = history.made()
        tags = [
            (t.name, t.commit_id, t.tagged_by, t.tagged_at) for t in records.current().tags.tags()
        ]
    report = Report(as_of, LOAD)
    for name, commit, by, at in sorted(tags, key=lambda t: (-len(reach[t[0]]), t[0])):
        report.rows.append(
            {
                "Tag": name,
                "Type": kinds.kind(name, settings.release_types),
                "Commit": str(commit)[:8],
                "Tagged by": by or "",
                "Tagged at": (at if load_tags.zoned(at) else f"{at} local") if at else "",
                "Commits": len(reach[name]),
                "Previous": history.previous(name, reach, marks, times) or "",
                "Inside": history.inside(name, reach, marks, times) or "",
            }
        )
    return report


def flagged(rows: list[dict[str, Any]], forms: dict[str, str]) -> bool:
    """Return whether forms are stated and a tag matches none."""
    return bool(forms) and any(not r["Type"] for r in rows)
