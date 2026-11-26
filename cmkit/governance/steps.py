"""The walk's step for the baseline audit of a release."""

from cmkit.governance import findings
from cmkit.record.walk import DONE, FINDINGS, KIT, Folder, State, Step, counted, tagged, values
from cmkit.release import baseline


def baseline_audited(found: Folder) -> State:
    """Return the state of the newest tag's baseline audit and confirmation."""
    tag = str(found.tag)
    report = findings.rows(found.settings, found.path, tag, None)
    if report.may_ship:
        standing = baseline.confirmation(found.path, tag)
        if standing.state == "confirmed":
            return State(DONE, f"baseline confirmed by {standing.by} at {standing.at}")
        return values(f"cm release confirm {tag} --by <name> --reason <reason>")
    dispositions = [str(r["Disposition"]) for r in report.rows]
    return State(FINDINGS, f"{len(report.rows)} findings", counted(dispositions, "findings"))


STEPS: tuple[Step, ...] = (
    Step(
        "S23",
        "Releases",
        KIT,
        tagged,
        baseline_audited,
        heading="Baseline Audit",
        was="Run The Baseline Audit",
    ),
)
