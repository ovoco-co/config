"""Compare what each site system should run with its latest install."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.api import Report, moment
from cmkit.database import records
from cmkit.install import expected as should_run
from cmkit.store import store

LOADS = ("installs",)
COLUMNS = [
    "Site",
    "System",
    "Expected release",
    "Installed release",
    "Expected updates",
    "Installed updates",
    "Installed on",
    "Difference",
]
MATCHES = "matches"


def difference(expected: tuple[str, str] | None, installed: tuple[str, str] | None) -> str:
    """Return how a site system's latest install differs from what it should run.

    Outcomes: matches; not installed; not expected; release differs; updates differ.
    """
    if installed is None:
        return "not installed"
    if expected is None:
        return "not expected"
    if expected[0] != installed[0]:
        return "release differs"
    if set(filter(None, expected[1].split(";"))) != set(filter(None, installed[1].split(";"))):
        return "updates differ"
    return MATCHES


def rows(settings: settings_module.Settings, folder: Path, every: bool) -> Report:
    """Return one row per site system that differs, or per site system when every is set."""
    with store.connect(folder) as db:
        as_of = min(moment.of(db, loader) for loader in LOADS)
        latest: dict[tuple[str, str], tuple[str, str, str, str, str]] = {}
        installs = sorted(
            records.current().facts.rows("install"), key=lambda r: (str(r["date"]), int(r["id"]))
        )
        for site_key, system_key, site, system, release, updates, day in (
            (
                r["site_key"],
                r["system_key"],
                r["site"],
                r["system"],
                r["release"],
                r["updates"],
                r["date"],
            )
            for r in installs
        ):
            latest[(site_key, system_key)] = (site, system, release, updates, day)
    expected = should_run.held()
    report = Report(as_of, "expected and installs")
    for at in sorted(set(expected) | set(latest)):
        should, runs = expected.get(at), latest.get(at)
        found = difference(
            (should[2], should[3]) if should else None, (runs[2], runs[3]) if runs else None
        )
        if found == MATCHES and not every:
            continue
        named = should or runs
        assert named is not None
        report.rows.append(
            {
                "Site": named[0],
                "System": named[1],
                "Expected release": should[2] if should else "",
                "Installed release": runs[2] if runs else "",
                "Expected updates": should[3] if should else "",
                "Installed updates": runs[3] if runs else "",
                "Installed on": runs[4] if runs else "",
                "Difference": found,
            }
        )
    return report


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether a row is a difference."""
    return any(r["Difference"] != MATCHES for r in rows)
