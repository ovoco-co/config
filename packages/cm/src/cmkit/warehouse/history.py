"""What a dimension load opens, closes, and retires, and the join of a fact by its day."""

from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from cmkit.warehouse.plan import Dimension

Row = dict[str, Any]
LIST = ";"
UNKNOWN = -1


def natural(name: Any) -> str:
    """Return a Name as a fact joins it: in lower case, with outer spaces taken off."""
    return str(name or "").strip().casefold()


def _project(key: str) -> str:
    return key.split("\\", 1)[0]


def of_projects(current: dict[str, Row], records: list[Row]) -> dict[str, Row]:
    """Return the current rows of a path dimension whose project the records have.

    Outcomes: a row whose path starts with another project's name is left out, so a load of one
    project's export retires none of another's; records of no project give no row.
    """
    projects = {_project(natural(record.get("Name"))) for record in records}
    return {key: row for key, row in current.items() if _project(key) in projects}


def row_of(dimension: Dimension, record: Row) -> Row:
    """Return the columns a record fills in its dimension, a list joined by `;`."""
    row: Row = {"natural_key": natural(record["Name"]), "name": str(record["Name"])}
    for attribute in dimension.attributes:
        value = record.get(attribute.column)
        row[attribute.column] = LIST.join(map(str, value)) if isinstance(value, list) else value
    return row


def same(stated: Any, held: Any) -> bool:
    """Return whether a record's value and the value the database returned are equal.

    Outcomes: dates compare as text; a number against a decimal the database returned compares
    at the column's two places, rounded as SQL Server rounds when it stores one; other values
    compare as given.
    """
    if isinstance(stated, date) or isinstance(held, date):
        return str(stated) == str(held)
    if isinstance(held, Decimal) and isinstance(stated, (int, float, Decimal)):
        places = Decimal("0.01")
        return Decimal(str(stated)).quantize(places, ROUND_HALF_UP) == held.quantize(places)
    return bool(stated == held)


@dataclass
class Changes:
    """The rows a dimension load opens, the keys it closes and retires, and the count unchanged."""

    opened: list[Row] = field(default_factory=list)
    closed: list[int] = field(default_factory=list)
    retired: list[int] = field(default_factory=list)
    unchanged: int = 0


def changes(dimension: Dimension, records: list[Row], current: dict[str, Row]) -> Changes:
    """Return the rows to open, the keys to close and to retire, and the count left as it is.

    Outcomes: records with one natural key are one row, the last record's, since the dimension
    holds one current row for each natural key.
    """
    found = Changes()
    rows: dict[str, Row] = {}
    for record in records:
        row = row_of(dimension, record)
        rows.pop(row["natural_key"], None)
        rows[row["natural_key"]] = row
    seen = set(rows)
    for row in rows.values():
        held = current.get(row["natural_key"])
        if held is not None and all(same(v, held.get(c)) for c, v in row.items()):
            found.unchanged += 1
            continue
        if held is not None:
            found.closed.append(held[dimension.key])
        found.opened.append(row)
    found.retired = [row[dimension.key] for key, row in current.items() if key not in seen]
    return found


@dataclass(frozen=True)
class Version:
    """A dimension row a fact can join: its key, its Name, and when it was in effect."""

    key: int
    natural_key: str
    effective_from: datetime
    effective_to: datetime | None


def resolve(versions: list[Version], name: Any, day: date | None) -> int:
    """Return the key in effect at the day's end, the first before it, the last after, or -1."""
    key = natural(name)
    rows = sorted((v for v in versions if v.natural_key == key), key=lambda v: v.effective_from)
    if not rows:
        return UNKNOWN
    at = datetime.combine(day or date.max, time.max)
    for row in rows:
        if row.effective_from <= at and (row.effective_to is None or row.effective_to > at):
            return row.key
    return rows[0].key if at < rows[0].effective_from else rows[-1].key
