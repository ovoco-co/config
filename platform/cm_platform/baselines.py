"""The platform baselines, read from the CM database's Baselines, listed and shown."""

import argparse
import json
import os
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

from kitcore import sqlserver as database

from cmkit import settings
from cmkit.api import joined_settings
from cmkit.errors import Failure

Record = dict[str, Any]


@dataclass(frozen=True)
class Baseline:
    """One platform baseline: its Name, kind, whether it changes another, state, and version."""

    name: str
    kind: str
    change: str
    state: str
    version: str
    supersedes: str
    members: tuple[str, ...]
    procedures: tuple[str, ...]
    approval: str


def text(value: Any) -> str:
    """Return a single value as text, an empty string where it states none."""
    return value.strip() if isinstance(value, str) else ""


def names(value: Any) -> tuple[str, ...]:
    """Return the Names a multiple reference lists, as a list or a semicolon string."""
    if isinstance(value, list):
        return tuple(text(v) for v in value if text(v))
    return tuple(n.strip() for n in text(value).split(";") if n.strip())


BASELINES = (
    "SELECT b.name, s.name, st.name, v.name, p.name, d.name FROM [cm].[baseline] b"
    " LEFT JOIN [cm].[system] s ON s.id = b.product_id"
    " LEFT JOIN [cm].[baseline_status] st ON st.id = b.status_id"
    " LEFT JOIN [cm].[version] v ON v.id = b.version_id"
    " LEFT JOIN [cm].[baseline] p ON p.id = b.supersedes_id"
    " LEFT JOIN [cm].[board_decision] d ON d.id = b.board_decision_id"
)
LINKS = {
    "componentInstances": (
        "SELECT b.name, t.name FROM [cm].[baseline__component_instances] l"
        " JOIN [cm].[baseline] b ON b.id = l.source_id"
        " JOIN [cm].[version] t ON t.id = l.target_id ORDER BY b.name, l.position"
    ),
    "documents": (
        "SELECT b.name, t.name FROM [cm].[baseline__documents] l"
        " JOIN [cm].[baseline] b ON b.id = l.source_id"
        " JOIN [cm].[information] t ON t.id = l.target_id ORDER BY b.name, l.position"
    ),
}
VERSIONS = (
    "SELECT v.name, COALESCE(sy.name, so.name, hm.name), v.version_number FROM [cm].[version] v"
    " LEFT JOIN [cm].[system] sy ON sy.id = v.of_system_id"
    " LEFT JOIN [cm].[software] so ON so.id = v.of_software_id"
    " LEFT JOIN [cm].[hardware_model] hm ON hm.id = v.of_hardware_model_id"
)
COLUMNS = ("name", "product", "status", "version", "supersedes", "board_decision")


def records_from(
    rows: list[dict[str, Any]], links: dict[str, list[tuple[str, str]]]
) -> list[Record]:
    """Return each Baseline as a record of CMDB-kit's data files, with its members and documents."""
    found = []
    for row in rows:
        name = text(row.get("name"))
        record: Record = {
            "Name": name,
            "product": text(row.get("product")),
            "status": text(row.get("status")),
            "version": text(row.get("version")),
            "supersedes": text(row.get("supersedes")),
            "boardDecision": text(row.get("board_decision")),
        }
        for attribute, pairs in links.items():
            record[attribute] = [target for source, target in pairs if source == name]
        found.append(record)
    return found


def cm_records(found: settings.Settings, environ: Mapping[str, str]) -> dict[str, list[Record]]:
    """Return the Baselines and the Versions the CM database has, as records of the data files."""
    with database.connect(found.warehouse_place, found.warehouse_cm_database, environ) as linked:
        rows = [dict(zip(COLUMNS, row, strict=True)) for row in database.query(linked, BASELINES)]
        links = {
            attribute: [(str(a), str(b)) for a, b in database.query(linked, text_of)]
            for attribute, text_of in LINKS.items()
        }
        versions = [
            {"Name": text(name), "of": text(of), "versionNumber": text(number)}
            for name, of, number in database.query(linked, VERSIONS)
        ]
    return {"baseline": records_from(rows, links), "version": versions}


def kinds_of(found: settings.Settings) -> dict[str, str]:
    """Return the kind of each platform System, case folded, from the app's platform section."""
    section = found.packages.get("platform")
    if not section:
        raise Failure("The settings file has no platform section; see Platform Section")
    return {
        str(section["fielded_system"]).casefold(): "fielded",
        str(section["lab_system"]).casefold(): "lab",
    }


def baselines_of(records: list[Record], kinds: dict[str, str]) -> list[Baseline]:
    """Return the platform baselines among the Baselines: each Baseline of a System of a kind."""
    found = []
    for record in records:
        kind = kinds.get(text(record.get("product")).casefold())
        if kind is None:
            continue
        supersedes = text(record.get("supersedes"))
        found.append(
            Baseline(
                text(record.get("Name")),
                kind,
                "out-of-band" if supersedes else "quarterly",
                text(record.get("status")).casefold() or "proposed",
                text(record.get("version")),
                supersedes,
                names(record.get("componentInstances")),
                names(record.get("documents")),
                text(record.get("boardDecision")),
            )
        )
    return sorted(found, key=lambda b: (b.kind, b.name.casefold()))


def loaded(args: argparse.Namespace) -> tuple[list[Baseline], dict[str, list[Record]]]:
    """Return the platform baselines the CM database has, with the records they were read from."""
    folder = settings.workspace_folder(args.workspace)
    found = joined_settings(folder, None)
    kinds = kinds_of(found)
    found.require_warehouse()
    records = cm_records(found, os.environ)
    return baselines_of(records["baseline"], kinds), records


def list_command(args: argparse.Namespace) -> tuple[int, str]:
    """List the platform baselines with their kind, change, state, and version."""
    found, _ = loaded(args)
    if args.kind:
        found = [b for b in found if b.kind == args.kind]
    if args.json:
        return 0, json.dumps([asdict(b) for b in found], indent=2)
    lines = ["Baseline | Kind | Change | State | Version"]
    lines += [f"{b.name} | {b.kind} | {b.change} | {b.state} | {b.version}" for b in found]
    return 0, "\n".join(lines if found else [*lines, "No platform baseline"])


def show_command(args: argparse.Namespace) -> tuple[int, str]:
    """Show one platform baseline: its kind, procedures, members, and approval."""
    found, records = loaded(args)
    wanted = next((b for b in found if b.name.casefold() == args.baseline.casefold()), None)
    if wanted is None:
        raise Failure(f"{args.baseline} is no platform baseline in the CM database")
    if args.json:
        return 0, json.dumps(asdict(wanted), indent=2)
    versions = {text(v.get("Name")).casefold(): v for v in records["version"]}
    lines = [
        f"Baseline: {wanted.name}",
        f"Kind: {wanted.kind}, {wanted.change}",
        f"State: {wanted.state}",
        f"Version: {wanted.version}",
    ]
    if wanted.supersedes:
        lines.append(f"Changes: {wanted.supersedes}")
    lines.append(f"Install procedures: {', '.join(wanted.procedures) or 'none named'}")
    lines.append("Member | Of | Version")
    for member in wanted.members:
        held = versions.get(member.casefold(), {})
        lines.append(f"{member} | {text(held.get('of'))} | {text(held.get('versionNumber'))}")
    lines.append(f"Approval: {wanted.approval or 'none recorded'}")
    return 0, "\n".join(lines)
