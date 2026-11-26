"""A finding put in words, at the sheet, row, and column the person filled."""

from dataclasses import dataclass
from typing import Any

from cmdbkit.model import Model
from cmdbkit.records.files import Finding
from cmdbkit.tables.plan import kind_of, targets_of
from cmdbkit.workbooks.intake import Returned, natural

KIND_WORDS = {
    "text": "text",
    "number": "a whole number",
    "flag": "true or false",
    "date": "a day written as YYYY-MM-DD",
    "reference": "one Name",
    "references": "Names separated by semicolons",
}


@dataclass(frozen=True)
class Place:
    """A sheet's name and what was read from it."""

    sheet: str
    returned: Returned


def rows_text(numbers: list[int]) -> str:
    """Return row numbers as words: `row 3`, or `rows 3 and 4`."""
    if len(numbers) == 1:
        return f"row {numbers[0]}"
    return f"rows {', '.join(str(n) for n in numbers[:-1])} and {numbers[-1]}"


def shown(value: Any) -> str:
    """Return a value as the person typed it."""
    return "; ".join(str(v) for v in value) if isinstance(value, list) else str(value)


def words(model: Model, finding: Finding, record: dict[str, Any]) -> tuple[str, str]:
    """Return the column a finding is in, and what is wrong there, in words."""
    attribute, _, target = finding.detail.partition(": ")
    definition = model.attributes[finding.type].get(attribute, {})
    if finding.rule == "no-such-record":
        named = " or ".join(targets_of(definition))
        return attribute, f'names {named} "{target}", which no row or record has'
    if finding.rule == "listed-twice":
        return attribute, f'names "{target}" twice'
    if finding.rule == "several-records":
        return attribute, f"{target}; name one"
    if finding.rule == "wrong-kind":
        kind = KIND_WORDS.get(str(kind_of(definition)), "a value this column keeps")
        return attribute, f"{shown(record.get(attribute))} is not {kind}"
    if finding.rule == "no-value":
        return attribute, "is required and is blank"
    if finding.rule == "too-long":
        return attribute, "is longer than the column holds"
    if finding.rule in ("same-value", "same-identity"):
        return attribute, "another record has the same"
    return attribute, finding.rule


def placed(model: Model, finding: Finding, where: dict[str, Place]) -> str:
    """Return a finding at its sheet, row, and column, or by type and Name where no sheet has it."""
    place = where.get(finding.type)
    general = f"{finding.type} {finding.name}: {finding.rule}: {finding.detail}".strip()
    if place is None:
        return general
    if finding.rule == "no-name" and place.returned.unnamed:
        return f"{place.sheet}, {rows_text(place.returned.unnamed)}: has no Name"
    row = place.returned.rows.get(natural(finding.name))
    if row is None:
        return general
    record = next(
        (r for r in place.returned.records if natural(r.get("Name")) == natural(finding.name)), {}
    )
    column, wrong = words(model, finding, record)
    return f"{place.sheet}, row {row}, {column}: {wrong}"


def repeats(where: dict[str, Place]) -> list[str]:
    """Return each Name that more than one row of a sheet has, with its rows."""
    return [
        f"{place.sheet}, {rows_text(numbers)}: the same Name, {name}"
        for place in where.values()
        for name, numbers in place.returned.repeats
    ]
