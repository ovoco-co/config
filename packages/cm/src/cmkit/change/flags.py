"""When each commit on an integration branch was first judged flagged, and when it passed."""

from typing import Any

from cmkit.change import listing
from cmkit.database import records
from cmkit.database.commit_flags import CommitFlag


def note(line: listing.Line, rows: list[dict[str, Any]], at: str) -> None:
    """Keep when each commit was first judged flagged, and when it first passed after that.

    Outcomes: a flag added for a commit the rule flags that has none; a held flag settled the
    first time its commit passes; the change committed when there was one.
    """
    session = records.current()
    held = {f.commit_id[:8]: f for f in session.commit_flags.on_branch(*line)}
    changed = False
    for row in rows:
        short, status = str(row["Commit"]), str(row["Status"])
        flag = held.get(short)
        if status not in listing.PASSING and flag is None:
            session.commit_flags.put(CommitFlag(*line, short, at, status))
            changed = True
        elif status in listing.PASSING and flag is not None and flag.settled_at is None:
            flag.settled_at, flag.settled_as = at, status
            session.commit_flags.put(flag)
            changed = True
    if changed:
        session.commit()
