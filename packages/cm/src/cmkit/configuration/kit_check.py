"""The kit's part of cm settings check: the installed wheels, and each listed workspace's pin."""

from dataclasses import dataclass
from pathlib import Path

from kitcore import pin as kitpin
from kitcore import wheels as kitwheels
from kitcore.formats import FormatFault

from cmkit import layout, table
from cmkit import pin as pin_module
from cmkit import settings as settings_module
from cmkit.configuration.check import Fault


@dataclass(frozen=True)
class Listed:
    """A workspace the check reports: its name, folder, pinned version, and environment."""

    name: str
    folder: Path
    version: str
    built: bool
    problem: str = ""


def _listed_one(name: str, folder: Path) -> Listed:
    try:
        pin = pin_module.pin_of(folder)
    except (kitpin.BadPin, FormatFault) as error:
        return Listed(name, folder, "", False, str(error))
    if pin is None:
        return Listed(name, folder, "", False)
    if pin.kit != pin_module.KIT:
        return Listed(name, folder, "", False, pin_module.other_kit(folder, pin))
    built = pin_module.program(pin_module.environment_of(folder, pin.version)).is_file()
    return Listed(name, folder, pin.version, built)


def listed(folder: Path, named: dict[str, str]) -> list[Listed]:
    """Return this workspace, then each workspace the local file names, with its pin."""
    found = [_listed_one(folder.name, folder)]
    found += [_listed_one(name, Path(text)) for name, text in named.items()]
    return found


def faults(
    wheels: Path | None,
    findings: list[kitwheels.Finding],
    workspaces: list[Listed],
    named: str = "",
) -> list[Fault]:
    """Return the check's faults of the installed wheels and the listed workspaces' pins.

    Outcomes: Not checked with no wheel folder, or one named that is not a folder; Changed
    wheel; Bad wheel; Not in wheel folder; Bad pin; No pin; No environment.
    """
    found: list[Fault] = []
    if wheels is None:
        reason = (
            f"The wheel folder {named} is not a folder"
            if named
            else f"{layout.LOCAL_FILE} names no wheel folder"
        )
        found.append(
            Fault("kit", "Not checked", "kit.wheels", f"{reason}, so the wheels are not checked")
        )
    for f in findings:
        if f.state == kitwheels.CHANGED:
            found.append(Fault(f.name, "Changed wheel", f.wheel, ", ".join(f.changed)))
        elif f.state == kitwheels.UNREADABLE:
            found.append(
                Fault(f.name, "Bad wheel", f.wheel, "the wheel is no zip file, or has no RECORD")
            )
        elif f.state == kitwheels.MISSING:
            found.append(
                Fault(
                    f.name,
                    "Not in wheel folder",
                    f"{f.name} {f.version}",
                    "installed, with no wheel of its name and version in the folder",
                )
            )
    for w in workspaces:
        if w.problem:
            found.append(Fault(w.name, "Bad pin", "workspace.toml", w.problem))
        elif not w.version:
            found.append(
                Fault(
                    w.name,
                    "No pin",
                    "workspace.toml",
                    f"{w.folder} has no workspace.toml, so it runs the kit that is called",
                )
            )
        elif not w.built:
            found.append(
                Fault(
                    w.name,
                    "No environment",
                    f"{pin_module.KIT} {w.version}",
                    f"Run cm workspace environment in {w.folder}",
                )
            )
    return found


def listed_text(workspaces: list[Listed]) -> str:
    """Return the table of each listed workspace's pin and environment."""
    rows = [
        {
            "Workspace": w.name,
            "Folder": str(w.folder),
            "Kit": f"{pin_module.KIT} {w.version}" if w.version else "no pin",
            "Environment": "built" if w.built else ("not built" if w.version else ""),
        }
        for w in workspaces
    ]
    return table.render(rows)


def check(folder: Path) -> tuple[list[Fault], list[Listed]]:
    """Return the faults of the installed wheels and the listed workspaces, and the list."""
    text, named = settings_module.local_kit(folder)
    workspaces = listed(folder, named)
    wheels = Path(text) if text and Path(text).is_dir() else None
    findings: list[kitwheels.Finding] = []
    if wheels is not None:
        others = [
            pin_module.environment_of(w.folder, w.version)
            for w in workspaces
            if w.built and w.version
        ]
        seen: set[tuple[str, str, str]] = set()
        for f in pin_module.wheel_findings(wheels, None) + pin_module.wheel_findings(
            wheels, others
        ):
            if (f.name, f.version, f.state) not in seen:
                seen.add((f.name, f.version, f.state))
                findings.append(f)
    return faults(wheels, findings, workspaces, text), workspaces
