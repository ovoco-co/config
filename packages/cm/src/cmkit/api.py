"""The kit's published interface: what a module, built in or installed, may call."""

import argparse
import json
import os
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cmkit import csvfile, moment, output, settings, sheet, signin, table
from cmkit import scope as scope_module
from cmkit.ado import Client, MissingToken, Unreachable, clients_of
from cmkit.errors import Failure
from cmkit.report import Report

__all__ = [
    "Report",
    "SettingsClient",
    "csvfile",
    "each_project",
    "joined_settings",
    "moment",
    "now",
    "output",
    "per_project",
    "run_report",
    "settings_of",
    "settings_on",
    "sheet",
    "table",
]

SettingsClient = Client


def joined_settings(folder: Path, repository: str | None) -> settings.Settings:
    """Return the folder's settings, read through the server where it has the app's file."""
    try:
        server = settings.app_server(folder)
        if server is None:
            # no app's file: the joined reader names what's missing, the file or its repositories
            found = settings.load_app(folder)
        else:
            # each repository's file is read from its own collection's server
            app = settings.read_app(folder)
            auth = str(app.get("work_tracking", {}).get("auth") or signin.PAT)
            clients = clients_of(
                settings.entry_server(app, server),
                lambda variable: signin.token(auth, variable),
                signin.bearer(auth),
            )

            def read(project: str, name: str, branch: str) -> str | None:
                try:
                    client = clients(name)
                except MissingToken as error:
                    raise Failure(
                        f"{signin.missing(auth, str(error))}. The kit reads each"
                        f" repository's {settings.REPOSITORY_FILE} from the server, so each"
                        " command needs a token with Code (Read)"
                    ) from error
                try:
                    return client.file_text(project, name, "/" + settings.REPOSITORY_FILE, branch)
                except Unreachable as error:
                    raise settings.ServerUnreached(str(error)) from error

            notes: list[str] = []
            found = settings.load_joined(folder, read, repository, notes)
            for note in notes:
                print(note, file=sys.stderr)
    except (settings.NoSettingsFile, settings.BadSettingsFile, settings.SettingMissing) as error:
        raise Failure(str(error)) from error
    return found


def each_project(s: settings.Settings) -> list[tuple[str, settings.Settings]]:
    """Return each project with its settings: its first repository's, with its repositories."""
    projects = s.projects()
    if len(projects) < 2:
        return [(projects[0] if projects else "", s)]
    return [(p, joined_settings(s.folder, s.repositories_in(p)[0]).within(p)) for p in projects]


def now() -> str:
    """Return the time now, in UTC, to the second."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def settings_of(args: argparse.Namespace) -> settings.Settings:
    """Return the settings a command reads: its workspace's, narrowed to --project where given."""
    folder = settings.workspace_folder(args.workspace)
    wanted = settings.chosen(getattr(args, "repository", None), os.environ)
    found = joined_settings(folder, wanted)
    project = getattr(args, "scope_project", None)
    if not project:
        return found
    names = found.repositories_in(project)
    if wanted and settings.folded(wanted) not in {settings.folded(n) for n in names}:
        raise Failure(f"Repository {wanted} is not in the project {project}")
    if names and found.layout == "joined" and found.project != project:
        found = joined_settings(folder, names[0])
    narrowed = found.within(project)
    scope_module.scope(scope_module.Scope(project, tuple(names)))
    return narrowed


def settings_on(args: argparse.Namespace) -> settings.Settings:
    """Return the settings with the repository --repository names in the code section's place."""
    try:
        return settings_of(args).as_code(args.repository)
    except settings.SettingMissing as error:
        raise Failure(str(error)) from error


def per_project(
    args: argparse.Namespace, run: Callable[[settings.Settings], tuple[int, str]]
) -> tuple[int, str]:
    """Run a command once for each project with its own settings; exit with the highest code."""
    runs = [(project, run(found)) for project, found in each_project(settings_of(args))]
    if len(runs) == 1:
        return runs[0][1]
    code = max(c for _, (c, _) in runs)
    if args.json:
        body = [{"project": p, "result": json.loads(t)} for p, (_, t) in runs]
        return code, json.dumps(body, indent=2)
    return code, "\n\n".join(f"Project {p}\n{t}" for p, (_, t) in runs)


REPORT_LIMITS = {"Title": 40}


def run_report(
    s: settings.Settings,
    name: str,
    columns: list[str],
    build: Callable[[], Report],
    flagged: Callable[[list[dict[str, Any]]], bool],
    as_json: bool,
    kind: str = "status",
) -> tuple[int, str]:
    """Build the report, write its CSV file, and return the exit code and the text to print."""
    report = build()
    path = csvfile.write(
        s.output_folder, name, columns, report.rows, report.as_of, csvfile.stamp(now()), kind=kind
    )
    code = 1 if flagged(report.rows) else 0
    if as_json:
        body = {"as_of": report.as_of, "load": report.load, "file": str(path), "rows": report.rows}
        if report.notes:
            body["notes"] = report.notes
        return code, json.dumps(body, indent=2)
    lines = [
        f"As of {report.as_of} ({report.load} load)",
        table.render(report.rows, limits=REPORT_LIMITS),
        *report.notes,
        f"File: {path}",
    ]
    return code, "\n".join(lines)
