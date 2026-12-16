"""Run the cm cmdb exchange verbs: each reads the parsed arguments and returns the exit code."""

import argparse
from collections.abc import Mapping
from pathlib import Path

from cmdbkit import settings
from cmdbkit.exchange import run as exchange


def run(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the exchange verb the arguments name."""
    verb, as_json = getattr(arguments, "verb", None), arguments.json
    if verb == "people":
        return exchange.propose_people(
            found, Path(arguments.folder), Path(arguments.out), source, as_json
        )
    if verb == "reviews":
        into = Path(arguments.into) if arguments.into else None
        return exchange.load_reviews(
            found, Path(arguments.sheet), into, arguments.dry_run, as_json, environ
        )
    return exchange.write_exchange(found, Path(arguments.out), source, as_json, environ)
