"""The `cm cmdb attest list` command: the records whose attestation is due."""

from datetime import date
from pathlib import Path

from cmdbkit import model, settings
from cmdbkit.batch.run import batch_types
from cmdbkit.records import attestation as attest
from cmdbkit.records import files
from cmdbkit.report import FOUND, OK, show
from cmdbkit.workbooks.commands import plural


def list_due(
    found: settings.Settings,
    team: str | None,
    names: list[str] | None,
    source: Path | None,
    as_json: bool,
) -> int:
    """Print each record whose attestation is due, with its last one; exit 1 on any."""
    found_model = model.load(found.model_folder)
    label, types = batch_types(found_model, team, names)
    records = (
        files.read_over(found_model, source, found.data_folder)
        if source
        else files.read(found_model, found.data_folder)
    ).records
    cycles = attest.load(found.model_folder)
    due = attest.due(found_model, records, types, cycles, date.today())
    lines = [
        f"{d.type} {d.name}: "
        + (
            f"last {d.last.action.lower()} {d.last.at[:10]} by {d.last.by}"
            if d.last
            else "never attested"
        )
        + f"; cycle {d.cycle} days; "
        + (f"owner {d.owner}" if d.owner else f"no owner, to {d.team}")
        for d in due
    ]
    held = sum(len(records.get(t, [])) for t in types)
    unowned = sum(1 for d in due if not d.owner)
    lines.append(
        f"{label}: {plural(len(due), 'record')} of {held} due for attestation, "
        f"{unowned} with no owner"
    )
    result = [
        {
            "type": d.type,
            "name": d.name,
            "cycle": d.cycle,
            "last": d.last.__dict__ if d.last else None,
            "owner": d.owner,
            "team": d.team,
        }
        for d in due
    ]
    show(as_json, result, lines)
    return FOUND if due else OK
