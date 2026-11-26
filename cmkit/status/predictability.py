"""PI predictability: the business value achieved over the value planned, from the warehouse."""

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
from cmkit.status.metrics import shown_time
from cmkit.warehouse import load

RULE = (
    "Predictability: the business value achieved by every objective over the business value"
    " planned for the committed ones, with three decimals"
)
COLUMNS = ["Team", "Committed", "Uncommitted", "Planned value", "Achieved value", "Predictability"]


@dataclass
class Objective:
    """One PI objective as one load of the sheet states it."""

    increment: str
    area_path: str
    objective: str
    committed: bool
    planned: int
    achieved: int | None
    loaded_at: datetime


@dataclass
class Team:
    """One team's objectives counted, or the program's."""

    team: str
    committed: int = 0
    uncommitted: int = 0
    planned: int = 0
    achieved: int = 0

    @property
    def share(self) -> float | None:
        """Return the value achieved over the value planned, with three decimals."""
        return round(self.achieved / self.planned, 3) if self.planned else None


@dataclass
class Predictability:
    """Each team's row, the program's, and the objectives with no achieved value."""

    teams: list[Team] = field(default_factory=list)
    program: Team = field(default_factory=lambda: Team("Program"))
    unassessed: list[Objective] = field(default_factory=list)


def latest(objectives: list[Objective], increment: str) -> list[Objective]:
    """Return the objectives of the increment's latest load, the name matched ignoring capitals."""
    mine = [o for o in objectives if o.increment.casefold() == increment.casefold()]
    last = max((o.loaded_at for o in mine), default=None)
    return [o for o in mine if o.loaded_at == last]


def _add(team: Team, one: Objective) -> None:
    if one.committed:
        team.committed += 1
        team.planned += one.planned
    else:
        team.uncommitted += 1
    team.achieved += one.achieved or 0


def predictability(objectives: list[Objective], area: str | None) -> Predictability:
    """Return each team's predictability and the program's, from one load's objectives.

    Outcomes: the value planned counts the committed objectives, the value achieved counts
    every objective; with an area, its team and the teams under it alone.
    """
    made = Predictability()
    teams: dict[str, Team] = {}
    for one in sorted(objectives, key=lambda o: (o.area_path.casefold(), o.objective)):
        if area and not under(one.area_path, area):
            continue
        team = teams.setdefault(one.area_path.casefold(), Team(one.area_path))
        _add(team, one)
        _add(made.program, one)
        if one.achieved is None:
            made.unassessed.append(one)
    made.teams = list(teams.values())
    return made


@dataclass
class Report:
    """The predictability as printed and written: the exit, the heading, the rows, the named."""

    code: int
    heading: list[str]
    rows: list[dict[str, Any]]
    named: list[str]


def _row(team: Team) -> dict[str, Any]:
    return {
        "Team": team.team,
        "Committed": team.committed,
        "Uncommitted": team.uncommitted,
        "Planned value": team.planned,
        "Achieved value": team.achieved,
        "Predictability": "" if team.share is None else f"{team.share:.3f}",
    }


def report(
    objectives: list[Objective],
    increment: str,
    area: str | None,
    last_day: date | None,
    today: date,
    loaded: datetime,
) -> Report:
    """Return the increment's predictability from the warehouse's objectives.

    Outcomes: Failure where the warehouse has no objectives of the increment; exit 1 where the
    increment's last day has passed and an objective of its latest load has no achieved value,
    named; 0 otherwise.
    """
    found = latest(objectives, increment)
    if not found:
        raise Failure(
            f"The warehouse has no objectives of {increment}; load the sheet with"
            " cm record load objectives, export the records, and load the facts"
        )
    made = predictability(found, area)
    heading = [
        f"PI predictability for {increment}, {'area ' + area if area else 'all areas'}, from the"
        f" objectives load of {shown_time(found[0].loaded_at)}, in the facts load of"
        f" {shown_time(loaded)}",
        RULE,
    ]
    ended = last_day is not None and today > last_day
    named = (
        ["Not assessed: " + "; ".join(f"{o.area_path}, {o.objective}" for o in made.unassessed)]
        if ended and made.unassessed
        else []
    )
    rows = [*(_row(t) for t in made.teams), _row(made.program)]
    return Report(1 if named else 0, heading, rows, named)


def _read(
    settings: settings_module.Settings, increment: str, environ: Mapping[str, str]
) -> tuple[datetime, list[Objective], date | None]:
    """Return the warehouse's last facts load, its objectives, and the increment's last day."""
    settings.require_warehouse()
    schema = settings.warehouse_schema
    path = settings.increments.get(increment)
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
            "SELECT [increment], [area_path], [objective], [committed], [planned], [achieved],"
            f" [loaded_at] FROM {load.named(schema, 'fact_pi_objective')}"
            " WHERE [network] = %s AND [workspace] = %s",
            (settings.network, settings.name),
        )
        finish = (
            database.query(
                connection,
                f"SELECT [finish] FROM {load.named(schema, 'dim_iteration')}"
                " WHERE [is_current] = 1 AND [natural_key] = %s",
                (path.strip().casefold(),),
            )
            if path
            else []
        )
    found = [
        Objective(
            str(increment_name),
            str(area_path),
            str(name),
            bool(committed),
            int(planned),
            None if achieved is None else int(achieved),
            at,
        )
        for increment_name, area_path, name, committed, planned, achieved, at in rows
    ]
    return last[0][0], found, finish[0][0] if finish else None


def command(
    settings: settings_module.Settings,
    increment: str,
    area: str | None,
    as_json: bool,
    environ: Mapping[str, str],
) -> tuple[int, str]:
    """Read the warehouse, count the predictability, write the CSV file; return exit and text."""
    loaded, found, last_day = _read(settings, increment, environ)
    made = report(found, increment, area, last_day, datetime.now(UTC).date(), loaded)
    as_of = shown_time(loaded)
    stamp = csvfile.stamp(datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    files: list[Path] = [
        csvfile.write(settings.output_folder, "predictability", COLUMNS, made.rows, as_of, stamp)
    ]
    if as_json:
        body = {
            "as_of": as_of,
            "heading": made.heading,
            "rows": made.rows,
            "named": made.named,
            "files": [str(path) for path in files],
        }
        return made.code, json.dumps(body, indent=2)
    lines = [*made.heading, table.render(made.rows), *made.named]
    return made.code, "\n".join([*lines, *(f"File: {path}" for path in files)])
