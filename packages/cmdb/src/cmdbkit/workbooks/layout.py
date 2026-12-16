"""A type's records as a sheet, and the sheet of lookup Names."""

import re
from typing import Any

from cmdbkit.model import Model
from cmdbkit.records.files import Record
from cmdbkit.tables.plan import kind_of, targets_of
from cmdbkit.workbooks.xlsx import HEADER, NOTE, Sheet, Value, column_letter

LIMIT = 31
NOT_IN_A_NAME = re.compile(r"[:\\/?*\[\]]")
NOTE_COLUMN = "Note to CM"
SOURCE_COLUMN = "Source"
SOURCE_NOTE = (
    "The file this row came from, and its lines, such as plans/support-plan.md, lines 12, 14, "
    "or its sheet and row, such as Site Log.xlsx, Sites, row 12."
)
GRADE_COLUMN = "Grade"
GRADE_NOTE = (
    "How far the Source can be trusted: A a source of record, such as a contract; B an approved "
    "plan, register, or report; C a person's word; D a draft no person confirmed."
)
ATTEST_COLUMN, ATTESTED_BY_COLUMN = "Attest", "Attested by"
ATTEST_COLUMNS = (ATTEST_COLUMN, ATTESTED_BY_COLUMN)
ATTEST_NOTES = (
    "Write Attested where the row is true as it stands, or Rejected where the thing is gone.",
    "Who attests the row, by name.",
)
EVIDENCE_SHEET = "Evidence"
EVIDENCE_HEADS = ("Type", "Name", "Attribute", "Source", "Grade", "By", "Date")
LINES_COLUMN = "Lines"
CHECK_COLUMN = "Check"
EVIDENCE_COLUMNS = (LINES_COLUMN, CHECK_COLUMN)
EVIDENCE_NOTES = (
    "The lines the Source names, each with its number. The kit writes this column and reads "
    "nothing from it.",
    "The attributes whose values are not on those lines. Check each against its line. The kit "
    "writes this column and reads nothing from it.",
)
LOOKUPS = "_Lookups"
ORDER = "Fill Order"
LIST_ROWS = 2000
SEPARATOR = "; "


def sheet_name(type_name: str) -> str:
    """Return a type's sheet name: the characters Excel refuses made hyphens, cut to 31."""
    return NOT_IN_A_NAME.sub("-", type_name)[:LIMIT]


def type_of_sheet(name: str, types: list[str]) -> str | None:
    """Return the one type whose sheet has this name, or None."""
    found = [t for t in types if sheet_name(t) == name]
    return found[0] if len(found) == 1 else None


def described(definition: dict[str, Any], text: str) -> str:
    """Return an attribute's description, with `Required.` where the model marks it."""
    words = text.rstrip(".") + "." if text else ""
    return f"{words} Required.".strip() if definition.get("required") is True else words


def cell_of(value: Any) -> Value:
    """Return a record's value as a cell holds it."""
    if isinstance(value, list):
        return SEPARATOR.join(str(v) for v in value)
    return value if isinstance(value, str | int | float | bool) else None


def sheet_of(
    model: Model,
    type_name: str,
    records: list[Record],
    ranges: dict[str, str],
    sources: dict[str, str] | None = None,
    evidence: dict[str, tuple[str, str]] | None = None,
    grades: dict[str, str] | None = None,
    attest: bool = False,
) -> Sheet:
    """Return a type's sheet: names, descriptions, a row per record with its Source, and lists.

    With evidence, each record's cited lines and the attributes not on them follow its Source,
    and the records with such an attribute come first.
    """
    attributes = model.attributes[type_name]
    extra = list(EVIDENCE_COLUMNS) if evidence is not None else []
    attesting = list(ATTEST_COLUMNS) if attest else []
    names = ["Name", *attributes, SOURCE_COLUMN, GRADE_COLUMN, *extra, *attesting, NOTE_COLUMN]
    notes: list[Value] = [
        described({"required": True}, "The record's name"),
        *(described(d, str(d.get("description") or "")) for d in attributes.values()),
        SOURCE_NOTE,
        GRADE_NOTE,
        *(EVIDENCE_NOTES if evidence is not None else ()),
        *(ATTEST_NOTES if attest else ()),
        "Anything you want the CM Lead to look at in this row.",
    ]
    rows: list[list[Value]] = [list(names), notes]
    found = evidence or {}
    ordered = (
        [r for r in records if found.get(str(r.get("Name")), ("", ""))[1]]
        + [r for r in records if not found.get(str(r.get("Name")), ("", ""))[1]]
        if evidence is not None
        else records
    )
    for record in ordered:
        name = str(record.get("Name"))
        lines, check = found.get(name, ("", ""))
        rows.append(
            [cell_of(record.get(n)) for n in ["Name", *attributes]]
            + [(sources or {}).get(name), (grades or {}).get(name) or None]
            + ([lines or None, check or None] if evidence is not None else [])
            + [None] * len(attesting)
            + [None]
        )
    lists = tuple(
        (column, 3, LIST_ROWS, ranges[targets_of(definition)[0]])
        for column, (attribute, definition) in enumerate(attributes.items(), start=2)
        if kind_of(definition) == "reference"
        and len(targets_of(definition)) == 1
        and targets_of(definition)[0] in ranges
    )
    widths = (
        32.0,
        *(20.0 for _ in attributes),
        32.0,
        8.0,
        *(60.0, 24.0)[: len(extra)],
        *(12.0, 20.0)[: len(attesting)],
        32.0,
    )
    kinds = [kind_of(d) for d in attributes.values()]
    texts = tuple(
        column
        for column, kind in enumerate(
            ["text", *kinds, "text", "text", *(["text"] * (len(extra) + len(attesting))), "text"],
            start=1,
        )
        if kind not in ("number", "flag", "date")
    )
    return Sheet(
        sheet_name(type_name),
        rows,
        frozen_rows=2,
        frozen_columns=1,
        lists=lists,
        widths=widths,
        styles=(HEADER, NOTE),
        texts=texts,
    )


def lookup_sheet(
    records: dict[str, list[Record]], lookups: list[str]
) -> tuple[Sheet, dict[str, str]]:
    """Return the hidden sheet of lookup Names, a column each, and each lookup's range."""
    kept = [t for t in lookups if records.get(t)]
    columns = [[t, *(str(r.get("Name")) for r in records[t])] for t in kept]
    height = max((len(c) for c in columns), default=0)
    rows: list[list[Value]] = [
        [c[i] if i < len(c) else None for c in columns] for i in range(height)
    ]
    ranges = {
        t: f"'{LOOKUPS}'!${column_letter(i)}$2:${column_letter(i)}${len(c)}"
        for i, (t, c) in enumerate(zip(kept, columns, strict=True), start=1)
    }
    return Sheet(LOOKUPS, rows, hidden=True), ranges


def named_by(model: Model, type_name: str) -> list[str]:
    """Return the other types a type's records name, in the order its attributes name them."""
    found = [
        target
        for definition in model.attributes[type_name].values()
        if kind_of(definition) in ("reference", "references")
        for target in targets_of(definition)
        if target != type_name
    ]
    return list(dict.fromkeys(found))


def together(model: Model, types: list[str]) -> list[list[str]]:
    """Return the types in groups that name each other, each group in the model's order."""
    reach = {t: {n for n in named_by(model, t) if n in types} for t in types}
    changed = True
    while changed:
        changed = False
        for t in types:
            more = set().union(*(reach[n] for n in reach[t])) - reach[t]
            if more:
                reach[t] |= more
                changed = True
    groups: list[list[str]] = []
    for t in types:
        if not any(t in g for g in groups):
            groups.append([u for u in types if u == t or (u in reach[t] and t in reach[u])])
    return groups


def fill_order(model: Model, types: list[str]) -> list[str]:
    """Return the types in the order to fill them: each after the types its records name.

    Types that name each other come together, in the model's order, before the types that name
    them.
    """
    groups = together(model, [t for t in model.types() if t in types])
    placed: list[str] = []
    while groups:
        ready = next(
            g
            for g in groups
            if all(n in placed or n in g for t in g for n in named_by(model, t) if n in types)
        )
        placed += ready
        groups.remove(ready)
    return placed


def joined(names: list[str]) -> str | None:
    """Return names as one cell, or None for none."""
    return SEPARATOR.join(names) or None


def order_sheet(model: Model, types: list[str], lists: frozenset[str] = frozenset()) -> Sheet:
    """Return the first sheet: each sheet in fill order, the sheets it names, and other types."""
    ordered = fill_order(model, types)
    groups = together(model, ordered)
    rows: list[list[Value]] = [
        [
            "Step",
            "Sheet",
            "Fill after these sheets",
            "Names these other types",
            "Fill together with",
        ]
    ]
    for step, type_name in enumerate(ordered, start=1):
        names = named_by(model, type_name)
        group = next(g for g in groups if type_name in g)
        inside = [sheet_name(t) for t in names if t in ordered and t not in group]
        outside = [t for t in names if t not in ordered and t not in lists]
        others = [sheet_name(t) for t in group if t != type_name]
        rows.append([step, sheet_name(type_name), joined(inside), joined(outside), joined(others)])
    widths = (8.0, 32.0, 40.0, 40.0, 32.0)
    return Sheet(ORDER, rows, frozen_rows=1, widths=widths, styles=(HEADER,))


def sheet_ranges(types: list[str]) -> dict[str, str]:
    """Return the range of each sheet's Names, for the columns that name its type."""
    return {t: f"'{sheet_name(t)}'!$A$3:$A${LIST_ROWS}" for t in types}


def evidence_sheet(rows: list[list[Value]]) -> Sheet:
    """Return the Evidence sheet: a row for each value with a source of its own."""
    note: list[Value] = [
        "The record's type, as its sheet is named.",
        "The record's Name.",
        "The attribute whose value this row is for.",
        "Where this value came from, where it differs from the record's Source.",
        GRADE_NOTE,
        "Who gave or confirmed the value.",
        "The day they did.",
    ]
    return Sheet(
        EVIDENCE_SHEET,
        [list(EVIDENCE_HEADS), note, *rows],
        frozen_rows=2,
        widths=(24.0, 32.0, 20.0, 40.0, 8.0, 20.0, 12.0),
        styles=(HEADER, NOTE),
        texts=tuple(range(1, len(EVIDENCE_HEADS) + 1)),
    )
