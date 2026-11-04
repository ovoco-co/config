"""The work metrics of an iteration or a period, read from the warehouse's revisions."""

import json
import math
import re
import statistics
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import table
from cmkit.errors import Failure
from cmkit.status import csvfile
from cmkit.warehouse import database, load

STARTED = frozenset({"InProgress", "Resolved"})
FINISHED = frozenset({"Completed"})
REMOVED = "Removed"
CATEGORIES = ("Proposed", "InProgress", "Resolved", "Completed")


@dataclass(frozen=True)
class Revision:
    """A revision of a work item as the warehouse holds it, its time in UTC."""

    number: int
    revision: int
    changed_at: datetime
    kind: str
    state: str
    iteration: str
    area: str
    points: float | None
    severity: str | None
    category: str | None
    parent: int | None = None
    title: str = ""
    increment: str | None = None
    change_type: str | None = None
    cause: str | None = None
    board_priority: str | None = None
    found_in_release: str | None = None
    duplicate_of: int | None = None


def under(path: str, given: str) -> bool:
    """Say whether the path is the one given or a path under it, ignoring capitals."""
    found, whole = path.casefold().rstrip("\\"), given.casefold().rstrip("\\")
    return found == whole or found.startswith(whole + "\\")


def at_end(history: list[Revision], day: date) -> Revision | None:
    """Return the item's latest revision made before the next day begins, or None."""
    end = datetime.combine(day + timedelta(days=1), time())
    latest = None
    for revision in history:
        if revision.changed_at < end:
            latest = revision
    return latest


def _first_move(history: list[Revision], categories: frozenset[str]) -> Revision | None:
    previous: Revision | None = None
    for revision in history:
        moved = previous is None or previous.category not in categories
        if revision.category in categories and moved:
            return revision
        previous = revision
    return None


def started(history: list[Revision]) -> Revision | None:
    """Return the revision of the item's first move into `InProgress` or `Resolved`."""
    return _first_move(history, STARTED)


def finished(history: list[Revision]) -> Revision | None:
    """Return the revision of the item's first move into `Completed`."""
    return _first_move(history, FINISHED)


@dataclass(frozen=True)
class Scope:
    """The days counted, the iteration paths an item is a member under, and the area, if any."""

    days: list[date]
    paths: tuple[str, ...]
    area: str | None


def histories(revisions: list[Revision]) -> dict[int, list[Revision]]:
    """Return each work item's revisions, oldest first."""
    found: dict[int, list[Revision]] = {}
    for revision in sorted(revisions, key=lambda r: (r.number, r.revision)):
        found.setdefault(revision.number, []).append(revision)
    return found


def on_day(history: list[Revision], day: date, scope: Scope) -> Revision | None:
    """Return the item's revision at the end of the day where it is in the scope, else None.

    Outcomes: None where the item did not yet exist, was in another iteration or area, or was
    `Removed` at the end of the day.
    """
    found = at_end(history, day)
    if found is None or found.category == REMOVED:
        return None
    if not any(under(found.iteration, path) for path in scope.paths):
        return None
    if scope.area is not None and not under(found.area, scope.area):
        return None
    return found


def members(found: dict[int, list[Revision]], scope: Scope) -> dict[int, list[Revision]]:
    """Return the items in the scope at the end of its last day (D-1, D-2)."""
    last = scope.days[-1]
    return {n: h for n, h in found.items() if on_day(h, last, scope) is not None}


def finished_within(history: list[Revision], scope: Scope) -> Revision | None:
    """Return the item's first move into `Completed` where it falls within the days."""
    found = finished(history)
    if found is None or not scope.days[0] <= found.changed_at.date() <= scope.days[-1]:
        return None
    return found


def _finishes(found: dict[int, list[Revision]], scope: Scope) -> dict[int, Revision]:
    finishes = {n: finished_within(h, scope) for n, h in sorted(found.items())}
    return {n: f for n, f in finishes.items() if f is not None}


@dataclass(frozen=True)
class Velocity:
    """The points finished, the items finished, and the finished items with no points."""

    points: float
    items: int
    no_points: list[int]


def velocity(found: dict[int, list[Revision]], scope: Scope) -> Velocity:
    """Return the points of the members at their first move into `Completed` within the days."""
    finishes = _finishes(found, scope)
    points = sum(f.points or 0.0 for f in finishes.values())
    return Velocity(
        float(points), len(finishes), [n for n, f in finishes.items() if f.points is None]
    )


@dataclass(frozen=True)
class Day:
    """A day's scope, done, remaining, and ideal points, its count by category, its additions."""

    day: date
    scope: float
    done: float
    remaining: float
    ideal: float
    counts: dict[str, int]
    added: list[int] = field(default_factory=list)


def days(found: dict[int, list[Revision]], scope: Scope) -> list[Day]:
    """Return each day of the scope, counting the members in it at the end of the day.

    Outcomes: the ideal runs straight from the first day's scope to zero on the last day; an
    item in the scope on a day after the first and not on the day before is named as added.
    """
    rows: list[Day] = []
    before: set[int] = set()
    count = len(scope.days)
    first_scope = 0.0
    for index, day in enumerate(scope.days):
        held = {n: on_day(h, day, scope) for n, h in sorted(found.items())}
        there = {n: r for n, r in held.items() if r is not None}
        total = float(sum(r.points or 0.0 for r in there.values()))
        done = float(sum(r.points or 0.0 for r in there.values() if r.category in FINISHED))
        if index == 0:
            first_scope = total
        ideal = first_scope * (count - 1 - index) / (count - 1) if count > 1 else 0.0
        counts = {c: sum(1 for r in there.values() if r.category == c) for c in CATEGORIES}
        added = sorted(set(there) - before) if index > 0 else []
        rows.append(Day(day, total, done, total - done, ideal, counts, added))
        before = set(there)
    return rows


@dataclass(frozen=True)
class Timed:
    """A finished item's start, or first revision where it has none, finish, and days."""

    number: int
    begun: datetime
    finished: datetime
    cycle: float
    lead: float


@dataclass(frozen=True)
class Times:
    """The finished items' times, the medians and 85th percentiles, and the items named."""

    items: list[Timed]
    cycle_median: float | None
    cycle_85: float | None
    lead_median: float | None
    lead_85: float | None
    past: list[int]
    no_start: list[int]


def _days_between(first: datetime, last: datetime) -> float:
    return (last - first).total_seconds() / 86400


def percentile(values: list[float], share: float) -> float:
    """Return the nearest-rank percentile: the value at rank ceil(share × n) sorted."""
    ordered = sorted(values)
    return ordered[max(math.ceil(share * len(ordered)), 1) - 1]


def past(cycles: dict[int, float], limit: float) -> list[int]:
    """Return the items whose cycle time is longer than the limit."""
    return sorted(n for n, cycle in cycles.items() if cycle > limit)


def times(found: dict[int, list[Revision]], scope: Scope) -> Times:
    """Return the cycle and lead time of each member finished within the days.

    Outcomes: an item with no start is timed from its first revision and named; with no item
    finished, no median or percentile.
    """
    items: list[Timed] = []
    no_start: list[int] = []
    for number, finish in _finishes(found, scope).items():
        history = found[number]
        start = started(history)
        if start is None or start.changed_at > finish.changed_at:
            no_start.append(number)
            start = history[0]
        items.append(
            Timed(
                number,
                start.changed_at,
                finish.changed_at,
                _days_between(start.changed_at, finish.changed_at),
                _days_between(history[0].changed_at, finish.changed_at),
            )
        )
    if not items:
        return Times([], None, None, None, None, [], [])
    cycles = [t.cycle for t in items]
    leads = [t.lead for t in items]
    cycle_85 = percentile(cycles, 0.85)
    return Times(
        items,
        float(statistics.median(cycles)),
        cycle_85,
        float(statistics.median(leads)),
        percentile(leads, 0.85),
        past({t.number: t.cycle for t in items}, cycle_85),
        no_start,
    )


def types(found: dict[int, list[Revision]], scope: Scope) -> list[tuple[str, int, float]]:
    """Return each type's count of the members finished within the days and its share."""
    finishes = _finishes(found, scope)
    counted: dict[str, int] = {}
    for finish in finishes.values():
        counted[finish.kind] = counted.get(finish.kind, 0) + 1
    return [(kind, n, n / len(finishes)) for kind, n in sorted(counted.items())]


@dataclass(frozen=True)
class Defects:
    """The items and defects finished, the rate, the rate by severity, those with no severity."""

    finished: int
    defects: int
    rate: float | None
    by_severity: list[tuple[str | None, int, float]]
    no_severity: list[int]


def defects(found: dict[int, list[Revision]], scope: Scope, defect_types: list[str]) -> Defects:
    """Return the defects finished over the items finished, overall and for each severity.

    Outcomes: the defects with no severity are counted apart, after the severities; with no
    item finished, no rate.
    """
    finishes = _finishes(found, scope)
    kinds = {k.casefold() for k in defect_types}
    found_defects = {n: f for n, f in finishes.items() if f.kind.casefold() in kinds}
    if not finishes:
        return Defects(0, 0, None, [], [])
    counted: dict[str, int] = {}
    for finish in found_defects.values():
        if finish.severity:
            counted[finish.severity] = counted.get(finish.severity, 0) + 1
    no_severity = [n for n, f in found_defects.items() if not f.severity]
    total = len(finishes)
    by_severity: list[tuple[str | None, int, float]] = [
        (severity, n, n / total) for severity, n in sorted(counted.items())
    ]
    if no_severity:
        by_severity.append((None, len(no_severity), len(no_severity) / total))
    return Defects(total, len(found_defects), len(found_defects) / total, by_severity, no_severity)


Iteration = tuple[str, date | None, date | None]
PERIOD = re.compile(r"^(\d{4}-\d{2}-\d{2}):(\d{4}-\d{2}-\d{2})$")
FIGURE_COLUMNS = ["Metric", "Figure", "Rule"]
DAY_COLUMNS = ["Day", "Scope", "Done", "Remaining", "Ideal", *CATEGORIES, "Added"]
ITEM_COLUMNS = [
    "Work item",
    "Type",
    "Points",
    "Severity",
    "Started",
    "Finished",
    "Cycle days",
    "Lead days",
]
DAYS_RULE = (
    "Scope: the points of the members in the scope at the end of the day, not Removed."
    " Done: those in a Completed state. Remaining: Scope less Done."
    " Ideal: a straight line from the first day's Scope to 0 on the last day."
)


def shown_time(moment: datetime) -> str:
    """Return a time in UTC as the reports print it, to the second, ending in Z."""
    return moment.replace(tzinfo=None).isoformat(timespec="seconds") + "Z"


def shown_points(value: float) -> str:
    """Return points as the reports print them, with no trailing zeros."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def _span(first: date, last: date) -> list[date]:
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]


def _and(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def own(iterations: list[Iteration], project: str | None) -> list[Iteration]:
    """Return the iterations of the settings file's project: its own path and those under it.

    Outcomes: every iteration where the settings file names no project.
    """
    if not project:
        return iterations
    return [i for i in iterations if i[0].split("\\", 1)[0].casefold() == project.casefold()]


def scope_of(
    iterations: list[Iteration],
    iteration: str | None,
    period: str | None,
    area: str | None,
    loaded: datetime,
) -> tuple[Scope, str]:
    """Return the scope the options name, cut at the day of the last facts load, and its name.

    Outcomes: refused where neither or both options are given, the iteration is not held or has
    no days, the period is not two days in order or overlaps no iteration with days, or the load
    is before the first day.
    """
    if bool(iteration) == bool(period):
        raise Failure("Give --iteration or --period, one of them")
    if iteration:
        held = [i for i in iterations if i[0].casefold() == iteration.casefold()]
        if not held:
            raise Failure(f"Iteration {iteration} is not in the warehouse's dim_iteration")
        path, start, finish = held[0]
        if start is None or finish is None:
            raise Failure(
                f"Iteration {path} has no start or finish day; set its days on the server, then"
                " load the work items, export them, and load the warehouse again"
            )
        first, last, named = start, finish, path
        paths: tuple[str, ...] = (path,)
    else:
        found = PERIOD.match(period or "")
        if not found:
            raise Failure("--period has to be two days, YYYY-MM-DD:YYYY-MM-DD")
        first, last = date.fromisoformat(found.group(1)), date.fromisoformat(found.group(2))
        if first > last:
            raise Failure("--period has to start on or before the day it ends")
        overlapping = sorted(
            p
            for p, s, f in iterations
            if s is not None and f is not None and s <= last and f >= first
        )
        if not overlapping:
            raise Failure(f"No iteration with days overlaps {first} to {last}")
        paths = tuple(overlapping)
        word = "iteration" if len(paths) == 1 else "iterations"
        named = f"{first} to {last}, {word} {_and(list(paths))}"
        if loaded.date() < last:
            named = f"{first} to {last}, counted to {loaded.date()}, {word} {_and(list(paths))}"
    if loaded.date() < first:
        raise Failure(f"The warehouse's last facts load, {shown_time(loaded)}, is before {first}")
    days_counted = _span(first, min(last, loaded.date()))
    if iteration:
        named = f"{named}, {days_counted[0]} to {days_counted[-1]}"
    return Scope(days_counted, paths, area), named


@dataclass(frozen=True)
class Report:
    """The metrics as printed and written: the exit, the heading, the rows, the items named."""

    code: int
    heading: list[str]
    figures: list[dict[str, Any]]
    days: list[dict[str, Any]]
    items: list[dict[str, Any]]
    named: list[str]


def _figures(
    found: dict[int, list[Revision]], scope: Scope, defect_types: list[str]
) -> list[dict[str, Any]]:
    speed = velocity(found, scope)
    timed = times(found, scope)
    rate = defects(found, scope, defect_types)
    kinds = _and(defect_types)

    def days_of(value: float | None) -> str:
        return "" if value is None else f"{value:.1f}"

    cycle = "Days from the first move into an InProgress or Resolved state to the first move into"
    cycle += " a Completed state"
    lead = "Days from the first revision to the first move into a Completed state"
    rows = [
        (
            "Velocity",
            shown_points(speed.points),
            "The points of each member at its first move into a Completed state within the days",
        ),
        (
            "Items finished",
            str(speed.items),
            "The members whose first move into a Completed state is within the days",
        ),
        ("Cycle time, median", days_of(timed.cycle_median), cycle),
        ("Cycle time, 85th percentile", days_of(timed.cycle_85), cycle),
        ("Lead time, median", days_of(timed.lead_median), lead),
        ("Lead time, 85th percentile", days_of(timed.lead_85), lead),
        *(
            (f"Work by type, {kind}", f"{n} ({share:.3f})", "The finished items of the type")
            for kind, n, share in types(found, scope)
        ),
        (
            "Defect rate",
            "" if rate.rate is None else f"{rate.rate:.3f}",
            f"The finished {kinds} over the items finished",
        ),
        *(
            (
                f"Defect rate, {severity or 'no severity'}",
                f"{share:.3f}",
                f"The finished {kinds} of {'the severity' if severity else 'no severity'}"
                " over the items finished",
            )
            for severity, _, share in rate.by_severity
        ),
    ]
    return [dict(zip(FIGURE_COLUMNS, row, strict=True)) for row in rows]


def report(
    revisions: list[Revision],
    iterations: list[Iteration],
    iteration: str | None,
    period: str | None,
    area: str | None,
    loaded: datetime,
    defect_types: list[str],
) -> Report:
    """Return the metrics of the scope the options name, from the warehouse's rows.

    Outcomes: exit 1 where a finished item has no points, a finished defect no severity, or a
    finished item no start; an item added to the scope is named and leaves the exit as it is.
    """
    scope, named = scope_of(iterations, iteration, period, area, loaded)
    found = members(histories(revisions), scope)
    last = scope.days[-1]
    heading = [
        f"Work metrics for {named}, {'area ' + area if area else 'all areas'},"
        f" from the facts load of {shown_time(loaded)}",
        f"Members: {len(found)}, the work items in the"
        f" {'iteration' if iteration else 'iterations'} and the area at the end of {last},"
        " not Removed",
    ]
    counted = days(found, scope)
    day_rows = [
        {
            "Day": d.day.isoformat(),
            "Scope": shown_points(d.scope),
            "Done": shown_points(d.done),
            "Remaining": shown_points(d.remaining),
            "Ideal": shown_points(d.ideal),
            **d.counts,
            "Added": ", ".join(str(n) for n in d.added),
        }
        for d in counted
    ]
    timed = times(found, scope)
    finishes = _finishes(found, scope)
    item_rows = [
        {
            "Work item": t.number,
            "Type": finishes[t.number].kind,
            "Points": ""
            if finishes[t.number].points is None
            else shown_points(finishes[t.number].points or 0.0),
            "Severity": finishes[t.number].severity or "",
            "Started": "" if t.number in timed.no_start else shown_time(t.begun),
            "Finished": shown_time(t.finished),
            "Cycle days": f"{t.cycle:.1f}",
            "Lead days": f"{t.lead:.1f}",
        }
        for t in timed.items
    ]
    speed = velocity(found, scope)
    rate = defects(found, scope, defect_types)

    def listed(numbers: list[int]) -> str:
        return ", ".join(str(n) for n in numbers)

    flagged = [
        ("Finished with no points, counted as 0", speed.no_points),
        (
            "Finished with no move into a started state, timed from the first revision",
            timed.no_start,
        ),
        ("Finished defects with no severity, counted apart", rate.no_severity),
    ]
    lines = [f"{said}: {listed(numbers)}" for said, numbers in flagged if numbers]
    if timed.past:
        lines.append(f"Past the 85th percentile of cycle time: {listed(timed.past)}")
    lines += [
        f"Added to the scope after the first day: {listed(d.added)} on {d.day}"
        for d in counted
        if d.added
    ]
    code = 1 if any(numbers for _, numbers in flagged) else 0
    return Report(code, heading, _figures(found, scope, defect_types), day_rows, item_rows, lines)


REVISION_COLUMNS = [
    "work_item_number",
    "revision",
    "changed_at",
    "work_item_type",
    "state",
    "iteration_path",
    "area_path",
    "story_points",
    "severity",
    "state_category",
    "parent_number",
    "title",
    "planned_increment",
    "change_type",
    "cause",
    "board_priority",
    "found_in_release",
    "duplicate_of",
]


def revision_of(row: tuple[Any, ...]) -> Revision:
    """Return a revision from a row of fact_work_item_revision, in REVISION_COLUMNS order."""
    number, revision, changed_at, kind, state, iteration, area, points, severity, category = row[
        :10
    ]
    parent, title, increment, change_type = row[10:14]
    cause, priority, found_in, duplicate = (*row[14:18], None, None, None, None)[:4]
    return Revision(
        int(number),
        int(revision),
        changed_at,
        kind or "",
        state or "",
        iteration or "",
        area or "",
        None if points is None else float(points),
        severity or None,
        category or None,
        None if parent is None else int(parent),
        title or "",
        increment or None,
        change_type or None,
        cause or None,
        None if priority is None else str(priority),
        found_in or None,
        None if duplicate is None else int(duplicate),
    )


def text(made: Report, files: list[Path]) -> str:
    """Return the report as printed: heading, figures, days, items named, and files written."""
    return "\n".join(
        [
            *made.heading,
            table.render(made.figures),
            DAYS_RULE,
            table.render(made.days),
            *made.named,
            *(f"File: {path}" for path in files),
        ]
    )


def command(
    settings: settings_module.Settings,
    iteration: str | None,
    period: str | None,
    area: str | None,
    as_json: bool,
    environ: Mapping[str, str],
) -> tuple[int, str]:
    """Read the warehouse, count the metrics, write the CSV files, and return the exit and text."""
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
        iterations = own(
            [
                (str(name), start, finish)
                for name, start, finish in database.query(
                    connection,
                    f"SELECT [name], [start], [finish] FROM {load.named(schema, 'dim_iteration')}"
                    " WHERE [is_current] = 1",
                )
            ],
            settings.project,
        )
        rows = database.query(
            connection,
            f"SELECT {load.listed(REVISION_COLUMNS)}"
            f" FROM {load.named(schema, 'fact_work_item_revision')}"
            " WHERE [network] = %s AND [workspace] = %s",
            (settings.network, settings.name),
        )
    loaded = last[0][0]
    made = report(
        [revision_of(row) for row in rows],
        iterations,
        iteration,
        period,
        area,
        loaded,
        settings.defect_types,
    )
    as_of = shown_time(loaded)
    stamp = csvfile.stamp(datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    out = settings.output_folder
    files = [
        csvfile.write(out, "metrics", FIGURE_COLUMNS, made.figures, as_of, stamp),
        csvfile.write(out, "metrics-days", DAY_COLUMNS, made.days, as_of, stamp),
        csvfile.write(out, "metrics-items", ITEM_COLUMNS, made.items, as_of, stamp),
    ]
    if as_json:
        body = {
            "as_of": as_of,
            "heading": made.heading,
            "figures": made.figures,
            "days": made.days,
            "items": made.items,
            "named": made.named,
            "files": [str(path) for path in files],
        }
        return made.code, json.dumps(body, indent=2)
    return made.code, text(made, files)
