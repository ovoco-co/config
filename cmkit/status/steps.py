"""The walk's step for the trace reports of a release."""

from cmkit.record.walk import DONE, KIT, Folder, State, Step, atc_on, page, run, tagged
from cmkit.status import traces

TRACES = ("unimplemented", "test-trace", "requirements-trace", "matrix", "parents")


def tagged_with_atc(found: Folder) -> bool:
    """Return whether the workspace has a tag and an evidence store for ATC."""
    return tagged(found) and atc_on(found)


def trace_reports(found: Folder) -> State:
    """Return the state of the newest tag's trace reports."""
    tag = str(found.tag)
    if not traces.release_runs(found.db, tag):
        state = page()
        state.findings = (
            f"No ATC run of {tag}'s commit is loaded; run ATC in a build of the tag's commit,"
            " then cm pipeline collect"
        )
        return state
    for name in TRACES:
        if not found.reports(f"status-{name}-", tag):
            return run(f"cm status {name} {tag}")
    return State(DONE, "the five trace reports")


STEPS: tuple[Step, ...] = (
    Step(
        "S24",
        "Trace Reports",
        KIT,
        tagged_with_atc,
        trace_reports,
        was="Produce The Trace Reports Of A Release",
    ),
)
