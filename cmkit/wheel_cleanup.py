"""The wheel cleanup: the wheels of a folder that no pin, requirement, or newest version uses."""

import re
import subprocess
import tempfile
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from kitcore import pin as kitpin
from kitcore import wheels as kitwheels

from cmkit import pin as pin_module
from cmkit import workspace as workspace_module

NEWEST = "newest"
EXACT = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)\s*==\s*([^\s;,]+)")


@dataclass
class Plan:
    """One folder's wheels: each kept with its reason, and each that nothing uses."""

    folder: Path
    kept: list[tuple[Path, str]] = field(default_factory=list)
    unused: list[Path] = field(default_factory=list)


def _parts(path: Path) -> tuple[str, str] | None:
    """Return a wheel file's distribution name and version, or None for a file that is none."""
    parts = path.stem.split("-")
    if len(parts) < 5:
        return None
    return kitwheels.canonical(parts[0]), parts[1]


def _requires(path: Path) -> list[tuple[str, str]]:
    """Return each distribution and version a wheel requires exactly, from its METADATA."""
    try:
        with zipfile.ZipFile(path) as archive:
            name = next(n for n in archive.namelist() if n.endswith(".dist-info/METADATA"))
            text = archive.read(name).decode("utf-8", "replace")
    except (zipfile.BadZipFile, StopIteration, OSError):
        return []
    found = []
    for line in text.splitlines():
        if line.startswith("Requires-Dist:"):
            matched = EXACT.match(line.removeprefix("Requires-Dist:").strip())
            if matched:
                found.append((kitwheels.canonical(matched.group(1)), matched.group(2)))
    return found


def pinned(pins: Mapping[str, kitpin.Pin]) -> dict[str, dict[str, str]]:
    """Return each pinned distribution's versions, each with the names of what pins it."""
    found: dict[str, dict[str, list[str]]] = {}
    for owner, pin in pins.items():
        for name, version in [(pin.kit, pin.version), *pin.modules.items()]:
            found.setdefault(kitwheels.canonical(name), {}).setdefault(version, []).append(owner)
    return {
        name: {version: "pinned by " + ", ".join(owners) for version, owners in versions.items()}
        for name, versions in found.items()
    }


def builds_pin(folder: Path, branch: str) -> kitpin.Pin | None:
    """Return the pin on the settings branch of the clone the folder is, or None.

    Outcomes: the pin of workspace.toml on the branch as the server has it, its commits fetched
    first; None where the folder is no clone, or the branch has no workspace.toml.
    """
    if not (folder / ".git").exists():
        return None
    subprocess.run(["git", "-C", str(folder), "fetch", "-q", "origin"], capture_output=True)
    shown = subprocess.run(
        ["git", "-C", str(folder), "show", f"origin/{branch}:{workspace_module.WORKSPACE_FILE}"],
        capture_output=True,
        text=True,
    )
    if shown.returncode != 0:
        return None
    with tempfile.TemporaryDirectory() as other:
        workspace_module.workspace_file(Path(other)).write_text(
            shown.stdout, encoding="utf-8", newline="\n"
        )
        return pin_module.pin_of(Path(other))


def plan(folder: Path, kept: Mapping[str, Mapping[str, str]]) -> Plan:
    """Return the folder's plan: the newest of each distribution, the pinned, and their needs.

    Outcomes: a wheel is kept where it is the newest version of its distribution, where a
    pin names its version, or where a kept wheel requires its version exactly; each other
    wheel is unused; a file whose name is no wheel's is left out of both.
    """
    wheels = {path: parts for path in sorted(folder.glob("*.whl")) if (parts := _parts(path))}
    newest: dict[str, str] = {}
    for name, version in wheels.values():
        if name not in newest or kitpin.version_key(version) > kitpin.version_key(newest[name]):
            newest[name] = version
    reasons: dict[Path, str] = {}
    for path, (name, version) in wheels.items():
        pin = {kitwheels.canonical(n): v for n, v in kept.items()}.get(name, {})
        if version in pin:
            reasons[path] = pin[version]
        elif newest[name] == version:
            reasons[path] = NEWEST
    pending = list(reasons)
    while pending:
        path = pending.pop()
        owner, owner_version = wheels[path]
        for name, version in _requires(path):
            for other, parts in wheels.items():
                if parts == (name, version) and other not in reasons:
                    reasons[other] = f"required by {owner} {owner_version}"
                    pending.append(other)
    found = Plan(folder)
    for path in wheels:
        if path in reasons:
            found.kept.append((path, reasons[path]))
        else:
            found.unused.append(path)
    return found


def delete(found: Plan) -> None:
    """Delete each unused wheel of the plan."""
    for path in found.unused:
        path.unlink()


def _count(n: int) -> str:
    return f"{n} wheel" if n == 1 else f"{n} wheels"


def text(plans: list[Plan], deleted: bool) -> str:
    """Return each folder's wheels, the unused first, then the kept with their reasons."""
    lines: list[str] = []
    for found in plans:
        lines.append(f"Folder: {found.folder}")
        width = max((len(p.name) for p, _ in found.kept), default=0)
        width = max([width, *(len(p.name) for p in found.unused)])
        lines += [f"  {p.name:<{width}}  unused" for p in found.unused]
        lines += [f"  {p.name:<{width}}  kept, {reason}" for p, reason in found.kept]
    total = sum(len(f.unused) for f in plans)
    if deleted:
        lines.append(f"Deleted {_count(total)}")
    else:
        lines.append(f"Would delete {_count(total)}. Run with --delete to delete them")
    return "\n".join(lines)
