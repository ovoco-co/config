"""Confirm a release's baseline, which its findings must allow."""

from pathlib import Path

from kitcore import account

from cmkit import settings as settings_module
from cmkit.database import records
from cmkit.database.release_decisions import ReleaseDecision
from cmkit.governance import findings
from cmkit.release import baseline
from cmkit.store import store


def confirm(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    by: str,
    reason: str,
    at: str,
    dry_run: bool,
) -> str:
    """Record the baseline's confirmation with the commit the tag names, and return the commit.

    Outcomes: Refused, recording nothing, while the release's findings say it may not ship.
    """
    store.create(folder)
    report = findings.rows(settings, folder, tag, None)
    if not report.may_ship:
        stopping = [r for r in report.rows if r["Disposition"] in findings.STOPPING]
        named = ", ".join(str(r["Commit"]) for r in stopping)
        raise baseline.Refused(
            f"{tag} may not ship: {len(stopping)} findings open or overdue ({named});"
            " settle them as cm governance findings shows, then confirm"
        )
    with store.connect(folder) as db:
        commit = baseline.tag_commit(db, tag)
    if not dry_run:
        session = records.current()
        session.release_decisions.put(
            ReleaseDecision(
                baseline.repository_of(settings, folder, tag),
                tag,
                baseline.CONFIRMED,
                decided_by=by,
                text=reason,
                decided_at=at,
                commit_id=commit,
                decided_account=account.signed_in(),
            )
        )
        session.commit()
    return commit
