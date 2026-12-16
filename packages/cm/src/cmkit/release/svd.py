"""A release's Software Version Description, in the sections of DI-IPSC-81442A (Releases)."""

import html
import re
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any

from cmkit import output
from cmkit import settings as settings_module
from cmkit.release import baseline, contents, shipping
from cmkit.store import store

TAILORED = "This paragraph has been tailored out."
REQUIRED = {
    "DocNumber": "Information.documentNumber",
    "DocDate": "Information.publishDate",
    "Version": "Version.versionNumber",
    "DeliveryOrder": "CDRL.deliveryOrder",
    "CDRL": "CDRL.cdrlNumber",
    "Contract": "CDRL.contract",
    "DiskDate": "Release.diskDate",
    "SVD Rev": "Information.revision",
}
SECTIONS = (
    ("1.1", "Identification"),
    ("1.2", "System Overview"),
    ("1.3", "Document Overview"),
    ("2", "Referenced Documents"),
    ("3.1", "Inventory Of Materials Released"),
    ("3.2", "Inventory Of Software Contents"),
    ("3.3", "Changes Installed"),
    ("3.4", "Adaptation Data"),
    ("3.5", "Related Documents"),
    ("3.6", "Installation Instructions"),
    ("3.7", "Possible Problems And Known Errors"),
    ("4", "Notes"),
)
TITLES = dict(SECTIONS)
FROM_FILES = ("1.2", "1.3", "2", "3.4", "3.6", "4")
SETTINGS = ("system", "prepared_for", "prepared_by", "distribution")


@dataclass(frozen=True)
class Problem:
    """A declared problem with its state at delivery and the steps and handling it states."""

    number: int
    kind: str
    title: str
    state: str
    category: str
    fix: str
    workaround: str


@dataclass
class Inputs:
    """What the SVD of a release reads: its records, its section texts, and its settings."""

    tag: str
    fields: dict[str, tuple[str, str]]
    components: list[str]
    documents: list[tuple[str, str, str]]
    media: list[tuple[str, int, str]]
    changes: list[dict[str, object]]
    declared_on: str | None
    problems: list[Problem]
    sections: dict[str, str | None]
    title: str
    system: str
    markings: str
    prepared_for: str
    prepared_by: str
    distribution: str
    required: list[str] = field(default_factory=list)
    tailored_out: list[str] = field(default_factory=list)
    sbom: tuple[str, str, str] | None = None


def file_name(number: str) -> str:
    """Return the name of the file in the sections folder that holds a section's text."""
    return f"{number} {TITLES[number]}.md"


def _record_of(name: str) -> str:
    if name in REQUIRED:
        return REQUIRED[name]
    if name.endswith("_Version"):
        return "Version.versionNumber"
    if name.endswith(" Rev"):
        return "Information.revision"
    return "the CMDB's release values"


def absent(made: Inputs) -> list[str]:
    """Return what the SVD lacks, each with the record, the file, or the command that gives it.

    Outcomes: a field the SVD needs, a setting of the title page, a section's file, the media,
    the declaration, and each declared problem's Proposed Fix and Workaround; a paragraph
    tailored out needs nothing.
    """
    found = [
        f"absent: {name}, from {_record_of(name)}"
        for name in dict.fromkeys([*REQUIRED, *made.required])
        if not made.fields.get(name, ("", ""))[0]
    ]
    found += [
        f"absent: svd.{key} in the settings file" for key in SETTINGS if not getattr(made, key)
    ]
    found += [
        f"absent: section {number} {TITLES[number]}, from the file {file_name(number)}"
        for number in FROM_FILES
        if number not in made.tailored_out and not (made.sections.get(number) or "").strip()
    ]
    if not made.media and "3.2" not in made.tailored_out:
        found.append("absent: the media; record it with cm release media")
    if made.declared_on is None:
        found.append(f"{made.tag} has not declared its problems; run cm release problems")
        return found
    for problem in made.problems:
        if not problem.fix:
            found.append(f"absent: the Proposed Fix of problem {problem.number}")
        if not problem.workaround:
            found.append(f"absent: the Workaround of problem {problem.number}")
    return found


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _table(header: list[str], rows: list[list[object]]) -> str:
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
        *("| " + " | ".join(_cell(c) for c in row) + " |" for row in rows),
    ]
    return "\n".join(lines)


def _value(made: Inputs, name: str) -> str:
    return made.fields.get(name, ("", ""))[0]


def _revision(made: Inputs) -> str:
    """Return the SVD's own revision, the revision of the baseline's SVD document."""
    return _value(made, "SVD Rev")


def _body(made: Inputs, number: str) -> str:
    """Return a section's body: tailored out, its file's text, or the records' rows."""
    if number in made.tailored_out:
        return TAILORED
    if number in FROM_FILES:
        return (made.sections.get(number) or "").strip()
    if number == "1.1":
        lead = (
            f"This document describes {made.system} version {_value(made, 'Version')},"
            f" released as {made.tag} on media dated {_value(made, 'DiskDate')}."
        )
        rows: list[list[object]] = [
            [name, value, record] for name, (value, record) in sorted(made.fields.items())
        ]
        return lead + "\n\n" + _table(["Value", "Content", "From"], rows)
    if number == "3.1":
        components = _table(["Component"], [[c] for c in made.components])
        media = (
            f"The media, dated {_value(made, 'DiskDate')}, holds the files 3.2 lists, each with"
            " its SHA-256 hash."
        )
        bill = (
            _table(["Software bill of materials", "Format", "SHA-256"], [list(made.sbom)])
            if made.sbom
            else ""
        )
        return "\n\n".join(part for part in (components, media, bill) if part)
    if number == "3.2":
        return _table(["File", "Size", "SHA-256"], [list(m) for m in made.media])
    if number == "3.3":
        if not made.changes:
            return "No change was installed since the earlier release."
        return _table(
            ["Change", "Change request", "Type", "Title"],
            [[c["Change"], c["Change request"], c["Type"], c["Title"]] for c in made.changes],
        )
    if number == "3.5":
        return _table(
            ["Number", "Type and title", "Revision"],
            [[number, detail, revision] for number, revision, detail in made.documents],
        )
    if not made.problems:
        return f"No problem was open on {made.declared_on}, the day the release declared."
    rows = [[p.number, p.kind, p.title, p.state, p.fix, p.workaround] for p in made.problems]
    lead = f"The problems open on {made.declared_on}, the day the release declared."
    return (
        lead
        + "\n\n"
        + _table(
            [
                "Work item",
                "Type",
                "Title",
                "State at delivery",
                "Steps being taken",
                "Recognizing, avoiding, or correcting it",
            ],
            rows,
        )
    )


def markdown(made: Inputs) -> str:
    """Return the SVD as Markdown: the title page, then DI-IPSC-81442A's sections in order."""
    title_rows: list[list[object]] = [
        ["Document number", _value(made, "DocNumber")],
        ["Revision", _revision(made)],
        ["Date", _value(made, "DocDate")],
        *([["Markings", made.markings]] if made.markings else list[list[object]]()),
        ["System", made.system],
        ["Version", _value(made, "Version")],
        ["Contract", _value(made, "Contract")],
        ["Delivery order", _value(made, "DeliveryOrder")],
        ["CDRL item", _value(made, "CDRL")],
        ["Prepared for", made.prepared_for],
        ["Prepared by", made.prepared_by],
        ["Distribution", made.distribution],
    ]
    parts = [f"# {made.title}", _table(["Item", "Value"], title_rows)]
    heads = {"1": "Scope", "3": "Version Description"}
    for number, title in SECTIONS:
        top = number.split(".")[0]
        if top in heads and number.endswith(".1"):
            parts.append(f"## {top} {heads[top]}")
        level = "###" if "." in number else "##"
        parts.append(f"{level} {number} {title}")
        parts.append(_body(made, number))
    return "\n\n".join(parts) + "\n"


def text(value: str) -> str:
    """Return a field's value as plain words, where the form's editor stored it as markup."""
    words = html.unescape(re.sub(r"<[^>]+>", " ", value)).replace("\xa0", " ")
    return re.sub(r"\s+([.,;:])(?=\s|$)", r"\1", " ".join(words.split()))


def _latest_fields(db: Any, field_name: str) -> dict[int, str]:
    """Return each work item's latest value of a field the work item load keeps."""
    found: dict[int, tuple[int, str]] = {}
    for item, value, rev in db.execute(
        "SELECT work_item_id, value, rev FROM work_item_field WHERE field = ?", (field_name,)
    ):
        if int(item) not in found or int(rev) > found[int(item)][0]:
            found[int(item)] = (int(rev), text(str(value or "")))
    return {item: value for item, (_, value) in found.items()}


def bill_of(folder: Path, tag: str) -> tuple[str, str, str] | None:
    """Return the recorded bill of materials' file name, format, and SHA-256, or None."""
    with store.connect(folder) as db:
        found = db.execute(
            "SELECT source, form, version, sha256 FROM release_sbom WHERE tag = ?", (tag,)
        ).fetchone()
    if found is None:
        return None
    source, form, version, sha256 = (str(v) for v in found)
    name = PureWindowsPath(source.rsplit(", ", 1)[-1]).name
    return name, f"{form} {version}", sha256


def gather(settings: settings_module.Settings, folder: Path, tag: str) -> Inputs:
    """Return what the SVD of a release reads, from the store and the sections folder."""
    report = contents.rows(settings, folder, tag, None)
    declared = baseline.declaration(settings, folder, tag)
    with store.connect(folder) as db:
        rows = db.execute(
            "SELECT part, name, value, detail, record FROM release_value WHERE tag = ?"
            " ORDER BY part, name",
            (tag,),
        ).fetchall()
        fixes = _latest_fields(db, settings.proposed_fix_field)
        workarounds = _latest_fields(db, settings.workaround_field)
    sections_folder = (
        settings.folder / settings.svd_sections_folder if settings.svd_sections_folder else None
    )
    sections: dict[str, str | None] = {}
    for number in FROM_FILES:
        path = sections_folder / file_name(number) if sections_folder else None
        sections[number] = path.read_text(encoding="utf-8") if path and path.is_file() else None
    return Inputs(
        tag=tag,
        fields={str(n): (str(v or ""), str(r or "")) for p, n, v, _, r in rows if p == "field"},
        components=[str(n) for p, n, _, _, _ in rows if p == "component"],
        documents=[
            (str(n), str(v or ""), str(d or "")) for p, n, v, d, _ in rows if p == "document"
        ],
        media=[
            (str(m["Item"]), int(m["Size"]), str(m["Hash"])) for m in shipping.media(folder, tag)
        ],
        sbom=bill_of(folder, tag),
        changes=[
            {k: r[k] for k in ("Change", "Change request", "Type", "Title")} for r in report.rows
        ],
        declared_on=declared.day if declared else None,
        problems=[
            Problem(
                p.number,
                p.kind,
                p.title,
                p.state,
                p.category,
                fixes.get(p.number, ""),
                workarounds.get(p.number, ""),
            )
            for p in (declared.problems if declared else [])
        ],
        sections=sections,
        title=settings.svd_title,
        system=settings.svd_system,
        markings=settings.svd_markings,
        prepared_for=settings.svd_prepared_for,
        prepared_by=settings.svd_prepared_by,
        distribution=settings.svd_distribution,
        required=list(settings.svd_fields),
        tailored_out=list(settings.svd_tailored_out),
    )


def write(settings: settings_module.Settings, folder: Path, made: Inputs, at: str) -> Path:
    """Write the SVD under the output folder's reports folder, and return its path."""
    stamp = at.replace("-", "").replace(":", "").replace("T", "-").rstrip("Z")
    reports = output.folder(settings.output_folder) / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    path = reports / f"svd-{output.file_safe(made.tag)}-{stamp}.md"
    path.write_text(markdown(made), encoding="utf-8", newline="\n")
    return path
