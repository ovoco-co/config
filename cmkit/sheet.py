"""Read a CSV sheet a person saved from a spreadsheet."""

import csv
import io
from datetime import date
from pathlib import Path

from cmkit.errors import Failure

NOTHING = "Nothing written: correct the skipped rows and load the sheet again"
WOULD = "A real run would write nothing: correct the skipped rows first"


class NoFile(Failure):
    """The file is missing."""


class NoColumn(Failure):
    """The sheet lacks a required column."""


def key(name: str) -> str:
    """Return a name as it is matched: lower case, outer spaces removed."""
    return name.strip().casefold()


def whole(cell: str) -> bool:
    """Return whether the cell is a whole number in plain digits, of nine digits or fewer."""
    return cell.isascii() and cell.isdigit() and len(cell) <= 9


def updates(cell: str) -> list[str]:
    """Return the updates in a cell, split on semicolons, blanks left out."""
    return [part.strip() for part in cell.split(";") if part.strip()]


def _text(path: Path) -> str:
    """Return the file's text, read as UTF-8 and, where it is not, as the Windows encoding."""
    data = path.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            return data.decode("utf-16")
        except UnicodeDecodeError as error:
            raise NoColumn(f"{path} could not be read as text; save it again as CSV") from error
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def read(
    path: Path, required: list[str], optional: tuple[str, ...] = ()
) -> list[tuple[int, dict[str, str]]]:
    """Return each data row with its line number, by the required and optional column names.

    Outcomes: the rows; NoFile for a missing file; NoColumn naming the first required column
    the header lacks. Column names match without case or outer spaces.
    """
    if not path.is_file():
        raise NoFile(f"No file: {path}")
    try:
        lines = list(csv.reader(io.StringIO(_text(path), newline="")))
    except csv.Error as error:
        raise NoColumn(
            f"{path} could not be read as a CSV file ({error});"
            " look for a quotation mark with no partner"
        ) from error
    if any("\n" in cell or "\r" in cell for line in lines for cell in line):
        raise NoColumn(
            f"{path} has a cell that runs over a line end;"
            " look for a quotation mark with no partner"
        )
    names = [key(name) for name in lines[0]] if lines else []
    for name in required:
        if names.count(key(name)) > 1:
            raise NoColumn(f"{path} has the {name} column more than once")
    header = {name: index for index, name in enumerate(names)}
    for name in required:
        if key(name) not in header:
            if lines and len(lines[0]) == 1 and (";" in lines[0][0] or "\t" in lines[0][0]):
                raise NoColumn(
                    f"{path} has no {name} column; save it with commas between the columns"
                )
            raise NoColumn(f"{path} has no {name} column")
    wanted = [n for n in (*required, *optional) if key(n) in header]
    rows = []
    for number, line in enumerate(lines[1:], start=2):
        if not any(cell.strip() for cell in line):
            continue
        cells = {
            n: (line[header[key(n)]].strip() if header[key(n)] < len(line) else "") for n in wanted
        }
        rows.append((number, cells))
    return rows


def bad_day(cell: str) -> str | None:
    """Return the fault of a date not written as year-month-day, or None for a valid one."""
    try:
        valid = date.fromisoformat(cell).isoformat() == cell
    except ValueError:
        valid = False
    return None if valid else f"date {cell} is not year-month-day"
