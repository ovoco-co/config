"""An old CMDB workspace moved into cm-kit's: its settings as the cmdb section, and its folders.

Before cm-kit 0.22.0 the CMDB module kept a workspace of its own, with a settings file of its own.
The adopt writes that file's database, model, and library lines as the cmdb section of cm-kit's
settings, and moves the model, the trial, and the output into the module's folder in cm-kit's
workspace. It refuses where the old file states a network or a CM database that cm-kit's settings
state otherwise, and it leaves the old folder in place for the lead to back up and remove.
"""

import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmdbkit import settings, start
from cmdbkit.commands import SECTION

# The old file's database lines, each with the cmdb section's name for it.
DATABASE_LINES = {
    "server": "server",
    "port": "port",
    "name": "database",
    "authentication": "authentication",
    "user": "user",
    "password_variable": "password_variable",
    "rebuildable": "rebuildable",
    "backup_folder": "backup_folder",
    "rebuild_user": "rebuild_user",
    "rebuild_password_variable": "rebuild_password_variable",
    "certificate": "certificate",
}
# The old workspace's folders the module keeps, which move into its folder; the old filled manual,
# under output, is left, since cm record manual fills the module's pages again.
MOVED = ("model", "trial", "output")
LEFT = ("output/manual",)


@dataclass
class Adopted:
    """The section written, the folders moved, and the file the section went in."""

    lines: dict[str, Any] = field(default_factory=dict)
    moved: list[str] = field(default_factory=list)
    file: str = ""
    folder: str = ""
    dry_run: bool = False


def section_lines(old: Path) -> dict[str, Any]:
    """Return the cmdb section the old workspace's settings file states."""
    raw = settings.read(old / settings.FILE)
    database = raw.get("database")
    if not isinstance(database, dict) or "server" not in database or "name" not in database:
        raise settings.Refused(
            f"{old / settings.FILE} is not an old CMDB workspace's file: it lacks database.server"
            " or database.name"
        )
    lines: dict[str, Any] = {
        DATABASE_LINES[k]: v for k, v in database.items() if k in DATABASE_LINES
    }
    model = raw.get("model", {})
    if isinstance(model, dict):
        for line in ("folder", "data"):
            if line in model:
                lines["model" if line == "folder" else "data"] = _moved(old, str(model[line]))
    library = raw.get("library", {})
    if isinstance(library, dict) and "folder" in library:
        lines["library"] = str(library["folder"])
    return lines


def _moved(old: Path, given: str) -> str:
    """Return a folder line as it reads once moved: a folder in the old workspace stays relative."""
    path = Path(given)
    if not path.is_absolute():
        return given
    try:
        return path.relative_to(old).as_posix()
    except ValueError:
        return given


def differences(workspace: Path, old: Path, lines: dict[str, Any]) -> list[str]:
    """Return each value the old file states that cm-kit's settings state otherwise."""
    shared = settings.read(workspace / settings.FILE)
    found = []
    own = shared.get("workspace", {}) if isinstance(shared.get("workspace"), dict) else {}
    held = settings.read(old / settings.FILE).get("workspace", {})
    if isinstance(held, dict) and own.get("network") and held.get("network"):
        if str(held["network"]) != str(own["network"]):
            found.append(
                f"workspace.network: {held['network']} in {old}, {own['network']} in {workspace}"
            )
    warehouse = shared.get("warehouse", {}) if isinstance(shared.get("warehouse"), dict) else {}
    for mine, theirs in (("cm_database", "database"), ("server", "server")):
        stated = warehouse.get(mine)
        if stated and str(stated).casefold() != str(lines.get(theirs, "")).casefold():
            found.append(
                f"{SECTION}.{theirs}: {lines.get(theirs)} in {old}, warehouse.{mine} {stated}"
                f" in {workspace}"
            )
    return found


def adopt(workspace: Path, old: Path, dry_run: bool) -> Adopted:
    """Write the old workspace's settings as the cmdb section and move its folders in.

    Refused where the workspace has the section already, where the old folder is no old CMDB
    workspace, where a value differs from cm-kit's settings, and where a folder it would move
    is in the module's folder already.
    """
    if not (workspace / settings.FILE).is_file():
        raise settings.Refused(
            f"{workspace} has no {settings.FILE}; give cm-kit's workspace with --workspace"
        )
    if settings.started(workspace):
        raise settings.Refused(f"{workspace} has a {SECTION} section already; nothing changed")
    lines = section_lines(old)
    found = differences(workspace, old, lines)
    if found:
        raise settings.Refused(
            "\n  ".join(
                ["The old workspace differs from cm-kit's settings; nothing changed", *found]
            )
        )
    folder = settings.module_folder(workspace)
    moving = [name for name in MOVED if (old / name).exists()]
    there = [name for name in moving if (folder / name).exists()]
    if there:
        raise settings.Refused(
            f"{folder} has {', '.join(there)} already; move it away first, then adopt again"
        )
    done = Adopted(lines=lines, moved=moving, folder=str(folder), dry_run=dry_run)
    done.file = str(settings.section_file(workspace))
    if dry_run:
        return done
    folder.mkdir(parents=True, exist_ok=True)
    for name in moving:
        shutil.move(str(old / name), str(folder / name))
    for left in LEFT:
        stale = folder / left
        if stale.exists():
            (old / left).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(stale), str(old / left))
    start.add_section(workspace, lines)
    if not (folder / start.AGENTS).exists():
        start.write_agents(folder)
    return done


def lines_of(done: Adopted) -> list[str]:
    """Return what an adopt did, or would do, for a person."""
    would = "Would" if done.dry_run else "Did"
    lines = [f"{would} add the {SECTION} section to {done.file}:"]
    lines += [f"  {k} = {v}" for k, v in done.lines.items()]
    lines += [f"{would} move {name} into {done.folder}" for name in done.moved]
    if done.dry_run:
        return [*lines, "Dry run: nothing changed"]
    return [
        *lines,
        "The old folder keeps its settings file. Back it up, check the copy, then remove it.",
    ]
