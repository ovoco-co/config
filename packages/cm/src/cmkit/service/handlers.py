"""Run the service verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse

from cmkit import api
from cmkit.service import run as service_run


def register(args: argparse.Namespace) -> tuple[int, str]:
    """Load the services sheet."""
    return service_run.registers(api.settings_of(args), args.file, args.dry_run, args.json)


def list_services(args: argparse.Namespace) -> tuple[int, str]:
    """List the services."""
    return service_run.lists(api.settings_of(args), args.json)


def support(args: argparse.Namespace) -> tuple[int, str]:
    """List services near the end of support."""
    return service_run.supports(api.settings_of(args), args.days, args.json)


def impact(args: argparse.Namespace) -> tuple[int, str]:
    """List the services a change reaches."""
    return service_run.impacts(api.settings_of(args), args.service, args.json)


def requests(args: argparse.Namespace) -> tuple[int, str]:
    """Check the requests and changes."""
    return service_run.asks(api.settings_of(args), args.json)
