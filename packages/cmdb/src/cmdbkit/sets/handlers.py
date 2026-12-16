"""Run the cm cmdb sets, cutover, backup and rebuild verbs, each returning the exit code."""

import argparse
from collections.abc import Mapping
from pathlib import Path

from cmdbkit import settings
from cmdbkit.sets import run as sets


def run(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the sets verb the arguments name."""
    verb, as_json = getattr(arguments, "verb", None), arguments.json
    if verb == "export":
        return sets.export_set(found, Path(arguments.out), environ, as_json)
    if verb == "amend":
        return sets.amend(
            found, source, arguments.dry_run, not arguments.no_backup_check, environ, as_json
        )
    if verb == "reconcile":
        if source is None:
            raise settings.Refused("cm cmdb sets reconcile needs --from, the working set")
        return sets.reconcile_set(found, source, environ, as_json)
    return sets.round_trip(
        found, Path(arguments.out), not arguments.no_backup_check, environ, as_json
    )


def cutover(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the cutover verb the arguments name."""
    verb, as_json = getattr(arguments, "verb", None), arguments.json
    return sets.cutover(
        found,
        verb,
        getattr(arguments, "by", None),
        getattr(arguments, "note", None),
        getattr(arguments, "confirm", None),
        environ,
        as_json,
    )


def backup(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Back up the database and verify the backup."""
    return sets.backup(found, environ, arguments.json)


def rebuild(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Drop the cm tables, build them, and load the records."""
    return sets.rebuild_database(found, arguments.confirm, environ, arguments.json)
