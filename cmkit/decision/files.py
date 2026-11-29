"""A person's decision, written as one file in its repository's clone."""

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit.errors import Failure

FOLDER = "cm-decisions"
SETTINGS = "settings"
UNSAFE = re.compile(r'[<>:"/\\|?*\s\x00-\x1f]')
DIGITS = 12


class NotAClone(Failure):
    """The folder named as a repository's clone is not a Git repository."""


class OnIntegrationBranch(Failure):
    """The clone has its integration branch out, where no decision is written."""


@dataclass(frozen=True)
class DecisionFile:
    """One decision: its Name, type, attributes, recording, and a received transfer's items."""

    name: str
    type: str
    attributes: dict[str, Any]
    recorded: str
    recorded_by: str
    items: list[dict[str, Any]] = field(default_factory=list)

    def content(self) -> dict[str, Any]:
        """Return the file's fields, as the CMDB module's add reads them."""
        stated: dict[str, Any] = {
            "name": self.name,
            "type": self.type,
            "recorded": self.recorded,
            "recordedBy": self.recorded_by,
            "attributes": self.attributes,
        }
        if self.items:
            stated["items"] = self.items
        return stated

    def text(self) -> str:
        """Return the file's text, two spaces deep."""
        return json.dumps(self.content(), indent=2, ensure_ascii=False) + "\n"


@dataclass(frozen=True)
class Written:
    """Where a decision's file is, and whether this write made it or found it there."""

    path: Path
    outcome: str


def kind_of(type_name: str) -> str:
    """Return a type's name as the first part of a decision's Name, in lower case with hyphens."""
    return "-".join(type_name.lower().split())


def name_of(
    type_name: str, repository: str, attributes: dict[str, Any], items: list[dict[str, Any]]
) -> str:
    """Return a decision's Name: its kind, its repository, and a hash of what was decided."""
    stated: dict[str, Any] = {"type": type_name, "repository": repository, "attributes": attributes}
    if items:
        stated["items"] = items
    digest = hashlib.sha256(
        json.dumps(stated, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return f"{kind_of(type_name)}-{UNSAFE.sub('-', repository.lower())}-{digest[:DIGITS]}"


def decision(
    type_name: str,
    repository: str,
    attributes: dict[str, Any],
    recorded: str,
    recorded_by: str,
    items: list[dict[str, Any]] | None = None,
) -> DecisionFile:
    """Return a decision about a repository, or the settings repository, named by what it says."""
    listed = list(items or [])
    return DecisionFile(
        name_of(type_name, repository, attributes, listed),
        type_name,
        dict(attributes),
        recorded,
        recorded_by,
        listed,
    )


def branch_of(clone: Path) -> str:
    """Return the branch a clone has out, refusing a folder that is not a clone."""
    found = subprocess.run(
        ["git", "-C", str(clone), "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True,
        text=True,
    )
    if found.returncode != 0:
        raise NotAClone(f"{clone} is not a clone of a Git repository")
    return found.stdout.strip()


def write(
    clone: Path, integration_branch: str, made: DecisionFile, dry_run: bool = False
) -> Written:
    """Write a decision's file in the clone's decisions folder, on the branch it has out.

    Outcomes: written, or unchanged where the file is there, kept as it was; NotAClone;
    OnIntegrationBranch with the step to make a branch.
    """
    branch = branch_of(clone)
    if branch == integration_branch:
        raise OnIntegrationBranch(
            f"{clone} has {integration_branch} out. Make a branch for the decision first:"
            f" git -C {clone} switch -c <branch>"
        )
    path = clone / FOLDER / f"{made.name}.json"
    if path.is_file():
        return Written(path, "unchanged")
    if not dry_run:
        path.parent.mkdir(exist_ok=True)
        path.write_text(made.text(), encoding="utf-8", newline="\n")
    return Written(path, "written")
