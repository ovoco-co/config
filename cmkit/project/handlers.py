"""Run the project verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse

from cmkit import api
from cmkit.project import setup as project_setup


def setup(args: argparse.Namespace) -> tuple[int, str]:
    """Add what the process lacks, once for each project the repositories are in."""
    return api.per_project(args, lambda found: project_setup.command(found, args.write, args.json))
