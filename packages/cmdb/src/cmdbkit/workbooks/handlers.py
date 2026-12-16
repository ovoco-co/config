"""Run the cm cmdb workbooks verbs: each reads the parsed arguments and returns the exit code."""

import argparse
from collections.abc import Mapping
from pathlib import Path

from cmdbkit import settings
from cmdbkit.workbooks import run as workbooks


def run(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the workbooks verb the arguments name."""
    verb, as_json = getattr(arguments, "verb", None), arguments.json
    if verb == "teams":
        return workbooks.show_teams(found, as_json)
    if verb == "write":
        return workbooks.write_workbook(
            found,
            arguments.team,
            Path(arguments.out),
            source,
            as_json,
            arguments.types,
            arguments.attest,
        )
    into = Path(arguments.into) if arguments.into else None
    return workbooks.read_workbook(
        found, Path(arguments.workbook), into, arguments.dry_run, as_json
    )
