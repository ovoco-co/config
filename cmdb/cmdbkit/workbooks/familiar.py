"""A returned sheet of the earlier model's types, moved by the model's map into its own types."""

from dataclasses import dataclass, field

from cmdbkit.model import Model
from cmdbkit.records import move
from cmdbkit.records.files import Record
from cmdbkit.workbooks import intake
from cmdbkit.workbooks.layout import (
    ATTEST_COLUMNS,
    EVIDENCE_COLUMNS,
    GRADE_COLUMN,
    NOTE_COLUMN,
    SOURCE_COLUMN,
)
from cmdbkit.workbooks.xlsx import Value

OWN = ("Name", NOTE_COLUMN, SOURCE_COLUMN, GRADE_COLUMN, *EVIDENCE_COLUMNS, *ATTEST_COLUMNS)


@dataclass
class Taken:
    """A sheet's rows as the model's records, one `Returned` a type, and the rows not placed."""

    returned: dict[str, intake.Returned] = field(default_factory=dict)
    not_placed: list[str] = field(default_factory=list)
    adding_only: set[str] = field(default_factory=set)


def is_earlier(
    found: Model, familiar: Model, sheet_type: str | None, earlier: str, heads: list[str]
) -> bool:
    """Return whether a sheet is the earlier type's: the model lacks it, or a column is only its."""
    if sheet_type is None:
        return True
    return any(
        h not in OWN and h in familiar.attributes[earlier] and h not in found.attributes[sheet_type]
        for h in heads
    )


def taken(
    found: Model,
    familiar: Model,
    the_map: move.Map,
    seeded: dict[str, list[Record]],
    earlier: str,
    cells: list[list[Value]],
    workspace: str,
    known: dict[str, list[Record]],
) -> Taken:
    """Return an earlier sheet's rows moved by the map, as the records of each type they reach."""
    rows = intake.rows_of(familiar, earlier, cells)
    moved = move.move_all(
        familiar, {earlier: rows.records}, found, seeded, the_map, workspace, known
    )
    result = Taken(not_placed=list(moved.report.get("Not placed", [])))
    own = the_map["types"].get(earlier, {}).get("to", earlier)
    for type_name, records in moved.records.items():
        held = {intake.natural(r.get("Name")) for r in seeded.get(type_name, [])}
        held |= {intake.natural(r["Name"]) for r in the_map.get("records", {}).get(type_name, [])}
        new = [r for r in records if intake.natural(r.get("Name")) not in held]
        if not new:
            continue
        if type_name != own:
            result.adding_only.add(type_name)
        names = {intake.natural(r.get("Name")) for r in new}
        result.returned[type_name] = intake.Returned(
            records=new,
            notes={n: t for n, t in rows.notes.items() if intake.natural(n) in names},
            sources={n: s for n, s in rows.sources.items() if intake.natural(n) in names},
            rows={n: r for n, r in rows.rows.items() if n in names},
        )
    return result
