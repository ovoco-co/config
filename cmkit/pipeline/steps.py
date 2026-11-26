"""The walk's step for the audit of the pull requests."""

from cmkit.pipeline import audit
from cmkit.record.walk import DONE, FINDINGS, KIT, Folder, State, Step, code_loaded, counted


def audited(found: Folder) -> State:
    """Return the state of the audit of the pull requests, with each finding counted."""
    rows = audit.rows(found.settings, found.path).rows
    shown = f"{len(rows)} pull requests"
    flagged = [f for r in rows for f in str(r["Finding"]).split("; ") if f]
    with_findings = sum(1 for r in rows if r["Finding"])
    return (
        State(FINDINGS, shown, counted(flagged, "pull requests", with_findings))
        if flagged
        else State(DONE, shown)
    )


STEPS: tuple[Step, ...] = (
    Step(
        "S18",
        "Change Control",
        KIT,
        code_loaded,
        audited,
        heading="Unit Test Audit",
        was="Run The Unit Test Audit",
    ),
)
