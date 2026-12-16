"""The problem reports: the problem status and the Pareto of causes, from the warehouse."""

import json
import statistics
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from kitcore import sqlserver as database

from cmkit import settings as settings_module
from cmkit import table
from cmkit.api import csvfile
from cmkit.change.paths import under
from cmkit.errors import Failure
from cmkit.status.commitment import category_of
from cmkit.status.metrics import (
    FIGURE_COLUMNS,
    REVISION_COLUMNS,
    Revision,
    at_end,
    histories,
    revision_of,
    shown_time,
)
from cmkit.warehouse import load

CLOSED = ("Completed", "Removed")


@dataclass
class Release:
    """The earliest release that delivers a work item, as the warehouse keeps it."""

    tag: str
    repository: str
    tagged_at: datetime | None


@dataclass
class Problem:
    """One problem as it stands at the end of the last day counted."""

    number: int
    kind: str
    title: str
    state: str
    priority: str
    found_in: str
    fixed_in: str
    closed: datetime | None
    age: int | None
    cause: str
    duplicate_of: int | None = None
    created: datetime | None = None


@dataclass
class Problems:
    """The problems listed, open ones first, the duplicates apart, and the data checks."""

    listed: list[Problem] = field(default_factory=list)
    duplicates: list[Problem] = field(default_factory=list)
    no_priority: list[int] = field(default_factory=list)
    no_found_in: list[int] = field(default_factory=list)

    @property
    def exit(self) -> int:
        """Return 1 where a problem has no Board Priority or no found in release, else 0."""
        return 1 if self.no_priority or self.no_found_in else 0


@dataclass
class Figures:
    """The count open and closed, and the oldest and the median age of the open problems."""

    open: int
    closed: int
    oldest: int | None
    median: float | None


@dataclass
class Cause:
    """One Cause of the Pareto: its count, its share, and the running share."""

    cause: str
    count: int
    share: float
    running: float


@dataclass
class Pareto:
    """The causes, largest first, and the problems with no Cause."""

    rows: list[Cause] = field(default_factory=list)
    no_cause: list[int] = field(default_factory=list)

    @property
    def exit(self) -> int:
        """Return 1 where a problem has no Cause, else 0."""
        return 1 if self.no_cause else 0


def is_problem(
    end: Revision, categories: Mapping[str, str], defect_types: list[str], feature_type: str
) -> bool:
    """Say whether the work item is a problem: a defect type, or a Feature of category DR."""
    if end.kind in defect_types:
        return True
    return end.kind == feature_type and category_of(end.change_type, categories) == "DR"


def closed_at(history: list[Revision], end: Revision) -> datetime | None:
    """Return the time of the item's latest move into a closed state, where it is closed."""
    if end.category not in CLOSED:
        return None
    moved: datetime | None = None
    before: str | None = None
    for revision in history:
        if revision.changed_at > end.changed_at:
            break
        if revision.category in CLOSED and before not in CLOSED:
            moved = revision.changed_at
        before = revision.category
    return moved


def _earliest(found: list[Release]) -> str:
    known = sorted(found, key=lambda r: (r.tagged_at is None, r.tagged_at or datetime.min, r.tag))
    return known[0].tag if known else ""


def problems(
    revisions: list[Revision],
    releases: Mapping[int, Release],
    last: date,
    area: str | None,
    categories: Mapping[str, str],
    defect_types: list[str],
    feature_type: str,
) -> Problems:
    """Return the problems at the end of the last day counted.

    Outcomes: open problems first, the oldest first, then closed ones, the latest closed first;
    a problem's fixed in release is the earliest that delivers it or one of its children; a
    Duplicate is listed apart; a problem with no Board Priority or found in release is named.
    """
    found = histories(revisions)
    ends = {number: at_end(history, last) for number, history in found.items()}
    children: dict[int, list[int]] = {}
    for number, end in ends.items():
        if end is not None and end.parent is not None:
            children.setdefault(end.parent, []).append(number)
    made = Problems()
    for number, history in found.items():
        end = ends[number]
        if end is None or not is_problem(end, categories, defect_types, feature_type):
            continue
        if area and not under(end.area, area):
            continue
        closed = closed_at(history, end)
        delivered = [releases[n] for n in [number, *children.get(number, [])] if n in releases]
        one = Problem(
            number,
            end.kind,
            end.title,
            end.state,
            end.board_priority or "",
            end.found_in_release or "",
            _earliest(delivered),
            closed,
            None if closed else (last - history[0].changed_at.date()).days,
            end.cause or "",
            end.duplicate_of,
            history[0].changed_at,
        )
        if one.duplicate_of is not None:
            made.duplicates.append(one)
            continue
        made.listed.append(one)
        if not one.priority:
            made.no_priority.append(number)
        if not one.found_in:
            made.no_found_in.append(number)
    made.listed.sort(
        key=lambda p: (
            p.closed is not None,
            -(p.age or 0),
            -(p.closed.timestamp() if p.closed else 0),
            p.number,
        )
    )
    return made


def figures(found: Problems) -> Figures:
    """Return the count open and closed and the oldest and median age of the open problems."""
    ages = [p.age for p in found.listed if p.closed is None and p.age is not None]
    closed = sum(1 for p in found.listed if p.closed is not None)
    median = float(statistics.median(ages)) if ages else None
    return Figures(len(ages), closed, max(ages) if ages else None, median)


def pareto(listed: list[Problem], release: str | None) -> Pareto:
    """Return the problems counted by Cause, largest first, those with no Cause apart.

    Outcomes: with a release, the problems found in it alone; each share is of the problems
    with a Cause, with three decimals, and the running share adds the shares before it.
    """
    chosen = [p for p in listed if release is None or p.found_in == release]
    counts: dict[str, int] = {}
    for one in chosen:
        if one.cause:
            counts[one.cause] = counts.get(one.cause, 0) + 1
    total = sum(counts.values())
    made = Pareto(no_cause=sorted(p.number for p in chosen if not p.cause))
    running = 0
    for cause, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        running += count
        made.rows.append(Cause(cause, count, round(count / total, 3), round(running / total, 3)))
    return made


PROBLEM_COLUMNS = [
    "Problem",
    "Type",
    "Title",
    "State",
    "Board priority",
    "Found in",
    "Fixed in",
    "Closed",
    "Age days",
    "Cause",
]
PARETO_COLUMNS = ["Cause", "Problems", "Share", "Running share"]


@dataclass
class Report:
    """A problem report as printed and written: the exit, the heading, the rows, the named."""

    code: int
    heading: list[str]
    figures: list[dict[str, Any]]
    rows: list[dict[str, Any]]
    named: list[str]


def _where(area: str | None) -> str:
    return f"area {area}" if area else "all areas"


def problems_report(
    revisions: list[Revision],
    releases: Mapping[int, Release],
    area: str | None,
    loaded: datetime,
    categories: Mapping[str, str],
    defect_types: list[str],
    feature_type: str,
) -> Report:
    """Return the problem status from the warehouse's rows, as printed and written."""
    last = loaded.date()
    found = problems(revisions, releases, last, area, categories, defect_types, feature_type)
    counted = figures(found)
    heading = [
        f"Problem status, {_where(area)}, from the facts load of {shown_time(loaded)}",
        f"Problems: {len(found.listed)}, the work items of a defect type and the Features of"
        f" category DR at the end of {last}, with the Duplicates left out",
    ]
    rows = [
        {
            "Metric": "Open",
            "Figure": str(counted.open),
            "Rule": f"Problems whose state at the end of {last} is in no Completed or Removed"
            " category",
        },
        {
            "Metric": "Closed",
            "Figure": str(counted.closed),
            "Rule": "Problems whose state is in the Completed or Removed category",
        },
        {
            "Metric": "Oldest open, days",
            "Figure": "" if counted.oldest is None else str(counted.oldest),
            "Rule": f"The days from the oldest open problem's first revision to {last}",
        },
        {
            "Metric": "Median open age, days",
            "Figure": "" if counted.median is None else f"{counted.median:.1f}",
            "Rule": f"The median of the open problems' days from their first revision to {last}",
        },
        {
            "Metric": "Duplicates left out",
            "Figure": str(len(found.duplicates)),
            "Rule": "Problems whose Duplicate Of link names another work item",
        },
    ]
    listed = [
        {
            "Problem": p.number,
            "Type": p.kind,
            "Title": p.title,
            "State": p.state,
            "Board priority": p.priority,
            "Found in": p.found_in,
            "Fixed in": p.fixed_in,
            "Closed": shown_time(p.closed) if p.closed else "",
            "Age days": "" if p.age is None else p.age,
            "Cause": p.cause,
        }
        for p in found.listed
    ]
    named: list[str] = []
    if found.duplicates:
        named.append(
            "Duplicates, left out: "
            + ", ".join(f"{p.number} (of {p.duplicate_of})" for p in found.duplicates)
        )
    for said, numbers in (
        ("No Board Priority", found.no_priority),
        ("No found in release", found.no_found_in),
    ):
        if numbers:
            named.append(f"{said}: {', '.join(str(n) for n in numbers)}")
    return Report(found.exit, heading, rows, listed, named)


def pareto_report(
    revisions: list[Revision],
    releases: Mapping[int, Release],
    release: str | None,
    area: str | None,
    loaded: datetime,
    categories: Mapping[str, str],
    defect_types: list[str],
    feature_type: str,
) -> Report:
    """Return the Pareto of causes from the warehouse's rows, as printed and written."""
    last = loaded.date()
    found = problems(revisions, releases, last, area, categories, defect_types, feature_type)
    made = pareto(found.listed, release)
    with_cause = sum(row.count for row in made.rows)
    heading = [
        f"Pareto of causes, {'release ' + release if release else 'all releases'},"
        f" {_where(area)}, from the facts load of {shown_time(loaded)}",
        f"Problems with a Cause: {with_cause}; with none: {len(made.no_cause)}",
    ]
    rows = [
        {
            "Cause": row.cause,
            "Problems": row.count,
            "Share": f"{row.share:.3f}",
            "Running share": f"{row.running:.3f}",
        }
        for row in made.rows
    ]
    named = (
        [f"No Cause, counted apart: {', '.join(str(n) for n in made.no_cause)}"]
        if made.no_cause
        else []
    )
    return Report(made.exit, heading, [], rows, named)


def read(
    settings: settings_module.Settings, environ: Mapping[str, str]
) -> tuple[datetime, list[Revision], dict[int, Release]]:
    """Return the warehouse's last facts load, its revisions, and its delivering releases."""
    settings.require_warehouse()
    schema = settings.warehouse_schema
    with database.connect(
        settings.warehouse_place, settings.warehouse_database, environ
    ) as connection:
        last = database.query(
            connection,
            f"SELECT [last_run] FROM {load.named(schema, 'load_control')}"
            " WHERE [loader] = 'facts' AND [network] = %s AND [workspace] = %s",
            (settings.network, settings.name),
        )
        if not last or last[0][0] is None:
            raise Failure(
                f"No facts load has run in {settings.warehouse_database} for workspace"
                f" {settings.name}; run cm warehouse facts"
            )
        rows = database.query(
            connection,
            f"SELECT {load.listed(REVISION_COLUMNS)}"
            f" FROM {load.named(schema, 'fact_work_item_revision')}"
            " WHERE [network] = %s AND [workspace] = %s",
            (settings.network, settings.name),
        )
        delivered = database.query(
            connection,
            "SELECT [work_item_number], [tag], [repository], [tagged_at]"
            f" FROM {load.named(schema, 'fact_work_item_release')}"
            " WHERE [network] = %s AND [workspace] = %s",
            (settings.network, settings.name),
        )
    releases = {
        int(number): Release(str(tag or ""), str(repository or ""), at)
        for number, tag, repository, at in delivered
    }
    return last[0][0], [revision_of(row) for row in rows], releases


def _text(made: Report, files: list[Path]) -> str:
    return "\n".join(
        [
            *made.heading,
            *([table.render(made.figures)] if made.figures else []),
            table.render(made.rows, limits={"Title": 40}),
            *made.named,
            *(f"File: {path}" for path in files),
        ]
    )


def _shown(made: Report, files: list[Path], as_of: str, as_json: bool) -> tuple[int, str]:
    if as_json:
        body = {
            "as_of": as_of,
            "heading": made.heading,
            "figures": made.figures,
            "rows": made.rows,
            "named": made.named,
            "files": [str(path) for path in files],
        }
        return made.code, json.dumps(body, indent=2)
    return made.code, _text(made, files)


def problems_command(
    settings: settings_module.Settings,
    area: str | None,
    as_json: bool,
    environ: Mapping[str, str],
) -> tuple[int, str]:
    """Read the warehouse, list the problems, write the CSV files, and return exit and text."""
    loaded, revisions, releases = read(settings, environ)
    made = problems_report(
        revisions,
        releases,
        area,
        loaded,
        settings.categories,
        settings.defect_types,
        settings.feature_type,
    )
    as_of = shown_time(loaded)
    stamp = csvfile.stamp(datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    out = settings.output_folder
    files = [
        csvfile.write(out, "problems-figures", FIGURE_COLUMNS, made.figures, as_of, stamp),
        csvfile.write(out, "problems", PROBLEM_COLUMNS, made.rows, as_of, stamp),
    ]
    return _shown(made, files, as_of, as_json)


def pareto_command(
    settings: settings_module.Settings,
    release: str | None,
    area: str | None,
    as_json: bool,
    environ: Mapping[str, str],
) -> tuple[int, str]:
    """Read the warehouse, count the causes, write the CSV file, and return exit and text."""
    loaded, revisions, releases = read(settings, environ)
    made = pareto_report(
        revisions,
        releases,
        release,
        area,
        loaded,
        settings.categories,
        settings.defect_types,
        settings.feature_type,
    )
    as_of = shown_time(loaded)
    stamp = csvfile.stamp(datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    files = [
        csvfile.write(settings.output_folder, "pareto", PARETO_COLUMNS, made.rows, as_of, stamp)
    ]
    return _shown(made, files, as_of, as_json)
