"""The `cm cmdb trial` command: the attributes a trial's records leave unstated."""

from pathlib import Path

from cmdbkit import model, settings
from cmdbkit.trial import gaps as trial
from cmdbkit.records import files
from cmdbkit.report import FOUND, OK, show
from cmdbkit.workbooks.commands import named_types


def show_gaps(found: settings.Settings, folder: Path, names: list[str], as_json: bool) -> int:
    """Print each type's trial records and unstated attributes; exit 1 on any file finding."""
    found_model = model.load(found.model_folder)
    records = files.read(found_model, folder)
    gaps = trial.gaps_of(found_model, records, named_types(found_model, names))
    strays = [f"{f.name}: {f.detail}" for f in records.findings]
    result = {
        "files": strays,
        "types": [{"type": g.type, "records": g.records, "counts": g.counts} for g in gaps],
    }
    show(as_json, result, strays + trial.lines_of(gaps))
    return FOUND if strays else OK
