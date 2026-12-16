"""What each site system should run, read from the CMDB."""

from datetime import UTC, datetime

from cmkit import sheet
from cmkit.database import cmdb, records

Key = tuple[str, str]
Expected = tuple[str, str, str, str]


def now() -> str:
    """Return the time as the kit writes it."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def skips(items: list[tuple[int, str]]) -> str:
    """Return the skipped rows for a report line, or none."""
    return ", ".join(f"line {line} ({reason})" for line, reason in items) or "none"


def held() -> dict[Key, Expected]:
    """Return what each site system should run, by site and system in any capitals.

    Outcomes per system: its site, its name, its release, and its updates joined by semicolons;
    a row with no site, system or release is left out, and a site system met again keeps its
    first row.
    """
    found: dict[Key, Expected] = {}
    for cells in records.current().cmdb.sheet(cmdb.INSTALLS):
        if not cells["Site"] or not cells["System"] or not cells["Release"]:
            continue
        at = (sheet.key(cells["Site"]), sheet.key(cells["System"]))
        if at in found:
            continue
        updates = ";".join(sheet.updates(cells["Updates"]))
        found[at] = (cells["Site"], cells["System"], cells["Release"], updates)
    return found
