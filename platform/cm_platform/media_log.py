"""The platform team's media log, read into Transfer Media decision files for the CMDB's add."""

import argparse
import os
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cm_platform.software_list import (
    ListFault,
    Question,
    Reading,
    Record,
    decision_files,
    text,
    write,
)
from cmkit.errors import Failure

NUMBER = "Assigned Media Number"
ENTERED = "Date Entered into Control"
OWNER = "Media Owner"
TYPE = "Media Type"
TITLE = "Media Title"
STORAGE = "Storage Location"
TURNED_IN = "Date Turned into Security"
FINAL = "Final Disposition"
NOTES = "Notes"
NEEDED = (NUMBER, ENTERED, OWNER, TYPE, TITLE, STORAGE, TURNED_IN, FINAL)
DATE = re.compile(r"^\d{4}-\d\d-\d\d")
KEPT = re.compile(r"master|in house|\broom\b|building|\bb\d{3}\b", re.I)
DRIVE = re.compile(r"hdd|drive", re.I)
DISC = re.compile(r"cd|dvd|brd|disc", re.I)


def heading_of(cell: Any) -> str:
    """Return a heading's first words: its text before the hint in parentheses."""
    return " ".join(str(cell or "").split("(")[0].split()).rstrip(" *")


def columns_of(heading: list[Any], sheet: str) -> dict[str, int]:
    """Return each column's index by its heading's first words.

    Outcomes: the indexes; ListFault naming the sheet and each needed column it lacks.
    """
    found: dict[str, int] = {}
    for at, cell in enumerate(heading):
        words = heading_of(cell)
        for name in (*NEEDED, NOTES):
            if words.startswith(name) and name not in found:
                found[name] = at
    lacking = [n for n in NEEDED if n not in found]
    if lacking:
        raise ListFault(f"The media log's sheet {sheet} lacks the columns {', '.join(lacking)}")
    return found


def media_type(given: str) -> str:
    """Return the Media Type a log's type names, or an empty string where it names none."""
    if DRIVE.search(given):
        return "Removable Drive"
    if DISC.search(given):
        return "Optical Disc"
    return ""


def disposition(given: str) -> str:
    """Return the Media Disposition a final disposition names, or an empty string for none."""
    if re.search(r"destroy", given, re.I):
        return "Destroyed"
    if KEPT.search(given):
        return "Retained"
    return ""


def read(sheets: list[tuple[str, list[list[Any]]]], source: str) -> Reading:
    """Return a Transfer Media record for each media row of the log's sheets, and the questions.

    Outcomes: the records and questions; ListFault where no sheet has the media number heading,
    or a sheet lacks a column the reader reads.
    """
    where = f"the media log {source}"
    reading = Reading(records={"Transfer Media": []})
    names: dict[str, int] = {}
    unplaced: dict[str, int] = {}
    wordings: dict[str, str] = {}
    types: dict[str, int] = {}
    read_any = False
    for sheet, rows in sheets:
        at = next(
            (i for i, row in enumerate(rows) if any(heading_of(c).startswith(NUMBER) for c in row)),
            None,
        )
        if at is None:
            continue
        read_any = True
        columns = columns_of(rows[at], sheet)

        def cell(row: list[Any], name: str, columns: dict[str, int] = columns) -> str:
            index = columns.get(name)
            return text(row[index]) if index is not None and index < len(row) else ""

        for number_of_row, row in enumerate(rows[at + 1 :], start=at + 2):
            number = cell(row, NUMBER)
            if not re.search(r"\d", number):
                continue
            entered = cell(row, ENTERED)[:10]
            base = f"{number} {entered}" if DATE.match(entered) else number
            names[base] = names.get(base, 0) + 1
            name = base if names[base] == 1 else f"{base} ({names[base]})"
            final = cell(row, FINAL)
            parts = [
                f"Row {number_of_row} of the {sheet} sheet of {where}.",
                *(
                    f"{label}: {value}."
                    for label, value in (
                        ("Title", cell(row, TITLE)),
                        ("Owner as listed", cell(row, OWNER)),
                        ("Storage location", cell(row, STORAGE)),
                        ("Final disposition as listed", final),
                        ("Notes", cell(row, NOTES)),
                    )
                    if value
                ),
            ]
            record: Record = {
                "Name": name,
                "description": " ".join(parts),
                "mediaIdentifier": number,
            }
            given_type = cell(row, TYPE)
            kind = media_type(given_type)
            if kind:
                record["mediaType"] = kind
            elif given_type:
                types[given_type] = types.get(given_type, 0) + 1
            if DATE.match(entered):
                record["issuedDate"] = entered
            outcome = disposition(final)
            if outcome:
                record["disposition"] = outcome
                turned_in = cell(row, TURNED_IN)[:10]
                if outcome == "Destroyed" and DATE.match(turned_in):
                    record["dispositionDate"] = turned_in
            elif final:
                shown = wordings.setdefault(final.casefold(), final)
                unplaced[shown] = unplaced.get(shown, 0) + 1
            reading.records["Transfer Media"].append(record)
    if not read_any:
        raise ListFault(f"The media log has no sheet with the heading {NUMBER}: {source}")
    reading.questions += [
        Question(
            "Transfer Media",
            wording,
            "disposition",
            f'{count} rows give the final disposition "{wording}". How is it to be recorded?',
            where,
        )
        for wording, count in sorted(unplaced.items(), key=lambda item: -item[1])
    ]
    reading.questions += [
        Question(
            "Transfer Media",
            given,
            "mediaType",
            f'{count} rows give the media type "{given}". Which media type is it?',
            where,
        )
        for given, count in sorted(types.items())
    ]
    numbers = [str(r["mediaIdentifier"]) for r in reading.records["Transfer Media"]]
    if any(n.startswith(("U-", "C-")) for n in numbers):
        reading.questions.append(
            Question(
                "Transfer Media",
                "media numbers",
                "marking",
                "Media numbers start U- or C-. What marking does each mean?",
                where,
            )
        )
    return reading


def sheets_of(workbook: Path) -> list[tuple[str, list[list[Any]]]]:
    """Return each sheet's name and rows.

    Outcomes: the sheets; ListFault where the file is missing.
    """
    from cmdbkit.workbooks import xlsx

    if not workbook.is_file():
        raise ListFault(f"No media log: {workbook}")
    return [(sheet.name, [list(row) for row in sheet.rows]) for sheet in xlsx.read(workbook)]


def read_command(args: argparse.Namespace) -> tuple[int, str]:
    """Read the media log into decision files and questions.csv, and show what it wrote."""
    if args.dated:
        raise Failure("--dated is for the software list; leave it out for the media log")
    workbook = Path(args.workbook)
    reading = read(sheets_of(workbook), workbook.name)
    recorded = datetime.now(UTC).isoformat(timespec="seconds")
    domain, user = os.environ.get("USERDOMAIN", ""), os.environ.get("USERNAME", "")
    files = decision_files(reading, recorded, f"{domain}\\{user}" if domain else user)
    folder = Path(args.out)
    write(folder, files, reading.questions)
    lines = [f"{t}: {len(r)}" for t, r in reading.records.items()]
    lines += [f"{q.type} {q.name}: {q.question}" for q in reading.questions]
    lines.append(
        f"Wrote {len(files)} decision files and {len(reading.questions)} questions to {folder}"
    )
    return 0, "\n".join(lines)
