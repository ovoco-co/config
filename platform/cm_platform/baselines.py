"""The platform baselines, read from a folder of CMDB-kit records, listed and shown."""

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from cmkit import settings
from cmkit.cli import joined_settings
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


def read(folder: Path, type_file: str) -> list[Record]:
    """Return the records of one type's data file in the folder, none where it is absent."""
    path = folder / f"{type_file}.json"
    if not path.is_file():
        return []
    found = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(found, list):
        raise Failure(f"{path} is not a list of records")
    return [r for r in found if isinstance(r, dict)]


def kinds_of(found: settings.Settings) -> dict[str, str]:
    """Return the kind of each platform System, case folded, from the app's platform section."""
    section = found.packages.get("platform")
    if not section:
        raise Failure("The settings file has no platform section; see Platform Section")
    return {
        str(section["fielded_system"]).casefold(): "fielded",
        str(section["lab_system"]).casefold(): "lab",
    }


def baselines_of(folder: Path, kinds: dict[str, str]) -> list[Baseline]:
    """Return the platform baselines in the folder: each Baseline of a System of a kind."""
    if not folder.is_dir():
        raise Failure(f"No folder of records: {folder}")
    found = []
    for record in read(folder, "baseline"):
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


def loaded(args: argparse.Namespace) -> tuple[list[Baseline], Path]:
    """Return the platform baselines of the folder the arguments name, with the folder."""
    folder = settings.workspace_folder(args.workspace)
    found = joined_settings(folder, None)
    source = Path(args.source)
    return baselines_of(source, kinds_of(found)), source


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
    found, source = loaded(args)
    wanted = next((b for b in found if b.name.casefold() == args.baseline.casefold()), None)
    if wanted is None:
        raise Failure(f"{args.baseline} is no platform baseline in {source}")
    if args.json:
        return 0, json.dumps(asdict(wanted), indent=2)
    versions = {text(v.get("Name")).casefold(): v for v in read(source, "version")}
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
