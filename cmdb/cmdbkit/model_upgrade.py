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


@dataclass
class Upgrade:
    """The types, attributes, and list values the kit adds, and what the workspace has that the
    kit lacks, which an upgrade would lose."""

    types: list[str] = field(default_factory=list)
    attributes: list[str] = field(default_factory=list)
    values: dict[str, list[str]] = field(default_factory=dict)
    lost: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)


def attribute_names(found: model.Model) -> set[str]:
    """Return each type's attributes as the type, a period, and the attribute."""
    return {f"{t}.{a}" for t in found.types() for a in found.attributes[t]}


def planned(kit: Path, workspace: Path) -> Upgrade:
    """Return what taking the workspace's model to the kit's adds, and what it would lose."""
    theirs, ours = model.load(kit), model.load(workspace)
    result = Upgrade(
        types=[t for t in theirs.types() if t not in ours.attributes],
        lost=sorted(
            [t for t in ours.types() if t not in theirs.attributes]
            + [
                a
                for a in attribute_names(ours) - attribute_names(theirs)
                if a.split(".")[0] in theirs.attributes
            ]
        ),
    )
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
    return result


def apply(upgrade: Upgrade, kit: Path, workspace: Path) -> None:
    """Replace the workspace's model files with the kit's, and add the list values it lacks."""
    for name in MODEL_FILES:
        if (kit / name).is_file():
            shutil.copyfile(kit / name, workspace / name)
    (workspace / "data").mkdir(exist_ok=True)
    for type_name, names in upgrade.values.items():
        held = workspace / "data" / files.file_of(type_name)
        records = files.parsed(held) if held.is_file() else []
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
    lines += [f"{name}: replaced" for name in upgrade.files]
    added = sum(len(v) for v in upgrade.values.values())
    return [
        *lines,
        f"types {len(upgrade.types)}, attributes {len(upgrade.attributes)}, values {added}, "
        f"files {len(upgrade.files)}",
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
