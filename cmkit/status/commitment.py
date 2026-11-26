"""The increment commitment: the Features a program increment committed to, from the warehouse."""

import json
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
from cmkit.status.metrics import (
    FIGURE_COLUMNS,
    REVISION_COLUMNS,
    Iteration,
    Revision,
    at_end,
    histories,
    own,
    revision_of,
    shown_points,
    shown_time,
)
from cmkit.warehouse import load

CATEGORIES = ("ER", "DR")
REMOVED = "Removed"
DONE = "Completed"


@dataclass
class Feature:
    """One Feature of the report, with its values at the end of the last day counted."""

    number: int
    title: str
    category: str
    increment: str
    iteration: str
    moved: bool = False
    planned: float | None = None
    now: float = 0.0
    done: float = 0.0
    changed: bool = False


@dataclass
class Totals:
    """The points of the committed Features together, and the share of planned points done."""

    planned: float | None
    now: float
    done: float
    share: float | None


@dataclass
class Commitment:
    """The committed Features and those the increment's iteration has that it did not commit."""

    committed: list[Feature] = field(default_factory=list)
    after: list[Feature] = field(default_factory=list)
    unplanned: list[Feature] = field(default_factory=list)
    uncategorized: list[Feature] = field(default_factory=list)

    @property
    def exit(self) -> int:
        """Return 1 where a Feature states no increment or has no category, and 0 otherwise."""
        return 1 if self.unplanned or self.uncategorized else 0


def category_of(change_type: str | None, categories: Mapping[str, str]) -> str:
    """Return the category the change request type maps to, ignoring capitals, or blank."""
    wanted = (change_type or "").casefold()
    return next((c for kind, c in categories.items() if kind.casefold() == wanted), "")


def _children(found: dict[int, list[Revision]], feature: int, day: date) -> tuple[float, float]:
    """Return the points of the Feature's children at the end of the day, and those done then.

    A child is a work item whose parent is the Feature at the end of the day, not `Removed`.
    """
    scope = done = 0.0
    for history in found.values():
        end = at_end(history, day)
        if end is None or end.parent != feature or end.category == REMOVED:
            continue
        scope += end.points or 0.0
        if end.category == DONE:
            done += end.points or 0.0
    return scope, done


def commitment(
    revisions: list[Revision],
    increment: str,
    path: str | None,
    first: date | None,
    last: date,
    area: str | None,
    categories: Mapping[str, str],
    feature_type: str,
) -> Commitment:
    """Return the increment's commitment from the Features at the end of the last day counted.

    Outcomes: a Feature of category ER or DR whose increment field names the increment is
    committed, moved where its iteration is outside the increment's, and changed where its
    field named otherwise at the end of the first day; one in the increment's iteration that
    names another increment was taken on after planning, and one that names none states no
    increment; one with no category that is committed or in the iteration has no category. With
    no iteration path or first day, nothing reads as moved, taken on, or stating no increment,
    and no points are planned.
    """
    found = histories(revisions)
    made = Commitment()
    for number, history in found.items():
        end = at_end(history, last)
        if end is None or end.kind != feature_type or end.category == REMOVED:
            continue
        if area and not under(end.area, area):
            continue
        inside = bool(path) and under(end.iteration, path or "")
        named = end.increment or ""
        if named != increment and not inside:
            continue
        one = Feature(
            number, end.title, category_of(end.change_type, categories), named, end.iteration
        )
        if one.category not in CATEGORIES:
            made.uncategorized.append(one)
        elif named == increment:
            one.moved = bool(path) and not inside
            start = at_end(history, first) if first else None
            one.changed = first is not None and (start.increment if start else None) != named
            one.planned = _children(found, number, first)[0] if first else None
            one.now, one.done = _children(found, number, last)
            made.committed.append(one)
        elif named:
            made.after.append(one)
        else:
            made.unplanned.append(one)
    return made


def totals(committed: list[Feature]) -> Totals:
    """Return the committed Features' points together and the share of planned points done."""
    known = [f.planned for f in committed if f.planned is not None]
    planned = sum(known) if known else None
    done = sum(f.done for f in committed)
    share = round(done / planned, 3) if planned else None
    return Totals(planned, sum(f.now for f in committed), done, share)


FEATURE_COLUMNS = [
    "List",
    "Feature",
    "Title",
    "Category",
    "Increment",
    "Iteration",
    "Moved",
    "Planned",
    "Now",
    "Done",
]


@dataclass
class Report:
    """The commitment as printed and written: the exit, the heading, the rows, the named."""

    code: int
    heading: list[str]
    figures: list[dict[str, Any]]
    features: list[dict[str, Any]]
    named: list[str]


def days_of(
    iterations: list[Iteration], increment: str, path: str | None, loaded: datetime
) -> tuple[date | None, date]:
    """Return the increment's first day and the last day counted, refusing what has no days.

    Outcomes: with no path, no first day and the day of the load; the iteration's first day,
    and its last day or the load's day where that is earlier; Failure where the iteration is
    not in the warehouse, has no days, or starts after the load.
    """
    day = loaded.date()
    if path is None:
        return None, day
    held = [i for i in iterations if i[0].casefold() == path.casefold()]
    if not held:
        raise Failure(
            f"Iteration {path} of increment {increment} is not in the warehouse's dim_iteration"
        )
    _, first, last = held[0]
    if first is None or last is None:
        raise Failure(
            f"Iteration {path} of increment {increment} has no start or finish day; set its days"
            " on the server, then load the work items, export them, and load the warehouse again"
        )
    if day < first:
        raise Failure(f"The warehouse's last facts load, {shown_time(loaded)}, is before {first}")
    return first, min(last, day)


def _row(listed: str, one: Feature) -> dict[str, Any]:
    return {
        "List": listed,
        "Feature": one.number,
        "Title": one.title,
        "Category": one.category,
        "Increment": one.increment,
        "Iteration": one.iteration,
        "Moved": "moved" if one.moved else "",
        "Planned": "" if one.planned is None else shown_points(one.planned),
        "Now": shown_points(one.now) if listed == "committed" else "",
        "Done": shown_points(one.done) if listed == "committed" else "",
    }


def report(
    revisions: list[Revision],
    iterations: list[Iteration],
    increment: str,
    path: str | None,
    area: str | None,
    loaded: datetime,
    categories: Mapping[str, str],
    feature_type: str,
) -> Report:
    """Return the increment's commitment from the warehouse's rows, as printed and written."""
    first, last = days_of(iterations, increment, path, loaded)
    made = commitment(revisions, increment, path, first, last, area, categories, feature_type)
    sum_of = totals(made.committed)
    where = f"iteration {path}, {first} to {last}" if path else "no iteration"
    heading = [
        f"Increment commitment for {increment}, {where},"
        f" {'area ' + area if area else 'all areas'}, from the facts load of {shown_time(loaded)}",
        f"Committed: {len(made.committed)} Features of category ER or DR that name {increment}"
        f" at the end of {last}",
    ]
    children = "The story points of the committed Features' children, not Removed, at the end of"
    figures = [
        {
            "Metric": "Points planned",
            "Figure": "" if sum_of.planned is None else shown_points(sum_of.planned),
            "Rule": f"{children} {first}" if first else "No first day, so none",
        },
        {"Metric": "Points now", "Figure": shown_points(sum_of.now), "Rule": f"{children} {last}"},
        {
            "Metric": "Points done",
            "Figure": shown_points(sum_of.done),
            "Rule": f"The points of those children in a Completed state at the end of {last}",
        },
        {
            "Metric": "Share of planned points done",
            "Figure": "" if sum_of.share is None else f"{sum_of.share:.3f}",
            "Rule": "Points done over points planned, with three decimals",
        },
        {
            "Metric": "Moved out",
            "Figure": str(sum(1 for f in made.committed if f.moved)),
            "Rule": f"Committed Features whose iteration at the end of {last} is outside the"
            " increment's",
        },
        {
            "Metric": "Taken on after planning",
            "Figure": str(len(made.after)),
            "Rule": "Features in the increment's iteration that name another increment",
        },
        {
            "Metric": "States no increment",
            "Figure": str(len(made.unplanned)),
            "Rule": "Features in the increment's iteration that name none",
        },
        {
            "Metric": "No category",
            "Figure": str(len(made.uncategorized)),
            "Rule": "Features committed or in the iteration whose change type maps to no category",
        },
    ]
    features = [
        *(_row("committed", f) for f in made.committed),
        *(_row("taken on after planning", f) for f in made.after),
        *(_row("states no increment", f) for f in made.unplanned),
        *(_row("no category", f) for f in made.uncategorized),
    ]
    named: list[str] = []
    if path is None:
        named.append(
            f"The settings file names no iteration for {increment} under work_tracking.increments,"
            " so no Feature reads as moved or taken on after planning, and no points are planned"
        )
    if made.after:
        listed = ", ".join(f"{f.number} ({f.increment})" for f in made.after)
        named.append(f"Taken on after planning: {listed}")
    for said, found in (
        ("States no increment, out of the totals", made.unplanned),
        ("No category, out of the totals", made.uncategorized),
    ):
        if found:
            named.append(f"{said}: " + ", ".join(f"{f.number} {f.title}" for f in found))
    changed = [str(f.number) for f in made.committed if f.changed]
    if changed:
        named.append(f"Increment changed after the first day: {', '.join(changed)}")
    return Report(made.exit, heading, figures, features, named)


def text(made: Report, files: list[Path]) -> str:
    """Return the report as printed: heading, figures, Features, named, and files written."""
    return "\n".join(
        [
            *made.heading,
            table.render(made.figures),
            table.render(made.features, limits={"Title": 40}),
            *made.named,
            *(f"File: {path}" for path in files),
        ]
    )


def command(
    settings: settings_module.Settings,
    increment: str,
    area: str | None,
    as_json: bool,
    environ: Mapping[str, str],
) -> tuple[int, str]:
    """Read the warehouse, count the commitment, write the CSV files, and return exit and text."""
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
        increment,
        settings.increments.get(increment),
        area,
        loaded,
        settings.categories,
        settings.feature_type,
    )
    as_of = shown_time(loaded)
    stamp = csvfile.stamp(datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    out = settings.output_folder
    files = [
        csvfile.write(out, "commitment-figures", FIGURE_COLUMNS, made.figures, as_of, stamp),
        csvfile.write(out, "commitment", FEATURE_COLUMNS, made.features, as_of, stamp),
    ]
    if as_json:
        body = {
            "as_of": as_of,
            "heading": made.heading,
            "figures": made.figures,
            "features": made.features,
            "named": made.named,
            "files": [str(path) for path in files],
        }
        return made.code, json.dumps(body, indent=2)
    return made.code, text(made, files)
