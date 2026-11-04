"""The values of a release's Software Version Description, loaded from the CMDB's sheet."""

from dataclasses import dataclass, field
from pathlib import Path

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.record import store

COLUMNS = ["Tag", "Part", "Name", "Value", "Detail", "Record"]
PARTS = ("field", "component", "document", "supplied")


@dataclass
class Loaded:
    """What one load of the release values sheet read and kept."""

    read: int = 0
    kept: int = 0
    by_tag: dict[str, int] = field(default_factory=dict)
    skipped: list[tuple[int, str]] = field(default_factory=list)
    written: bool = False


def load(
    settings: settings_module.Settings, folder: Path, path: Path, at: str, dry_run: bool
) -> Loaded:
    """Load the sheet's rows, each tag's in place of the store's.

    Outcomes: nothing written for a sheet with a row that names no tag, no name, or a part
    other than field, component, document, or supplied; the store as it was on a dry run.
    """
    rows = sheet.read(path, COLUMNS)
    report = Loaded(read=len(rows))
    kept: list[tuple[str, ...]] = []
    for line, cells in rows:
        fault = next((f"no {c}" for c in ("Tag", "Part", "Name") if not cells[c].strip()), None)
        if not fault and cells["Part"].strip() not in PARTS:
            fault = f"Part {cells['Part']} is not field, component, document, or supplied"
        if fault:
            report.skipped.append((line, fault))
            continue
        tag = cells["Tag"].strip()
        kept.append(
            (
                tag,
                cells["Part"].strip(),
                cells["Name"].strip(),
                cells["Value"].strip(),
                cells["Detail"].strip(),
                cells["Record"].strip(),
                at,
            )
        )
        report.by_tag[tag] = report.by_tag.get(tag, 0) + 1
    report.kept = len(kept)
    if report.skipped or dry_run:
        return report
    store.create(folder)
    with store.connect(folder) as db:
        db.execute("BEGIN IMMEDIATE")
        db.executemany("DELETE FROM release_value WHERE tag = ?", [(tag,) for tag in report.by_tag])
        db.executemany(
            "INSERT OR REPLACE INTO release_value"
            " (tag, part, name, value, detail, record, loaded_at) VALUES (?,?,?,?,?,?,?)",
            kept,
        )
        db.commit()
    report.written = True
    return report
