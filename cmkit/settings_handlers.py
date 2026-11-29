"""Run the settings verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
from datetime import UTC, datetime

from kitcore import credentials

from cmkit import api, output, settings, settings_check, settings_show
from cmkit import pin as pin_module
from cmkit import workspace as workspace_module
from cmkit.ado import CredentialRefused, ServerError, Unreachable
from cmkit.api import SettingsClient
from cmkit.errors import Failure


def check(args: argparse.Namespace) -> tuple[int, str]:
    """Audit each repository's settings against the app's."""
    folder = settings.workspace_folder(args.workspace)
    app = settings.read_app(folder)
    server = settings.app_server(folder)
    if server is None:
        raise Failure(f"{workspace_module.settings_file(folder)} is not the app's settings file")
    collection, variable = server
    token = credentials.secret(variable)
    if not token:
        raise Failure(credentials.missing(variable))
    try:
        branch = str(app.get("settings", {}).get("branch", "main"))
        facts = settings_check.read_facts(
            app, SettingsClient(collection, token), f"refs/heads/{branch}"
        )
        found = settings_check.faults(app, facts, datetime.now(UTC).date().isoformat())
        kit_faults, workspaces = pin_module.check(folder)
        found += kit_faults
    except (CredentialRefused, Unreachable, ServerError) as error:
        raise Failure(str(error)) from error
    as_of = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    evidence = output.evidence_path(
        workspace_module.output(folder, settings.output_line(app)), "settings-check", as_of
    )
    evidence.write_text(settings_check.text(found, as_json=True), encoding="utf-8", newline="\n")
    code = settings_check.exit_code(found)
    if args.json:
        return code, settings_check.text(found, as_json=True)
    shown = pin_module.listed_text(workspaces)
    return code, f"{settings_check.text(found)}\n\nWorkspaces:\n{shown}\nEvidence: {evidence}"


def show(args: argparse.Namespace) -> tuple[int, str]:
    """Show a repository's settings."""
    found = api.settings_of(args)
    try:
        return 0, settings_show.text(found, args.repository, args.json)
    except settings_show.NotListed as error:
        raise Failure(str(error)) from error
