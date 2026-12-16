"""Run the intake verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
from pathlib import Path

from cmkit import api, signin, table
from cmkit.ado import CredentialRefused, NoWorkItemType, ServerError, Unreachable
from cmkit.errors import Failure
from cmkit.intake import convert as intake_convert
from cmkit.intake import create as intake_create
from cmkit.intake import listing


def convert(args: argparse.Namespace) -> tuple[int, str]:
    """Record the change requests of an export."""
    s = api.settings_of(args)
    report = intake_convert.run(s, Path(args.export), s.folder, args.dry_run, args.repository)
    code = 1 if report.flagged() else 0
    return code, intake_convert.as_json(report) if args.json else intake_convert.text(report)


def create(args: argparse.Namespace) -> tuple[int, str]:
    """Create Features and branches."""
    s = api.settings_on(args)
    collection, _ = s.require_work_tracking()
    token = signin.token(s.auth, s.token_variable)
    if not token:
        raise Failure(signin.missing(s.auth, s.token_variable))
    client = intake_create.Client(collection, token, bearer=signin.bearer(s.auth))
    try:
        report = intake_create.run(s, client, s.folder, args.dry_run)
    except (NoWorkItemType, CredentialRefused, Unreachable, ServerError) as error:
        raise Failure(str(error)) from error
    code = 0
    if report.refused():
        code = 2
    elif report.skipped():
        code = 1
    return code, intake_create.as_json(report) if args.json else intake_create.text(report)


def list_requests(args: argparse.Namespace) -> tuple[int, str]:
    """List the change requests with their approval."""
    s = api.settings_of(args)
    rows = listing.rows(s, s.folder)
    return 0, table.render(rows, as_json=args.json)
