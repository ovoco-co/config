"""Write the database section: the CM database's server, sign-in and name.

The app's file takes the server's lines; the certificate is a path on this computer, so it
goes into the local file. Where the files then can't be read, both are put back as they were.
"""

import json
import tomllib
from pathlib import Path
from typing import Any

from cmkit import layout
from cmkit import settings as settings_module
from cmkit.errors import Failure


def _section(given: list[tuple[str, Any]]) -> str:
    lines = [
        f"{key} = {value if isinstance(value, int) else json.dumps(value)}"
        for key, value in given
        if value is not None
    ]
    return "\n".join(["[database]", *lines])


def write(
    folder: Path,
    server: str,
    cm_database: str,
    port: int | None = None,
    authentication: str | None = None,
    user: str | None = None,
    password_variable: str | None = None,
    certificate: str | None = None,
) -> tuple[int, str]:
    """Add the database section to the app's file, and its certificate to the local file.

    Outcomes: the lines added, each file named; Failure for a file with a database section
    already, or files that can't then be read, which are left as they were.
    """
    path = layout.settings_file(folder)
    if not path.is_file():
        raise Failure(f"No settings file: {path}; run cm record start first")
    before = path.read_text(encoding="utf-8")
    if "database" in tomllib.loads(before):
        raise Failure(f"{path} has a database section already; change its lines in a text editor")
    local_path = layout.local_file(folder)
    local_before = local_path.read_text(encoding="utf-8") if local_path.is_file() else None
    if certificate is not None and local_before and "database" in tomllib.loads(local_before):
        raise Failure(
            f"{local_path.name} has a database section already; change its lines in a text editor"
        )
    app = _section(
        [
            ("server", server),
            ("port", port),
            ("authentication", authentication),
            ("user", user),
            ("password_variable", password_variable),
            ("cm_database", cm_database),
        ]
    )
    path.write_text(before.rstrip("\n") + "\n\n" + app + "\n", encoding="utf-8", newline="\n")
    shown = [f"Added to {path}:", app]
    if certificate is not None:
        local = _section([("certificate", certificate)])
        start = (local_before or "").rstrip("\n")
        local_path.write_text(
            (start + "\n\n" if start else "") + local + "\n", encoding="utf-8", newline="\n"
        )
        shown += [f"Added to {local_path}:", local]
    try:
        settings_module.load_app(folder).require_cm_database()
    except (settings_module.BadSettingsFile, settings_module.SettingMissing) as error:
        path.write_text(before, encoding="utf-8", newline="\n")
        if local_before is None:
            local_path.unlink(missing_ok=True)
        else:
            local_path.write_text(local_before, encoding="utf-8", newline="\n")
        raise Failure(f"{error}; the settings files are as they were") from error
    shown.append("Bring the app's file to the settings repository by a pull request, and tag it.")
    return 0, "\n".join(shown)
