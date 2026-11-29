"""Run the pipeline verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
import json
from dataclasses import asdict
from datetime import UTC, datetime

from kitcore import credentials

from cmkit import api, branching, output, settings, table
from cmkit import workspace as workspace_module
from cmkit.api import SettingsClient
from cmkit.atc import atc as pipeline_atc
from cmkit.errors import Failure
from cmkit.governance import settle
from cmkit.pipeline import audit as pipeline_audit
from cmkit.pipeline import create as pipeline_create
from cmkit.pipeline import definitions as pipeline_definitions
from cmkit.pipeline import gate as pipeline_gate
from cmkit.pipeline import link as pipeline_link
from cmkit.pipeline import policies as pipeline_policies
from cmkit.pipeline import ready as pipeline_ready
from cmkit.pipeline import release_check as pipeline_release_check
from cmkit.pipeline import template as pipeline_template
from cmkit.store import store


def _settings_or_none(args: argparse.Namespace) -> settings.Settings | None:
    """Return the settings the repository --repository names, or None with no settings file."""
    folder = settings.workspace_folder(args.workspace)
    if not workspace_module.settings_file(folder).is_file():
        return None
    return api.settings_on(args)


def _gated_items(args: argparse.Namespace) -> tuple[str, ...]:
    """Return the release and protected branch items of the repository's branching scheme.

    Outcomes: the items of the repository --repository names, else the default's, its
    integration branch aside; none where the workspace has no settings file or the file
    names no repository.
    """
    folder = settings.workspace_folder(args.workspace)
    if not workspace_module.settings_file(folder).is_file():
        return ()
    found = api.settings_on(args)
    if not found.repository:
        return ()
    scheme = branching.of(found, found.repository)
    return tuple(item for item in scheme.protected if item != found.integration_branch)


def gate(args: argparse.Namespace) -> tuple[int, str]:
    """Judge the built commit and exit 1 to stop."""
    return pipeline_gate.command(
        api.settings_of(args), args.commit, not args.no_load, args.json, args.repository, args.stop
    )


def release_check(args: argparse.Namespace) -> tuple[int, str]:
    """Judge the release of the build's tag and exit 1 to stop."""
    return pipeline_release_check.command(
        api.settings_of(args), args.tag, not args.no_load, args.json
    )


def link(args: argparse.Namespace) -> tuple[int, str]:
    """Link a pull request to its change."""
    return pipeline_link.command(
        api.settings_of(args), args.pull_request, args.dry_run, args.json, args.repository
    )


def decisions(args: argparse.Namespace) -> tuple[int, str]:
    """Take the decisions file from the integration branch."""
    found = api.settings_of(args)
    server = settings.app_server(found.folder)
    if server is None:
        raise Failure(
            "cm pipeline decisions reads the integration branch through the server, so the"
            " workspace needs the app's settings file"
        )
    collection, variable = server
    client = SettingsClient(collection, credentials.secret(variable) or "")
    return 0, settle.take(found, found.folder, client.file_text)


def audit(args: argparse.Namespace) -> tuple[int, str]:
    """Audit the completed pull requests."""
    s = api.settings_on(args)
    return api.run_report(
        s,
        "audit",
        pipeline_audit.columns(s),
        lambda: pipeline_audit.rows(s, s.folder),
        pipeline_audit.flagged,
        args.json,
        kind="pipeline",
    )


def policies(args: argparse.Namespace) -> tuple[int, str]:
    """Check the integration branch's policies."""
    return api.per_project(
        args, lambda found: pipeline_policies.command(found, args.json, args.write)
    )


def ready(args: argparse.Namespace) -> tuple[int, str]:
    """Say whether a repository's integration branch is ready for new work."""
    return pipeline_ready.command(api.settings_of(args), args.repository, args.feature, args.json)


def definitions(args: argparse.Namespace) -> tuple[int, str]:
    """List every pipeline that runs ATC."""
    return pipeline_definitions.command(api.settings_of(args), args.json)


def create(args: argparse.Namespace) -> tuple[int, str]:
    """Make the pull request pipeline."""
    return pipeline_create.command(
        api.settings_of(args),
        args.branch,
        args.write,
        args.json,
        args.file,
        args.repository,
        args.name,
    )


def collect(args: argparse.Namespace) -> tuple[int, str]:
    """Load ATC's run records."""
    s = api.settings_of(args)
    at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    if workspace_module.store(s.folder).is_file():
        store.create(s.folder, api.branch_owners(s))
    report = pipeline_atc.collect(s, s.folder, at, args.dry_run, args.reload)
    code = 1 if report.flagged() else 0
    body = json.dumps(asdict(report), indent=2)
    note = ""
    if not args.dry_run:
        note = output.keep(s.output_folder, pipeline_atc.LOADER, report.started, body)
    return code, body if args.json else output.with_note(pipeline_atc.text(report), note)


def runs(args: argparse.Namespace) -> tuple[int, str]:
    """List the ATC runs."""
    s = api.settings_of(args)
    if workspace_module.store(s.folder).is_file():
        store.create(s.folder, api.branch_owners(s))
    rows = pipeline_atc.rows(s, s.folder, args.verify)
    return (1 if pipeline_atc.flagged(rows) else 0), table.render(rows, as_json=args.json)


def template(args: argparse.Namespace) -> tuple[int, str]:
    """Print the pipeline definition."""
    items = _gated_items(args)
    found = _settings_or_none(args)
    joined = found is not None and found.layout == "joined"
    if args.compliance:
        return 0, pipeline_template.compliance(
            found.atc_evidence_store if found is not None else ""
        )
    return 0, pipeline_template.render(
        args.agent,
        args.media,
        items,
        found.settings_repository if found is not None and joined else None,
        found.project if found is not None and joined else None,
        found.runs_atc(found.repository or "") if found is not None else True,
        found.settings_branch if found is not None else "main",
    )
