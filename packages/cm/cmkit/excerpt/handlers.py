"""Run the excerpt verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse

from cmkit import api
from cmkit.excerpt import run as excerpt_run


def map_components(args: argparse.Namespace) -> tuple[int, str]:
    """Load the file to component map."""
    return excerpt_run.loads(api.settings_of(args), "map", args.file, args.dry_run, args.json)


def interfaces(args: argparse.Namespace) -> tuple[int, str]:
    """Load the interfaces."""
    return excerpt_run.loads(
        api.settings_of(args), "interfaces", args.file, args.dry_run, args.json
    )


def components(args: argparse.Namespace) -> tuple[int, str]:
    """List a change's components."""
    return excerpt_run.lists(api.settings_of(args), args.id, args.json)


def mark(args: argparse.Namespace) -> tuple[int, str]:
    """Mark a component or an interface as not affected."""
    return excerpt_run.marks(
        api.settings_of(args), args.id, args.component, args.reason, args.by, args.clear
    )


def check(args: argparse.Namespace) -> tuple[int, str]:
    """Check a release's changes."""
    return excerpt_run.checks(api.settings_of(args), args.tag, args.since, args.json)
