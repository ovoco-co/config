"""The platform team's software list, read into decision files for the CMDB module's add."""

import argparse
import csv
import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from kitcore import account

from cmkit import settings
from cmkit.api import joined_settings
from cmkit.decision.files import DecisionFile, kind_of
from cmkit.errors import Failure

Record = dict[str, Any]
Made = Callable[[re.Match[str]], tuple[str, str]]

SHEET_END = "COTS-GOTS List"
LINE = "Line #"
SOFTWARE = "Software & Version"
KIND = "COTS/ GOTS"
VENDOR = "Vendor"
MODIFIED = "Date modified in table"
CAGE = "Vendor CAGE Code (Parent)"
# Headings after the machine roles, where the last site type's columns end.
AFTER_ROLES = ("DADMS", "Software Part", "Notes", "Vendor", "Procure CAGE", "Date modified")
NEEDED = (LINE, SOFTWARE, KIND, VENDOR, MODIFIED)
GROUP = "Don't uncheck"
INFRASTRUCTURE_GROUP = "Operating System"
RELEASE = re.compile(r"^\d+\.\d+\.\d+\.\d+")
VERSION_WORD = re.compile(r"^(v?\d[\w.\-*]*|CU\d+|P\d+|RC\d+|SP\d+|FP\d+|ER|FR)$", re.I)
FOR_NOTE = re.compile(r"([\d.]+(?: [A-Z]{2})?) for ([^()]+?)(?= and [\d.]+ for |$)")
ORIGINS = {"COTS": "COTS", "GOTS": "GOTS"}


def suffixed(software: str) -> Made:
    """Return a pattern's result: the software with the match's second group, and the first."""
    return lambda m: (f"{software} {m[2]}".strip(), m[1])


# Lines that put the version inside the name, each turned to the software and its version.
PATTERNS: tuple[tuple[str, Made], ...] = (
    (
        r"Elastic Stack Basic \(Beats ([\d.]+) for (\w+)\)$",
        suffixed("Elastic Stack Basic Beats for"),
    ),
    (r"TCIP version ([\d.]+(?: RC\d)?) \(?(\w+) install\)$", suffixed("TCIP for")),
    (
        r"Microsoft Windows Server (\d{4}(?: R2 Update \d)?) (?:build (\w+) )?Standard Edition$",
        lambda m: (
            "Microsoft Windows Server Standard Edition",
            m[1] + (f" build {m[2]}" if m[2] else ""),
        ),
    ),
    (
        r"Microsoft SQL Server (\d{4}), Client Tools( SP\d)?$",
        lambda m: ("Microsoft SQL Server Client Tools", m[1] + (m[2] or "")),
    ),
    (
        r"Microsoft SQL Server (\d{4}), Express Edition (.+)$",
        lambda m: (f"Microsoft SQL Server {m[1]} Express Edition", m[2]),
    ),
    (
        r"Veritas Backup Exec ([\d.]+(?: FP\d)?) "
        r"(for Windows Server|Remote Agent for Windows|Remote Agent for Linux)",
        suffixed("Veritas Backup Exec"),
    ),
    (r"WinZip ([\d.]+) Enterprise$", lambda m: ("WinZip Enterprise", m[1])),
    (
        r"WinZip [\d.]+ Enterprise including command line support add-on ([\d.]+)",
        lambda m: ("WinZip Enterprise command line support add-on", m[1]),
    ),
    (
        r"Axway Desktop Validator ([\d.]+) (Enterprise|Standard) Edition",
        lambda m: (f"Axway Desktop Validator {m[2]} Edition", m[1]),
    ),
    (r"Dell PowerVault Manager (\S+)$", lambda m: ("Dell PowerVault Manager", m[1])),
    (
        r"Microsoft Windows 11 Enterprise GAC build (\w+)",
        lambda m: ("Microsoft Windows 11 Enterprise GAC", m[1]),
    ),
    (
        r"Microsoft Office 2024 LTSC Professional Plus, 64-bit\s+([\d.]+)",
        lambda m: ("Microsoft Office 2024 LTSC Professional Plus 64-bit", m[1]),
    ),
    (r"pgAdmin 4 ([\d.]+)", lambda m: ("pgAdmin 4", m[1])),
    (r"Mercator ([\d.]+) DEMO", lambda m: ("Mercator DEMO", m[1])),
    (r"SocketTools ([\d.]+) \.NET Edition", lambda m: ("SocketTools .NET Edition", m[1])),
    (
        r"Dell Openmanage Server Adminstrator ([\d.]+) for R740s",
        lambda m: ("Dell Openmanage Server Adminstrator for R740s", m[1]),
    ),
    (
        r"SAP Crystal Reports run-time ([\d.]+ SP\d)",
        lambda m: ("SAP Crystal Reports run-time", m[1]),
    ),
)


class ListFault(Failure):
    """The workbook is not a software list the reader can read."""


@dataclass(frozen=True)
class Question:
    """One thing the list leaves open, for the CM Lead to ask the platform team."""

    type: str
    name: str
    attribute: str
    question: str
    looked_at: str


@dataclass
class Reading:
    """The records read from the list, by type, and the questions it leaves open."""

    records: dict[str, list[Record]] = field(default_factory=dict)
    questions: list[Question] = field(default_factory=list)
    left_out: list[str] = field(default_factory=list)


@dataclass
class Found:
    """One version of one software, gathered from the lines that give it."""

    software: str
    version: str
    kind: str
    vendor_shown: str
    modified: str
    releases: set[str] = field(default_factory=set)
    lines: list[str] = field(default_factory=list)
    listed: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class Gathered:
    """What a list's rows give: versions, releases, groups, vendors, and questions."""

    versions: dict[str, Found] = field(default_factory=dict)
    order: list[str] = field(default_factory=list)
    columns: dict[str, list[str]] = field(default_factory=dict)
    groups: dict[str, str] = field(default_factory=dict)
    vendors: dict[str, str] = field(default_factory=dict)
    questions: list[Question] = field(default_factory=list)
    by_note: dict[tuple[str, str], set[str]] = field(default_factory=dict)
    cages: dict[str, set[str]] = field(default_factory=dict)
    hosted: dict[tuple[str, str, str], set[str]] = field(default_factory=dict)
    roles: list[tuple[str, str]] = field(default_factory=list)
    plain: dict[tuple[str, str], set[str]] = field(default_factory=dict)
    asked: set[tuple[str, str]] = field(default_factory=set)


def text(value: Any) -> str:
    """Return a cell's value as text with its spaces made single, an empty string for none."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return " ".join(str(value).split())


def releases_of(heading: str) -> list[str]:
    """Return the releases a column's heading names, a letter naming one of its number."""
    found: list[str] = []
    base = ""
    for part in (p.strip() for p in heading.split(",")):
        if RELEASE.match(part):
            base = part
            found.append(part)
        elif base and part:
            found.append(f"{base}.{part}")
    return found


def heading_row(rows: list[list[Any]]) -> int:
    """Return the index of the row whose first cell is the line column's heading.

    Outcomes: the index; ListFault where no row starts with it.
    """
    for at, row in enumerate(rows):
        if row and text(row[0]) == LINE:
            return at
    raise ListFault(f"The software list has no row that starts with {LINE}")


def columns_of(heading: list[Any]) -> tuple[dict[str, int], list[tuple[int, list[str]]]]:
    """Return each needed column's index by its heading, and each release column's releases.

    Outcomes: the two; ListFault naming each needed column the heading row lacks.
    """
    by_name: dict[str, int] = {}
    releases: list[tuple[int, list[str]]] = []
    for at, cell in enumerate(heading):
        name = text(cell)
        if name in NEEDED and name not in by_name:
            by_name[name] = at
        elif RELEASE.match(name):
            releases.append((at, releases_of(name)))
    lacking = [n for n in NEEDED if n not in by_name]
    if lacking:
        raise ListFault(f"The software list lacks the columns {', '.join(lacking)}")
    return by_name, releases


def lines_of(listed: str) -> list[str]:
    """Return a line as the lines it stands for: two where one note gives two versions."""
    two = re.match(r"^(.+?) \((\w+) ([\d.]+) for (\w+), ([\d.]+) for (\w+)\)$", listed)
    if not two:
        return [listed]
    return [
        f"{two[1]} ({two[2]} {two[3]} for {two[4]})",
        f"{two[1]} ({two[2]} {two[5]} for {two[6]})",
    ]


def split(listed: str) -> tuple[str, str, list[str]]:
    """Return a line's software, its version, and its notes.

    Outcomes: the three; an empty version where the line gives none the reader can find.
    """
    notes = re.findall(r"\(([^)]*)\)?", listed)
    bare = re.sub(r"\s*\([^)]*\)?", "", listed).strip()
    for pattern, made in PATTERNS:
        found = re.match(pattern, listed) or re.match(pattern, bare)
        if found:
            software, version = made(found)
            return software, version, [n for n in notes if version not in n]
    words = bare.split(" ")
    at = len(words)
    while at > 1 and VERSION_WORD.match(words[at - 1].rstrip(",")):
        at -= 1
    software = re.sub(r"\s+version$", "", " ".join(words[:at]).rstrip(","))
    return software, " ".join(words[at:]).rstrip(","), notes


def overrides(
    notes: list[str], releases: list[str]
) -> tuple[dict[str, set[str]], list[str], list[str]]:
    """Return the versions `for` notes give, the `for` notes left unplaced, and other notes."""
    given: dict[str, set[str]] = {}
    unplaced: list[str] = []
    other: list[str] = []
    for note in notes:
        parts = FOR_NOTE.findall(note.strip())
        if not parts:
            other.append(note)
            continue
        for version, targets in parts:
            for target in (t.strip() for t in re.split(r",| and ", targets)):
                hit = [r for r in releases if r == target]
                if not hit and re.fullmatch(r"[A-Z]", target):
                    hit = [r for r in releases if r.endswith(f".{target}")]
                if hit:
                    given.setdefault(version.strip(), set()).update(hit)
                else:
                    unplaced.append(f"{version} for {target}")
    return given, unplaced, other


def vendor_of(cell: str) -> str:
    """Return the company a vendor cell names.

    Outcomes: the company; an empty string where the cell names several, asks a question, or
    names a person or a date.
    """
    if not cell or "\n" in cell or "?" in cell or re.match(r"^\d{4}-\d\d-\d\d", cell):
        return ""
    if re.search(r"community|no result|Dev =", cell, re.I):
        return ""
    return cell.strip()


def roles_of(rows: list[list[Any]], at: int) -> list[tuple[int, str, str]]:
    """Return each machine role's column, its site type, and its name.

    Outcomes: a column for each heading under a site type of the row above the heading row, up
    to the first heading after the roles; none where the list names no site type. Text above a
    column the reader reads otherwise, such as a title over the line column, names no site type.
    """
    above = rows[at - 1] if at else []
    heading = rows[at]
    found: list[tuple[int, str, str]] = []
    site = ""
    for index, cell in enumerate(heading):
        name = text(cell)
        read_otherwise = bool(RELEASE.match(name)) or name in NEEDED or name == CAGE
        if index < len(above) and text(above[index]) and not read_otherwise:
            site = text(above[index])
        if not site or not name or read_otherwise:
            continue
        if name.startswith(AFTER_ROLES):
            break
        found.append((index, site, name))
    return found


def gathered(rows: list[list[Any]], source: str) -> Gathered:
    """Return what a list's rows give: its versions, releases, groups, vendors, and questions."""
    at = heading_row(rows)
    by_name, release_columns = columns_of(rows[at])
    result = Gathered(order=[r for _, names in release_columns for r in names])
    result.columns = {r: names for _, names in release_columns for r in names}
    roles = roles_of(rows, at)
    result.roles = list(dict.fromkeys((site, role) for _, site, role in roles))
    cage_at = next((i for i, c in enumerate(rows[at]) if text(c) == CAGE), None)

    def cell(row: list[Any], name: str) -> str:
        index = by_name[name]
        return text(row[index]) if index < len(row) else ""

    group = ""
    for row in rows[at + 1 :]:
        listed = cell(row, SOFTWARE)
        if cell(row, KIND).startswith(GROUP):
            group = listed
            continue
        releases = [
            r
            for index, names in release_columns
            if index < len(row) and text(row[index])
            for r in names
        ]
        if not listed or not releases:
            continue
        looked = f"{source}, line {cell(row, LINE)}"
        index = by_name[VENDOR]
        raw = str(row[index]) if index < len(row) and row[index] is not None else ""
        shown = " / ".join(p.strip() for p in raw.splitlines() if p.strip())
        for each in lines_of(listed):
            take(result, each, releases, group, raw, shown, looked, row, cell)
            software = split(each)[0]
            if software not in result.groups:
                continue
            company = vendor_of(raw)
            code = text(row[cage_at]) if cage_at is not None and cage_at < len(row) else ""
            if company and code:
                result.cages.setdefault(company, set()).add(code)
            for index, site, role in roles:
                mark = text(row[index]) if index < len(row) else ""
                if mark:
                    result.hosted.setdefault((site, role, software), set()).add(mark)
    return result


def take(
    result: Gathered,
    listed: str,
    releases: list[str],
    group: str,
    raw: str,
    shown: str,
    looked: str,
    row: list[Any],
    cell: Callable[[list[Any], str], str],
) -> None:
    """Add one line's versions, group, vendor, and questions to what the list gives."""
    software, version, notes = split(listed)
    given, unplaced, other = overrides(notes, releases)
    noted = bool(given)
    taken = set().union(*given.values()) if given else set()
    rest = [r for r in releases if r not in taken]
    if version and rest:
        given.setdefault(version, set()).update(rest)
    if not given:
        result.questions.append(
            Question(
                "Version",
                listed,
                "versionNumber",
                f'The line "{listed}" gives no version the reader can find. What is it?',
                looked,
            )
        )
        return
    result.questions += [
        Question(
            "Version",
            listed,
            "releases",
            f'The line "{listed}" has the note "{note}", which names no release of its '
            "column. Which release is it?",
            looked,
        )
        for note in unplaced
    ]
    company = vendor_of(raw)
    result.groups.setdefault(software, group)
    if company:
        result.vendors.setdefault(software, company)
    elif shown and software not in result.vendors and (software, "vendor") not in result.asked:
        result.asked.add((software, "vendor"))
        result.questions.append(
            Question(
                "Software",
                software,
                "vendor",
                f'The vendor cell reads "{shown}". Which company makes it?',
                looked,
            )
        )
    for number, its in given.items():
        found = result.versions.setdefault(
            f"{software} {number}",
            Found(
                software,
                number,
                cell(row, KIND),
                "" if company else shown,
                cell(row, MODIFIED)[:10],
            ),
        )
        found.releases |= its
        found.lines.append(cell(row, LINE))
        found.listed.append(listed)
        found.notes += [n for n in [*other, *unplaced] if n not in found.notes]
        for release in its:
            kept = result.by_note if noted else result.plain
            kept.setdefault((software, release), set()).add(number)


def version_record(name: str, found: Found, releases: list[str], system: str, where: str) -> Record:
    """Return the Version record of one software version."""
    listed = "; ".join(f'"{x}"' for x in dict.fromkeys(found.listed))
    description = (
        f"Line {', '.join(dict.fromkeys(found.lines))} of {where}, listed as {listed}, "
        f"in {system} {', '.join(releases)}."
    )
    if found.notes:
        description += f" Notes the list gives: {'; '.join(found.notes)}."
    if found.kind == "OSS":
        description += " Listed as OSS."
    if found.vendor_shown:
        description += f' Vendor as listed: "{found.vendor_shown}".'
    if found.modified:
        description += f" Changed in the list {found.modified}."
    record: Record = {
        "Name": name,
        "description": description,
        "of": found.software,
        "versionNumber": found.version,
    }
    if found.kind in ORIGINS:
        record["origin"] = ORIGINS[found.kind]
    return record


def read(rows: list[list[Any]], system: str, source: str, dated: str) -> Reading:
    """Return the records a software list's rows give, and the questions they leave open.

    Outcomes: the System, a Whole Life Configuration for each major release, a Version of the
    System and a Baseline for each release, and the Software, Version, and Actual Organization
    records; ListFault where the rows are not a software list.
    """
    got = gathered(rows, source)
    where = f"the software list {source}"
    reading = Reading(questions=got.questions)
    software: dict[str, Record] = {}
    versions: list[Record] = []
    components: dict[str, set[str]] = {r: set() for r in got.order}
    instances: dict[str, list[str]] = {r: [] for r in got.order}
    for name, found in got.versions.items():
        releases = [r for r in got.order if r in found.releases]
        versions.append(version_record(name, found, releases, system, where))
        for release in releases:
            components[release].add(found.software)
            instances[release].append(name)
        if found.software not in software:
            group = got.groups[found.software]
            entry: Record = {"Name": found.software, "description": f"{group}, from {where}."}
            if found.software in got.vendors:
                entry["vendor"] = got.vendors[found.software]
            if group == INFRASTRUCTURE_GROUP:
                entry["softwareKind"] = "Infrastructure"
            software[found.software] = entry
    for release in got.order:
        for (each, at_release), noted in got.by_note.items():
            others = got.plain.get((each, at_release), set()) - noted
            if at_release != release or not others:
                continue
            numbers = ", ".join(sorted(noted | others))
            reading.questions.append(
                Question(
                    "Version",
                    f"{system} {release}",
                    "components",
                    f"The list gives {each} {numbers} in {system} {release}, one by a note "
                    "for the release. Which one does it have?",
                    where,
                )
            )
    release_versions: list[Record] = []
    for at, release in enumerate(got.order):
        record: Record = {
            "Name": f"{system} {release}",
            "description": f"{system} release {release}, its software as {where} states it.",
            "of": system,
            "versionNumber": release,
            "components": sorted(components[release]),
        }
        if len(got.columns[release]) > 1:
            record["description"] += (
                f" The list gives one column to {', '.join(got.columns[release])}."
            )
        if at:
            record["previousVersion"] = f"{system} {got.order[at - 1]}"
        release_versions.append(record)
    majors = sorted({r.split(".")[0] for r in got.order}, key=int)
    reading.questions += [
        Question(
            "Actual Organization",
            v,
            "cageCode",
            f"The list gives {v} the CAGE codes {', '.join(sorted(codes))}. Which is it?",
            where,
        )
        for v, codes in sorted(got.cages.items())
        if len(codes) > 1
    ]
    sites, roles = site_records(got, system, where)
    reading.records = {
        "System": [
            {
                "Name": system,
                "description": f"The system whose software {where} lists.",
                "configurationItem": True,
            },
            *sites,
        ],
        "Whole Life Configuration": [
            {"Name": f"{system} {m}.x", "description": f"The {system} {m}.x line.", "of": system}
            for m in majors
        ],
        "Actual Organization": [
            organization(v, got.cages.get(v, set()), where)
            for v in sorted(set(got.vendors.values()))
        ],
        "Software": sorted(software.values(), key=lambda r: str(r["Name"])),
        "Version": [*release_versions, *versions],
        "Baseline": [
            {
                "Name": f"{system} {release} Software List {dated}",
                "description": (
                    f"The software of {system} {release} as {where} states it. "
                    "Its approval is not recorded here."
                ),
                "baselineType": "Product",
                "product": system,
                "version": f"{system} {release}",
                "status": "Draft",
                "components": sorted(components[release]),
                "componentInstances": instances[release],
                "milestone": "None",
            }
            for release in got.order
        ],
        "Resource Role": roles,
    }
    return reading


def organization(name: str, codes: set[str], where: str) -> Record:
    """Return a vendor's record, with its CAGE code where the list gives it one."""
    record: Record = {"Name": name, "description": f"A vendor, as {where} names it."}
    if len(codes) == 1:
        record["cageCode"] = next(iter(codes))
    return record


def site_records(got: Gathered, system: str, where: str) -> tuple[list[Record], list[Record]]:
    """Return the site types' and machine roles' Systems, and the Resource Roles that join them."""
    source = where[:1].upper() + where[1:]
    systems: list[Record] = []
    roles: list[Record] = []
    for site in dict.fromkeys(site for site, _ in got.roles):
        about = f"The {site} site type of {system}, with the machine roles {where} names."
        systems.append(
            {"Name": f"{system} {site}", "companionProducts": [system], "description": about}
        )
    for site, role in got.roles:
        kind = f"{system} {site} {role}"
        about = f"The {role} machine role of the {site} site type, as {where} names it."
        systems.append({"Name": kind, "description": about})
        has = f"The {site} site type has the {role} machine role, as {where} gives it."
        roles.append(
            {
                "Name": f"{system} {site} has {role}",
                "whole": f"{system} {site}",
                "roleName": role,
                "filledBy": kind,
                "roleKind": "Part",
                "description": has,
            }
        )
    for (site, role, software), marks in got.hosted.items():
        hosts = f"{source} puts {software} on the {role} machine role of {site}."
        other = sorted(m for m in marks if m.upper() != "X")
        if other:
            hosts += f" The list marks it {'; '.join(other)}."
        roles.append(
            {
                "Name": f"{system} {site} {role} hosts {software}",
                "whole": f"{system} {site} {role}",
                "roleName": software,
                "filledBy": software,
                "roleKind": "HostedSoftware",
                "description": hosts,
            }
        )
    return systems, roles


def decision_files(reading: Reading, recorded: str, recorded_by: str) -> list[DecisionFile]:
    """Return a decision file for each record read, as the CMDB module's add reads it."""
    return [
        DecisionFile(
            str(record["Name"]),
            type_name,
            {k: v for k, v in record.items() if k != "Name"},
            recorded,
            recorded_by,
        )
        for type_name, records in reading.records.items()
        for record in records
    ]


def file_name(made: DecisionFile) -> str:
    """Return a decision file's name: its type's kind and a hash of its record's Name."""
    digest = hashlib.sha256(made.name.encode("utf-8")).hexdigest()[:12]
    return f"{kind_of(made.type)}-{digest}.json"


def write(folder: Path, files: list[DecisionFile], questions: list[Question]) -> None:
    """Write the decision files and questions.csv to a folder that has no file in it.

    Outcomes: written; ListFault where the folder has a file in it.
    """
    from cmdbkit.workbooks.questions import HEADS

    if folder.exists() and any(folder.iterdir()):
        raise ListFault(f"The folder has files in it; give an empty folder: {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    for made in files:
        (folder / file_name(made)).write_text(made.text(), encoding="utf-8", newline="\n")
    with (folder / "questions.csv").open("w", encoding="utf-8", newline="") as out:
        sheet = csv.writer(out)
        sheet.writerow(HEADS)
        for q in questions:
            sheet.writerow([q.type, q.name, q.attribute, q.question, q.looked_at, "", "", "", ""])


def written(reading: Reading, folder: Path) -> str:
    """Write a reading's files, recorded now by this account, and return the lines to show.

    Outcomes: the lines; ListFault where the folder has a file in it.
    """
    recorded = datetime.now(UTC).isoformat(timespec="seconds")
    files = decision_files(reading, recorded, account.signed_in())
    write(folder, files, reading.questions)
    lines = [f"{t}: {len(r)}" for t, r in reading.records.items()]
    lines += reading.left_out
    lines += [f"{q.type} {q.name}: {q.question}" for q in reading.questions]
    lines.append(
        f"Wrote {len(files)} decision files and {len(reading.questions)} questions to {folder}"
    )
    return "\n".join(lines)


def rows_of(workbook: Path) -> list[list[Any]]:
    """Return the rows of the workbook's sheet whose name ends with the list's name.

    Outcomes: the rows; ListFault where the file or the sheet is missing.
    """
    from cmdbkit.workbooks import xlsx

    if not workbook.is_file():
        raise ListFault(f"No software list: {workbook}")
    for sheet in xlsx.read(workbook):
        if sheet.name.endswith(SHEET_END):
            return [list(row) for row in sheet.rows]
    raise ListFault(f"The workbook has no sheet whose name ends with {SHEET_END}: {workbook}")


def read_command(args: argparse.Namespace) -> tuple[int, str]:
    """Read the software list into decision files and questions.csv, and show what it wrote."""
    if not args.dated:
        raise Failure("The software list needs --dated, its date as YYYY-MM-DD")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", args.dated):
        raise Failure(f"--dated takes a date as YYYY-MM-DD: {args.dated}")
    found = joined_settings(settings.workspace_folder(args.workspace), None)
    section = found.packages.get("platform")
    if not section:
        raise Failure("The settings file has no platform section; see Platform Section")
    workbook = Path(args.workbook)
    reading = read(rows_of(workbook), str(section["fielded_system"]), workbook.name, args.dated)
    return 0, written(reading, Path(args.out))
