"""Run the settings verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
from datetime import UTC, datetime

from cmkit import api, layout, output, settings, signin
from cmkit.ado import CredentialRefused, MissingToken, ServerError, Unreachable, clients_of
from cmkit.configuration import check as settings_check
from cmkit.configuration import kit_check
from cmkit.configuration import repository as settings_repository
from cmkit.configuration import show as settings_show
from cmkit.errors import Failure


def check(args: argparse.Namespace) -> tuple[int, str]:
    """Audit each repository's settings against the app's."""
    folder = settings.workspace_folder(args.workspace)
    app = settings.read_app(folder)
    server = settings.app_server(folder)
    if server is None:
        raise Failure(f"{layout.settings_file(folder)} is not the app's settings file")
    auth = str(app.get("work_tracking", {}).get("auth") or signin.PAT)
    readers = clients_of(
        settings.entry_server(app, server),
        lambda variable: signin.token(auth, variable),
        signin.bearer(auth),
    )
    try:
        branch = settings.settings_branch(app)
        facts = settings_check.read_facts(app, readers, f"refs/heads/{branch}")
        found = settings_check.faults(app, facts, datetime.now(UTC).date().isoformat())
        kit_faults, workspaces = kit_check.check(folder)
        found += kit_faults
    except MissingToken as error:
        raise Failure(signin.missing(auth, str(error))) from error
    except (CredentialRefused, Unreachable, ServerError) as error:
        raise Failure(str(error)) from error
    as_of = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    evidence = output.evidence_path(
        layout.output(folder, settings.output_line(app)), "settings-check", as_of
    )
    evidence.write_text(settings_check.text(found, as_json=True), encoding="utf-8", newline="\n")
    code = settings_check.exit_code(found)
    if args.json:
        return code, settings_check.text(found, as_json=True)
    shown = kit_check.listed_text(workspaces)
    return code, f"{settings_check.text(found)}\n\nWorkspaces:\n{shown}\nEvidence: {evidence}"


def show(args: argparse.Namespace) -> tuple[int, str]:
    """Show a repository's settings."""
    found = api.settings_of(args)
    try:
        return 0, settings_show.text(found, args.repository, args.json)
    except settings_show.NotListed as error:
        raise Failure(str(error)) from error


def repository(args: argparse.Namespace) -> tuple[int, str]:
    """Add a repository to the app's settings file."""
    folder = settings.workspace_folder(args.workspace)
    return 0, settings_repository.add(folder, args.name, args.integration_branch, args.project)
