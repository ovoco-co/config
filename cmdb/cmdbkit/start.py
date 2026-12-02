"""The CMDB module started in cm-kit's workspace: its section, and the model with its lists."""

import json
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmdbkit import attest, model, settings
from cmdbkit.commands import SECTION
from cmdbkit.records import files
from cmdbkit.tables.plan import kind_of, targets_of
from cmdbkit.workbooks import teams

MODEL = "model"
AGENTS = "AGENTS.md"
INSTRUCTIONS = "docs/User-Guide/Record-Collection.md"
# uaf-names.json is the list of UAF 1.3 names the model check holds the model to.
MODEL_FILES = (
    "schema-structure.json",
    "schema-attributes.json",
    teams.FILE,
    attest.FILE,
    "uaf-names.json",
    "removed.json",
)


@dataclass
class Started:
    """The folder, each list type kept with its count, the types left empty, and the parts made."""

    folder: Path
    kept: dict[str, int] = field(default_factory=dict)
    empty: int = 0
    made: list[str] = field(default_factory=list)
    already: bool = False
    sources: dict[str, tuple[object, str]] = field(default_factory=dict)
    file: str = ""


def kept(found: model.Model, found_teams: teams.Teams) -> list[str]:
    """Return the list types that name no type outside the lists, whose records a start keeps."""
    lists = {t for t in found.types() if found_teams.is_lookup(t)}
    while True:
        naming = {
            t
            for t in lists
            for d in found.attributes[t].values()
            if kind_of(d) in ("reference", "references") and not set(targets_of(d)) <= lists
        }
        if not naming:
            return [t for t in found.types() if t in lists]
        lists -= naming


def kit_places() -> list[Path]:
    """Return the places the kit's model can be: beside the package, beside the environment, or
    under the environment's share folder where the kit is installed from its wheel."""
    return [
        Path(__file__).resolve().parent.parent,
        Path(sys.prefix).resolve().parent,
        Path(sys.prefix).resolve() / "share" / "cmdb-kit",
    ]


def kit_folder(places: list[Path]) -> Path | None:
    """Return the first place that is the kit's folder, with its model, or None."""
    return next((p for p in places if (p / "schema" / "uaf" / MODEL_FILES[0]).is_file()), None)


def differences(held: dict[str, Any], given: dict[str, object]) -> list[str]:
    """Return a line for each value given that the cmdb section states otherwise."""
    defaults: dict[str, object] = {"port": 1433, "user": "", "authentication": "sql"}
    found = []
    for line, value in given.items():
        stated = held.get(line, defaults.get(line))
        if value is not None and stated != value:
            found.append(
                f"cmdb.{line}: {json.dumps(stated)} in the settings, {json.dumps(value)} given"
            )
    return found


def quoted(value: str) -> str:
    """Return a value as a TOML string in ASCII, or refuse one with half of a character pair."""
    if any("\ud800" <= c <= "\udfff" for c in value):
        raise settings.Refused(f"{value!a} has a character no settings file can keep")
    escaped = (
        f"\\U{ord(c):08X}" if ord(c) > 0xFFFF or c == "\x7f" else json.dumps(c)[1:-1] for c in value
    )
    return f'"{"".join(escaped)}"'


def section_text(lines: dict[str, object]) -> str:
    """Return the cmdb section a start or an adopt writes, each line as TOML."""

    def value(v: object) -> str:
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, int):
            return str(v)
        return quoted(str(v))

    return f"\n[{SECTION}]\n" + "".join(f"{k} = {value(v)}\n" for k, v in lines.items())


def add_section(workspace: Path, lines: dict[str, object]) -> Path:
    """Add the cmdb section to the file it belongs in, and return that file."""
    path = settings.section_file(workspace)
    held = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    joined = held.rstrip("\n") + "\n" + section_text(lines) if held else section_text(lines)
    path.write_text(joined.lstrip("\n"), encoding="utf-8", newline="\n")
    return path


def agents_text() -> str:
    """Return the rules an assistant reads before it works in the CMDB module's folder."""
    return f"""# Rules For An Assistant In The CMDB Module's Folder

This folder, cmdb, in cm-kit's workspace, holds the CM records. The CM Lead decides what goes into
them, and a record
reaches the CM database only through the CM Lead's push. You may write a draft of any types from
the source files: a site trial, or the records the CM Lead fills in, such as Actual
Organization, Actual Person, and Actual Post. The CM Lead checks the draft in a workbook and takes
it in.

## Folders

Every path in these rules is from cm-kit's workspace, the folder this one, cmdb, is in. Open a
terminal there, and work there, since cm finds the workspace from the folder the terminal is in.
The kit's folder, where cm and its manual are, is a different folder: read its manual there, and
write nothing in it.

```text
workspace\\
  settings.toml, cm-local.toml   cm-kit's settings, with the cmdb section. Do not change them.
  cmdb\\
    AGENTS.md                    these rules. Read them. Do not change them.
    model\\
      schema-structure.json      the types. Change it only when the CM Lead decides a change.
      schema-attributes.json     each type's attributes. The same rule.
      data\\                      the records. Do not write here.
    trial\\                       the only folder you write in.
      files\\                     the source files as they arrived. Do not change them.
      text\\                      each source file's text with its line numbers, from
                                 cm cmdb trial text. Read these, not the files.
      tables.xlsx                the CM Lead's map of the tables. Do not change it.
      prompts\\                   the prompt for one document, from cm cmdb trial prompt. Do
                                 what it says.
      answers\\                   your answer for one document, where its prompt says.
      types.md                   the page of the types, from cm cmdb model describe. Read it.
      mapping.md                 the sorting you write first, then stop.
      outline.md                 the outline of the products and components, when asked for.
      install-places.md          where each program installs, when asked for.
      data\\                      the draft records you write, one JSON file per type.
        provenance\\              where each draft record's values came from, one file per type.
      findings.md                the facts with no place, and what you could not decide.
    output\\                      what cm cmdb commands write. Do not write here.
```

You write only under cmdb\\trial. A folder named cmdb\\trial-first, or trial and a word, is an
earlier trial
the CM Lead kept: read it only when asked, and write nothing in it. Where cmdb\\trial\\files is
missing
or empty, stop and ask the CM Lead for the files.

## The Model

The model follows the UAF 1.3 domain metamodel. Every type in cmdb\\model\\schema-structure.json is
a
UAF 1.3 element, a specialization of one, or an extension, and its description says which.
Two rules follow from it, and every record keeps them.

- A kind of thing and one real thing are different records. A System is a kind, and a
  Fielded Capability is one real system at one site. A Post is a kind of job, and an Actual Post
  is one position.
- A fact that changes over time is a record with dates, not an attribute of the thing it is
  about. A person's time in a position, a duty, and a build installed on a system each have a
  startDate, and an endDate once they end.

Use the types the model has. cmdb\\trial\\types.md, from cm cmdb model describe, gives each type's
attributes. In the kit's manual, Record Types lists every type by area, and Everyday Records
shows the records each everyday job makes. Where a fact has no type or attribute, write it in
cmdb\\trial\\findings.md. A new type or attribute is the CM Lead's decision: propose it there, with
the UAF 1.3 element it is, specializes, or extends.

## Words

These words name different types. Use each for its own kind of thing only.

- An Actual Organization is who: a company, a team, a department, a government office, a
  customer, a command, a military service, or a foreign partner, with its kind in
  organizationType. It builds, owns, pays for, operates, or receives. It is never a place in a
  record: not a site, not a system, not a network, and not part of a Name.
- An Actual Location is a real place: an office, a campus, a building, a room, a secure lab, or a
  data center, with its kind in locationKind. A site is the Actual Location where the product is
  installed and used, named for the command or the activity there. A ship can be a site. A
  customer is never a site.
- A Fielded Capability is one real system at one site, named for the site and the system. Its
  location names the site, and its resourceType names the System it is.
- A Platform Role is a kind of system a site runs, from its list in cmdb\\model\\data. Use a value
  of
  the list; do not make one.
- An Actual Person is one person. The position a person fills is an Actual Post, which names the
  kind of job, a Post. The person's time in the position is a Fills Post, with its dates.
- An owner, a point of contact, a lead, or a chair is an Actual Responsibility: the duty, who
  has it, and what it is for.

One name can be two things. A command can be the Actual Organization that operates a site and
the name of the site's Actual Location. Where the files use the name for where the product is
installed, it is the Actual Location. Where they use it for who operates, pays, or owns, it is
the Actual Organization. Where an attribute can name either and both records exist, write the
type first, such as Actual Location: North Site. Where you cannot tell, write it in
cmdb\\trial\\findings.md.

## Rules

- Change no source file. The source files stay as they arrived.
- Where the CM Lead gives you a prompt in cmdb\\trial\\prompts, follow it alone: it covers one
  document, and you write only its answer in cmdb\\trial\\answers.
- For a whole folder, sort before you write. First write cmdb\\trial\\mapping.md: each thing the
  files name, with the type whose first line on cmdb\\trial\\types.md says what it is; each column
  of each file, with the type and attribute it goes to, quoting what goes in it, or no place;
  and what you could not sort.
  Then write no record and stop, for the CM Lead to read and correct the mapping. Write the
  records only when the CM Lead asks, and by the mapping as corrected.
- A description says what its own record is. A fact about another thing, such as a change
  request, goes into cmdb\\trial\\findings.md, not into a description.
- A customer, such as Customer A, is an organization: never a site, a system, or part of a record's
  Name. A software list or a delivery, such as Q125, is no build.
- Write a draft only under cmdb\\trial, as cmdb\\trial\\data, one JSON file per type, in the form
  cmdb\\model\\data
  uses, each named for its type in lower case with hyphens, such as fielded-capability.json.
- cmdb\\trial\\data can have records the CM Lead made from the tables with cm cmdb trial rows.
  Leave them
  as they are. Where a type's file is there, add your records to it, and draft no record whose
  Name it has.
- Write nothing under cmdb\\model\\data: the CM Lead's take-in writes it.
- Write what you find that no type or attribute has a place for, and anything you could not
  decide, into cmdb\\trial\\findings.md, each with its file and row.
- Name the file and the lines each record's values came from, by the line numbers of the
  file's text in cmdb\\trial\\text, in cmdb\\trial\\data\\provenance, one JSON file per type named
  as
  its draft file, each an object from a record's Name to its Source, such as
  {{"Planning Team": "org-chart.csv, line 5"}}, or "plan.docx, lines 40, 52". The CM Lead's
  workbook shows it in the Source column.
- Check the draft with cm cmdb trial check before you stop. It lists each value that is not on
  the lines its record's Source names. Correct the value from its line, add the line the value
  is on to the Source, or take the value out, until it lists none.
- Where the files use another word for a list's value, such as SECRET for Classified, take the
  list's value and write the files' word in cmdb\\trial\\findings.md.
- Leave out a value the files do not state. Do not invent one.
- Where a document should give a value and does not, ask for it: in an answer, add a question
  under "questions", as the prompt shows, for the team that keeps the record.
- Write no program or script. Use the cm cmdb commands below.
- Change cmdb\\model\\schema-structure.json or cmdb\\model\\schema-attributes.json only when the CM
  Lead decides
  a change, and then run `cm cmdb model check`.

## Commands You Run

- `cm cmdb --help`: the CMDB module's commands, and `cm cmdb <command> --help` for each one.
- `cm cmdb model describe --types <type>... --out cmdb\\trial\\types.md`: the page of the types
  a draft covers.
- `cm cmdb trial text`: the text of each file in cmdb\\trial\\files, with its line numbers.
- `cm cmdb trial check`: each value in cmdb\\trial\\data that is not on the lines its Source names.
- `cm cmdb records check --from cmdb\\trial\\data`: the faults in the draft.
- `cm cmdb trial gaps --from cmdb\\trial\\data --types <type>...`: the attributes no draft record
  states.
- `cm cmdb model check`: the faults in the schema files after a change.

## Commands You Do Not Run

These are the CM Lead's. Where one is the next step, name it and stop.

- `cm cmdb workbooks write` and `cm cmdb workbooks read`, which make the workbook and write the data
  files.
- `cm cmdb trial tables` and `cm cmdb trial rows`, which write the map of the tables and the records
  it gives.
- `cm cmdb trial prompt` and `cm cmdb trial take`, which write a document's prompt and take your
  answer into cmdb\\trial\\data.
- `cm cmdb records load`, `cm cmdb tables apply`, `cm cmdb sets amend`, `cm cmdb cutover record`,
  `cm cmdb rebuild`, and each other command that reaches the database.

## Instructions

The kit's manual, in the kit's folder, gives the steps in
{INSTRUCTIONS}: drafting records, under Record Drafts, and fitting
the schema to one site, under Schema Fit.
"""


def write_agents(folder: Path) -> Path:
    """Write the agent rules into a folder, refusing a folder that has a rules file."""
    path = folder / AGENTS
    if path.exists():
        raise settings.Refused(f"{path} is there already; leave it, or move it away first")
    path.write_text(agents_text(), encoding="utf-8", newline="\n")
    return path


def start(
    model_folder: Path,
    workspace: Path,
    server: str,
    database: str,
    port: int | None = None,
    user: str = "",
    authentication: str | None = None,
) -> Started:
    """Add the cmdb section and each part the module's folder lacks; refuse a differing section."""
    if not (workspace / settings.FILE).is_file():
        raise settings.Refused(
            f"{workspace} has no {settings.FILE}; start the workspace first, with cm record start"
        )
    if not all((model_folder / f).is_file() for f in MODEL_FILES[:2]):
        raise settings.Refused(
            f"No model in {model_folder}: it needs {' and '.join(MODEL_FILES[:2])}"
        )
    given: dict[str, object] = {"server": server, "database": database, "port": port}
    if user:
        given["user"] = user
    if authentication:
        given["authentication"] = authentication
    held = settings.section_of(workspace)
    if held is not None:
        found_lines = differences(held, given)
        if found_lines:
            raise settings.Refused(
                "\n  ".join(
                    [
                        f"The {SECTION} section differs from the values given; nothing changed",
                        *found_lines,
                    ]
                )
            )
    folder = settings.module_folder(workspace)
    made = Started(folder)
    if held is None:
        lines = {k: v for k, v in given.items() if v not in (None, "")}
        made.file = str(add_section(workspace, lines))
        made.made.append(SECTION)
    if not (folder / MODEL).exists():
        folder.mkdir(parents=True, exist_ok=True)
        copy_model(model_folder, folder, made)
    if not (folder / AGENTS).exists():
        folder.mkdir(parents=True, exist_ok=True)
        write_agents(folder)
        made.made.append(AGENTS)
    made.already = not made.made
    return made


def copy_model(model_folder: Path, folder: Path, made: Started) -> None:
    """Copy the kit's model into the folder with the list types' records and no other record."""
    found = model.load(model_folder)
    lists = kept(found, teams.load(found))
    records = files.read(found, model_folder / "data").records
    data = folder / MODEL / "data"
    data.mkdir(parents=True)
    for name_of_file in MODEL_FILES:
        if (model_folder / name_of_file).is_file():
            shutil.copyfile(model_folder / name_of_file, folder / MODEL / name_of_file)
    for type_name in lists:
        source = model_folder / "data" / files.file_of(type_name)
        if source.is_file():
            shutil.copyfile(source, data / source.name)
        made.kept[type_name] = len(records[type_name])
    made.empty = len(found.types()) - len(lists)
    made.made.append(MODEL)


def lines_of(made: Started) -> list[str]:
    """Return what a start made: the section, each list kept with its count, and the parts."""
    if made.already:
        return [f"{made.folder} is already started; nothing changed"]
    lines = [f"Started {made.folder}"]
    if SECTION in made.made:
        lines.append(f"  Added the {SECTION} section to {made.file}")
        lines += [f"  {line}: {value}, {source}" for line, (value, source) in made.sources.items()]
    if MODEL in made.made:
        lines += [f"  {type_name}: {count}" for type_name, count in made.kept.items()]
        lines.append(f"Kept {len(made.kept)} list types; left empty {made.empty} types to fill")
    if AGENTS in made.made:
        lines.append(f"  Wrote {made.folder / AGENTS}")
    return lines
