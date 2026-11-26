"""The walk's steps for declaring a release and writing its version description."""

from cmkit import output
from cmkit.record.walk import DONE, KIT, VALUES, Folder, State, Step, run, tagged, values
from cmkit.release import baseline


def declared(found: Folder) -> State:
    """Return the state of the newest tag's declaration of its known problems."""
    tag = str(found.tag)
    made = baseline.declaration(found.path, tag)
    if made is None:
        return run(f"cm release problems {tag}")
    return State(DONE, f"problems declared on {made.day}: {len(made.problems)}")


def svd_section(found: Folder) -> bool:
    """Return whether the workspace has a tag and names a folder of SVD sections."""
    return tagged(found) and bool(found.settings.svd_sections_folder)


def svd(found: Folder) -> State:
    """Return the state of the newest tag's software version description."""
    tag = str(found.tag)
    folder = found.settings.output_folder / "reports"
    marked = output.file_safe(tag)
    written = sorted(folder.glob(f"svd-{marked}-*.md")) if folder.is_dir() else []
    return State(DONE, written[-1].name) if written else values(f"cm release svd {tag}")


STEPS: tuple[Step, ...] = (
    Step(
        "S23b",
        "Releases",
        KIT,
        tagged,
        declared,
        heading="Known Problems",
        was="Declare The Problems A Release Ships With",
    ),
    Step(
        "S27b",
        "Release Delivery",
        VALUES,
        svd_section,
        svd,
        heading="Software Version Description",
        was="Write The Software Version Description",
    ),
)
