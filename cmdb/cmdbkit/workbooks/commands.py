"""The `cmdb workbooks` commands: teams, write, and read."""

import difflib
import sys
import zipfile
from datetime import date
from pathlib import Path
from typing import Any
from xml.etree.ElementTree import ParseError

from kitcore.messages import message_of

from cmdbkit import attest, model, settings
from cmdbkit.records import check, files, move, numbers
from cmdbkit.report import FOUND, OK, show
from cmdbkit.sources import cited, text
from cmdbkit.tables.plan import kind_of, targets_of
from cmdbkit.workbooks import familiar, intake, layout, places, provenance, questions, teams, xlsx

ALIAS = "Alias"
ANSWER_GRADE = "C"


def show_teams(found: settings.Settings, as_json: bool) -> int:
    """Print each team with the types it keeps."""
    found_teams = teams.load(model.load(found.model_folder))
    result = {team: found_teams.types_of(team) for team in found_teams.teams()}
    lines = []
    for team, types in result.items():
        lines.append(f"{team}: {len(types)} types")
        lines += [f"  {t}" for t in types]
    show(as_json, result, lines)
    return OK


def entries_of(source: Path | None, base: Path, type_name: str) -> dict[str, provenance.Entry]:
    """Return each record's entry from the folder the workbook is written from, else the data."""
    held = provenance.entries(source, type_name) if source else {}
    found = provenance.entries(base, type_name)
    for name, entry in held.items():
        kept = found.get(name)
        if kept is not None:
            entry.values = {**kept.values, **entry.values}
        found[name] = entry
    return found


def sources_of(source: Path | None, base: Path, type_name: str) -> dict[str, str]:
    """Return each record's Source from the folder the workbook is written from, else the data."""
    return {n: e.source for n, e in entries_of(source, base, type_name).items()}


def evidence_rows(type_name: str, held: dict[str, provenance.Entry]) -> list[list[xlsx.Value]]:
    """Return the Evidence sheet's rows for a type: each value with a source of its own."""
    return [
        [type_name, name, attribute, *(given.get(k) for k in provenance.VALUE_KEYS)]
        for name in sorted(held, key=str.casefold)
        for attribute, given in sorted(held[name].values.items())
    ]


def plural(count: int, word: str) -> str:
    """Return a count with its word, the word with an s unless the count is one."""
    return f"{count} {word}{'' if count == 1 else 's'}"


def lookups_of(found_model: model.Model, found_teams: teams.Teams, types: list[str]) -> list[str]:
    """Return the lookup types the sheets of these types name in a reference column."""
    named = [
        targets_of(d)[0]
        for t in types
        for d in found_model.attributes[t].values()
        if kind_of(d) == "reference"
        and len(targets_of(d)) == 1
        and found_teams.is_lookup(targets_of(d)[0])
    ]
    return list(dict.fromkeys(named))


def named_types(found_model: model.Model, names: list[str]) -> list[str]:
    """Return the types named, refusing a name the model lacks with the closest it has."""
    types = found_model.types()
    for name in names:
        if name not in types:
            closest = difflib.get_close_matches(name, types, n=3)
            hint = f"; the closest are {', '.join(closest)}" if closest else ""
            raise settings.Refused(f"No type {name}{hint}")
    return list(dict.fromkeys(names))


def book_sheets(
    found_model: model.Model,
    types: list[str],
    records: dict[str, list[files.Record]],
    source: Path | None,
    base: Path,
    named: bool,
    attesting: bool = False,
    added: dict[str, dict[str, str]] | None = None,
) -> list[xlsx.Sheet]:
    """Return a workbook's sheets for the types, with the added Sources of records no file has."""
    found_teams = teams.load(found_model)
    lookup, ranges = layout.lookup_sheet(records, lookups_of(found_model, found_teams, types))
    if named:
        ranges = {**ranges, **layout.sheet_ranges(types)}
    texts = (
        cited.Texts.of(source.parent / text.FOLDER)
        if source is not None and (source.parent / text.FOLDER).is_dir()
        else None
    )
    sheets = []
    evidence_found: list[list[xlsx.Value]] = []
    for t in types:
        held = entries_of(source, base, t)
        sources = {**{n: e.source for n, e in held.items()}, **(added or {}).get(t, {})}
        grades = {n: e.grade for n, e in held.items() if e.grade}
        evidence = cited.evidence_of(texts, records[t], sources) if texts else None
        sheets.append(
            layout.sheet_of(
                found_model, t, records[t], ranges, sources, evidence, grades, attesting
            )
        )
        evidence_found += evidence_rows(t, held)
    codex_asked = (
        questions.held(source.parent) if source is not None and source.parent.is_dir() else []
    )
    asked = questions.asked(
        found_model,
        {t: records[t] for t in types},
        {t: entries_of(source, base, t) for t in types},
        codex_asked,
    )
    sheets.append(questions.sheet_of(asked))
    sheets.append(layout.evidence_sheet(evidence_found))
    if named:
        sheets.insert(0, layout.order_sheet(found_model, types, found_teams.lookups))
    return [*sheets, lookup] if lookup.rows else sheets


def write_workbook(
    found: settings.Settings,
    team: str | None,
    out: Path,
    source: Path | None,
    as_json: bool,
    named: list[str] | None = None,
    attesting: bool = False,
) -> int:
    """Write a team's workbook, or one of the types named in the order to fill them."""
    if out.exists():
        raise settings.Refused(f"{out} exists; name a new file")
    found_model = model.load(found.model_folder)
    if named:
        types = layout.fill_order(found_model, named_types(found_model, named))
    else:
        types = teams.load(found_model).types_of(str(team))
        if not types:
            raise settings.Refused(f"{team} keeps no type; run cmdb workbooks teams")
    base = found.data_folder
    records = (
        files.read_over(found_model, source, base) if source else files.read(found_model, base)
    ).records
    xlsx.write(out, book_sheets(found_model, types, records, source, base, bool(named), attesting))
    count = sum(len(records[t]) for t in types)
    show(
        as_json,
        {"file": str(out), "sheets": len(types), "records": count},
        [f"Wrote {out}: {plural(len(types), 'sheet')} of types, {count} records"],
    )
    return OK


def sheets_of(path: Path) -> list[xlsx.Sheet]:
    """Return a workbook's sheets, refusing a file that is not one."""
    try:
        return xlsx.read(path)
    except (zipfile.BadZipFile, KeyError, ParseError, ValueError, OSError) as error:
        raise settings.Refused(
            f"{path}: not a workbook the kit can read ({message_of(error)})"
        ) from error


def mark_line(mark: intake.Mark) -> str:
    """Return a mark as a line for the CM Lead."""
    if mark.attribute == layout.NOTE_COLUMN:
        return f"{mark.type} {mark.name}: note: {mark.returned}"
    if mark.attribute == "identity":
        return (
            f"{mark.type} {mark.name}: the same as {mark.returned}. "
            "Give the row the Name of the one it is"
        )
    return (
        f"{mark.type} {mark.name}: {mark.attribute}: recorded {mark.recorded!r}, "
        f"returned {mark.returned!r}"
    )


def unsourced_lines(where: dict[str, places.Place]) -> list[str]:
    """Return a line for each sheet with rows that state no Source, with their count."""
    lines = []
    for type_name, place in where.items():
        count = sum(
            1
            for r in place.returned.records
            if r.get("Name") and r["Name"] not in place.returned.sources
        )
        if count:
            lines.append(f"{type_name}: {count} row{'s' if count > 1 else ''} with no Source")
    return lines


def today() -> str:
    """Return today's date, the day a number issued now is issued."""
    return date.today().isoformat()


def held_grades(folder: Path, type_name: str) -> intake.GradeOf:
    """Return how to find a recorded value's grade: its own, else its record's."""
    held = {intake.natural(n): e for n, e in provenance.entries(folder, type_name).items()}

    def grade(name: str, attribute: str) -> str:
        entry = held.get(intake.natural(name))
        if entry is None:
            return ""
        return entry.values.get(attribute, {}).get("grade") or entry.grade

    return grade


def given_grades(read_sheets: list[xlsx.Sheet]) -> dict[tuple[str, str, str], str]:
    """Return the grade each Evidence row gives its value, by type, Name, and attribute."""
    sheet = next((s for s in read_sheets if s.name == layout.EVIDENCE_SHEET), None)
    found = {}
    for row in sheet.rows[2:] if sheet else []:
        cells = [intake.text_of(c) if c is not None else "" for c in row[:5]]
        cells += [""] * (5 - len(cells))
        if cells[0] and cells[1] and cells[2] and cells[4]:
            found[(cells[0], intake.natural(cells[1]), cells[2])] = cells[4].upper()
    return found


def row_grades(
    type_name: str, returned: intake.Returned, evidence: dict[tuple[str, str, str], str]
) -> intake.GradeOf:
    """Return how to find an incoming value's grade: its Evidence row's, else its row's."""

    def grade(name: str, attribute: str) -> str:
        given = evidence.get((type_name, intake.natural(name), attribute))
        return given or returned.grades.get(name, "")

    return grade


def settled_line(settled: intake.Settled, incoming: str) -> str:
    """Return a value precedence settled as a line for the CM Lead."""
    if intake.ranked(settled.returned_grade) < intake.ranked(settled.recorded_grade):  # type: ignore[operator]
        return (
            f"{settled.type} {settled.name}: {settled.attribute}: replaced "
            f"{settled.recorded!r} (grade {settled.recorded_grade}) with {settled.returned!r} "
            f"(grade {settled.returned_grade}) from {incoming}"
        )
    return (
        f"{settled.type} {settled.name}: {settled.attribute}: kept {settled.recorded!r} "
        f"(grade {settled.recorded_grade}); left out {settled.returned!r} "
        f"(grade {settled.returned_grade}) from {incoming}"
    )


def grade_faults(where: dict[str, places.Place]) -> list[str]:
    """Return a fault for each Grade a sheet gives that is not A, B, C, or D."""
    return [
        f"{place.sheet} sheet, row {place.returned.rows.get(intake.natural(name), '?')}, "
        f"Grade: {grade} is not A, B, C, or D"
        for place in where.values()
        for name, grade in place.returned.grades.items()
        if grade not in provenance.GRADES
    ]


def graded_entries(
    found_model: model.Model,
    folder: Path,
    where: dict[str, places.Place],
    given: list[list[xlsx.Value]],
    after: files.Found,
    replaced: list[intake.Settled] | None = None,
    own: list[tuple[str, str, str, dict[str, str]]] | None = None,
) -> tuple[dict[str, dict[str, provenance.Entry]], list[str]]:
    """Return each type's entries with the workbook's Sources, Grades, and Evidence rows, the
    types whose entries changed alone, and a fault for each Evidence row that is amiss.

    A person's grade in the workbook replaces the one held, higher or lower.
    """
    kept: dict[str, dict[str, provenance.Entry]] = {}

    def entries_for(type_name: str) -> dict[str, provenance.Entry]:
        if type_name not in kept:
            kept[type_name] = provenance.entries(folder, type_name)
        return kept[type_name]

    def kept_as(type_name: str, name: str) -> str:
        records = after.records.get(type_name, [])
        recorded = {intake.natural(r.get("Name")): str(r.get("Name")) for r in records}
        return recorded.get(intake.natural(name), name)

    for type_name, place in where.items():
        if not place.returned.sources and not place.returned.grades:
            continue
        held = entries_for(type_name)
        for name, source in place.returned.sources.items():
            held.setdefault(kept_as(type_name, name), provenance.Entry()).source = source
        for name, grade in place.returned.grades.items():
            held.setdefault(kept_as(type_name, name), provenance.Entry()).grade = grade
    for type_name, name, attribute, value in own or []:
        held = entries_for(type_name)
        known = {intake.natural(n): n for n in held}
        entry = held.setdefault(known.get(intake.natural(name), name), provenance.Entry())
        entry.values[attribute] = value
    for settled in replaced or []:
        held = entries_for(settled.type)
        known = {intake.natural(n): n for n in held}
        name = known.get(intake.natural(settled.name), kept_as(settled.type, settled.name))
        entry = held.setdefault(name, provenance.Entry())
        source = where[settled.type].returned.sources.get(settled.name, "")
        entry.values[settled.attribute] = {
            k: v for k, v in (("source", source), ("grade", settled.returned_grade)) if v
        }
    faults = []
    types = found_model.types()
    for number, row in enumerate(given, start=3):
        cells = [intake.text_of(c) if c is not None else "" for c in row[:7]]
        cells += [""] * (7 - len(cells))
        type_name, name, attribute, source, grade, by, day = cells
        if not any(cells):
            continue
        where_row = f"{layout.EVIDENCE_SHEET} sheet, row {number}"
        if type_name not in types:
            faults.append(f"{where_row}: no type {type_name}")
            continue
        names = {intake.natural(r.get("Name")): r for r in after.records.get(type_name, [])}
        if intake.natural(name) not in names:
            faults.append(f"{where_row}: no {type_name} {name}")
            continue
        if attribute not in found_model.attributes[type_name]:
            faults.append(f"{where_row}: {type_name} has no attribute {attribute}")
            continue
        if grade.upper() not in ("", *provenance.GRADES):
            faults.append(f"{where_row}, Grade: {grade} is not A, B, C, or D")
            continue
        record_name = str(names[intake.natural(name)]["Name"])
        value = {
            k: v
            for k, v in zip(provenance.VALUE_KEYS, (source, grade.upper(), by, day), strict=True)
            if v
        }
        entry = entries_for(type_name).setdefault(record_name, provenance.Entry())
        entry.values[attribute] = value
    changed = {
        t: e
        for t, e in kept.items()
        if {n: x.written() for n, x in e.items()}
        != {n: x.written() for n, x in provenance.entries(folder, t).items()}
    }
    return changed, faults


def take_answers(
    found_model: model.Model,
    folder: Path,
    current: files.Found,
    taken: dict[str, intake.Merged],
    answered: list[questions.Answer],
) -> tuple[
    list[str],
    list[tuple[str, str, str, dict[str, str]]],
    list[tuple[str, str, str, dict[str, str]]],
]:
    """Take each answered question into the records at grade C, and close each answered none.

    Return a fault for each row naming what is not there, the answered values' own sources,
    and the closed questions' own sources, which read not known.
    """
    faults: list[str] = []
    values: list[tuple[str, str, str, dict[str, str]]] = []
    closed: list[tuple[str, str, str, dict[str, str]]] = []
    types = found_model.types()
    for answer in answered:
        where_row = f"{questions.SHEET} sheet, row {answer.row}"
        if answer.type not in types:
            faults.append(f"{where_row}: no type {answer.type}")
            continue
        base = taken[answer.type].records if answer.type in taken else current.records[answer.type]
        names = {intake.natural(r.get("Name")): str(r.get("Name")) for r in base}
        if intake.natural(answer.name) not in names:
            faults.append(f"{where_row}: no {answer.type} {answer.name}")
            continue
        definition = found_model.attributes[answer.type].get(answer.attribute)
        if definition is None:
            faults.append(f"{where_row}: {answer.type} has no attribute {answer.attribute}")
            continue
        name = names[intake.natural(answer.name)]
        given = {k: v for k, v in (("by", answer.by), ("date", answer.date)) if v}
        if answer.closes():
            closed.append(
                (answer.type, name, answer.attribute, {"source": questions.NOT_KNOWN, **given})
            )
            continue
        merged = intake.merged(
            found_model,
            answer.type,
            base,
            intake.Returned(
                records=[
                    {
                        "Name": name,
                        answer.attribute: intake.value_of(kind_of(definition), answer.answer),
                    }
                ]
            ),
            stated=True,
            held_grade=held_grades(folder, answer.type),
            given_grade=lambda *_: ANSWER_GRADE,
        )
        before = taken.get(answer.type)
        if before is not None:
            merged.filled += before.filled
            merged.added += before.added
            merged.marks[:0] = before.marks
            merged.replaced[:0] = before.replaced
            merged.left[:0] = before.left
        taken[answer.type] = merged
        source = answer.source or "the team's answer"
        values.append(
            (
                answer.type,
                name,
                answer.attribute,
                {"source": source, "grade": ANSWER_GRADE, **given},
            )
        )
    return faults, values, closed


def attestations(
    found_model: model.Model,
    current: files.Found,
    taken: dict[str, intake.Merged],
    where: dict[str, places.Place],
    path: Path,
) -> tuple[list[str], list[str]]:
    """Add a Record Edit for each row marked Attested or Rejected, and the two actions to their
    list where it lacks them. Return a fault for each other mark, and the lines to print."""
    faults: list[str] = []
    lines: list[str] = []
    edits: list[files.Record] = []
    rejected: list[str] = []
    at = attest.now()
    for type_name, place in where.items():
        for name, (mark, by) in place.returned.attests.items():
            action = next((a for a in attest.ACTIONS if a.casefold() == mark.casefold()), None)
            if action is None:
                row = place.returned.rows.get(intake.natural(name), "?")
                faults.append(
                    f"{place.sheet} sheet, row {row}, Attest: {mark} is not Attested or Rejected"
                )
                continue
            why = f"{action} in the workbook {path.name}"
            edits.append(attest.edit_of(type_name, name, action, by or "the team", at, why))
            if action == attest.REJECTED:
                rejected.append(f"{type_name} {name}")
    if not edits:
        return faults, lines
    held = current.records.get(attest.ACTIONS_LIST, [])
    have = {intake.natural(a.get("Name")) for a in held}
    more = [
        {"Name": a, "description": d}
        for a, d in attest.ACTIONS.items()
        if intake.natural(a) not in have
    ]
    if more:
        taken[attest.ACTIONS_LIST] = intake.Merged([*held, *more], added=len(more))
    kept = taken.get(attest.RECORD_EDIT) or intake.Merged(
        current.records.get(attest.RECORD_EDIT, [])
    )
    kept.records = [*kept.records, *edits]
    kept.added += len(edits)
    taken[attest.RECORD_EDIT] = kept
    lines.append(
        f"Attested {plural(len(edits) - len(rejected), 'record')}, rejected {len(rejected)}"
    )
    lines += [f"Rejected: {r}; retire it through a working set where it is gone" for r in rejected]
    return faults, lines


def read_workbook(
    found: settings.Settings, path: Path, into: Path | None, dry_run: bool, as_json: bool
) -> int:
    """Take a returned workbook's filled blanks and new rows in, and list its marks."""
    folder = into or found.data_folder
    found_model = model.load(found.model_folder)
    types = found_model.types()
    if into is not None:
        into.mkdir(parents=True, exist_ok=True)
        current = files.read_over(found_model, into, found.data_folder)
    else:
        current = files.read(found_model, folder)
    taken: dict[str, intake.Merged] = {}
    evidence_given: list[list[xlsx.Value]] = []
    answered: list[questions.Answer] = []
    left_open = 0
    where: dict[str, places.Place] = {}
    earlier_lines: list[str] = []
    from_earlier: set[str] = set()
    not_placed: list[str] = []
    earlier_model = None if found.familiar_folder is None else model.load(found.familiar_folder)
    read_sheets = sheets_of(path)
    evidence_grades = given_grades(read_sheets)
    for sheet in read_sheets:
        if (sheet.hidden and sheet.name == layout.LOOKUPS) or sheet.name == layout.ORDER:
            continue
        if sheet.name == questions.SHEET:
            answered, left_open = questions.answers_of(sheet.rows)
            continue
        if sheet.name == layout.EVIDENCE_SHEET:
            evidence_given = sheet.rows[2:]
            continue
        type_name = layout.type_of_sheet(sheet.name, types)
        earlier = earlier_model and layout.type_of_sheet(sheet.name, earlier_model.types())
        heads = [intake.text_of(c) for c in (sheet.rows[0] if sheet.rows else []) if c is not None]
        if (
            earlier_model is not None
            and earlier
            and familiar.is_earlier(found_model, earlier_model, type_name, earlier, heads)
        ):
            moved = familiar.taken(
                found_model,
                earlier_model,
                move.read_map(found.model_folder),
                move.seeded_of(found_model, move.lists_of(found_model, folder)),
                earlier,
                sheet.rows,
                found.name,
                {t: m.records for t, m in taken.items()}
                | {t: r for t, r in current.records.items() if t not in taken},
            )
            not_placed += [f"{sheet.name} sheet: {line}" for line in moved.not_placed]
            for moved_type, returned in moved.returned.items():
                base = (
                    taken[moved_type].records
                    if moved_type in taken
                    else current.records[moved_type]
                )
                before = taken.get(moved_type)
                merged = intake.merged(
                    found_model,
                    moved_type,
                    base,
                    returned,
                    stated=True,
                    adding_only=moved_type in moved.adding_only,
                )
                added, filled = merged.added, merged.filled
                if before is not None:
                    merged.added += before.added
                    merged.filled += before.filled
                    merged.marks[:0] = before.marks
                taken[moved_type] = merged
                from_earlier.add(moved_type)
                where[moved_type] = places.Place(sheet.name, returned)
                if added or filled:
                    earlier_lines.append(
                        f"{sheet.name} sheet -> {moved_type}: added {added}, "
                        f"filled {filled} blank{'' if filled == 1 else 's'}"
                    )
            if not any(line.startswith(f"{sheet.name} sheet -> ") for line in earlier_lines):
                earlier_lines.append(f"{sheet.name} sheet: nothing new")
            continue
        if type_name is None:
            hint = (
                ""
                if earlier_model is not None
                else "; an earlier model's sheet needs model.familiar"
            )
            raise settings.Refused(f"{path}, sheet {sheet.name}: no type has this sheet{hint}")
        returned = intake.rows_of(found_model, type_name, sheet.rows)
        if returned.unknown:
            raise settings.Refused(
                f"{path}, sheet {sheet.name}: columns the type lacks: {', '.join(returned.unknown)}"
            )
        base = taken[type_name].records if type_name in taken else current.records[type_name]
        taken[type_name] = intake.merged(
            found_model,
            type_name,
            base,
            returned,
            held_grade=held_grades(folder, type_name),
            given_grade=row_grades(type_name, returned, evidence_grades),
        )
        from_earlier.discard(type_name)
        where[type_name] = places.Place(sheet.name, returned)
    answer_faults, answer_values, closed = take_answers(
        found_model, folder, current, taken, answered
    )
    attest_faults, attested_lines = attestations(found_model, current, taken, where, path)
    answer_faults += attest_faults
    issued = numbers.issue(
        files.Found({**current.records, **{t: m.records for t, m in taken.items()}}), today()
    )
    if issued:
        aliases = taken.get(ALIAS) or intake.Merged(current.records.get(ALIAS, []))
        aliases.records = [*aliases.records, *issued]
        aliases.added += len(issued)
        taken[ALIAS] = aliases
    after = files.Found({**current.records, **{t: m.records for t, m in taken.items()}})
    faults = (
        answer_faults
        + not_placed
        + places.repeats(where)
        + [places.placed(found_model, f, where) for f in check.findings(found_model, after)]
    )
    trial = into is not None and not (into / files.MANIFEST).is_file()
    if faults and trial:
        show(False, None, faults)
    elif faults:
        show(False, None, faults)
        sys.stdout.flush()
        raise settings.Refused(
            f"{len(faults)} fault{'s' if len(faults) > 1 else ''}. No file written"
        )
    changed = {t: m for t, m in taken.items() if m.filled or m.added or m.replaced}
    replaced = [s for m in taken.values() for s in m.replaced]
    graded, evidence_faults = graded_entries(
        found_model,
        folder,
        where,
        evidence_given,
        after,
        replaced,
        [*answer_values, *closed],
    )
    faults_more = grade_faults(where) + evidence_faults
    if faults_more:
        show(False, None, faults_more)
        sys.stdout.flush()
        raise settings.Refused(
            f"{len(faults_more)} fault{'s' if len(faults_more) > 1 else ''}. No file written"
        )
    marks = [mark for m in taken.values() for mark in m.marks]
    if not dry_run:
        for type_name, merged in changed.items():
            files.write(folder, type_name, merged.records)
        for type_name, kept in graded.items():
            provenance.write_entries(folder, type_name, kept)
    lines = earlier_lines + [
        f"{t}: added {m.added}, filled {m.filled} blank{'' if m.filled == 1 else 's'}"
        + (f", replaced {plural(len(m.replaced), 'value')}" if m.replaced else "")
        for t, m in changed.items()
        if t not in from_earlier
    ]
    lines += [
        f"{'Would issue' if dry_run else 'Issued'} {a['Name']} to {numbers.item_of(a)}"
        for a in issued
    ]
    lines += unsourced_lines(where)
    lines += [settled_line(s, "the workbook") for m in taken.values() for s in m.replaced]
    lines += [settled_line(s, "the workbook") for m in taken.values() for s in m.left]
    lines += [mark_line(mark) for mark in marks]
    lines += attested_lines
    if answered or left_open:
        lines.append(
            f"Questions: {len(answer_values)} answered, {len(closed)} closed, {left_open} left open"
        )
    lines.append(
        f"{'Would write' if dry_run else 'Wrote'} {len(changed)} data files in {folder}"
        + (f"; {plural(len(marks), 'mark')} for the CM Lead" if marks else "")
    )
    result: dict[str, Any] = {
        "folder": str(folder),
        "dry_run": dry_run,
        "changed": {t: {"filled": m.filled, "added": m.added} for t, m in changed.items()},
        "marks": [mark.__dict__ for mark in marks],
    }
    show(as_json, result, lines)
    if marks:
        print(f"{plural(len(marks), 'mark')} to decide", file=sys.stderr)
    return FOUND if marks or faults else OK
