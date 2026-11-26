"""The problem screening: the non-conformances and the causes that need corrective action."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from kitcore import sqlserver as database

from cmkit import settings as settings_module
from cmkit import table
from cmkit.api import csvfile
from cmkit.errors import Failure
from cmkit.status import problems as problem_reports
from cmkit.status.metrics import FIGURE_COLUMNS, shown_time
from cmkit.status.problems import Problem
from cmkit.warehouse import load

YES, NO, UNDETERMINED = "yes", "no", "undetermined"
RECURRENCE = 2


@dataclass
class Version:
    """A release as the warehouse keeps it: its name, its product line, and its number."""

    name: str
    line: str
    number: str


@dataclass
class Install:
    """One install: the site system, its day, and the name of the release installed."""

    site_system: str
    day: date | None
    release: str


@dataclass
class Screening:
    """One open problem's two screenings, each with its outcome and its reason."""

    number: int
    title: str
    non_conformance: str
    non_conformance_reason: str
    corrective_action: str
    corrective_action_reason: str


def parts(number: str) -> tuple[tuple[int, int | str], ...]:
    """Return a version number as its parts, a number as a number, for ordering.

    Outcomes: 1.10 follows 1.9, and 1.0.1 follows 1.0; a part that is not a number sorts after
    the numbers, by its text.
    """
    found: list[tuple[int, int | str]] = []
    for part in number.strip().split("."):
        found.append((0, int(part)) if part.isdigit() else (1, part))
    return tuple(found)


def running(installs: list[Install]) -> dict[str, str]:
    """Return each site system with the release of its latest install, by the install's day."""
    latest: dict[str, Install] = {}
    for one in installs:
        held = latest.get(one.site_system)
        if held is None or (one.day or date.min) >= (held.day or date.min):
            latest[one.site_system] = one
    return {system: one.release for system, one in latest.items()}


def in_release(found: Version, fixed: Version | None, release: Version) -> bool:
    """Say whether a problem found in one release and fixed in another is in the release given.

    Outcomes: the release is of the found in release's line, at or after it, and before the
    fixed in release where that is of the same line.
    """
    if release.line.casefold() != found.line.casefold():
        return False
    if parts(release.number) < parts(found.number):
        return False
    if fixed is not None and fixed.line.casefold() == found.line.casefold():
        return parts(release.number) < parts(fixed.number)
    return True


def first_number(priority: str) -> int | None:
    """Return the first number a Board Priority names, or None."""
    found = re.search(r"\d+", priority)
    return int(found.group()) if found else None


def _non_conformance(
    one: Problem, versions: Mapping[str, Version], runs: Mapping[str, str]
) -> tuple[str, str]:
    """Return the non-conformance screening of a problem and its reason.

    Outcomes: no where the Board Priority names a number other than 1; otherwise undetermined,
    naming every input it lacks, where the problem cannot be placed in the releases the site
    systems run; no where no site system runs a release with the problem; yes at Board
    Priority 1, and undetermined with no Board Priority.
    """
    priority = first_number(one.priority) if one.priority else None
    if one.priority and priority != 1:
        return NO, f"Board Priority {one.priority}"
    found = versions.get(one.found_in.casefold()) if one.found_in else None
    fixed = versions.get(one.fixed_in.casefold()) if one.fixed_in else None
    missing = [] if one.priority else ["No Board Priority"]
    if not one.found_in:
        missing.append("No found in release")
    elif found is None:
        missing.append(f"Its found in release, {one.found_in}, names no Version")
    if one.fixed_in and fixed is None:
        missing.append(f"Its fixed in release, {one.fixed_in}, names no Version")
    if not runs:
        missing.append("No install in the warehouse")
    if found is None or len(missing) > (0 if one.priority else 1):
        return UNDETERMINED, "; ".join(missing)
    held = [
        (system, name)
        for system, name in sorted(runs.items())
        if name.casefold() in versions and in_release(found, fixed, versions[name.casefold()])
    ]
    if not held:
        return NO, "In no release a site system runs"
    if not one.priority:
        return UNDETERMINED, "No Board Priority"
    system, name = held[0]
    return YES, f"Board Priority 1, in {name}, which {system} runs"


def _corrective_action(one: Problem, listed: list[Problem], since: date | None) -> tuple[str, str]:
    """Return the corrective action screening of a problem and its reason."""
    if not one.cause:
        return UNDETERMINED, "No Cause"
    others = [
        p
        for p in listed
        if p.number != one.number
        and p.cause.casefold() == one.cause.casefold()
        and (since is None or (p.created is not None and p.created.date() >= since))
    ]
    count = len(others)
    said = f"Cause {one.cause}, shared by {count} {'other' if count == 1 else 'others'}"
    if since is not None:
        said += f" found since {since}"
    return (YES if count >= RECURRENCE else NO), said


def screen(
    listed: list[Problem],
    versions: Mapping[str, Version],
    runs: Mapping[str, str],
    since: date | None,
) -> list[Screening]:
    """Return the screenings of the open problems, in the order given.

    Outcomes: the non-conformance screening reads yes for Board Priority 1 in a release a site
    system runs, no where the priority is another or no site system runs a release with the
    problem, and undetermined where an input it needs is missing; the corrective action
    screening reads yes where at least two other problems found since the day share the Cause.
    """
    made = []
    for one in listed:
        if one.closed is not None:
            continue
        conformance, reason = _non_conformance(one, versions, runs)
        action, why = _corrective_action(one, listed, since)
        made.append(Screening(one.number, one.title, conformance, reason, action, why))
    return made


SCREENING_COLUMNS = [
    "Problem",
    "Title",
    "Non-conformance",
    "Non-conformance reason",
    "Corrective action",
    "Corrective action reason",
]


@dataclass
class Report:
    """The screening as printed and written: the exit, the heading, the figures, the rows."""

    code: int
    heading: list[str]
    figures: list[dict[str, Any]]
    rows: list[dict[str, Any]]


def day_of(given: str | None) -> date | None:
    """Return the day --since gives, or None; Failure for a value that is not a day."""
    if given is None:
        return None
    try:
        return date.fromisoformat(given)
    except ValueError as error:
        raise Failure("--since has to be a day, YYYY-MM-DD") from error


def report(
    listed: list[Problem],
    versions: Mapping[str, Version],
    installs: list[Install],
    since: date | None,
    area: str | None,
    loaded: datetime,
) -> Report:
    """Return the screening of the open problems given, as printed and written."""
    made = screen(listed, versions, running(installs), since)
    heading = [
        f"Problem screening, {'found since ' + str(since) if since else 'every day'},"
        f" {'area ' + area if area else 'all areas'}, from the facts load of {shown_time(loaded)}",
        f"Open problems screened: {len(made)}",
    ]

    def counted(outcome: str, field: str) -> str:
        return str(sum(1 for s in made if getattr(s, field) == outcome))

    figures = [
        {
            "Metric": "Site systems with an install",
            "Figure": str(len(running(installs))),
            "Rule": "The site systems whose release the screening reads from their latest install",
        },
        {
            "Metric": "Non-conformances",
            "Figure": counted(YES, "non_conformance"),
            "Rule": "Open problems of Board Priority 1 in a release a site system runs, as its"
            " latest install states",
        },
        {
            "Metric": "Non-conformance undetermined",
            "Figure": counted(UNDETERMINED, "non_conformance"),
            "Rule": "Open problems whose screening lacks an input, which the row names",
        },
        {
            "Metric": "Corrective actions",
            "Figure": counted(YES, "corrective_action"),
            "Rule": "Open problems whose Cause at least two other problems"
            f"{' found since ' + str(since) if since else ''} share",
        },
        {
            "Metric": "Corrective action undetermined",
            "Figure": counted(UNDETERMINED, "corrective_action"),
            "Rule": "Open problems with no Cause",
        },
    ]
    rows = [
        {
            "Problem": s.number,
            "Title": s.title,
            "Non-conformance": s.non_conformance,
            "Non-conformance reason": s.non_conformance_reason,
            "Corrective action": s.corrective_action,
            "Corrective action reason": s.corrective_action_reason,
        }
        for s in made
    ]
    flagged = any(
        YES in (s.non_conformance, s.corrective_action)
        or UNDETERMINED in (s.non_conformance, s.corrective_action)
        for s in made
    )
    return Report(1 if flagged else 0, heading, figures, rows)


def _releases_and_installs(
    settings: settings_module.Settings, environ: Mapping[str, str]
) -> tuple[dict[str, Version], list[Install]]:
    """Return the warehouse's current Versions by name, and its installs with their releases."""
    schema = settings.warehouse_schema
    with database.connect(
        settings.warehouse_place, settings.warehouse_database, environ
    ) as connection:
        held = database.query(
            connection,
            "SELECT [name], [of], [version_number]"
            f" FROM {load.named(schema, 'dim_product_version')} WHERE [is_current] = 1",
        )
        installed = database.query(
            connection,
            "SELECT i.[site_system], i.[installed_on], v.[name]"
            f" FROM {load.named(schema, 'fact_install')} AS i"
            f" JOIN {load.named(schema, 'dim_product_version')} AS v"
            " ON v.[dim_product_version_key] = i.[dim_product_version_key]"
            " WHERE i.[network] = %s AND i.[workspace] = %s",
            (settings.network, settings.name),
        )
    versions = {
        str(name).casefold(): Version(str(name), str(line or ""), str(number or ""))
        for name, line, number in held
        if name
    }
    installs = [Install(str(system or ""), day, str(name or "")) for system, day, name in installed]
    return versions, installs


def text(made: Report, files: list[Path]) -> str:
    """Return the screening as printed: heading, figures, rows, and files written."""
    return "\n".join(
        [
            *made.heading,
            table.render(made.figures),
            table.render(made.rows, limits={"Title": 32}),
            *(f"File: {path}" for path in files),
        ]
    )


def command(
    settings: settings_module.Settings,
    since: str | None,
    area: str | None,
    as_json: bool,
    environ: Mapping[str, str],
) -> tuple[int, str]:
    """Read the warehouse, screen the open problems, write the CSV files; return exit and text."""
    day = day_of(since)
    loaded, revisions, releases = problem_reports.read(settings, environ)
    versions, installs = _releases_and_installs(settings, environ)
    found = problem_reports.problems(
        revisions,
        releases,
        loaded.date(),
        area,
        settings.categories,
        settings.defect_types,
        settings.feature_type,
    )
    made = report(found.listed, versions, installs, day, area, loaded)
    as_of = shown_time(loaded)
    stamp = csvfile.stamp(datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    out = settings.output_folder
    files = [
        csvfile.write(out, "screening-figures", FIGURE_COLUMNS, made.figures, as_of, stamp),
        csvfile.write(out, "screening", SCREENING_COLUMNS, made.rows, as_of, stamp),
    ]
    if as_json:
        body = {
            "as_of": as_of,
            "heading": made.heading,
            "figures": made.figures,
            "rows": made.rows,
            "files": [str(path) for path in files],
        }
        return made.code, json.dumps(body, indent=2)
    return made.code, text(made, files)
