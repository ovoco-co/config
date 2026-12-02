"""Attestation: each record confirmed by its owner, or its team, within its cycle."""

import json
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from cmdbkit.model import Model
from cmdbkit.records.files import Record
from cmdbkit.settings import Refused
from cmdbkit.tables.plan import typed_of
from cmdbkit.workbooks import teams
from cmdbkit.workbooks.intake import natural

FILE = "attestation-cycles.json"
RECORD_EDIT, ACTIONS_LIST = "Record Edit", "Record Edit Action"
RESPONSIBILITY, OWNER = "Actual Responsibility", "ResponsibleOwner"
ATTESTED, REJECTED = "Attested", "Rejected"
ACTIONS = {
    ATTESTED: "The record's team confirmed the record is true.",
    REJECTED: "The record's team says the record is no longer true.",
}
DEFAULTS: dict[str, Any] = {
    "default": 180,
    "teams": {"Field Service": 30},
    "types": {t: 90 for t in ("Actual Organization", "Actual Person", "Actual Post", "Fills Post")},
}


@dataclass(frozen=True)
class Cycles:
    """The days of each cycle: a default, a number for a team, and one for a type."""

    default: int = 180
    teams: dict[str, int] = field(default_factory=dict)
    types: dict[str, int] = field(default_factory=dict)

    def of(self, type_name: str, team: str) -> int:
        """Return a type's cycle: its own, else its team's, else the default."""
        return self.types.get(type_name) or self.teams.get(team) or self.default


def raw_of(folder: Path) -> Any:
    """Return the model's cycles file, or the kit's numbers where there is none."""
    path = folder / FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else DEFAULTS


def faults_of(raw: Any, model: Model) -> list[tuple[str, str]]:
    """Return each fault in a cycles file: a part that is not a whole number of days above 0,
    or a team or type the model lacks."""
    if not isinstance(raw, dict):
        return [("", "the file is not an object")]
    found = []

    def days(where: str, value: Any) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            found.append((where, f"{value!r} is not a whole number of days above 0"))

    days("default", raw.get("default"))
    known_teams = set(teams.load(model).teams())
    for kind, known in (("teams", known_teams), ("types", set(model.types()))):
        given = raw.get(kind, {})
        if not isinstance(given, dict):
            found.append((kind, "not an object"))
            continue
        for name, value in given.items():
            if name not in known:
                found.append((f"{kind} {name}", f"the model has no {kind[:-1]} {name}"))
            days(f"{kind} {name}", value)
    return found


def load(folder: Path) -> Cycles:
    """Return the cycles the model's file gives, refusing a file that is not whole days above 0."""
    raw = raw_of(folder)
    found: dict[str, Any] = raw if isinstance(raw, dict) else {"default": None}
    teams_given, types_given = found.get("teams", {}), found.get("types", {})
    if not isinstance(teams_given, dict) or not isinstance(types_given, dict):
        teams_given, types_given = {"": None}, {}
    days = [found.get("default", 180), *teams_given.values(), *types_given.values()]
    if not all(isinstance(d, int) and not isinstance(d, bool) and d > 0 for d in days):
        raise Refused(f"{folder / FILE} has a fault; run cm cmdb model check")
    return Cycles(days[0], dict(teams_given), dict(types_given))


@dataclass(frozen=True)
class Last:
    """A record's last attestation: when, by whom, and its action."""

    at: str
    by: str
    action: str


def lasts(edits: list[Record]) -> dict[tuple[str, str], Last]:
    """Return each record's last attestation, by its type and its Name as matched."""
    found: dict[tuple[str, str], Last] = {}
    for edit in edits:
        if edit.get("action") not in ACTIONS:
            continue
        key = (str(edit.get("recordType", "")), natural(edit.get("record")))
        at = str(edit.get("editedAt", ""))
        if key not in found or at > found[key].at:
            found[key] = Last(at, str(edit.get("editor", "")), str(edit.get("action")))
    return found


def day_of(at: str) -> date | None:
    """Return the day of a UTC time or a date, or none."""
    try:
        return datetime.fromisoformat(at.replace("Z", "+00:00")).date()
    except ValueError:
        return None


@dataclass(frozen=True)
class Due:
    """A record whose attestation is due: its type, its Name, its cycle, its last one, and who
    attests it: its owner, or its team where it has none."""

    type: str
    name: str
    cycle: int
    last: Last | None
    owner: str = ""
    team: str = ""


def owners(
    records: dict[str, list[Record]], today: date, targets: list[str]
) -> dict[tuple[str, str], str]:
    """Return each record's nominated owner, by its type and its Name as matched.

    Outcomes: a ResponsibleOwner responsibility in effect on the day names the owner of the
    record its `scopeOf` names, typed `<type>: <name>` or bare, a bare one under no type; one
    begun after the day or ended by it names none.
    """
    day = today.isoformat()
    found: dict[tuple[str, str], str] = {}
    for duty in records.get(RESPONSIBILITY, []):
        if duty.get("responsibleRoleKind") != OWNER or not duty.get("scopeOf"):
            continue
        if str(duty.get("startDate") or "") > day:
            continue
        if duty.get("endDate") and str(duty["endDate"]) <= day:
            continue
        type_name, name = typed_of(str(duty["scopeOf"]), targets)
        found[(type_name or "", natural(name))] = str(duty.get("assignedTo") or "")
    return found


def due(
    model: Model, records: dict[str, list[Record]], types: list[str], cycles: Cycles, today: date
) -> list[Due]:
    """Return each record of the types whose last attestation is older than its cycle, or none."""
    found_teams = teams.load(model)
    last = lasts(records.get(RECORD_EDIT, []))
    scope = model.attributes.get(RESPONSIBILITY, {}).get("scopeOf", {}).get("referenceType")
    owned = owners(records, today, scope if isinstance(scope, list) else [])
    found = []
    for type_name in types:
        team = found_teams.team_of(type_name)
        cycle = cycles.of(type_name, team)
        for record in records.get(type_name, []):
            name = str(record.get("Name", ""))
            held = last.get((type_name, natural(name)))
            when = day_of(held.at) if held else None
            if when is None or today - when > timedelta(days=cycle):
                owner = owned.get((type_name, natural(name))) or owned.get(("", natural(name)), "")
                found.append(Due(type_name, name, cycle, held, owner, team))
    return found


def edit_of(type_name: str, name: str, action: str, by: str, at: str, why: str) -> Record:
    """Return the Record Edit that records an attestation."""
    return {
        "Name": f"{type_name} {name} {action} {at}",
        "description": why,
        "editor": by,
        "editedAt": at,
        "recordType": type_name,
        "record": name,
        "action": action,
    }


def now() -> str:
    """Return the time now, as a UTC time to the second."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
