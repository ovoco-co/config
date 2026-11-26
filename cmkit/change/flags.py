"""When each commit on an integration branch was first judged flagged, and when it passed."""

import sqlite3
from typing import Any

from cmkit.change import listing
from cmkit.store import store


def note(db: Any, line: listing.Line, rows: list[dict[str, Any]], at: str) -> None:
    """Keep when each commit was first judged flagged, and when it first passed after that.

    A store whose flags wait for cm workspace upgrade keeps nothing, and the report still reads.
    """
    if not store.later_keys_ready(db):
        return
    try:
        held = {
            str(c)[:8]: (str(c), settled)
            for c, settled in db.execute(
                f"SELECT commit_id, settled_at FROM commit_flag WHERE {listing.ON_LINE}", line
            )
        }
    except sqlite3.OperationalError:
        return
    for row in rows:
        short, status = str(row["Commit"]), str(row["Status"])
        if status not in listing.PASSING and short not in held:
            db.execute(
                "INSERT OR IGNORE INTO main.commit_flag (repository, branch, commit_id,"
                " first_flagged_at, first_status) VALUES (?,?,?,?,?)",
                (*line, short, at, status),
            )
        elif status in listing.PASSING and short in held and held[short][1] is None:
            db.execute(
                "UPDATE main.commit_flag SET settled_at = ?, settled_as = ?"
                f" WHERE {listing.ON_LINE} AND commit_id = ?",
                (at, status, *line, held[short][0]),
            )
