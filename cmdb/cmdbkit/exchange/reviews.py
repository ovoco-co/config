"""cm-kit's reviews sheet, as one Document Review Report for each document and revision."""

import csv
import io
from typing import Any

from cmdbkit.records.add import account_of
from cmdbkit.records.files import Record, Unreadable

COLUMNS = ("Document", "Revision", "Reviewer", "Reviewed On", "Comments", "Open")
GIVEN = ("reportNumber", "document", "reviewers", "reviewDate", "commentCount", "openCount")
Row = dict[str, str]

__all__ = ["Unreadable", "merged", "reports", "rows_of"]


def fault_of(cells: Row) -> str | None:
    """Return the rule a row breaks, by cm-kit's own rules for the sheet, or None."""
    blank = next((c for c in COLUMNS if not cells[c]), None)
    if blank:
        return f"no {blank}"
    for column in ("Comments", "Open"):
        if not cells[column].isdigit():
            return f"{column} {cells[column]} is not a whole number"
    day = cells["Reviewed On"]
    if len(day) != 10 or day[4] != "-" or day[7] != "-" or not day.replace("-", "").isdigit():
        return f"Reviewed On {day} is not a day written 2026-11-15"
    if int(cells["Open"]) > int(cells["Comments"]):
        return "more open than comments"
    return None


def rows_of(text: str) -> tuple[list[Row], list[tuple[int, str]]]:
    """Return the sheet's rows by column, and each row skipped with its line and the reason."""
    lines = list(csv.reader(io.StringIO(text.lstrip("﻿"), newline="")))
    header = [cell.strip().casefold() for cell in lines[0]] if lines else []
    lacking = [c for c in COLUMNS if c.casefold() not in header]
    if lacking:
        raise Unreadable(f"The reviews sheet lacks the column {lacking[0]}")
    at = {c: header.index(c.casefold()) for c in COLUMNS}
    rows, skipped = [], []
    for number, line in enumerate(lines[1:], start=2):
        if not any(cell.strip() for cell in line):
            continue
        cells = {c: line[i].strip() if i < len(line) else "" for c, i in at.items()}
        fault = fault_of(cells)
        if fault:
            skipped.append((number, fault))
        else:
            rows.append(cells)
    return rows, skipped


def person_of(text: str, records: dict[str, list[Record]]) -> str | None:
    """Return the person a reviewer names: an account through Account Access, or a person's
    Name."""
    if "\\" in text:
        return account_of(text, records)
    return next(
        (
            str(p["Name"])
            for p in records.get("Actual Person", [])
            if str(p["Name"]).casefold() == text.casefold()
        ),
        None,
    )


def document_of(document: str, revision: str, records: dict[str, list[Record]]) -> str | None:
    """Return the Information record of a document revision, by its number or Name."""
    for found in records.get("Information", []):
        named = str(found.get("documentNumber") or found["Name"])
        if named.casefold() == document.casefold() and str(found.get("revision")) == revision:
            return str(found["Name"])
    return None


def reports(rows: list[Row], records: dict[str, list[Record]]) -> tuple[list[Record], list[str]]:
    """Return a report for each document and revision the rows give, and what was left out."""
    grouped: dict[tuple[str, str], list[Row]] = {}
    for row in rows:
        grouped.setdefault((row["Document"], row["Revision"]), []).append(row)
    made, left = [], []
    for (document, revision), group in grouped.items():
        found = document_of(document, revision, records)
        if found is None:
            left.append(
                f"{document} {revision}: no Information record states the document and revision"
            )
            continue
        people: list[str] = []
        for row in group:
            person = person_of(row["Reviewer"], records)
            if person is None:
                left.append(
                    f"{document} {revision}: the reviewer {row['Reviewer']} matches no person"
                )
            elif person not in people:
                people.append(person)
        name = f"{document} {revision} review"
        report: Record = {"Name": name, "reportNumber": name, "document": found}
        if people:
            report["reviewers"] = people
        report["reviewDate"] = max(row["Reviewed On"] for row in group)
        report["commentCount"] = str(sum(int(row["Comments"]) for row in group))
        report["openCount"] = str(sum(int(row["Open"]) for row in group))
        made.append(report)
    return made, left


def merged(held: list[Record], made: list[Record]) -> tuple[list[Record], dict[str, list[str]]]:
    """Return the reports on file with each made report added or its sheet's values corrected,
    every other value kept, and the Names added, corrected, and unchanged."""
    result = [dict(r) for r in held]
    by_name = {str(r["Name"]): r for r in result}
    outcomes: dict[str, list[str]] = {"added": [], "corrected": [], "unchanged": []}
    for report in made:
        name = str(report["Name"])
        on_file = by_name.get(name)
        if on_file is None:
            result.append(dict(report))
            outcomes["added"].append(name)
            continue
        given: dict[str, Any] = {a: report.get(a) for a in GIVEN}
        if all(on_file.get(a) == v for a, v in given.items()):
            outcomes["unchanged"].append(name)
            continue
        for attribute, value in given.items():
            if value is None:
                on_file.pop(attribute, None)
            else:
                on_file[attribute] = value
        outcomes["corrected"].append(name)
    return result, outcomes
