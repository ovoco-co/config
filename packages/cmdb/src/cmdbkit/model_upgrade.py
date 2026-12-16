"""A workspace's model taken to the kit's: its files replaced, and the kit's list values added."""

import json
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path

from cmdbkit import model, settings, start
from cmdbkit.records import files
from cmdbkit.report import OK, show
from cmdbkit.workbooks import teams

MODEL_FILES = start.MODEL_FILES
REMOVED_FILE = "removed.json"
REMOVED_FOLDER = "removed"


@dataclass
class Upgrade:
    """The types, attributes, and list values the kit adds, and what the workspace has that the
    kit lacks, which an upgrade would lose."""

    types: list[str] = field(default_factory=list)
    attributes: list[str] = field(default_factory=list)
    values: dict[str, list[str]] = field(default_factory=dict)
    lost: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)
    filled: dict[str, list[str]] = field(default_factory=dict)


def attribute_names(found: model.Model) -> set[str]:
    """Return each type's attributes as the type, a period, and the attribute."""
    return {f"{t}.{a}" for t in found.types() for a in found.attributes[t]}


def removed_names(kit: Path) -> set[str]:
    """Return each type and attribute a release of the kit removed, from the kit's list."""
    path = kit / REMOVED_FILE
    releases = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    return {
        name
        for release in releases.values()
        for name in [*release.get("types", []), *release.get("attributes", [])]
    }


def valued(workspace: Path, attribute: str) -> list[str]:
    """Return the Names of the workspace's records that give the attribute a value."""
    type_name, name = attribute.split(".", 1)
    held = workspace / "data" / files.file_of(type_name)
    records = files.parsed(held) if held.is_file() else []
    return [str(r.get("Name")) for r in records if r.get(name) not in (None, "", [])]


def planned(kit: Path, workspace: Path) -> Upgrade:
    """Return what taking the workspace's model to the kit's adds, and what it would lose.

    Outcomes: a type or attribute the kit's list says a release removed is `removed`, with a
    type's data file `kept` for the move; a removed attribute that a record gives a value is
    `lost`, with the record; any other name the kit lacks is `lost`.
    """
    theirs, ours = model.load(kit), model.load(workspace)
    gone = [t for t in ours.types() if t not in theirs.attributes] + [
        a
        for a in attribute_names(ours) - attribute_names(theirs)
        if a.split(".")[0] in theirs.attributes
    ]
    removed = removed_names(kit)
    result = Upgrade(
        types=[t for t in theirs.types() if t not in ours.attributes],
        lost=sorted(n for n in gone if n not in removed),
    )
    for name in sorted(n for n in gone if n in removed):
        if "." in name:
            holding = valued(workspace, name)
            if holding:
                result.lost.append(f"{name} (a value in {', '.join(holding)})")
                continue
        elif (workspace / "data" / files.file_of(name)).is_file():
            result.kept.append(files.file_of(name))
        result.removed.append(name)
    result.attributes = sorted(
        a
        for a in attribute_names(theirs) - attribute_names(ours)
        if a.split(".")[0] in ours.attributes
    )
    result.files = [
        name
        for name in MODEL_FILES
        if (kit / name).is_file()
        and (
            not (workspace / name).is_file()
            or (kit / name).read_bytes() != (workspace / name).read_bytes()
        )
    ]
    for type_name in start.kept(theirs, teams.load(theirs)):
        held = workspace / "data" / files.file_of(type_name)
        have = {str(r.get("Name")) for r in files.parsed(held)} if held.is_file() else set()
        missing = [
            str(r["Name"])
            for r in files.parsed(kit / "data" / files.file_of(type_name))
            if str(r["Name"]) not in have
        ]
        if missing:
            result.values[type_name] = missing
        blanks = [
            f"{r['Name']}.{a}"
            for r in files.parsed(kit / "data" / files.file_of(type_name))
            for a, v in r.items()
            if str(r["Name"]) in have
            and v not in (None, "", [])
            and held_value(workspace, type_name, str(r["Name"]), a) in (None, "", [])
        ]
        if blanks:
            result.filled[type_name] = blanks
    return result


def held_value(workspace: Path, type_name: str, name: str, attribute: str) -> object:
    """Return the value the workspace's list value of the Name gives the attribute, or None."""
    held = workspace / "data" / files.file_of(type_name)
    for record in files.parsed(held) if held.is_file() else []:
        if str(record.get("Name")) == name:
            return record.get(attribute)
    return None


def apply(upgrade: Upgrade, kit: Path, workspace: Path) -> None:
    """Replace the workspace's model files with the kit's, and add the list values it lacks.

    A removed type's data file moves into the model's `removed` folder, so its records are kept.
    """
    for name in upgrade.kept:
        (workspace / REMOVED_FOLDER).mkdir(exist_ok=True)
        shutil.move(workspace / "data" / name, workspace / REMOVED_FOLDER / name)
    for name in MODEL_FILES:
        if (kit / name).is_file():
            shutil.copyfile(kit / name, workspace / name)
    (workspace / "data").mkdir(exist_ok=True)
    for type_name in sorted(set(upgrade.values) | set(upgrade.filled)):
        names = upgrade.values.get(type_name, [])
        held = workspace / "data" / files.file_of(type_name)
        records = files.parsed(held) if held.is_file() else []
        kits = {str(r["Name"]): r for r in files.parsed(kit / "data" / files.file_of(type_name))}
        for blank in upgrade.filled.get(type_name, []):
            name, attribute = blank.rsplit(".", 1)
            for record in records:
                if str(record.get("Name")) == name:
                    record[attribute] = kits[name][attribute]
        records += [
            r
            for r in files.parsed(kit / "data" / files.file_of(type_name))
            if str(r["Name"]) in names
        ]
        held.write_text(
            json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
        )


def upgrade_lines(upgrade: Upgrade) -> list[str]:
    """Return a line for each type, attribute, and list value the upgrade adds, and the totals."""
    lines = [f"{t}: type added" for t in upgrade.types]
    lines += [f"{a}: attribute added" for a in upgrade.attributes]
    lines += [f"{t}: {v}: value added" for t, names in upgrade.values.items() for v in names]
    lines += [f"{t}: {b}: blank filled" for t, blanks in upgrade.filled.items() for b in blanks]
    lines += [f"{name}: replaced" for name in upgrade.files]
    lines += [f"{n}: removed by the kit" for n in upgrade.removed]
    lines += [f"{name}: moved to {REMOVED_FOLDER}" for name in upgrade.kept]
    added = sum(len(v) for v in upgrade.values.values())
    filled = sum(len(v) for v in upgrade.filled.values())
    return [
        *lines,
        f"types {len(upgrade.types)}, attributes {len(upgrade.attributes)}, values {added}, "
        f"files {len(upgrade.files)}, removed {len(upgrade.removed)}, filled {filled}",
    ]


def upgrade_model(found: settings.Settings, dry_run: bool, as_json: bool) -> int:
    """Take the workspace's model to the installed kit's, or with a dry run show what it adds."""
    kit_folder = start.kit_folder(start.kit_places())
    if kit_folder is None:
        raise settings.Refused("The installed kit has no model; install the kit again")
    kit = kit_folder / "schema" / "uaf"
    if kit.resolve() == found.model_folder.resolve():
        raise settings.Refused(
            f"{found.model_folder} is the kit's own model, which an upgrade of the kit brings"
        )
    upgrade = planned(kit, found.model_folder)
    if upgrade.lost:
        raise settings.Refused(
            f"{found.model_folder} has what the kit's model lacks, which an upgrade would lose: "
            + ", ".join(upgrade.lost)
        )
    if not dry_run:
        apply(upgrade, kit, found.model_folder)
    lines = upgrade_lines(upgrade)
    show(
        as_json,
        asdict(upgrade) | {"dry_run": dry_run},
        ["Would add:", *lines] if dry_run else lines,
    )
    return OK
