"""The `cm cmdb trial` commands that read the source files: text, tables, rows, and check."""

import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any
from xml.etree.ElementTree import ParseError

from kitcore.messages import message_of

from cmdbkit import model, settings
from cmdbkit.records import files
from cmdbkit.report import FOUND, OK, show
from cmdbkit.sources import alike, cited, exports, maps, prompts, rows, tables, text
from cmdbkit.tables.plan import identity_of, targets_of, typed_of
from cmdbkit.workbooks import provenance, questions, teams
from cmdbkit.workbooks.commands import held_grades, named_types, plural, settled_line
from cmdbkit.workbooks.intake import Returned, merged, natural

TRIAL = "trial"
PART_LINES = 250
DRAFT_GRADE = "D"
LEAST_PART = 50
SOURCES = "files"
DATA = "data"


def trial_of(found: settings.Settings) -> Path:
    """Return the workspace's trial folder."""
    return found.folder / TRIAL


def shown(path: Path, found: settings.Settings) -> str:
    """Return a path as the CM Lead types it: from cm-kit's workspace, with backslashes.

    The module's folder is in the workspace, so a trial path starts with the folder cmdb.
    """
    try:
        return str(path.relative_to(found.folder.parent)).replace("/", "\\")
    except ValueError:
        return str(path)


def write_text(found: settings.Settings, as_json: bool) -> int:
    """Write each source file in the trial as numbered text; list each file not read."""
    trial = trial_of(found)
    source = trial / SOURCES
    if not source.is_dir():
        raise settings.Refused(f"No folder {shown(source, found)}; copy the source files there")
    out = trial / text.FOLDER
    written, unread = [], []
    for path in sorted(p for p in source.rglob("*") if p.is_file()):
        relative = path.relative_to(source)
        try:
            lines = text.lines_of(path)
        except exports.NotATable as error:
            unread.append(f"{relative.as_posix()}: not read; {error}")
            continue
        except (zipfile.BadZipFile, KeyError, ParseError, ValueError, OSError) as error:
            unread.append(f"{relative.as_posix()}: not read ({message_of(error)})")
            continue
        if lines is None:
            unread.append(f"{relative.as_posix()}: not read; {text.why_not(path)}")
            continue
        target = out / text.text_name(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text.numbered(lines), encoding="utf-8", newline="\n")
        written.append(relative.as_posix())
    lines_out = [*unread, f"Wrote {plural(len(written), 'file')} in {shown(out, found)}"]
    show(as_json, {"folder": str(out), "written": written, "not_read": unread}, lines_out)
    return OK


def text_folder(found: settings.Settings) -> Path:
    """Return the trial's text folder, refusing where there is none."""
    folder = trial_of(found) / text.FOLDER
    if not folder.is_dir():
        raise settings.Refused(f"No folder {shown(folder, found)}; run cm cmdb trial text")
    return folder


def write_tables(
    found: settings.Settings, team: str | None, names: list[str] | None, as_json: bool
) -> int:
    """Write the tables workbook: each layout of table, and the map the kit proposes."""
    path = trial_of(found) / maps.FILE
    if path.exists():
        raise settings.Refused(
            f"{shown(path, found)} exists; your map is in it. Rename it to write it again"
        )
    folder = text_folder(found)
    found_model = model.load(found.model_folder)
    if names:
        types = named_types(found_model, names)
    else:
        types = teams.load(found_model).types_of(str(team))
        if not types:
            raise settings.Refused(f"{team} keeps no type; run cm cmdb workbooks teams")
    found_tables = tables.read(folder)
    layouts = tables.layouts_of(found_tables)
    proposed = maps.write(path, found_model, layouts, types)
    mapped = len({r.layout for r in proposed})
    lines = [
        f"Found {plural(len(found_tables), 'table')} of {plural(len(layouts), 'layout')} "
        f"in {shown(folder, found)}",
        f"Wrote {shown(path, found)}: a map for {plural(mapped, 'layout')}",
    ]
    result = {
        "file": str(path),
        "tables": len(found_tables),
        "layouts": len(layouts),
        "mapped": mapped,
    }
    show(as_json, result, lines)
    return OK


def joined(held: str | None, new: str) -> str:
    """Return a record's Source with the new lines, keeping what it held."""
    if not held or held == new:
        return new
    parts = [p.strip() for p in held.split(";")]
    return "; ".join([*parts, *(p for p in new.split("; ") if p not in parts)])


def layout_grades(made: rows.Made) -> Callable[[str, str], str]:
    """Return how to find the grade of a value the tables give: its record's layout grade."""

    def grade(name: str, _: str) -> str:
        return made.grades.get(natural(name), "")

    return grade


def make_rows(found: settings.Settings, as_json: bool) -> int:
    """Make the records the map gives into the trial's data, with each one's lines."""
    path = trial_of(found) / maps.FILE
    if not path.is_file():
        raise settings.Refused(f"No {shown(path, found)}; run cm cmdb trial tables")
    found_model = model.load(found.model_folder)
    try:
        listed, map_rows = maps.read(path)
    except (zipfile.BadZipFile, KeyError, ParseError, ValueError, OSError) as error:
        raise settings.Refused(
            f"{shown(path, found)}: not a workbook the kit can read ({message_of(error)})"
        ) from error
    if not map_rows:
        raise settings.Refused(f"{shown(path, found)}: the Map sheet has no row with a From")
    rows.checked(found_model, listed, map_rows)
    left = rows.unnamed_groups(map_rows)
    map_rows = [r for r in map_rows if r not in left]
    layouts = tables.layouts_of(tables.read(text_folder(found)))
    texts = cited.Texts.of(text_folder(found))
    grades = maps.grades_of(path)
    wrong = [f"{i} {g}" for i, g in grades.items() if g not in provenance.GRADES]
    if wrong:
        raise settings.Refused(
            f"{shown(path, found)}, Layouts sheet: grades not A, B, C, or D: {', '.join(wrong)}"
        )
    made = rows.made(found_model, layouts, listed, map_rows, texts, grades)
    data = trial_of(found) / DATA
    data.mkdir(parents=True, exist_ok=True)
    current = files.read(found_model, data).records
    lines: list[str] = []
    result: dict[str, Any] = {"folder": str(data), "types": {}}
    for type_name, from_tables in made.items():
        taken = merged(
            found_model,
            type_name,
            current.get(type_name, []),
            Returned(records=from_tables.records),
            stated=True,
            held_grade=held_grades(data, type_name),
            given_grade=layout_grades(from_tables),
        )
        held = provenance.held(data, type_name)
        kept_as = {
            str(r["Name"]): taken.names.get(str(r["Name"]), str(r["Name"]))
            for r in from_tables.records
        }
        sources = {
            kept_as[str(r["Name"])]: rows.refreshed(
                held.get(kept_as[str(r["Name"])]),
                rows.cite(from_tables.lines[natural(r["Name"])]),
                from_tables.read,
            )
            for r in from_tables.records
        }
        gone = rows.dropped(held, from_tables)
        files.write(data, type_name, taken.records)
        provenance.write(
            data,
            type_name,
            {**held, **sources},
            {
                kept_as[str(r["Name"])]: from_tables.grades.get(natural(r["Name"]), "")
                for r in from_tables.records
            },
        )
        lines.append(
            f"{type_name}: added {taken.added}, filled {taken.filled} "
            f"blank{'' if taken.filled == 1 else 's'}"
            + (
                f", {plural(from_tables.unnamed, 'row')} with no Name"
                if from_tables.unnamed
                else ""
            )
            + (f", {len(gone)} no longer in their files" if gone else "")
        )
        lines += [
            f"{type_name} {name}: no longer in {', '.join(rows.files_of(held[name]))}; "
            "left in cmdb\\trial\\data"
            for name in gone
        ]
        lines += from_tables.differ
        lines += [
            f"{m.type} {m.name}: {m.attribute}: cmdb\\trial\\data has {m.recorded!r}; "
            f"the tables give {m.returned!r}"
            for m in taken.marks
        ]
        lines += [settled_line(x, "the tables") for x in [*taken.replaced, *taken.left]]
        if taken.replaced:
            kept = provenance.entries(data, type_name)
            for x in taken.replaced:
                name = next((n for n in kept if natural(n) == natural(x.name)), x.name)
                cite = sources.get(kept_as.get(x.name, x.name), "")
                kept.setdefault(name, provenance.Entry()).values[x.attribute] = {
                    k: v for k, v in (("source", cite), ("grade", x.returned_grade)) if v
                }
            provenance.write_entries(data, type_name, kept)
        result["types"][type_name] = {
            "added": taken.added,
            "filled": taken.filled,
            "unnamed": from_tables.unnamed,
            "differ": from_tables.differ,
            "gone": gone,
            "marks": [m.__dict__ for m in taken.marks],
        }
    nameless = [f"{s} {t}" for s, t in dict.fromkeys((r.layout, r.type) for r in left)]
    if nameless:
        lines.append(f"No Name row, so no records: {', '.join(nameless)}")
    lines.append(f"Wrote {plural(len(made), 'data file')} in {shown(data, found)}")
    show(as_json, result, lines)
    return OK


def check_values(found: settings.Settings, as_json: bool) -> int:
    """List each drafted value not on its record's cited lines; exit 1 on any."""
    data = trial_of(found) / DATA
    if not data.is_dir():
        raise settings.Refused(f"No folder {shown(data, found)}; there is no draft to check")
    found_model = model.load(found.model_folder)
    texts = cited.Texts.of(trial_of(found) / text.FOLDER)
    records = files.read(found_model, data).records
    off: list[cited.Off] = []
    unsourced: list[str] = []
    wide: list[str] = []
    no_text: dict[str, int] = {}
    checked = 0
    for type_name, found_records in records.items():
        held = provenance.held(data, type_name)
        for record in found_records:
            name = str(record.get("Name", ""))
            source = held.get(name)
            if not source:
                unsourced.append(f"{type_name} {name}")
                continue
            lines = cited.cited(texts, source)
            for missing in lines.missing:
                no_text[missing] = no_text.get(missing, 0) + 1
            if not lines.lines:
                continue
            wide += [w for w in [cited.wide_line(type_name, name, lines)] if w]
            made = cited.from_name(record, identity_of(found_model.attributes[type_name]))
            if not cited.on_lines(name, lines):
                made = set()
            attributes = found_model.attributes[type_name]
            for attribute, value in cited.values_of(record):
                checked += 1
                named = value
                if isinstance(value, str):
                    named = typed_of(value, targets_of(attributes.get(attribute, {})))[1]
                if attribute not in made and not cited.on_lines(named, lines):
                    off.append(cited.Off(type_name, name, attribute, value, source))
    out = [f"{o.type} {o.name}: {o.attribute} {o.value!r} is not on {o.source}" for o in off]
    out += [f"{u}: no Source" for u in unsourced]
    out += wide
    out += [
        f"{file}: cited by {plural(count, 'record')}; cmdb\\trial\\text has no such file"
        for file, count in sorted(no_text.items())
    ]
    out.append(
        cited.last_line(
            plural(checked, "value"), len(off), plural(len(unsourced), "record"), len(wide)
        )
    )
    result = {
        "checked": checked,
        "off": [o.__dict__ for o in off],
        "unsourced": unsourced,
        "wide": wide,
        "no_text": no_text,
    }
    show(as_json, result, out)
    return FOUND if off or unsourced or no_text else OK


def types_of(found_model: model.Model, team: str | None, names: list[str] | None) -> list[str]:
    """Return the types named, or the team's, refusing a team that keeps none."""
    if names:
        return named_types(found_model, names)
    types = teams.load(found_model).types_of(str(team))
    if not types:
        raise settings.Refused(f"{team} keeps no type; run cm cmdb workbooks teams")
    return types


def source_lines(found: settings.Settings, file: str) -> tuple[str, list[str]]:
    """Return a source file's path under trial\\files and its text's lines, refusing where none."""
    relative = prompts.relative_of(file)
    folder = text_folder(found)
    path = folder / text.text_name(Path(relative))
    if not path.is_file():
        raise settings.Refused(
            f"No text of {relative} in {shown(folder, found)}; name a file under trial\\files "
            "as it is there, and run cm cmdb trial text"
        )
    return relative, text.unnumbered(path.read_text(encoding="utf-8"))


def write_prompt(
    found: settings.Settings,
    file: str,
    team: str | None,
    names: list[str] | None,
    as_json: bool,
    second: bool = False,
    size: int = PART_LINES,
    with_examples: bool = True,
) -> int:
    """Write the prompt for one document: its lines outside the mapped tables, and its types."""
    found_model = model.load(found.model_folder)
    types = types_of(found_model, team, names)
    relative, lines = source_lines(found, file)
    skipped: set[int] = set()
    workbook = trial_of(found) / maps.FILE
    if workbook.is_file():
        try:
            listed, map_rows = maps.read(workbook)
        except (zipfile.BadZipFile, KeyError, ParseError, ValueError, OSError) as error:
            raise settings.Refused(
                f"{shown(workbook, found)}: not a workbook the kit can read ({message_of(error)})"
            ) from error
        skipped = prompts.mapped_lines(tables.read(text_folder(found)), listed, map_rows).get(
            relative, set()
        )
    data = trial_of(found) / DATA
    records = (
        files.read_over(found_model, data, found.data_folder)
        if data.is_dir()
        else files.read(found_model, found.data_folder)
    ).records
    if size < LEAST_PART:
        raise settings.Refused(f"--lines {size}: a part needs at least {LEAST_PART} lines")
    body = prompts.document(lines, skipped)
    known = prompts.known(found_model, records, types)
    shown_examples = (
        prompts.examples(
            cited.Texts.of(text_folder(found)),
            files.read(found_model, found.data_folder).records,
            {t: provenance.held(found.data_folder, t) for t in types},
            types,
            relative,
        )
        if with_examples
        else []
    )
    second_part = prompts.SECOND if second else ""
    parts = prompts.parts_of(body, size) if len(body) > size else [([], body)]
    folder = trial_of(found) / prompts.PROMPTS
    written: list[dict[str, Any]] = []
    lines_out: list[str] = []
    for index, (above, part_body) in enumerate(parts, start=1):
        suffix = (f"{prompts.PART}{index}" if len(parts) > 1 else "") + second_part
        out = folder / Path(relative + suffix + ".md")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            prompts.prompt_text(
                found_model,
                relative,
                part_body,
                types,
                known,
                suffix,
                above,
                (index, len(parts)) if len(parts) > 1 else None,
                shown_examples,
            ),
            encoding="utf-8",
            newline="\n",
        )
        paste = f"Read {shown(out, found)} and do what it says."
        written.append({"file": str(out), "paste": paste})
        lines_out.append(
            f"Wrote {shown(out, found)}: {plural(len(part_body), 'line')} of the document, "
            f"{plural(len(types), 'type')}"
        )
    if len(parts) > 1:
        lines_out.append(
            f"The document is long, so it has {len(parts)} parts. Paste each line into Codex, "
            "one part at a time:"
        )
    else:
        lines_out.append("Paste this into Codex:")
    lines_out += [f"  {w['paste']}" for w in written]
    result = {"types": types, "prompts": written}
    show(as_json, result, lines_out)
    return OK


def read_one(
    found: settings.Settings, path: Path, found_model: model.Model, last: int, file: str = ""
) -> prompts.Answer:
    """Return one answer file's records, refusing where there is none or it is not JSON."""
    if not path.is_file():
        raise settings.Refused(f"No {shown(path, found)}; give Codex the prompt first")
    try:
        raw = prompts.read_answer(path)
    except ValueError as error:
        raise settings.Refused(f"{shown(path, found)}: not JSON ({error})") from error
    return prompts.answer_of(found_model, raw, last, file)


def parts_written(found: settings.Settings, relative: str, second: str) -> int:
    """Return how many part prompts a document has for a reading, or 0 where it has one prompt."""
    folder = (trial_of(found) / prompts.PROMPTS / Path(relative)).parent
    name = Path(relative).name
    count = 0
    while (folder / f"{name}{prompts.PART}{count + 1}{second}.md").is_file():
        count += 1
    return count


def second_there(found: settings.Settings, relative: str) -> bool:
    """Return whether a second reading's answer is there, whole or as its first part."""
    folder = (trial_of(found) / prompts.ANSWERS / Path(relative)).parent
    name = Path(relative).name
    return any(
        (folder / f"{name}{p}{prompts.SECOND}.json").is_file() for p in ("", f"{prompts.PART}1")
    )


def reading_of(
    found: settings.Settings, relative: str, second: str, found_model: model.Model, last: int
) -> prompts.Answer:
    """Return one reading of a document: its answer, or its parts' answers as one."""
    folder = (trial_of(found) / prompts.ANSWERS / Path(relative)).parent
    name = Path(relative).name
    whole = folder / f"{name}{second}.json"
    count = parts_written(found, relative, second)
    if count == 0 or whole.is_file():
        return read_one(found, whole, found_model, last, relative)
    return prompts.joined_answers(
        [
            read_one(
                found, folder / f"{name}{prompts.PART}{n}{second}.json", found_model, last, relative
            )
            for n in range(1, count + 1)
        ]
    )


def take_answer(found: settings.Settings, file: str, as_json: bool) -> int:
    """Take Codex's answer for one document into the trial's data, and check what it took."""
    relative, lines = source_lines(found, file)
    found_model = model.load(found.model_folder)
    answer = reading_of(found, relative, "", found_model, len(lines))
    readings: prompts.Compared | None = None
    if second_there(found, relative):
        readings = prompts.compared(
            answer,
            reading_of(found, relative, prompts.SECOND, found_model, len(lines)),
            cited.Texts.of(text_folder(found)),
            relative,
        )
        answer = readings.answer
    data = trial_of(found) / DATA
    data.mkdir(parents=True, exist_ok=True)
    current = files.read(found_model, data).records
    out: list[str] = []
    taken_records: list[tuple[str, files.Record, str]] = []
    result: dict[str, Any] = {"folder": str(data), "types": {}, "refused": answer.refused}
    for type_name, given in answer.records.items():
        merged_records = merged(
            found_model,
            type_name,
            current.get(type_name, []),
            Returned(records=given),
            stated=True,
            held_grade=held_grades(data, type_name),
            given_grade=lambda *_: DRAFT_GRADE,
        )
        held = provenance.held(data, type_name)
        sources: dict[str, str] = {}
        for record in given:
            name = str(record["Name"])
            cite = rows.cite([(relative, n) for n in answer.lines[(type_name, name)]])
            kept_as = merged_records.names.get(name, name)
            sources[kept_as] = joined(sources.get(kept_as, held.get(kept_as)), cite)
            taken_records.append((type_name, record, cite))
        files.write(data, type_name, merged_records.records)
        provenance.write(
            data, type_name, {**held, **sources}, {name: DRAFT_GRADE for name in sources}
        )
        out.append(
            f"{type_name}: added {merged_records.added}, filled {merged_records.filled} "
            f"blank{'' if merged_records.filled == 1 else 's'}"
        )
        out += [
            f"{m.type} {m.name}: {m.attribute}: cmdb\\trial\\data has {m.recorded!r}; "
            f"the answer gives {m.returned!r}"
            for m in merged_records.marks
        ]
        out += [settled_line(x, "the answer") for x in merged_records.left]
        result["types"][type_name] = {
            "added": merged_records.added,
            "filled": merged_records.filled,
        }
    out += [f"Refused: {r}" for r in answer.refused]
    if answer.questions:
        questions.keep(trial_of(found), answer.questions)
        out.append(
            f"Kept {plural(len(answer.questions), 'question')} for the workbook in "
            f"trial\\{questions.FILE}"
        )
        result["questions"] = len(answer.questions)
    if readings is not None:
        out += readings.lines
        out.append(
            f"Two readings: {plural(readings.agreed, 'value')} agreed, "
            f"{readings.one} from one reading on their lines, {readings.left} left out"
        )
        result["readings"] = {
            "agreed": readings.agreed,
            "one": readings.one,
            "left": readings.left,
            "lines": readings.lines,
        }
    off = prompts.off_values(cited.Texts.of(text_folder(found)), taken_records)
    out += [f"{o.type} {o.name}: {o.attribute} {o.value!r} is not on {o.source}" for o in off]
    count = sum(len(cited.values_of(r)) for _, r, _ in taken_records)
    out.append(
        f"Took {plural(len(taken_records), 'record')}: "
        f"{len(off)} of {plural(count, 'value')} not on their lines"
    )
    result["off"] = [o.__dict__ for o in off]
    show(as_json, result, out)
    left = readings.left if readings is not None else 0
    return FOUND if off or answer.refused or left else OK


def list_alike(found: settings.Settings, names: list[str] | None, as_json: bool) -> int:
    """List the Names of each type that are likely one thing; exit 1 on any."""
    found_model = model.load(found.model_folder)
    types = named_types(found_model, names) if names else found_model.types()
    held = files.read(found_model, found.data_folder).records
    data = trial_of(found) / DATA
    drafted = files.read(found_model, data).records if data.is_dir() else {}
    pairs: list[alike.Pair] = []
    for type_name in types:
        named = [
            (str(r["Name"]), place)
            for place, records in (("cmdb\\trial\\data", drafted), ("the records", held))
            for r in records.get(type_name, [])
            if r.get("Name")
        ]
        pairs += alike.pairs_of(type_name, named)
    lines = [
        f"{p.type}: {p.first} ({p.first_place}) and {p.second} ({p.second_place}), {p.score:.2f}"
        for p in pairs
    ]
    lines.append(f"{plural(len(pairs), 'likely pair')}" if pairs else "No likely pair")
    show(as_json, [p.__dict__ for p in pairs], lines)
    return FOUND if pairs else OK
