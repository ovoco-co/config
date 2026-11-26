"""Run the service verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse

from cmkit import api
from cmkit.service import command as service_command


def register(args: argparse.Namespace) -> tuple[int, str]:
    """Load the services sheet."""
    return service_command.registers(api.settings_of(args), args.file, args.dry_run, args.json)


def list_services(args: argparse.Namespace) -> tuple[int, str]:
    """List the services."""
    return service_command.lists(api.settings_of(args), args.json)


def support(args: argparse.Namespace) -> tuple[int, str]:
    """List services near the end of support."""
    return service_command.supports(api.settings_of(args), args.days, args.json)


def impact(args: argparse.Namespace) -> tuple[int, str]:
    """List the services a change reaches."""
    return service_command.impacts(api.settings_of(args), args.service, args.json)


def requests(args: argparse.Namespace) -> tuple[int, str]:
    """Check the requests and changes."""
    return service_command.asks(api.settings_of(args), args.json)
