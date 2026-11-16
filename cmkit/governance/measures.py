"""The governance measures: how commits arrive, how departures settle, and whether they recur."""

import sqlite3
import statistics
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.governance import acceptance, findings
from cmkit.record import store
from cmkit.release import audit, history

ARRIVE = "Do commits arrive under approved changes?"
SETTLE = "How quickly is a departure settled?"
RECUR = "Does the same departure recur?"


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


def _days(start: str, end: str) -> float:
    def moment(text: str) -> datetime:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))

    return (moment(end) - moment(start)).total_seconds() / 86400


def _report_days(db: Any, line: listing.Line, since: str | None, tag: str) -> int:
    """Return the days of an approved report period after the earlier release, through this one."""
    dates = {str(n): str(at or "")[:10] for n, at in db.execute("SELECT name, tagged_at FROM tag")}
    end = date.fromisoformat(dates[tag])
    start = date.fromisoformat(dates[since]) + timedelta(days=1) if since else None
    days: set[date] = set()
    for proposed, until in db.execute(
        f"SELECT proposed_at, until FROM acceptance WHERE {listing.ON_LINE}"
        " AND effectivity = 'period' AND disposition IN ('approved', 'closed')"
        " AND withdrawn_at IS NULL",
        line,
    ):
        first = max(date.fromisoformat(str(proposed)[:10]), start or date.min)
        last = min(date.fromisoformat(str(until)), end)
        days |= {first + timedelta(days=n) for n in range((last - first).days + 1)}
    return len(days)


def _count(counted: Counter[str]) -> str:
    return ", ".join(f"{k} {v}" for k, v in sorted(counted.items())) or "none"


def release(settings: settings_module.Settings, folder: Path, tag: str) -> list[dict[str, str]]:
    """Return the measures of the commits the release adds since the release before it."""
    line = listing.line_of(settings)
    audited = audit.rows(settings, folder, tag, None)
    shorts = {str(r["Commit"]) for r in audited.rows}
    with store.connect(folder) as db:
        flags = [
            (str(c)[:8], str(first), settled, str(as_ or ""))
            for c, first, settled, as_ in db.execute(
                "SELECT commit_id, first_flagged_at, settled_at, settled_as FROM commit_flag"
                f" WHERE {listing.ON_LINE}",
                line,
            )
            if str(c)[:8] in shorts
        ]
        reported = _report_days(db, line, audited.since, tag)
    settled = [_days(first, str(at)) for _, first, at, _ in flags if at]
    status = {str(r["Commit"]): str(r["Status"]) for r in audited.rows}
    corrected = sum(1 for c, _, _, _ in flags if status.get(c) == "authorized")
    covering = [
        r
        for r in acceptance.records(folder, line)
        if not r["withdrawn_at"] and any(c[:8] in shorts for c in r["commits"])
    ]
    kinds = Counter(f"{r['classification']} {r['disposition']}" for r in covering)
    actions = Counter(
        "closed" if r["disposition"] == acceptance.CLOSED else "open" for r in covering
    )
    found = findings.rows(settings, folder, tag, None)
    states = Counter(str(r["Disposition"]) for r in found.rows)
    return [
        {"Question": ARRIVE, "Measure": "Commits", "Count": _count(Counter(status.values()))},
        {"Question": ARRIVE, "Measure": "Report days", "Count": str(reported)},
        {
            "Question": SETTLE,
            "Measure": "Days to settle",
            "Count": (
                f"mean {statistics.mean(settled):.1f}, longest {max(settled):.1f}, "
                if settled
                else ""
            )
            + f"{len(settled)} settled, {len(flags) - len(settled)} not settled",
        },
        {"Question": SETTLE, "Measure": "Corrected", "Count": str(corrected)},
        {
            "Question": SETTLE,
            "Measure": "Acceptances",
            "Count": f"{_count(kinds)}; corrective actions open {actions['open']},"
            f" closed {actions['closed']}",
        },
        {
            "Question": RECUR,
            "Measure": "Findings",
            "Count": f"open {states['open'] + states['overdue']}, accepted {states['accepted']},"
            f" resolved {states['resolved']}",
        },
    ]


def trend(settings: settings_module.Settings, folder: Path) -> list[dict[str, str]]:
    """Return each release's flagged commits and findings, oldest first, with mean and spread."""
    with store.connect(folder) as db:
        reach, _ = history.read(db)
        named = [
            str(n)
            for (n,) in db.execute(
                "SELECT name FROM tag WHERE repository = ? COLLATE NOCASE",
                (settings.require_repository(),),
            )
        ]
    rows = []
    for tag in sorted(named, key=lambda t: (len(reach.get(t, set())), t)):
        flagged = audit.rows(settings, folder, tag, None).flagged
        found = len(findings.rows(settings, folder, tag, None).rows)
        rows.append({"Release": tag, "Flagged": str(flagged), "Findings": str(found)})
    if len(rows) > 1:
        for label, how in (("Mean", statistics.mean), ("Standard deviation", statistics.stdev)):
            rows.append(
                {
                    "Release": label,
                    "Flagged": f"{how(float(r['Flagged']) for r in rows[: len(named)]):.1f}",
                    "Findings": f"{how(float(r['Findings']) for r in rows[: len(named)]):.1f}",
                }
            )
    return rows
