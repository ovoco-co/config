"""Run the release verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
import os

from cmkit import api, extensions
from cmkit.errors import Failure
from cmkit.release import baseline as release_baseline
from cmkit.release import command as release_command

# governance sits above release, so the confirmation is named here and imported to run.
CONFIRMS = "cmkit.governance.command:confirms"


def list_releases(args: argparse.Namespace) -> tuple[int, str]:
    """List the tags as releases."""
    return release_command.releases(api.settings_of(args), args.json)


def contents(args: argparse.Namespace) -> tuple[int, str]:
    """List the changes a release installs."""
    return release_command.installs(
        api.settings_of(args), args.tag, args.since, args.json, args.files
    )


def audit(args: argparse.Namespace) -> tuple[int, str]:
    """Judge each commit a release adds."""
    return release_command.audits(
        api.settings_of(args), args.tag, args.since, args.json, args.iteration
    )


def media(args: argparse.Namespace) -> tuple[int, str]:
    """Record a release's media."""
    return release_command.medias(
        api.settings_of(args), args.tag, args.path, args.dry_run, args.json
    )


def verify(args: argparse.Namespace) -> tuple[int, str]:
    """Compare a copy of the media with the record."""
    return release_command.verifies(api.settings_of(args), args.tag, args.path, args.json)


def design(args: argparse.Namespace) -> tuple[int, str]:
    """Read and keep a database's design."""
    return release_command.designs(
        api.settings_of(args),
        args.tag,
        args.database,
        args.side,
        args.dry_run,
        os.environ,
        args.json,
    )


def design_check(args: argparse.Namespace) -> tuple[int, str]:
    """Compare the design and delivered databases."""
    return release_command.design_checks(api.settings_of(args), args.tag, args.database, args.json)


def design_audit(args: argparse.Namespace) -> tuple[int, str]:
    """Audit a release's database design against its scripts."""
    return release_command.design_audits(
        api.settings_of(args), args.tag, args.database, args.json, os.environ, args.since
    )


def scans(args: argparse.Namespace) -> tuple[int, str]:
    """Load a release's scan results."""
    return release_command.scanned(
        api.settings_of(args), args.tag, args.path, args.dry_run, args.json, args.scanned_on
    )


def exception(args: argparse.Namespace) -> tuple[int, str]:
    """Record a scan exception."""
    return release_command.decides(
        api.settings_of(args), args.tag, "scan exception", args.by, args.reference, args.dry_run
    )


def confirm(args: argparse.Namespace) -> tuple[int, str]:
    """Confirm the release's baseline, which its findings in governance must allow."""
    confirms = extensions.function(CONFIRMS)
    confirmed: tuple[int, str] = confirms(
        api.settings_of(args), args.tag, args.by, args.reason, args.dry_run
    )
    return confirmed


def problems(args: argparse.Namespace) -> tuple[int, str]:
    """Declare the problems it ships with."""
    if args.again and not (args.by and args.reason):
        raise Failure("Give --by and --reason with --again: who declares again, and why")
    if not args.again and (args.by or args.reason):
        raise Failure("--by and --reason go with --again")
    again = release_baseline.Again(args.by, args.reason) if args.again else None
    return release_command.declares(
        api.settings_of(args), args.tag, args.dry_run, args.json, args.area, again
    )


def values(args: argparse.Namespace) -> tuple[int, str]:
    """Load the CMDB's release values sheet."""
    return release_command.loads_values(api.settings_of(args), args.path, args.dry_run, args.json)


def sbom(args: argparse.Namespace) -> tuple[int, str]:
    """Record a release's bill of materials."""
    return release_command.sboms(
        api.settings_of(args),
        args.tag,
        args.path,
        args.dry_run,
        args.json,
        compare=args.compare,
        check=args.check,
        media=args.media,
    )


def svd(args: argparse.Namespace) -> tuple[int, str]:
    """Write the release's SVD."""
    return release_command.svds(api.settings_of(args), args.tag, args.json)


def promote(args: argparse.Namespace) -> tuple[int, str]:
    """Record the promotion decision."""
    return release_command.decides(
        api.settings_of(args), args.tag, "promotion", args.by, args.decision, args.dry_run
    )


def status(args: argparse.Namespace) -> tuple[int, str]:
    """Print a release's scans, media, promotion."""
    return release_command.statuses(api.settings_of(args), args.tag, args.json)
