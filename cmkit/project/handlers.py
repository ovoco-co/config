"""Run the project verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse

from cmkit import api
from cmkit.project import setup as project_setup


def setup(args: argparse.Namespace) -> tuple[int, str]:
    """Add what the process lacks."""
    return project_setup.command(api.settings_of(args), args.write, args.json)
