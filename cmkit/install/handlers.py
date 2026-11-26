"""Run the install verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse

from cmkit import api
from cmkit.install import command as install_command


def expect(args: argparse.Namespace) -> tuple[int, str]:
    """Load the sheet of what each site system should run."""
    return install_command.expect(api.settings_of(args), args.file, args.dry_run, args.json)


def report(args: argparse.Namespace) -> tuple[int, str]:
    """Load a table of install reports."""
    return install_command.installs(api.settings_of(args), args.file, args.dry_run, args.json)


def list_installs(args: argparse.Namespace) -> tuple[int, str]:
    """List the installs."""
    return install_command.listing(api.settings_of(args), args.site, args.json)


def compare(args: argparse.Namespace) -> tuple[int, str]:
    """Compare expected with installed."""
    return install_command.comparison(api.settings_of(args), args.all, args.json)
