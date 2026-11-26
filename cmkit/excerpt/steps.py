"""The walk's step for the model excerpts of a release."""

from cmkit.excerpt import components
from cmkit.record.walk import DONE, FINDINGS, KIT, Folder, State, Step, counted, run, tagged


def mapped(found: Folder) -> bool:
    """Return whether the workspace has a tag and a component map to excerpt."""
    return tagged(found) and bool(found.rows("SELECT 1 FROM component_map LIMIT 1"))


def excerpts(found: Folder) -> State:
    """Return the state of the model excerpts of the newest tag's changes."""
    if not found.loaded("files"):
        return run("cm record load files")
    tag = str(found.tag)
    rows = components.check(found.settings, found.path, tag, None)
    produced = sum(1 for r in rows if r["Excerpt"] == components.PRODUCED)
    shown = f"{produced} of {len(rows)} produced"
    if components.flagged(rows):
        flagged = [str(r["Excerpt"]) for r in rows if r["Excerpt"] != components.PRODUCED]
        state = State(FINDINGS, shown, counted(flagged, "changes"))
        state.command = f"cm excerpt check {tag}"
        return state
    return State(DONE, shown)


STEPS: tuple[Step, ...] = (
    Step(
        "S25",
        "Model Excerpts",
        KIT,
        mapped,
        excerpts,
        heading="Excerpt",
        was="Produce A Model Excerpt",
    ),
)
