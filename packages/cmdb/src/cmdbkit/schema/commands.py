"""The `cm cmdb model` commands: describe and check."""

import json
from pathlib import Path

from cmdbkit import model, settings
from cmdbkit.report import FOUND, OK, show
from cmdbkit.schema import check, describe, uaf_rules
from cmdbkit.workbooks.commands import named_types


def describe_types(found: settings.Settings, names: list[str], out: Path, as_json: bool) -> int:
    """Write the page of the named types, refusing a name the schema lacks."""
    found_model = model.load(found.model_folder)
    types = named_types(found_model, names)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(describe.page_of(found_model, types), encoding="utf-8", newline="\n")
    show(
        as_json,
        {"file": str(out), "types": types},
        [f"Wrote {out}: {len(types)} type{'s' if len(types) != 1 else ''}"],
    )
    return OK


def check_model(found: settings.Settings, as_json: bool) -> int:
    """Print each fault in the workspace's schema files; exit 1 when there is one."""
    faults = check.faults_in(found.model_folder)
    lines = [f"{f.type} {f.attribute}".strip() + f": {f.rule}" for f in faults]
    names_file = found.model_folder / uaf_rules.NAMES_FILE
    if names_file.is_file():
        lines.insert(0, uaf_rules.versions_line(json.loads(names_file.read_text(encoding="utf-8"))))
    lines.append(f"{len(faults)} fault{'s' if len(faults) != 1 else ''}" if faults else "no fault")
    show(as_json, [f.__dict__ for f in faults], lines)
    return FOUND if faults else OK
