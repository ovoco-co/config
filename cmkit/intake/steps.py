"""The walk's steps for converting change requests and writing requirement files."""

from cmkit.intake import listing as intake_listing
from cmkit.record.walk import DONE, ELSEWHERE, VALUES, Folder, State, Step, page, run, values


def intake(found: Folder) -> bool:
    """Return whether the workspace names a change request export to convert."""
    return bool(found.settings.export_type)


def requirements(found: Folder) -> bool:
    """Return whether the workspace converts exports and names ATC's requirements."""
    return intake(found) and bool(found.settings.atc_requirements)


def converted(found: Folder) -> State:
    """Return the state of converting the change request export."""
    rows = intake_listing.rows(found.settings, found.path)
    if not rows:
        return values("cm intake convert <export>")
    if any(r["Feature"] == "" for r in rows):
        return run("cm intake create")
    features = ", ".join(str(r["Feature"]) for r in rows)
    return State(DONE, f"{len(rows)} change requests, Features {features}")


def requirement_files(found: Folder) -> State:
    """Return the state of the requirement file of each converted change request."""
    rows = intake_listing.rows(found.settings, found.path)
    if rows and all(r["Requirement file"] == "found" for r in rows):
        return State(DONE, f"{len(rows)} found")
    return page()


STEPS: tuple[Step, ...] = (
    Step(
        "S13",
        "Change Requests",
        VALUES,
        intake,
        converted,
        heading="Change Request Export",
        was="Convert A Change Request Export",
    ),
    Step(
        "S14",
        "Change Requests",
        ELSEWHERE,
        requirements,
        requirement_files,
        heading="Requirement Files",
        was="Write Requirement Files From A Change Request Export",
    ),
)
