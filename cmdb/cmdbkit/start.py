"""The CMDB module started in cm-kit's workspace: its section, and the model with its lists."""

import json
import shutil
import sys
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

from cmdbkit import attest, model, settings
from cmdbkit.commands import SECTION
from cmdbkit.records import files
from cmdbkit.tables.plan import kind_of, targets_of
from cmdbkit.workbooks import teams

MODEL = "model"
AGENTS = "AGENTS.md"
# uaf-names.json is the list of UAF 1.3 names the model check holds the model to.
MODEL_FILES = (
    "schema-structure.json",
    "schema-attributes.json",
    teams.FILE,
    attest.FILE,
    "uaf-names.json",
    "removed.json",
)


@dataclass
class Started:
    """The folder, each list type kept with its count, the types left empty, and the parts made."""

    folder: Path
    kept: dict[str, int] = field(default_factory=dict)
    empty: int = 0
    made: list[str] = field(default_factory=list)
    already: bool = False
    sources: dict[str, tuple[object, str]] = field(default_factory=dict)
    file: str = ""


def kept(found: model.Model, found_teams: teams.Teams) -> list[str]:
    """Return the list types that name no type outside the lists, whose records a start keeps."""
    lists = {t for t in found.types() if found_teams.is_lookup(t)}
    while True:
        naming = {
            t
            for t in lists
            for d in found.attributes[t].values()
            if kind_of(d) in ("reference", "references") and not set(targets_of(d)) <= lists
        }
        if not naming:
            return [t for t in found.types() if t in lists]
        lists -= naming


def kit_places() -> list[Path]:
    """Return the places the kit's model can be: beside the package, beside the environment, or
    under the environment's share folder where the kit is installed from its wheel."""
    return [
        Path(__file__).resolve().parent.parent,
        Path(sys.prefix).resolve().parent,
        Path(sys.prefix).resolve() / "share" / "cmdb-kit",
    ]


def kit_folder(places: list[Path]) -> Path | None:
    """Return the first place that is the kit's folder, with its model, or None."""
    return next((p for p in places if (p / "schema" / "uaf" / MODEL_FILES[0]).is_file()), None)


def differences(held: dict[str, Any], given: dict[str, object]) -> list[str]:
    """Return a line for each value given that the cmdb section states otherwise."""
    defaults: dict[str, object] = {"port": 1433, "user": "", "authentication": "sql"}
    found = []
    for line, value in given.items():
        stated = held.get(line, defaults.get(line))
        if value is not None and stated != value:
            found.append(
                f"cmdb.{line}: {json.dumps(stated)} in the settings, {json.dumps(value)} given"
            )
    return found


def quoted(value: str) -> str:
    """Return a value as a TOML string in ASCII, or refuse one with half of a character pair."""
    if any("\ud800" <= c <= "\udfff" for c in value):
        raise settings.Refused(f"{value!a} has a character no settings file can keep")
    escaped = (
        f"\\U{ord(c):08X}" if ord(c) > 0xFFFF or c == "\x7f" else json.dumps(c)[1:-1] for c in value
    )
    return f'"{"".join(escaped)}"'


def section_text(lines: dict[str, object]) -> str:
    """Return the cmdb section a start or an adopt writes, each line as TOML."""

    def value(v: object) -> str:
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, int):
            return str(v)
        return quoted(str(v))

    return f"\n[{SECTION}]\n" + "".join(f"{k} = {value(v)}\n" for k, v in lines.items())


def add_section(workspace: Path, lines: dict[str, object]) -> Path:
    """Add the cmdb section to the file it belongs in, and return that file."""
    path = settings.section_file(workspace)
    held = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    joined = held.rstrip("\n") + "\n" + section_text(lines) if held else section_text(lines)
    path.write_text(joined.lstrip("\n"), encoding="utf-8", newline="\n")
    return path


def agents_text() -> str:
    """Return the rules an assistant reads before it works in the CMDB module's folder."""
    return (resources.files("cmdbkit") / "agents.md").read_text(encoding="utf-8")


def write_agents(folder: Path) -> Path:
    """Write the agent rules into a folder, refusing a folder that has a rules file."""
    path = folder / AGENTS
    if path.exists():
        raise settings.Refused(f"{path} is there already; leave it, or move it away first")
    path.write_text(agents_text(), encoding="utf-8", newline="\n")
    return path


def start(
    model_folder: Path,
    workspace: Path,
    server: str,
    database: str,
    port: int | None = None,
    user: str = "",
    authentication: str | None = None,
) -> Started:
    """Add the cmdb section and each part the module's folder lacks; refuse a differing section."""
    if not (workspace / settings.FILE).is_file():
        raise settings.Refused(
            f"{workspace} has no {settings.FILE}; start the workspace first, with cm record start"
        )
    if not all((model_folder / f).is_file() for f in MODEL_FILES[:2]):
        raise settings.Refused(
            f"No model in {model_folder}: it needs {' and '.join(MODEL_FILES[:2])}"
        )
    given: dict[str, object] = {"server": server, "database": database, "port": port}
    if user:
        given["user"] = user
    if authentication:
        given["authentication"] = authentication
    held = settings.section_of(workspace)
    if held is not None:
        found_lines = differences(held, given)
        if found_lines:
            raise settings.Refused(
                "\n  ".join(
                    [
                        f"The {SECTION} section differs from the values given; nothing changed",
                        *found_lines,
                    ]
                )
            )
    folder = settings.module_folder(workspace)
    made = Started(folder)
    if held is None:
        lines = {k: v for k, v in given.items() if v not in (None, "")}
        made.file = str(add_section(workspace, lines))
        made.made.append(SECTION)
    if not (folder / MODEL).exists():
        folder.mkdir(parents=True, exist_ok=True)
        copy_model(model_folder, folder, made)
    if not (folder / AGENTS).exists():
        folder.mkdir(parents=True, exist_ok=True)
        write_agents(folder)
        made.made.append(AGENTS)
    made.already = not made.made
    return made


def copy_model(model_folder: Path, folder: Path, made: Started) -> None:
    """Copy the kit's model into the folder with the list types' records and no other record."""
    found = model.load(model_folder)
    lists = kept(found, teams.load(found))
    records = files.read(found, model_folder / "data").records
    data = folder / MODEL / "data"
    data.mkdir(parents=True)
    for name_of_file in MODEL_FILES:
        if (model_folder / name_of_file).is_file():
            shutil.copyfile(model_folder / name_of_file, folder / MODEL / name_of_file)
    for type_name in lists:
        source = model_folder / "data" / files.file_of(type_name)
        if source.is_file():
            shutil.copyfile(source, data / source.name)
        made.kept[type_name] = len(records[type_name])
    made.empty = len(found.types()) - len(lists)
    made.made.append(MODEL)


def lines_of(made: Started) -> list[str]:
    """Return what a start made: the section, each list kept with its count, and the parts."""
    if made.already:
        return [f"{made.folder} is already started; nothing changed"]
    lines = [f"Started {made.folder}"]
    if SECTION in made.made:
        lines.append(f"  Added the {SECTION} section to {made.file}")
        lines += [f"  {line}: {value}, {source}" for line, (value, source) in made.sources.items()]
    if MODEL in made.made:
        lines += [f"  {type_name}: {count}" for type_name, count in made.kept.items()]
        lines.append(f"Kept {len(made.kept)} list types; left empty {made.empty} types to fill")
    if AGENTS in made.made:
        lines.append(f"  Wrote {made.folder / AGENTS}")
    return lines
