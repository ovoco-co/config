"""Add a repository to the app's settings file: its section, with its project and branch.

A team that joins a program brings its repository; the app's file lists each repository the
kit reads, with the project it's in and the branch its pull requests complete into. Where the
file then can't be read, it's put back as it was.
"""

import json
import tomllib
from pathlib import Path

from cmkit import layout
from cmkit import settings as settings_module
from cmkit.errors import Failure


def _projects(data: dict[str, object]) -> list[str]:
    """Return the project of each repository the file lists, in its order."""
    listed = data.get("repositories")
    if not isinstance(listed, dict):
        return []
    return [str(r["project"]) for r in listed.values() if isinstance(r, dict) and "project" in r]


def add(folder: Path, name: str, integration_branch: str, project: str | None) -> str:
    """Add the repository's section to the app's file; return the lines added, the file named.

    Outcomes: the section, with the project given, or else the first listed repository's;
    Failure for no settings file, a repository the file lists already (capital letters aside),
    no project given or listed, or a file that can't then be read, which is put back.
    """
    path = layout.settings_file(folder)
    if not path.is_file():
        raise Failure(f"No settings file: {path}; run cm record start first")
    before = path.read_text(encoding="utf-8")
    data = tomllib.loads(before)
    listed = data.get("repositories")
    names = [str(n) for n in listed] if isinstance(listed, dict) else []
    same = [n for n in names if settings_module.folded(n) == settings_module.folded(name)]
    if same:
        raise Failure(f"{path} lists {same[0]} already; change its lines in a text editor")
    chosen = project or next(iter(_projects(data)), None)
    if chosen is None:
        raise Failure(f"Name the project {name} is in, with --project")
    section = "\n".join(
        [
            f"[repositories.{json.dumps(name)}]",
            f"project = {json.dumps(chosen)}",
            f"integration_branch = {json.dumps(integration_branch)}",
        ]
    )
    path.write_text(before.rstrip("\n") + "\n\n" + section + "\n", encoding="utf-8", newline="\n")
    try:
        settings_module.load_app(folder)
    except (settings_module.BadSettingsFile, settings_module.SettingMissing) as error:
        path.write_text(before, encoding="utf-8", newline="\n")
        raise Failure(f"{error}; the settings file is as it was") from error
    return "\n".join(
        [
            f"Added to {path}:",
            section,
            f"Next: cm settings show --repository {name}, then cm record load code",
        ]
    )
