"""The platform's sections of the app's file and of the platform repository's file."""

from typing import Any

SYSTEMS = ("fielded_system", "lab_system")
AUTHORITIES = ("ccb", "chief_engineer", "issm", "isso")
APP_LINES = (*SYSTEMS, *AUTHORITIES)


def check_app(lines: dict[str, Any]) -> list[str]:
    """Return the faults of the app's platform section.

    Outcomes: each line of APP_LINES missing or empty is named; two kinds that name one System
    are named; an empty list for a section with each line, and a System for each kind.
    """
    faults = [f"platform.{line} is missing" for line in APP_LINES if not str(lines.get(line, ""))]
    fielded, lab = str(lines.get("fielded_system", "")), str(lines.get("lab_system", ""))
    if fielded and fielded.casefold() == lab.casefold():
        faults.insert(0, "platform.fielded_system and platform.lab_system name one System")
    return faults
