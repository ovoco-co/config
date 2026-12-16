"""The settings file cm record start writes."""

import json
from pathlib import Path

from cmkit import layout
from cmkit.settings.model import SettingsFileExists

START_LINES = (
    ("workspace", "name"),
    ("workspace", "network"),
    ("work_tracking", "collection"),
    ("work_tracking", "project"),
    ("work_tracking", "token_variable"),
    ("code", "repository"),
    ("code", "integration_branch"),
)


def start_text(
    values: dict[str, str],
    repositories: list[tuple[str, str, str]] | None = None,
    projects: dict[str, str] | None = None,
) -> str:
    """Return the settings file's text for the start lines, one section each.

    Outcomes: a table under code.repositories for each repository, with its integration branch
    and its clone where one is given, the repository and branch values the first; a default
    line where there are two or more; a project line in the table of each repository the
    projects name, which is one in another project than the work tracking section's.
    """
    sections: list[str] = []
    for section in dict.fromkeys(name for name, _ in START_LINES):
        if section == "code":
            continue
        lines = [
            f"{line} = {json.dumps(values[line], ensure_ascii=False)}\n"
            for name, line in START_LINES
            if name == section and values.get(line)
        ]
        if lines:
            sections.append(f"[{section}]\n" + "".join(lines))
    listed = list(repositories or [])
    if not listed and values.get("repository"):
        listed = [(values["repository"], values.get("integration_branch", ""), "")]
    if len(listed) > 1:
        sections.append(f"[code]\ndefault = {json.dumps(listed[0][0], ensure_ascii=False)}\n")
    for repository, branch, clone in listed:
        lines = [f"integration_branch = {json.dumps(branch, ensure_ascii=False)}\n"]
        if (projects or {}).get(repository):
            other = json.dumps((projects or {})[repository], ensure_ascii=False)
            lines.insert(0, f"project = {other}\n")
        if clone:
            lines.append(f"clone = {json.dumps(clone, ensure_ascii=False)}\n")
        name = json.dumps(repository, ensure_ascii=False)
        sections.append(f"[code.repositories.{name}]\n" + "".join(lines))
    return "\n".join(["format = 1\n", *sections])


def write_start(folder: Path, text: str) -> Path:
    """Write the settings file as UTF-8 with newline ends; raises SettingsFileExists."""
    path = layout.settings_file(folder)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except FileExistsError as error:
        raise SettingsFileExists(f"{path} exists; start never writes over it") from error
    return path
