"""A wave's sample check: its size, its draw, its sheet, and the Assessment it records."""

import random
from dataclasses import dataclass
from math import ceil, comb
from typing import Any

from cmdbkit.records.files import Record
from cmdbkit.workbooks.intake import text_of
from cmdbkit.workbooks.layout import cell_of
from cmdbkit.workbooks.xlsx import HEADER, NOTE, Sheet, Value

LIMIT = 5.0
CONFIDENCE = 90.0
SAMPLE, WAVE, DRAWN = "Sample", "Wave", "Drawn"
HEADS = ("Type", "Name", "Attribute", "Value", "Source", "Lines", "Wrong", "Right value")
NOTES = (
    "The record's type.",
    "The record's Name.",
    "The attribute.",
    "The value the records give.",
    "Where the value came from.",
    "The lines the Source names, where the trial has them.",
    "Write x where the value is wrong.",
    "The right value, where you know it.",
)
WAVE_KEYS = ("Wave", "Records in the wave", "Records to check", "Seed", "Limit", "Confidence")
GATE = "Sampling Gate"
GATE_NOTE = "A sample of a wave of records, checked against their sources before the wave counts"


def size_of(records: int, limit: float = LIMIT, confidence: float = CONFIDENCE) -> int:
    """Return the fewest records to check so that, where the limit's share of the wave is
    wrong, the sample holds a wrong one with the confidence given."""
    if records <= 0:
        return 0
    wrong = max(1, ceil(limit / 100 * records))
    miss = 1 - confidence / 100
    for size in range(1, records + 1):
        if comb(records - wrong, size) / comb(records, size) <= miss:
            return size
    return records


def drawn(wave: list[tuple[str, Record]], size: int, seed: int) -> list[tuple[str, Record]]:
    """Return the records drawn at random with the seed, in the wave's order."""
    picked = set(random.Random(seed).sample(range(len(wave)), min(size, len(wave))))
    return [w for i, w in enumerate(wave) if i in picked]


def values_of(record: Record) -> list[tuple[str, Any]]:
    """Return a record's stated values but its Name, each attribute once."""
    return [(a, v) for a, v in record.items() if a != "Name" and v not in (None, "", [])]


def sample_sheet(
    picked: list[tuple[str, Record]], sources: dict[str, dict[str, str]], lines: Any
) -> Sheet:
    """Return the Sample sheet: a row for each value of each record drawn."""
    rows: list[list[Value]] = [list(HEADS), list(NOTES)]
    for type_name, record in picked:
        name = str(record.get("Name"))
        source = sources.get(type_name, {}).get(name, "")
        shown = lines(source) if source and lines else ""
        for attribute, value in values_of(record) or [("Name", name)]:
            rows.append([type_name, name, attribute, cell_of(value), source or None, shown or None])
    return Sheet(
        SAMPLE,
        rows,
        frozen_rows=2,
        widths=(24.0, 32.0, 20.0, 32.0, 40.0, 60.0, 8.0, 32.0),
        styles=(HEADER, NOTE),
        texts=tuple(range(1, len(HEADS) + 1)),
    )


def drawn_sheet(sample: Sheet) -> Sheet:
    """Return the Drawn sheet: the type, Name, and attribute of each row of a Sample sheet."""
    rows: list[list[Value]] = [list(HEADS[:3]), *(r[:3] for r in sample.rows[2:])]
    return Sheet(DRAWN, rows, frozen_rows=1, widths=(24.0, 32.0, 20.0), styles=(HEADER,))


Row = tuple[str, str, str]


def keys_of(rows: list[list[Value]]) -> list[Row]:
    """Return the type, Name, and attribute of each row that has a value."""
    cells = [[text_of(c) if c is not None else "" for c in r[:3]] for r in rows]
    return [(c[0], c[1], c[2]) for c in (c + [""] * 3 for c in cells) if any(c)]


def compared(sheets: dict[str, Sheet]) -> tuple[list[Row], list[Row]]:
    """Return the drawn rows the Sample sheet lacks, and its rows that were not drawn."""
    drew, has = keys_of(sheets[DRAWN].rows[1:]), keys_of(sheets[SAMPLE].rows[2:])
    return [r for r in drew if r not in set(has)], [r for r in has if r not in set(drew)]


def wave_sheet(values: list[Value]) -> Sheet:
    """Return the Wave sheet: what the sample was drawn from, and how."""
    return Sheet(WAVE, [[k, v] for k, v in zip(WAVE_KEYS, values, strict=True)], widths=(24, 40))


@dataclass(frozen=True)
class Checked:
    """A checked sample: the wave, the records and values checked, and the values marked wrong."""

    wave: dict[str, str]
    records: int
    values: int
    wrong: list[list[str]]

    def passed(self) -> bool:
        """Return whether no value is marked wrong."""
        return not self.wrong


def checked(sheets: dict[str, Sheet]) -> Checked:
    """Return what a checked sample says."""
    wave = {text_of(r[0]): text_of(r[1]) for r in sheets[WAVE].rows if len(r) > 1 and r[0]}
    rows = [
        [text_of(c) if c is not None else "" for c in r[: len(HEADS)]]
        for r in sheets[SAMPLE].rows[2:]
        if r and any(c not in (None, "") for c in r)
    ]
    rows = [r + [""] * (len(HEADS) - len(r)) for r in rows]
    names = {(r[0], r[1]) for r in rows}
    return Checked(wave, len(names), len(rows), [r for r in rows if r[6].strip()])


def assessment(found: Checked, day: str) -> Record:
    """Return the Assessment that records a checked sample."""
    label = found.wave.get("Wave", "")
    verdict = "Passed" if found.passed() else "Did not pass"
    wrong = "; ".join(
        f"{r[0]} {r[1]} {r[2]}: {r[3]!r}" + (f", right value {r[7]!r}" if r[7] else "")
        for r in found.wrong
    )
    findings = (
        f"{verdict}: {found.records} records and {found.values} values checked, "
        f"{len(found.wrong)} wrong" + (f". {wrong}" if wrong else "")
    )
    return {
        "Name": f"{GATE} {label} {day}",
        "description": (
            f"Sample of the wave {label}: {found.wave.get('Records to check', '')} of "
            f"{found.wave.get('Records in the wave', '')} records, seed "
            f"{found.wave.get('Seed', '')}, limit {found.wave.get('Limit', '')} percent wrong "
            f"at {found.wave.get('Confidence', '')} percent confidence"
        ),
        "assessmentType": GATE,
        "assessmentDate": day,
        "status": "Complete",
        "findings": findings,
    }
