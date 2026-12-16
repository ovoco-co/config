"""One document's prompt for Codex, and Codex's answer taken into the trial's data."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from cmdbkit.model import Model
from cmdbkit.records.files import Record
from cmdbkit.schema import describe
from cmdbkit.sources import cited, dates, maps, rows, tables
from cmdbkit.tables.plan import kind_of
from cmdbkit.workbooks import questions as asking
from cmdbkit.workbooks.intake import natural

PROMPTS, ANSWERS = "prompts", "answers"
LINES = "lines"
NAME = "Name"
SPAN = re.compile(r"^\s*(\d+)\s*(?:-|–|to)\s*(\d+)\s*$")


def relative_of(file: str) -> str:
    """Return a file's path under the trial's files, with forward slashes."""
    return PurePosixPath(file.strip().replace("\\", "/")).as_posix()


def mapped_lines(
    found: list[tables.Table], listed: dict[str, tuple[str, ...]], map_rows: list[maps.Row]
) -> dict[str, set[int]]:
    """Return, for each file, the lines of the tables whose layout the map makes records of."""
    named = {r.layout for r in map_rows if r.attribute == NAME}
    keys = {listed[i] for i in named if i in listed}
    result: dict[str, set[int]] = {}
    for layout in tables.layouts_of(found):
        if (layout.kind, *layout.headings) not in keys:
            continue
        for table in layout.tables:
            last = max((n for numbers, _ in table.rows for n in numbers), default=table.line + 1)
            result.setdefault(table.file, set()).update(range(table.line, last + 1))
    return result


def document(lines: list[str], skipped: set[int]) -> list[str]:
    """Return a document's lines, each led by its number, a taken table as one line."""
    out: list[str] = []
    number = 1
    while number <= len(lines):
        if number in skipped:
            end = number
            while end + 1 in skipped:
                end += 1
            out.append(f"(lines {number}-{end}: a table the kit made records from)")
            number = end + 1
            continue
        if lines[number - 1].strip():
            out.append(f"{number}: {lines[number - 1]}")
        number += 1
    return out


def known(model: Model, records: dict[str, list[Record]], types: list[str]) -> list[str]:
    """Return the Names recorded of the types and of the types they name, a heading each."""
    out: list[str] = []
    for type_name in [*types, *describe.named_by(model, types)]:
        names = sorted({str(r[NAME]) for r in records.get(type_name, []) if r.get(NAME)})
        if names:
            out += [f"### {type_name}", "", *(f"- {n}" for n in names), ""]
    return out


SECOND = ".second"


def prompt_text(
    model: Model,
    file: str,
    body: list[str],
    types: list[str],
    names: list[str],
    suffix: str = "",
    above: list[str] | None = None,
    part: tuple[int, int] | None = None,
    examples: list[str] | None = None,
) -> str:
    """Return the prompt for one document: its rules, its answer's form, its lines, its types.

    A part of a long document names its place in the document and the headings above it.
    """
    answer = f"trial\\{ANSWERS}\\{file.replace('/', chr(92))}{suffix}.json"
    page = describe.page_of(model, types).replace("\n## ", "\n### ").replace("# Types\n", "", 1)
    shown_examples = "\n".join(examples) + "\n" if examples else ""
    which = f"part {part[0]} of {part[1]} of one document" if part else "one document"
    where = (
        "This part comes under these headings of the document:\n\n"
        + "\n".join(f"- {h}" for h in above)
        + "\n\n"
        if above
        else ""
    )
    if part:
        where += (
            "Draft only what this part's lines give. The other parts have prompts of their own.\n\n"
        )
    rules = f"""# Draft Records From One Document

Draft the records {which} gives, {file}. Follow these rules the whole time.

## Rules

- Read the lines under Document from start to end. Each line opens with its number.
- Draft records only of the types under Types. A thing of no type there gets no record.
- One record is one thing of its type. Its Name is the name the document gives it, copied as
  the line writes it.
- Give a value only where a line states it, copied as the line writes it. Leave out a value
  no line states. Do not invent one, and do not take one from another document.
- A link names a record by its Name. Where the thing is under Names Already Recorded, write
  that Name exactly as it is listed.
- A thing under Names Already Recorded is drafted already. Write it only where the document
  gives it a value, with its Name and that value alone.
- A description says what its own record is, in the document's words.
- Write one file, {answer}, and nothing else. Write no script or program, and run no
  command.

## Answer

Write {answer} as JSON, an object with a key for each type you drafted, each a list of
records:

{{"Actual Organization": [{{"Name": "Planning Team", "description": "The team that plans the
routes.", "lines": [12, 14]}}]}}

- Each record has its Name, each value you found under its attribute's name, and "lines".
- "lines" lists the number of every line a value of the record came from.
- A link to several records is a list of Names, such as ["b412", "b413"].
- A date is written as the line writes it, or as a day, such as 2025-05-14.
- Where the document should give a value of a record and does not, add a question to
  "questions", a list beside the types, for the team that keeps the record to answer:
  {{"questions": [{{"type": "Actual Organization", "name": "Planning Team", "attribute":
  "location", "question": "Where is the Planning Team based?", "lines": [12, 14]}}]}}
  "lines" lists the lines where the document speaks of it.

Then write this line, with the count of records of each type, and stop:
Done: {answer}

{shown_examples}## Document

{where}"""
    names_part = ["## Names Already Recorded", "", *(names or ["None.", ""])]
    return rules + "\n".join(body) + "\n\n## Types\n" + page + "\n" + "\n".join(names_part)


@dataclass
class Answer:
    """Codex's records by type, with their lines, and what the kit refused in them."""

    records: dict[str, list[Record]] = field(default_factory=dict)
    lines: dict[tuple[str, str], list[int]] = field(default_factory=dict)
    refused: list[str] = field(default_factory=list)
    questions: list[asking.Question] = field(default_factory=list)


QUESTIONS = "questions"


def questions_of(model: Model, raw: Any, file: str, last: int, found: Answer) -> None:
    """Add the questions an answer asks, refusing one that names a type or attribute not there."""
    for given in raw if isinstance(raw, list) else []:
        if not isinstance(given, dict):
            continue
        type_name, name = str(given.get("type", "")), str(given.get("name", "")).strip()
        attribute = str(given.get("attribute", ""))
        if type_name not in model.types() or attribute not in model.attributes[type_name]:
            found.refused.append(f"question {type_name} {name} {attribute}: no such attribute")
            continue
        numbers = numbers_of(given.get(LINES), last) or []
        looked = f"{file}, lines {', '.join(str(n) for n in numbers)}" if numbers else file
        found.questions.append(
            asking.Question(
                type_name, name, attribute, str(given.get("question", "")).strip(), looked
            )
        )


def numbers_of(given: Any, last: int) -> list[int] | None:
    """Return the line numbers an answer gives, or none where one is not a line of the file."""
    found: list[int] = []
    for one in given if isinstance(given, list) else [given]:
        text = str(one).strip()
        span = SPAN.match(text)
        if span:
            found += list(range(int(span.group(1)), int(span.group(2)) + 1))
        elif text.isdigit():
            found.append(int(text))
        else:
            return None
    return found if found and all(0 < n <= last for n in found) else None


def answer_of(model: Model, raw: Any, last: int, file: str = "") -> Answer:
    """Return the records an answer gives, refusing a type, a record, or a value that is amiss."""
    found = Answer()
    if not isinstance(raw, dict):
        found.refused.append("the answer is not an object of types")
        return found
    types = model.types()
    questions_of(model, raw.get(QUESTIONS), file, last, found)
    for type_name, records in raw.items():
        if type_name == QUESTIONS:
            continue
        if type_name not in types:
            found.refused.append(f"{type_name}: no such type{rows.closest(type_name, types)}")
            continue
        if not isinstance(records, list):
            found.refused.append(f"{type_name}: not a list of records")
            continue
        attributes = model.attributes[type_name]
        for given in records:
            name = str(given.get(NAME, "")).strip() if isinstance(given, dict) else ""
            if not name:
                found.refused.append(f"{type_name}: a record with no Name")
                continue
            numbers = numbers_of(given.get(LINES), last)
            if numbers is None:
                found.refused.append(
                    f"{type_name} {name}: lines {given.get(LINES)!r} are not lines of the file"
                )
                continue
            record: Record = {NAME: name}
            for attribute, value in given.items():
                if attribute in (NAME, LINES) or value in (None, "", []):
                    continue
                if attribute not in attributes:
                    found.refused.append(
                        f"{type_name} {name}: no attribute {attribute}"
                        f"{rows.closest(attribute, list(attributes))}"
                    )
                    continue
                kind = kind_of(attributes[attribute])
                text = "; ".join(str(v) for v in value) if isinstance(value, list) else str(value)
                record[attribute] = rows.value(kind, text)
            found.records.setdefault(type_name, []).append(record)
            key = (type_name, name)
            found.lines[key] = sorted({*found.lines.get(key, []), *numbers})
    return found


def off_values(texts: cited.Texts, records: list[tuple[str, Record, str]]) -> list[cited.Off]:
    """Return each value of the records not on the lines its Source names."""
    off = []
    for type_name, record, source in records:
        lines = cited.cited(texts, source)
        for attribute, value in cited.values_of(record):
            if not cited.on_lines(value, lines):
                off.append(cited.Off(type_name, str(record[NAME]), attribute, value, source))
    return off


def read_answer(path: Path) -> Any:
    """Return an answer file's JSON."""
    return json.loads(path.read_text(encoding="utf-8-sig"))


def same_reading(first: Any, second: Any) -> bool:
    """Return whether two readings of a value say the same: the same day, or the same words."""
    one, other = (
        "; ".join(str(v) for v in x) if isinstance(x, list) else str(x) for x in (first, second)
    )
    day, other_day = dates.day(one), dates.day(other)
    if day or other_day:
        return day == other_day
    return sorted(cited.TOKEN.findall(one.casefold())) == sorted(
        cited.TOKEN.findall(other.casefold())
    )


@dataclass
class Compared:
    """Two readings taken together: what is taken, and a line for each reading set apart."""

    answer: Answer
    lines: list[str] = field(default_factory=list)
    agreed: int = 0
    one: int = 0
    left: int = 0


def compared(first: Answer, second: Answer, texts: cited.Texts, file: str) -> Compared:
    """Return the values both readings give alike, and those one gives that are on their lines.

    A value the two give differently is left out. Each value or record one reading alone gives
    is listed, and taken where it is on the lines either reading names.
    """
    found = Compared(
        Answer(
            refused=[*first.refused, *second.refused],
            questions=[*first.questions, *second.questions],
        )
    )
    for type_name in dict.fromkeys([*first.records, *second.records]):
        by_name: dict[str, list[Record | None]] = {}
        for index, answer in enumerate((first, second)):
            for record in answer.records.get(type_name, []):
                by_name.setdefault(natural(record[NAME]), [None, None])[index] = record
        for pair in by_name.values():
            name = str(next(r for r in pair if r)[NAME])
            numbers = sorted(
                {
                    n
                    for record, answer in zip(pair, (first, second), strict=True)
                    if record is not None
                    for n in answer.lines[(type_name, str(record[NAME]))]
                }
            )
            source = ", ".join(str(n) for n in numbers)
            lines = cited.cited(texts, f"{file}, lines {source}")
            taken: Record = {NAME: name}
            attributes = dict.fromkeys(a for r in pair if r for a in r if a != NAME)
            if None in pair:
                reading = "first" if pair[0] else "second"
                if not cited.on_lines(name, lines):
                    found.left += 1
                    found.lines.append(
                        f"{type_name} {name}: only the {reading} reading gives it, and its Name "
                        "is not on its lines; left out"
                    )
                    continue
                found.lines.append(f"{type_name} {name}: only the {reading} reading gives it")
            for attribute in attributes:
                values = [r.get(attribute) if r else None for r in pair]
                if None not in pair and None not in values:
                    if same_reading(values[0], values[1]):
                        taken[attribute] = values[0]
                        found.agreed += 1
                    else:
                        found.left += 1
                        found.lines.append(
                            f"{type_name} {name}: {attribute}: the first reading gives "
                            f"{values[0]!r}, the second {values[1]!r}; left out"
                        )
                    continue
                value = next(v for v in values if v is not None)
                if cited.on_lines(value, lines):
                    taken[attribute] = value
                    found.one += 1
                    if None not in pair:
                        found.lines.append(
                            f"{type_name} {name}: {attribute}: one reading gives {value!r}; "
                            "taken, since it is on its lines"
                        )
                else:
                    found.left += 1
                    found.lines.append(
                        f"{type_name} {name}: {attribute}: one reading gives {value!r}, and it "
                        "is not on its lines; left out"
                    )
            found.answer.records.setdefault(type_name, []).append(taken)
            found.answer.lines[(type_name, name)] = numbers
    return found


PART = ".part"
HEADING = re.compile(r"^(\d+): (#{1,6}) (.*)$")


def parts_of(body: list[str], size: int) -> list[tuple[list[str], list[str]]]:
    """Return a document's lines cut into parts at its headings, each with the headings above.

    Each part takes whole heading sections in order up to the size; a section longer than the
    size is cut at the size.
    """
    sections: list[list[str]] = [[]]
    for line in body:
        if HEADING.match(line) and sections[-1]:
            sections.append([])
        sections[-1].append(line)
    chunks = [s[i : i + size] for s in sections for i in range(0, len(s), size)]
    packed: list[list[str]] = []
    for chunk in chunks:
        if packed and len(packed[-1]) + len(chunk) <= size:
            packed[-1] += chunk
        else:
            packed.append(list(chunk))
    found = []
    trail: dict[int, str] = {}
    for part in packed:
        found.append(([trail[k] for k in sorted(trail)], part))
        for line in part:
            match = HEADING.match(line)
            if match:
                level = len(match.group(2))
                trail = {k: v for k, v in trail.items() if k < level}
                trail[level] = match.group(3).strip()
    return found


def joined_answers(answers: list[Answer]) -> Answer:
    """Return the answers of a document's parts as one: a Name in two parts is one record."""
    found = Answer()
    for index, answer in enumerate(answers, start=1):
        found.refused += [f"part {index}: {r}" for r in answer.refused]
        found.questions += answer.questions
        for type_name, records in answer.records.items():
            held = {natural(r[NAME]): r for r in found.records.get(type_name, [])}
            for record in records:
                key = natural(record[NAME])
                lines = answer.lines[(type_name, str(record[NAME]))]
                if key in held:
                    kept = held[key]
                    for attribute, value in record.items():
                        kept.setdefault(attribute, value)
                    name = (type_name, str(kept[NAME]))
                    found.lines[name] = sorted({*found.lines[name], *lines})
                    continue
                found.records.setdefault(type_name, []).append(dict(record))
                held[key] = found.records[type_name][-1]
                found.lines[(type_name, str(record[NAME]))] = list(lines)
    return found


EXAMPLES_IN_ALL = 3
EXAMPLE_LINES = 15


@dataclass(frozen=True)
class Example:
    """A record taken in already, with the file and the lines its values came from."""

    type: str
    record: Record
    file: str
    numbers: tuple[int, ...]


def example_of(texts: cited.Texts, type_name: str, record: Record, source: str) -> Example | None:
    """Return a record as an example where its Source names one file and every value is on it."""
    parts = [p for p in source.split(";") if p.strip()]
    match = cited.PART.match(parts[0].strip()) if len(parts) == 1 else None
    if match is None:
        return None
    file, places = match.groups()
    lines = texts.lines(file)
    if lines is None:
        return None
    numbers = tuple(
        n for n in cited.numbers_of(places, file.lower().endswith(".csv")) if 0 < n <= len(lines)
    )
    found = cited.cited(texts, source)
    values = cited.values_of(record)
    if not numbers or len(numbers) > EXAMPLE_LINES or not values:
        return None
    if not all(cited.on_lines(v, found) for _, v in values):
        return None
    return Example(type_name, record, relative_of(file), numbers)


def likeness(example: Example, file: str) -> tuple[int, int]:
    """Return how near an example is to a document: the same file, then folder; then fuller."""
    folder = PurePosixPath(file).parent
    near = 0 if example.file == file else 1 if PurePosixPath(example.file).parent == folder else 2
    return (near, -len(example.record))


def examples(
    texts: cited.Texts,
    records: dict[str, list[Record]],
    sources: dict[str, dict[str, str]],
    types: list[str],
    file: str,
) -> list[str]:
    """Return the Worked Examples section: the nearest qualifying record of each type, few."""
    chosen: list[Example] = []
    for type_name in types:
        held = sources.get(type_name, {})
        found = [
            e
            for r in records.get(type_name, [])
            if held.get(str(r.get(NAME)))
            and (e := example_of(texts, type_name, r, held[str(r.get(NAME))])) is not None
        ]
        if found:
            chosen.append(min(found, key=lambda e: likeness(e, file)))
        if len(chosen) == EXAMPLES_IN_ALL:
            break
    if not chosen:
        return []
    out = [
        "## Worked Examples",
        "",
        "These records are taken in already. Each is shown with the lines it came from, and "
        "the answer that gives it. Answer the same way: copy each value as its line writes it, "
        "and leave out what no line states.",
        "",
    ]
    for example in chosen:
        lines = texts.lines(example.file) or []
        shown = {**example.record, LINES: list(example.numbers)}
        out += [
            f"### {example.type}",
            "",
            f"From {example.file}:",
            "",
            *(f"{n}: {lines[n - 1]}" for n in example.numbers),
            "",
            json.dumps({example.type: [shown]}, ensure_ascii=False),
            "",
        ]
    return out
