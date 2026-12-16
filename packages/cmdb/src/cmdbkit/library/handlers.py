"""Run the cm cmdb library verbs: each reads the parsed arguments and returns the exit code."""

import argparse
from collections.abc import Mapping
from pathlib import Path

from cmdbkit import settings
from cmdbkit.library import run as library_run


def run(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the library verb the arguments name."""
    verb, as_json = getattr(arguments, "verb", None), arguments.json
    if verb == "media":
        return library_run.media(
            found,
            arguments.item,
            Path(arguments.listing),
            Path(arguments.sums),
            arguments.zip,
            arguments.version,
            arguments.location,
            arguments.dry_run,
            as_json,
        )
    return library_run.receipt(
        found,
        arguments.reference,
        Path(arguments.receipts),
        Path(arguments.items),
        arguments.item,
        arguments.type,
        arguments.version,
        arguments.location,
        arguments.dry_run,
        as_json,
    )
