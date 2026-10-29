"""The objectives loader, which keeps the PI objectives from the release train's sheet."""

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.errors import Failure
from cmkit.record import store

LOADER = "objectives"

COLUMNS = ["Increment", "Area path", "Objective", "Committed", "Planned value"]
ACHIEVED = "Achieved value"
ANSWERS = {"yes": True, "no": False}


@dataclass
class Objective:
    """One PI objective as the sheet states it."""

    increment: str
    area_path: str
    objective: str
    committed: bool
    planned: int
    achieved: int | None


def _value(cell: str) -> int | None:
    """Return a business value from 1 to 10, or None for any other cell."""
    return int(cell) if sheet.whole(cell) and 1 <= int(cell) <= 10 else None


def rows(path: Path) -> tuple[list[Objective], list[tuple[int, str]]]:
    """Return the sheet's objectives and its skipped rows, each with its line and its fault.

    Outcomes: an empty required cell, a Committed other than yes or no, a value that is not a
    whole number from 1 to 10, or an objective named again for its increment and team skips the
    row; an empty or absent achieved value reads None.
    """
    found: list[Objective] = []
    skipped: list[tuple[int, str]] = []
    seen: dict[tuple[str, str, str], int] = {}
    for line, cells in sheet.read(path, COLUMNS, (ACHIEVED,)):
        blank = next((c for c in COLUMNS if not cells[c]), None)
        achieved = cells.get(ACHIEVED, "")
        fault = f"no {blank}" if blank else None
        if not fault and cells["Committed"].casefold() not in ANSWERS:
            fault = f"Committed {cells['Committed']} is not yes or no"
        if not fault and _value(cells["Planned value"]) is None:
            fault = f"Planned value {cells['Planned value']} is not a whole number from 1 to 10"
        if not fault and achieved and _value(achieved) is None:
            fault = f"Achieved value {achieved} is not a whole number from 1 to 10"
        at = (
            sheet.key(cells["Increment"]),
            sheet.key(cells["Area path"]),
            sheet.key(cells["Objective"]),
        )
        if not fault and at in seen:
            fault = (
                f"the objective {cells['Objective']} of {cells['Increment']} and"
                f" {cells['Area path']} is on line {seen[at]} already"
            )
        if fault:
            skipped.append((line, fault))
            continue
        seen[at] = line
        found.append(
            Objective(
                cells["Increment"],
                cells["Area path"],
                cells["Objective"],
                ANSWERS[cells["Committed"].casefold()],
                int(cells["Planned value"]),
                _value(achieved) if achieved else None,
            )
        )
    return found, skipped


@dataclass
class Loaded:
    """What one load of the sheet read, by increment, and whether it wrote the rows."""

    sheet: str
    at: str
    dry_run: bool
    read: dict[str, int] = field(default_factory=dict)
    skipped: list[tuple[int, str]] = field(default_factory=list)
    written: bool = False


def load(
    settings: settings_module.Settings, path: Path, folder: Path, dry_run: bool, at: str
) -> Loaded:
    """Keep the sheet's objectives as one load, with its time, beside the earlier loads.

    Outcomes: the store's missing tables made, each row written with the load's time, and the
    run recorded; nothing written for a dry run, or for a sheet with a skipped row or no row, so
    a typing fault cannot change a team's predictability.
    """
    found, skipped = rows(path)
    made = Loaded(str(path), at, dry_run, skipped=skipped)
    for one in found:
        made.read[one.increment] = made.read.get(one.increment, 0) + 1
    if not found and not skipped:
        made.skipped.append((1, "the sheet has no rows"))
    if dry_run or made.skipped:
        return made
    store.create(folder)
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        db.executemany(
            "INSERT INTO pi_objective (increment, area_path, objective, committed, planned,"
            " achieved, loaded_at) VALUES (?,?,?,?,?,?,?)",
            [
                (o.increment, o.area_path, o.objective, int(o.committed), o.planned, o.achieved, at)
                for o in found
            ],
        )
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
            (LOADER, at, at, json.dumps({"read": made.read})),
        )
        db.commit()
    made.written = True
    return made


def text(made: Loaded) -> str:
    """Render the load's report for a person."""
    lines = [f"Load objectives from {made.sheet}, {made.at}"]
    if made.dry_run:
        lines.append("Dry run: nothing written")
    read = ", ".join(f"{name} {count}" for name, count in sorted(made.read.items()))
    lines.append(f"Read: {read or 'none'}")
    lines += [f"Skipped line {line}: {fault}" for line, fault in made.skipped]
    if made.skipped:
        lines.append(sheet.WOULD if made.dry_run else sheet.NOTHING)
    return "\n".join(lines)


def command(
    settings: settings_module.Settings, path: str | None, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Run the objectives load from the command; exit 1 for a sheet with a skipped row."""
    if not path:
        raise Failure("Give the objectives sheet: cm record load objectives <sheet>")
    at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        made = load(settings, Path(path), settings.folder, dry_run, at)
    except (sheet.NoFile, sheet.NoColumn, store.NotAStore, store.StoreBusy) as error:
        raise Failure(str(error)) from error
    code = 1 if made.skipped else 0
    return code, json.dumps(asdict(made), indent=2) if as_json else text(made)
