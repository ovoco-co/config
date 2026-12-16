"""A returned sheet's rows, merged into the records."""

import copy
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from cmdbkit.model import Model
from cmdbkit.records.files import Record
from cmdbkit.tables.plan import identity_of, kind_of
from cmdbkit.workbooks.layout import (
    ATTEST_COLUMN,
    ATTEST_COLUMNS,
    ATTESTED_BY_COLUMN,
    EVIDENCE_COLUMNS,
    GRADE_COLUMN,
    NOTE_COLUMN,
    SOURCE_COLUMN,
)
from cmdbkit.workbooks.xlsx import Value

EXCEL_DAY_ZERO = date(1899, 12, 30)
TRUE, FALSE = ("true", "yes", "y", "1"), ("false", "no", "n", "0")


@dataclass(frozen=True)
class Mark:
    """A recorded value the team changed or cleared, or a note it wrote, for the CM Lead."""

    type: str
    name: str
    attribute: str
    recorded: Any
    returned: Any


@dataclass
class Returned:
    """A sheet's rows as records, with each row's note, Source, and place, and what is amiss.

    `rows` gives the sheet row of each Name, as `natural` makes it; `unnamed` the rows with no
    Name; `repeats` each Name that more than one row has, with those rows.
    """

    records: list[Record] = field(default_factory=list)
    notes: dict[str, str] = field(default_factory=dict)
    unknown: list[str] = field(default_factory=list)
    sources: dict[str, str] = field(default_factory=dict)
    grades: dict[str, str] = field(default_factory=dict)
    attests: dict[str, tuple[str, str]] = field(default_factory=dict)
    rows: dict[str, int] = field(default_factory=dict)
    unnamed: list[int] = field(default_factory=list)
    repeats: list[tuple[str, list[int]]] = field(default_factory=list)


def natural(name: object) -> str:
    """Return a Name as it is matched: without capitals or outer spaces."""
    return str(name or "").strip().casefold()


@dataclass(frozen=True)
class Settled:
    """A value precedence settled: the recorded and the incoming value, with their grades."""

    type: str
    name: str
    attribute: str
    recorded: Any
    returned: Any
    recorded_grade: str
    returned_grade: str


GradeOf = Callable[[str, str], str]


@dataclass
class Merged:
    """The records with the sheet taken in, the counts of what was taken, and the marks.

    `replaced` gives each value a higher grade replaced, and `left` each one a lower grade left
    out. `names` gives, for each row's Name, the Name of the record the row was taken as.
    """

    records: list[Record]
    filled: int = 0
    added: int = 0
    marks: list[Mark] = field(default_factory=list)
    replaced: list[Settled] = field(default_factory=list)
    left: list[Settled] = field(default_factory=list)
    names: dict[str, str] = field(default_factory=dict)


GRADES = ("A", "B", "C", "D")


def ranked(grade: str) -> int | None:
    """Return a grade's rank, A first, or none where it is not a grade."""
    return GRADES.index(grade) if grade in GRADES else None


def text_of(value: Value) -> str:
    """Return a cell as text, a whole number with no fraction."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def value_of(kind: str | None, value: Value) -> Any:
    """Return a cell as the value its attribute's kind keeps, or the text where it does not fit."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if kind == "number" and not isinstance(value, bool):
        if isinstance(value, int | float) and float(value).is_integer():
            return int(value)
        text = text_of(value)
        return int(text) if text.lstrip("-").isdigit() else text
    if kind == "flag":
        if isinstance(value, bool):
            return value
        text = text_of(value).lower()
        return True if text in TRUE else False if text in FALSE else text_of(value)
    if kind == "date" and isinstance(value, int | float) and not isinstance(value, bool):
        return (EXCEL_DAY_ZERO + timedelta(days=int(value))).isoformat()
    if kind == "references":
        return [part.strip() for part in text_of(value).split(";") if part.strip()]
    return text_of(value)


def rows_of(model: Model, type_name: str, cells: list[list[Value]]) -> Returned:
    """Return a sheet's rows from the third as records, with their notes and unknown columns."""
    attributes = model.attributes[type_name]
    heads = [text_of(c) if c is not None else "" for c in (cells[0] if cells else [])]
    found = Returned(
        unknown=[
            h
            for h in heads
            if h
            and h
            not in (
                "Name",
                NOTE_COLUMN,
                SOURCE_COLUMN,
                GRADE_COLUMN,
                *EVIDENCE_COLUMNS,
                *ATTEST_COLUMNS,
            )
            and h not in attributes
        ]
    )
    seen: dict[str, tuple[str, list[int]]] = {}
    for number, row in enumerate(cells[2:], start=3):
        values = {head: row[i] for i, head in enumerate(heads) if i < len(row) and head}
        record: Record = {}
        for head, raw in values.items():
            if head in (
                NOTE_COLUMN,
                SOURCE_COLUMN,
                GRADE_COLUMN,
                *EVIDENCE_COLUMNS,
                *ATTEST_COLUMNS,
            ):
                continue
            kind = "text" if head == "Name" else kind_of(attributes.get(head, {}))
            value = value_of(kind, raw)
            if value is not None and value != []:
                record[head] = value
        note = value_of("text", values.get(NOTE_COLUMN))
        source = value_of("text", values.get(SOURCE_COLUMN))
        if not record and not note:
            continue
        name = str(record.get("Name", ""))
        if note:
            found.notes[name] = str(note)
        if source and name:
            found.sources[name] = str(source)
        attesting = value_of("text", values.get(ATTEST_COLUMN))
        if attesting and name:
            by = value_of("text", values.get(ATTESTED_BY_COLUMN))
            found.attests[name] = (str(attesting).strip(), str(by or "").strip())
        grade = value_of("text", values.get(GRADE_COLUMN))
        if grade and name:
            found.grades[name] = str(grade).strip().upper()
        if not name:
            found.unnamed.append(number)
        else:
            seen.setdefault(natural(name), (name, []))[1].append(number)
            found.rows.setdefault(natural(name), number)
        found.records.append(record)
    found.repeats = [(name, numbers) for name, numbers in seen.values() if len(numbers) > 1]
    return found


def same(attribute: str, recorded: Any, now: Any) -> bool:
    """Return whether a moved value says what is recorded: in other capitals, or a part of a
    description the move joined from several records."""
    if attribute == "description" and natural(now) in natural(recorded):
        return True
    return natural(recorded) == natural(now)


def merged(
    model: Model,
    type_name: str,
    records: list[Record],
    returned: Returned,
    stated: bool = False,
    adding_only: bool = False,
    held_grade: GradeOf | None = None,
    given_grade: GradeOf | None = None,
) -> Merged:
    """Return the records with blanks filled and new rows added; a changed value is a mark.

    With the grades of the recorded and the incoming values, a value of a higher grade replaces
    the recorded one, and one of a lower grade is left out. The same grade, or none, is a mark.

    With `stated`, a row speaks only for the attributes it has: one it lacks is not a clearing,
    a list it gives adds its new values, and a new Name whose stated identity names one recorded
    record is that record. With `adding_only`, a recorded Name is left as it is.
    """
    result = Merged(copy.deepcopy(records))
    by_name = {natural(r.get("Name")): r for r in result.records}
    identity = [a for a in identity_of(model.attributes[type_name]) if a != "Name"]
    for row in returned.records:
        name = str(row.get("Name", ""))
        note = returned.notes.get(name)
        said = [a for a in identity if a in row] if stated else []
        if natural(name) not in by_name and said:
            named = [
                r for r in result.records if all(natural(r.get(a)) == natural(row[a]) for a in said)
            ]
            if len(named) > 1:
                found = "; ".join(str(r["Name"]) for r in named)
                result.marks.append(Mark(type_name, name, "identity", None, found))
                continue
            if named:
                by_name[natural(name)] = named[0]
        if natural(name) not in by_name:
            if row.get("Name"):
                result.records.append(dict(row))
                by_name[natural(name)] = result.records[-1]
                result.names[name] = name
                result.added += 1
            else:
                result.records.append(dict(row))
            if note:
                result.marks.append(Mark(type_name, name, NOTE_COLUMN, None, note))
            continue
        record = by_name[natural(name)]
        result.names[name] = str(record.get("Name"))
        if adding_only:
            continue
        for attribute in model.attributes[type_name]:
            if stated and attribute not in row:
                continue
            recorded, now = record.get(attribute), row.get(attribute)
            if stated and isinstance(recorded, list) and isinstance(now, list):
                held = {natural(v) for v in recorded}
                more = [v for v in now if natural(v) not in held]
                if more:
                    record[attribute] = [*recorded, *more]
                    result.filled += 1
                continue
            if stated and recorded not in (None, []) and same(attribute, recorded, now):
                continue
            if recorded in (None, []) and now is not None:
                record[attribute] = now
                result.filled += 1
            elif recorded not in (None, []) and now != recorded:
                kept_grade = held_grade(str(record.get("Name")), attribute) if held_grade else ""
                new_grade = given_grade(name, attribute) if given_grade else ""
                rank, new = ranked(kept_grade), ranked(new_grade)
                if now in (None, []) or rank is None or new is None or rank == new:
                    result.marks.append(Mark(type_name, name, attribute, recorded, now))
                    continue
                settled = Settled(type_name, name, attribute, recorded, now, kept_grade, new_grade)
                if new < rank:
                    record[attribute] = now
                    result.replaced.append(settled)
                else:
                    result.left.append(settled)
        if note:
            result.marks.append(Mark(type_name, name, NOTE_COLUMN, None, note))
    return result
