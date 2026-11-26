"""The Questions sheet: what the records leave empty, asked of the team, and its answers."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cmdbkit.model import Model
from cmdbkit.records.files import Record
from cmdbkit.workbooks.intake import natural, text_of
from cmdbkit.workbooks.provenance import Entry
from cmdbkit.workbooks.xlsx import HEADER, NOTE, Sheet, Value

SHEET = "Questions"
HEADS = ("Type", "Name", "Attribute", "Question", "Looked at", "Answer", "Source", "By", "Date")
NOTES = (
    "The record's type, as its sheet is named.",
    "The record's Name.",
    "The attribute the question is for.",
    "What the records do not say.",
    "Where it was looked for.",
    "Your answer, as the attribute takes it. Write none or not known where there is none.",
    "Where your answer comes from, such as a document, a system, or you.",
    "Who answers.",
    "The day you answer.",
)
NOT_KNOWN = "not known"
CLOSING = ("none", NOT_KNOWN, "unknown")
FILE = "questions.json"


@dataclass(frozen=True)
class Question:
    """A value the records leave empty: the record, the attribute, the question, and where."""

    type: str
    name: str
    attribute: str
    question: str
    looked: str = ""


def closed(entry: Entry | None, attribute: str) -> bool:
    """Return whether an attribute's value has a source of its own: answered, or closed with
    no value found."""
    return bool(entry and entry.values.get(attribute))


def asked(
    model: Model,
    records: dict[str, list[Record]],
    entries: dict[str, dict[str, Entry]],
    given: list[Question],
) -> list[Question]:
    """Return the questions for the records: each required value empty, and each one Codex asked.

    A question answered or closed already, or about a value the record has, is not asked.
    """
    found: dict[tuple[str, str, str], Question] = {}
    for type_name, held in records.items():
        kept = {natural(n): e for n, e in entries.get(type_name, {}).items()}
        for record in held:
            name = str(record.get("Name", ""))
            for attribute, definition in model.attributes[type_name].items():
                if not definition.get("required") or record.get(attribute) not in (None, "", []):
                    continue
                if closed(kept.get(natural(name)), attribute):
                    continue
                what = str(definition.get("description") or attribute).rstrip(".")
                found[(type_name, natural(name), attribute)] = Question(
                    type_name,
                    name,
                    attribute,
                    f"{attribute} is required and empty: {what}.",
                    kept.get(natural(name), Entry()).source,
                )
    for question in given:
        by_name = {natural(r.get("Name")): r for r in records.get(question.type, [])}
        asked_of = by_name.get(natural(question.name))
        if asked_of is None or asked_of.get(question.attribute) not in (None, "", []):
            continue
        entry = {natural(n): e for n, e in entries.get(question.type, {}).items()}
        if closed(entry.get(natural(question.name)), question.attribute):
            continue
        found.setdefault((question.type, natural(question.name), question.attribute), question)
    return list(found.values())


def sheet_of(found: list[Question]) -> Sheet:
    """Return the Questions sheet, a row for each question and blanks for the answer."""
    rows: list[list[Value]] = [list(HEADS), list(NOTES)]
    rows += [[q.type, q.name, q.attribute, q.question, q.looked or None] for q in found]
    return Sheet(
        SHEET,
        rows,
        frozen_rows=2,
        widths=(24.0, 32.0, 20.0, 60.0, 40.0, 32.0, 32.0, 20.0, 12.0),
        styles=(HEADER, NOTE),
        texts=tuple(range(1, len(HEADS) + 1)),
    )


@dataclass(frozen=True)
class Answer:
    """A question answered on the sheet, with its row."""

    row: int
    type: str
    name: str
    attribute: str
    answer: str
    source: str
    by: str
    date: str

    def closes(self) -> bool:
        """Return whether the answer says no value is known."""
        return self.answer.strip().casefold() in CLOSING


def answers_of(rows: list[list[Value]]) -> tuple[list[Answer], int]:
    """Return the answered rows of a Questions sheet, and the count left unanswered."""
    found, open_count = [], 0
    for number, row in enumerate(rows[2:], start=3):
        cells = [text_of(c) if c is not None else "" for c in row[: len(HEADS)]]
        cells += [""] * (len(HEADS) - len(cells))
        if not any(cells):
            continue
        type_name, name, attribute, _, _, answer, source, by, day = cells
        if not answer:
            open_count += 1
            continue
        found.append(Answer(number, type_name, name, attribute, answer, source, by, day))
    return found, open_count


def held(folder: Path) -> list[Question]:
    """Return the questions Codex asked, as kept in the trial, or none."""
    path = folder / FILE
    raw: Any = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    return [
        Question(
            str(q.get("type", "")),
            str(q.get("name", "")),
            str(q.get("attribute", "")),
            str(q.get("question", "")),
            str(q.get("looked", "")),
        )
        for q in raw
        if isinstance(q, dict)
    ]


def keep(folder: Path, more: list[Question]) -> Path:
    """Add questions to the trial's file, one for each record and attribute, and return it."""
    found = {(q.type, natural(q.name), q.attribute): q for q in held(folder)}
    for question in more:
        found[(question.type, natural(question.name), question.attribute)] = question
    path = folder / FILE
    path.write_text(
        json.dumps([q.__dict__ for q in found.values()], indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return path
