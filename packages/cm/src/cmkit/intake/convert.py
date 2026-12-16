"""The conversion: export documents to change request rows."""

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.database import records
from cmkit.intake import export
from cmkit.store import store

LOADER = "intake"

# ATC's converter names a change request's requirement by this field, or by the tracker's key
# where the document has none.
FORMAL_NUMBER = "Formal Number"


@dataclass
class Report:
    """What one conversion recorded and found."""

    dry_run: bool
    converted: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)
    other: list[tuple[str, str]] = field(default_factory=list)
    unresolved: list[str] = field(default_factory=list)

    def flagged(self) -> bool:
        """Return whether the report lists a skip or an unresolved reference."""
        return bool(self.skipped or self.unresolved)


# A converted change request's values, in the order the conversion makes them; feature_id,
# which intake's create gives it, is no part of a conversion.
CONVERTED = (
    "number",
    "title",
    "type",
    "reference",
    "source_key",
    "converted",
    "fields",
    "category",
    "description",
    "requirement_id",
    "repository",
)


def _ids(items: list[str]) -> str:
    return ", ".join(items) or "none"


def text(report: Report) -> str:
    """Render the report for a person."""
    lines = ["Convert change requests"]
    if report.dry_run:
        lines.append("Dry run: nothing written")
    lines += [
        f"Converted: {_ids(report.converted)}",
        f"Unchanged: {_ids(report.unchanged)}",
        "Skipped: " + (", ".join(f"{f} ({r})" for f, r in report.skipped) or "none"),
        "Other types: " + (", ".join(f"{f} ({r})" for f, r in report.other) or "none"),
        f"Unresolved references: {_ids(report.unresolved)}",
    ]
    return "\n".join(lines)


def as_json(report: Report) -> str:
    """Render the report as JSON."""
    return json.dumps(asdict(report), indent=2)


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _repository(
    settings: settings_module.Settings, export_folder: Path, repository: str | None
) -> str:
    """Return the repository the export's change requests are work on, or an empty text.

    Outcomes: the named repository, as the settings file spells it; else the repository
    whose clone the export folder is in; else none. SettingMissing for a name the settings
    file lacks.
    """
    if repository:
        return settings.as_code(repository).repository or ""
    where = export_folder.resolve()
    for name, lines in settings.repository_lines.items():
        if not lines.clone:
            continue
        clone = Path(lines.clone)
        clone = (clone if clone.is_absolute() else settings.folder / clone).resolve()
        if where == clone or clone in where.parents:
            return name
    return ""


def run(
    settings: settings_module.Settings,
    export_folder: Path,
    folder: Path,
    dry_run: bool,
    repository: str | None = None,
) -> Report:
    """Record the export's change requests as rows, each with the repository it is work on.

    The repository is the one named, or the one whose clone the export folder is in. A row
    converted again with neither keeps the repository it has.
    """
    settings.require_intake()
    own = _repository(settings, export_folder, repository)
    store.create(folder)
    if settings.categories and not settings.category_field:
        raise settings_module.SettingMissing(
            "Settings file names no intake.category_field; the intake.categories section maps"
            " its values"
        )
    keyed = {sheet.key(kind): category for kind, category in settings.categories.items()}
    documents = export.read(export_folder)
    report = Report(dry_run=dry_run)
    seen: set[str] = set()
    with store.connect(folder):
        facts = records.current().facts
        existing = {
            r["number"]: (
                r["title"],
                r["type"],
                r["reference"],
                r["source_key"],
                r["fields"],
                r["category"] or "",
                r["description"] or "",
                r["requirement_id"] or "",
                r["repository"] or "",
            )
            for r in facts.rows("change_request")
        }
        rows: list[tuple[object, ...]] = []
        for doc in documents:
            if doc.unreadable:
                report.skipped.append((doc.file, "not UTF-8 text"))
                continue
            if not doc.fields:
                report.skipped.append((doc.file, "no field table"))
                continue
            kind = doc.fields.get("Type", "")
            if kind and kind != settings.export_type:
                report.other.append((doc.file, kind))
                continue
            if not kind:
                report.skipped.append((doc.file, "type absent"))
                continue
            number = doc.fields.get(settings.number_field, "").strip()
            if not number:
                report.skipped.append((doc.file, f"no {settings.number_field}"))
                continue
            if number in (".", "..") or len(number) > 100 or any(c in number for c in '/\\:*?"<>|'):
                report.skipped.append(
                    (doc.file, f"{settings.number_field} {number} cannot name a file")
                )
                continue
            if number in seen:
                report.skipped.append((doc.file, f"duplicate of {number}"))
                continue
            seen.add(number)
            category = ""
            if keyed:
                cr_type = doc.fields.get(settings.category_field, "").strip()
                category = keyed.get(sheet.key(cr_type), "")
                if not category:
                    report.skipped.append(
                        (
                            doc.file,
                            f'{settings.category_field} "{cr_type}" is in no line'
                            " of intake.categories",
                        )
                    )
                    continue
            reference = doc.fields.get(settings.reference_field, "").strip()
            mapped = {
                name: doc.fields[name]
                for name in settings.field_map
                if name in doc.fields and name != settings.number_field
            }
            if not reference:
                report.unresolved.append(number)
            current = (
                doc.title,
                kind,
                reference,
                doc.key,
                json.dumps(mapped, sort_keys=True),
                category,
                doc.description,
                doc.fields.get(FORMAL_NUMBER, "").strip() or doc.key,
                own or (existing[number][8] if number in existing else ""),
            )
            if existing.get(number) == current:
                report.unchanged.append(number)
                continue
            report.converted.append(number)
            if not dry_run:
                rows.append(
                    (
                        number,
                        doc.title,
                        kind,
                        reference,
                        doc.key,
                        _now(),
                        current[4],
                        category,
                        current[6],
                        current[7],
                        current[8],
                    )
                )
        if not dry_run:
            for row in rows:
                values: dict[str, object] = dict(zip(CONVERTED, row, strict=True))
                if values["number"] in existing:
                    held = values.pop("number")
                    facts.update("change_request", {"number": held}, values)
                else:
                    facts.add("change_request", [values])
            session = records.current()
            session.load_runs.record(LOADER, _now(), _now(), {"converted": len(report.converted)})
            session.commit()
    return report
