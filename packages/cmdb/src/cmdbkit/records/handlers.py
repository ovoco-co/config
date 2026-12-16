"""Run the cm cmdb records verbs: each reads the parsed arguments and returns the exit code."""

import argparse
from collections.abc import Mapping
from pathlib import Path

from cmdbkit import settings
from cmdbkit.records import run as records


def run(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the records verb the arguments name."""
    verb, as_json = getattr(arguments, "verb", None), arguments.json
    if verb == "check":
        return records.check_records(found, source, as_json, arguments.grades)
    if verb == "measures":
        return records.show_measures(found, source, as_json)
    if verb == "approvals":
        return records.show_approvals(
            found, source, arguments.expiring, arguments.missing, arguments.today, as_json
        )
    if verb == "add":
        return records.add_records(
            found,
            Path(arguments.source),
            arguments.dry_run,
            environ,
            as_json,
            not arguments.no_backup_check,
        )
    return records.load_records(found, arguments.dry_run, environ, as_json)
