"""Run the warehouse verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
import os
from pathlib import Path

from cmkit import api
from cmkit.warehouse import command as warehouse_command


def tables(args: argparse.Namespace) -> tuple[int, str]:
    """Plan, script, check, or apply the tables."""
    return warehouse_command.tables(
        api.settings_of(args),
        args.action,
        getattr(args, "empty", False),
        getattr(args, "dry_run", False),
        os.environ,
        args.json,
        getattr(args, "confirm", None),
    )


def dimensions(args: argparse.Namespace) -> tuple[int, str]:
    """Bring the dimensions to the CM tables."""
    return warehouse_command.dimensions(api.settings_of(args), args.dry_run, os.environ, args.json)


def facts(args: argparse.Namespace) -> tuple[int, str]:
    """Load the facts from the record export."""
    return warehouse_command.load_facts(
        api.settings_of(args), Path(args.source), args.dry_run, os.environ, args.json
    )


def control(args: argparse.Namespace) -> tuple[int, str]:
    """Print each loader's last run in the warehouse."""
    return warehouse_command.control(api.settings_of(args), os.environ, args.json)


def settings(args: argparse.Namespace) -> tuple[int, str]:
    """Add the warehouse section to the settings file."""
    return warehouse_command.write_settings(
        api.settings_of(args),
        args.server,
        args.cm_database,
        args.port,
        args.authentication,
        args.user,
        args.password_variable,
        args.database,
        args.schema,
        args.certificate,
    )
