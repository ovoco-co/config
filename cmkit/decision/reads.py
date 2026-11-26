"""A person's decisions, read entered in the CM database, merged, or written in a clone."""

import json
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from kitcore import sqlserver as database

from cmkit.decision.files import FOLDER, DecisionFile
from cmkit.errors import Failure
from cmkit.warehouse import catalog

ENTERED, MERGED, WRITTEN = "entered", "merged", "written"
STAMPS = ("id", "name", "created_at", "updated_at")
RECORDED, RECORDED_BY = "recordedAt", "recordedByAsWritten"
SCHEMA = "cm"


class BadFile(Failure):
    """A file in a decisions folder is not a decision file."""


class Server(Protocol):
    """The part of the server's client the reads use."""

    def folder_files(self, project: str, repository_id: str, path: str, branch: str) -> list[str]:
        """Return the paths of the files in a folder on the branch."""

    def file_text(self, project: str, repository_id: str, path: str, branch: str) -> str | None:
        """Return a file's text on the branch."""


@dataclass(frozen=True)
class Read:
    """One decision, its state, and the repository it is about."""

    decision: DecisionFile
    state: str
    repository: str


def parsed(text: str, where: str) -> DecisionFile:
    """Return the decision a file's text states, refusing text that is not a decision file."""
    try:
        stated = json.loads(text)
        return DecisionFile(
            str(stated["name"]),
            str(stated["type"]),
            dict(stated["attributes"]),
            str(stated["recorded"]),
            str(stated["recordedBy"]),
            list(stated.get("items", [])),
        )
    except (ValueError, KeyError, TypeError) as error:
        raise BadFile(f"{where} is not a decision file: {error}") from error


def merged(server: Server, project: str, repository_id: str, branch: str) -> list[DecisionFile]:
    """Return the decisions in the decisions folder on the server's integration branch."""
    found = []
    for path in server.folder_files(project, repository_id, f"/{FOLDER}", branch):
        if path.endswith(".json"):
            text = server.file_text(project, repository_id, path, branch)
            if text is not None:
                found.append(parsed(text, path))
    return found


def git(clone: Path, *words: str) -> str:
    """Return the output of a Git command run in the clone."""
    return subprocess.run(
        ["git", "-C", str(clone), *words], check=True, capture_output=True, text=True
    ).stdout


def on_ref(clone: Path, ref: str) -> list[DecisionFile]:
    """Return the decisions in the decisions folder at a branch or a remote branch of the clone."""
    listed = (
        git(clone, "ls-tree", "--name-only", f"{ref}:{FOLDER}") if has_folder(clone, ref) else ""
    )
    return [
        parsed(git(clone, "show", f"{ref}:{FOLDER}/{name}"), f"{ref}:{FOLDER}/{name}")
        for name in listed.split()
        if name.endswith(".json")
    ]


def has_folder(clone: Path, ref: str) -> bool:
    """Return whether the branch has a decisions folder."""
    return (
        subprocess.run(
            ["git", "-C", str(clone), "cat-file", "-e", f"{ref}:{FOLDER}"], capture_output=True
        ).returncode
        == 0
    )


def written(clone: Path, merged_names: set[str]) -> list[DecisionFile]:
    """Return the decisions on the clone's branches and working tree that are not merged."""
    found: dict[str, DecisionFile] = {}
    for branch in git(clone, "for-each-ref", "--format=%(refname:short)", "refs/heads").split():
        for each in on_ref(clone, branch):
            found.setdefault(each.name, each)
    folder = clone / FOLDER
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        each = parsed(path.read_text(encoding="utf-8"), str(path))
        found.setdefault(each.name, each)
    return [d for name, d in sorted(found.items()) if name not in merged_names]


def table_of(type_name: str) -> str:
    """Return the CM table of a type: its name in lower case, its words joined by underscores."""
    return "_".join(type_name.lower().split())


def attribute_of(column: str) -> str:
    """Return the attribute a column keeps, in the model's spelling."""
    head, *rest = column.removesuffix("_id").split("_")
    return head + "".join(word.capitalize() for word in rest)


def from_row(
    type_name: str, listed: catalog.Listed, row: dict[str, Any], names: dict[str, dict[int, str]]
) -> DecisionFile:
    """Return the decision a CM table's row states, each reference as the Name it names."""
    attributes: dict[str, Any] = {}
    for column in listed.columns:
        value = row.get(column)
        if column in STAMPS or value is None:
            continue
        target = listed.references.get(column)
        attributes[attribute_of(column)] = names.get(target, {}).get(value) if target else value
    recorded = str(attributes.pop(RECORDED, ""))
    by = str(attributes.pop(RECORDED_BY, ""))
    return DecisionFile(str(row["name"]), type_name, attributes, recorded, by)


def joined(
    entered: list[DecisionFile],
    merged_files: list[DecisionFile],
    written_files: list[DecisionFile],
    repository: str,
) -> list[Read]:
    """Return each decision once, entered before merged before written where they share a Name."""
    found: dict[str, Read] = {}
    for state, listed in ((ENTERED, entered), (MERGED, merged_files), (WRITTEN, written_files)):
        for each in listed:
            found.setdefault(each.name, Read(each, state, repository))
    return list(found.values())


def when(found: Read) -> datetime:
    """Return when a decision was recorded, the earliest time where it states none."""
    try:
        return datetime.fromisoformat(found.decision.recorded)
    except ValueError:
        return datetime.min.replace(tzinfo=datetime.now().astimezone().tzinfo)


def root_of(found: Read, by_name: dict[str, Read]) -> str:
    """Return the Name of the first record of the chain a decision is part of."""
    name, seen = found.decision.name, {found.decision.name}
    while (earlier := by_name.get(name)) and (
        before := earlier.decision.attributes.get("supersedes")
    ):
        if str(before) in seen:
            break
        name = str(before)
        seen.add(name)
    return name


def in_effect(found: list[Read]) -> list[Read]:
    """Return the newest record of each chain of decisions, by type."""
    newest: dict[tuple[str, str], Read] = {}
    by_name = {r.decision.name: r for r in found}
    for each in found:
        key = (each.decision.type, root_of(each, by_name))
        if key not in newest or when(each) > when(newest[key]):
            newest[key] = each
    return list(newest.values())


def entered(connection: Any, types: list[str]) -> list[DecisionFile]:
    """Return the decisions of the types the CM database's tables have, read with SELECT alone."""
    listing = catalog.listing_of(catalog.rows_of(connection, SCHEMA))
    names: dict[str, dict[int, str]] = {}
    found = []
    for type_name in types:
        table = table_of(type_name)
        listed = listing.tables.get(table)
        if listed is None:
            continue
        for target in set(listed.references.values()) - set(names):
            names[target] = dict(
                database.query(connection, f"SELECT [id], [name] FROM [{SCHEMA}].[{target}]")
            )
        columns = list(listed.columns)
        selected = ", ".join(f"[{c}]" for c in columns)
        for row in database.query(connection, f"SELECT {selected} FROM [{SCHEMA}].[{table}]"):
            found.append(from_row(type_name, listed, dict(zip(columns, row, strict=True)), names))
    return found
