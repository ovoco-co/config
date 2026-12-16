"""The `cm cmdb exchange` commands: write the files cm-kit reads, and read its accounts and its
reviews sheet."""

from collections.abc import Mapping
from datetime import date
from pathlib import Path

from cmdbkit import settings
from cmdbkit.exchange import accounts, reviews, sheets
from cmdbkit.records import commands as records
from cmdbkit.records import files
from cmdbkit.records.files import MANIFEST
from cmdbkit.report import FOUND, OK, show
from cmdbkit.sets import guard
from cmdbkit.workbooks import layout, xlsx
from cmdbkit.workbooks.commands import book_sheets, plural

WRITERS = (
    sheets.installs,
    sheets.services,
    sheets.interfaces,
    sheets.revisions,
    sheets.cdrls,
    sheets.release_values,
)
# A model with no tagged release writes no release sheet, and that is no fault.
OPTIONAL = ("release-values.csv",)
REPORT = "Document Review Report"


def guarded(
    found: settings.Settings,
    folder: Path | None,
    environ: Mapping[str, str],
    option: str = "--from",
) -> bool:
    """Refuse the data files after the cutover, and return whether the cutover was checked.

    Outcomes: True for a working set, a folder with a manifest, which is read alone; refused
    where the database passed its cutover and the folder is none or no working set, since any
    other folder is read over the data files; False where the database cannot be read.
    """
    if folder is not None and (folder / MANIFEST).is_file():
        return True
    cutover, checked = guard.cutover_if_read(found, environ)
    refusal = guard.stale_refusal(found.database, cutover, None, option)
    if refusal:
        raise settings.Refused(refusal)
    return checked


NOT_CHECKED = "The cutover was not checked, since {database} could not be read; {then}"


def write_exchange(
    found: settings.Settings,
    out: Path,
    source: Path | None,
    as_json: bool,
    environ: Mapping[str, str] | None = None,
) -> int:
    """Write each cm-kit sheet the records fill, and name the records left out.

    Outcomes: refused after the database's cutover where no working set is given; where the
    database cannot be read, the sheets come from the data files, with a line that says so.
    """
    checked = guarded(found, source, environ) if environ is not None else True
    _, found_records = records.checked_records(found, source)
    written = [
        sheets.revisions(found_records.records, found.library_folder)
        if writer is sheets.revisions
        else writer(found_records.records)
        for writer in WRITERS
    ]
    out.mkdir(parents=True, exist_ok=True)
    lines = []
    for sheet in written:
        path = out / sheet.file
        if sheet.rows:
            path.write_bytes(sheets.text_of(sheet).encode("utf-8"))
            lines.append(f"{sheet.file}: {len(sheet.rows)} rows")
        else:
            path.unlink(missing_ok=True)
            lines.append(f"{sheet.file}: no row, not written")
    left_out = [(s.file, *entry) for s in written for entry in s.left_out]
    lines += [f"{file}: {type_name} {name}: {why}" for file, type_name, name, why in left_out]
    if not checked:
        lines.append(
            NOT_CHECKED.format(database=found.database, then="the sheets come from the data files")
        )
    faulted = bool(left_out) or any(not s.rows and s.file not in OPTIONAL for s in written)
    show(
        as_json,
        {
            "folder": str(out),
            "cutover_checked": checked,
            "files": {s.file: len(s.rows) for s in written},
            "left_out": [
                dict(zip(("file", "type", "name", "why"), e, strict=True)) for e in left_out
            ],
        },
        lines,
    )
    return FOUND if faulted else OK


def export_text(folder: Path, file: str) -> str:
    """Return the text of one of cm-kit's record files, refusing an absent or unreadable one."""
    path = folder / file
    if not path.is_file():
        raise settings.Refused(f"No file {path}")
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise settings.Refused(f"{path}: not a file cm record accounts wrote ({error})") from error


def people_lines(found: accounts.Proposal) -> list[str]:
    """Return the report of a comparison: the records proposed, and what else it found."""
    in_groups = {n: f", in {', '.join(g)}" if g else "" for n, g in found.groups.items()}
    lines = [f"{accounts.PERSON} proposed: {len(found.persons)}"]
    lines += [f"  {p['Name']}" for p in found.persons]
    lines.append(f"{accounts.ACCESS} proposed: {len(found.accesses)}")
    for access in found.accesses:
        name = str(access["Name"])
        whose = f"an {accounts.PERSON} by Name" if name in found.for_known else "proposed"
        lines.append(f"  {name} for {access['accountFor']}, {whose}{in_groups[name]}")
    lines.append(f"Already recorded: {len(found.recorded)}")
    lines += [f"  {a}: {accounts.ACCESS} {n}, by {by}" for a, n, by in found.recorded]
    lines.append(f"Not proposed: {len(found.left)}")
    lines += [f"  {a}: {why}" for a, why in found.left]
    lines.append(f"Groups not recorded: {accounts.ACCESS} has no attribute for a group")
    lines.append(f"In the records and not in the export: {len(found.absent)}")
    lines += [f"  {accounts.ACCESS} {n}, {a}, for {p}" for n, a, p in found.absent]
    return lines


def propose_people(
    found: settings.Settings, folder: Path, out: Path, source: Path | None, as_json: bool
) -> int:
    """Write a workbook of the person records cm-kit's exported accounts lack."""
    if out.exists():
        raise settings.Refused(f"{out} exists; name a new file")
    read = accounts.read_accounts(export_text(folder, accounts.ACCOUNT_FILE))
    groups = accounts.read_members(export_text(folder, accounts.MEMBER_FILE))
    found_model, found_records, _ = records.read_records(found, source)
    held = found_records.records
    proposal = accounts.proposed(read, groups, held, date.today().isoformat())
    lines = [
        f"Read {accounts.ACCOUNT_FILE}: {plural(len(read), 'account')}. Read "
        f"{accounts.MEMBER_FILE}: {plural(sum(len(g) for g in groups.values()), 'membership')}",
        *people_lines(proposal),
    ]
    written = bool(proposal.accesses or proposal.absent)
    if written:
        types = layout.fill_order(found_model, [accounts.PERSON, accounts.ACCESS])
        held[accounts.PERSON] = [*held[accounts.PERSON], *proposal.persons]
        held[accounts.ACCESS] = [*held[accounts.ACCESS], *proposal.accesses]
        base = found.data_folder
        xlsx.write(
            out, book_sheets(found_model, types, held, source, base, True, added=proposal.sources)
        )
        lines.append(
            f"Wrote {out}; review the proposed rows, then run cm cmdb workbooks read {out}"
        )
    else:
        lines.append("No record to propose and none to end, so no workbook is written")
    result = {
        "file": str(out) if written else None,
        "accounts": len(read),
        "persons": proposal.persons,
        "accesses": proposal.accesses,
        "recorded": [
            dict(zip(("account", "record", "by"), r, strict=True)) for r in proposal.recorded
        ],
        "left": [dict(zip(("account", "why"), e, strict=True)) for e in proposal.left],
        "groups": proposal.groups,
        "absent": [
            dict(zip(("record", "account", "person"), a, strict=True)) for a in proposal.absent
        ],
    }
    show(as_json, result, lines)
    return OK


def load_reviews(
    found: settings.Settings,
    sheet: Path,
    into: Path | None,
    dry_run: bool,
    as_json: bool,
    environ: Mapping[str, str] | None = None,
) -> int:
    """Write cm-kit's reviews sheet as Document Review Reports into the data or a working set.

    Outcomes: refused after the database's cutover where no working set is given, and where the
    record check faults the records; where the database cannot be read, the reports go into the
    data files, with a line that says so.
    """
    checked = guarded(found, into, environ, "--into") if environ is not None else True
    folder = into or found.data_folder
    if not sheet.is_file():
        raise settings.Refused(f"No reviews sheet: {sheet}")
    _, found_records = records.checked_records(found, into)
    rows, skipped = reviews.rows_of(sheet.read_text(encoding="utf-8-sig"))
    made, left = reviews.reports(rows, found_records.records)
    kept = found_records.records.get(REPORT, [])
    result, outcomes = reviews.merged(kept, made)
    if (outcomes["added"] or outcomes["corrected"]) and not dry_run:
        files.write(folder, REPORT, result)
    lines = [f"{sheet.name} line {n}: skipped, {why}" for n, why in skipped]
    lines += [f"{sheet.name}: {why}" for why in left]
    lines += [f"{REPORT} {name}: {word}" for word, names in outcomes.items() for name in names]
    lines.append(
        f"{folder}: " + ", ".join(f"{word} {len(names)}" for word, names in outcomes.items())
    )
    if not checked:
        lines.append(
            NOT_CHECKED.format(database=found.database, then="the reports go into the data files")
        )
    show(
        as_json,
        {
            "folder": str(folder),
            "cutover_checked": checked,
            "dry_run": dry_run,
            "skipped": [{"line": n, "why": why} for n, why in skipped],
            "left_out": left,
            **outcomes,
        },
        ["Would write:", *lines] if dry_run else lines,
    )
    return FOUND if skipped or left else OK
