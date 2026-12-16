"""cm pipeline definitions: each pipeline on the collection that runs ATC, with its pin."""

import json
import re
from collections.abc import Collection, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import signin, table
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.errors import Failure

STAGE = "template: compliance/pipeline.yml@settings"
PIN = re.compile(r"^\s*atcAdditions:\s*['\"]?([0-9][0-9A-Za-z.+-]*)['\"]?\s*$", re.MULTILINE)
NO_ATC = re.compile(r"^\s*runsAtc:\s*false\s*$", re.MULTILINE)
HIGHEST = "highest"
STAGE_DEFAULT = "stage default"
DISABLED = "disabled"


@dataclass(frozen=True)
class DefinitionRow:
    """One pipeline that runs ATC: where it is, its file, and the additions version it takes."""

    project: str
    definition: int
    name: str
    repository: str
    file: str
    branch: str
    pin: str
    extends_stage: bool
    listed: bool
    note: str = ""


def runs_atc(text: str) -> bool:
    """Return whether a pipeline file runs ATC.

    Outcomes: a file that extends the stage runs ATC unless it passes runsAtc false; another file
    runs ATC where it calls atc-lab or names atcWheels.
    """
    if STAGE in text:
        return not NO_ATC.search(text)
    return "atc-lab" in text or "atcWheels" in text


def pin_of(text: str) -> str:
    """Return the additions version a file names or passes to the stage.

    Outcomes: the version where the file sets atcAdditions to one; else the stage's default for a
    file that extends the stage; else highest, the highest wheel in the folder.
    """
    found = PIN.search(text)
    if found:
        return found.group(1)
    return STAGE_DEFAULT if STAGE in text else HIGHEST


def reading_branch(definition: dict[str, Any], branches: Mapping[str, str]) -> str:
    """Return the branch whose file the listing reads.

    Outcomes: the integration branch a settings file names for the repository, its name folded;
    else the pipeline's default branch.
    """
    repository = definition.get("repository") or {}
    named = branches.get(settings_module.folded(str(repository.get("name", ""))))
    return named or str(repository.get("defaultBranch", "")).removeprefix("refs/heads/")


def row(
    project: str,
    definition: dict[str, Any],
    text: str | None,
    note: str,
    listed: Collection[str],
    branch: str | None = None,
) -> DefinitionRow | None:
    """Return a pipeline's row, or None where its file runs no ATC.

    Outcomes: a file that could not be read gets a row with the server's reason and no pin; a
    file that runs no ATC gets no row; a pipeline the server queues no build for notes disabled;
    listed folds the repository's name as the store does.
    """
    repository = definition.get("repository") or {}
    name = str(repository.get("name", ""))
    found = DefinitionRow(
        project=project,
        definition=int(definition["id"]),
        name=str(definition.get("name", "")),
        repository=name,
        file=str((definition.get("process") or {}).get("yamlFilename", "")),
        branch=branch or str(repository.get("defaultBranch", "")).removeprefix("refs/heads/"),
        pin="",
        extends_stage=False,
        listed=settings_module.folded(name) in listed,
        note=note,
    )
    if text is None:
        return found
    if not runs_atc(text):
        return None
    disabled = DISABLED if definition.get("queueStatus") == DISABLED else ""
    return DefinitionRow(
        **{**asdict(found), "pin": pin_of(text), "extends_stage": STAGE in text, "note": disabled}
    )


def listed_repositories(settings: settings_module.Settings, folder: Path) -> dict[str, str]:
    """Return the integration branch of each repository this workspace and those it names list."""
    names = {settings_module.folded(r): b for r, b in settings.repositories()}
    _, workspaces = settings_module.local_kit(folder)
    for other in workspaces.values():
        try:
            found = settings_module.load_app(Path(other))
        except (settings_module.SettingMissing, settings_module.BadSettingsFile, OSError):
            continue
        names |= {settings_module.folded(r): b for r, b in found.repositories()}
    return names


def rows_of(client: Client, listed: Mapping[str, str]) -> list[DefinitionRow]:
    """Return a row for each pipeline of each project on the collection that runs ATC."""
    found = []
    for project in client.project_names():
        for summary in client.definitions(project):
            definition = client.definition(project, int(summary["id"]))
            process = definition.get("process") or {}
            repository = definition.get("repository") or {}
            if process.get("type") != 2:
                if "atc" in str(definition.get("name", "")).casefold():
                    found.append(
                        DefinitionRow(
                            project,
                            int(definition["id"]),
                            str(definition.get("name", "")),
                            str(repository.get("name", "")),
                            "",
                            "",
                            "",
                            False,
                            settings_module.folded(str(repository.get("name", ""))) in listed,
                            "a classic pipeline, with no file to read",
                        )
                    )
                continue
            branch = reading_branch(definition, listed)
            try:
                text = client.file_text(
                    project,
                    str(repository.get("id", "")),
                    str(process.get("yamlFilename", "")),
                    branch,
                )
                note = "" if text is not None else f"no file on {branch}"
            except (CredentialRefused, ServerError) as error:
                text, note = None, str(error)
            made = row(project, definition, text, note, listed, branch)
            if made is not None:
                found.append(made)
    return found


def shown(rows: list[DefinitionRow]) -> list[dict[str, Any]]:
    """Return the rows as the contract's columns."""
    return [
        {
            "Project": r.project,
            "Definition": r.definition,
            "Repository": r.repository,
            "File": r.file,
            "Pin": r.pin,
            "Stage": "yes" if r.extends_stage else "no",
            "Listed": "yes" if r.listed else "no",
            "Note": r.note,
        }
        for r in rows
    ]


def command(settings: settings_module.Settings, as_json: bool) -> tuple[int, str]:
    """List every ATC pipeline on the collection; exit 0, or 1 where the collection is unread."""
    try:
        collection, _ = settings.require_work_tracking()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = signin.token(settings.auth, settings.token_variable)
    if not token:
        raise Failure(signin.missing(settings.auth, settings.token_variable))
    listed = listed_repositories(settings, settings.folder)
    try:
        found = rows_of(Client(collection, token, bearer=signin.bearer(settings.auth)), listed)
    except (CredentialRefused, Unreachable, ServerError) as error:
        return 1, f"Could not read {collection}: {error}"
    if as_json:
        return 0, json.dumps([asdict(r) for r in found], indent=2)
    return 0, table.render(shown(found))
