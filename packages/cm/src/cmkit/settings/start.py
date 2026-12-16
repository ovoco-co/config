"""The settings files cm record start writes: the app's file, and this computer's."""

import json
from pathlib import Path

from cmkit import layout
from cmkit.settings.model import SettingsFileExists

START_LINES = (
    ("workspace", "name"),
    ("workspace", "network"),
    ("work_tracking", "collection"),
    ("work_tracking", "token_variable"),
)


def _toml_text(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def start_text(
    values: dict[str, str],
    repositories: list[tuple[str, str, str]] | None = None,
    projects: dict[str, str] | None = None,
) -> str:
    """Return the app's file for the start lines: its sections, and an entry per repository.

    Outcomes: an entry under repositories for each repository, with its project and its
    integration branch, the repository and branch values the first; the first is the settings
    repository, which a one-repository setup's product repository may be. Each repository's
    lines are the entry's until the team brings it a cm-repository.toml.
    """
    sections: list[str] = []
    for section in dict.fromkeys(name for name, _ in START_LINES):
        lines = [
            f"{line} = {_toml_text(values[line])}\n"
            for name, line in START_LINES
            if name == section and values.get(line)
        ]
        if lines:
            sections.append(f"[{section}]\n" + "".join(lines))
    listed = list(repositories or [])
    if not listed and values.get("repository"):
        listed = [(values["repository"], values.get("integration_branch", ""), "")]
    if listed:
        sections.append(f"[settings]\nrepository = {_toml_text(listed[0][0])}\n")
    for repository, branch, _ in listed:
        project = (projects or {}).get(repository) or values.get("project", "")
        sections.append(
            f"[repositories.{_toml_text(repository)}]\n"
            f"project = {_toml_text(project)}\n"
            f"integration_branch = {_toml_text(branch)}\n"
        )
    return "\n".join(["format = 2\n", *sections])


def local_text(repositories: list[tuple[str, str, str]]) -> str:
    """Return this computer's file: the clone of each repository start was given one of."""
    clones = [(name, clone) for name, _, clone in repositories if clone]
    if not clones:
        return ""
    return "format = 1\n\n[clones]\n" + "".join(
        f"{_toml_text(name)} = {_toml_text(clone)}\n" for name, clone in clones
    )


def write_start(folder: Path, text: str, local: str = "") -> Path:
    """Write the app's file, and the local file where there's one, as UTF-8 with newline ends.

    Raises SettingsFileExists for an app's file there already; a local file there is kept.
    """
    path = layout.settings_file(folder)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except FileExistsError as error:
        raise SettingsFileExists(f"{path} exists; start never writes over it") from error
    local_path = layout.local_file(folder)
    if local and not local_path.exists():
        local_path.write_text(local, encoding="utf-8", newline="\n")
    return path
