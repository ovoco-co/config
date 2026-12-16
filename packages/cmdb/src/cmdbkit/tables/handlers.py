"""Run the cm cmdb tables verbs: each reads the parsed arguments and returns the exit code."""

import argparse
from collections.abc import Mapping
from pathlib import Path

from cmdbkit import settings
from cmdbkit.tables import run as tables


def run(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the tables verb the arguments name."""
    verb, as_json = getattr(arguments, "verb", None), arguments.json
    if verb == "plan":
        return tables.show_plan(found, as_json)
    if verb == "script":
        return tables.write_script(found, arguments.empty, environ, as_json)
    if verb == "check":
        return tables.check(found, environ, as_json)
    return tables.apply(found, arguments.dry_run, environ, as_json, not arguments.no_backup_check)
