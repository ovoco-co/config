"""Run the cm cmdb batch verbs: each reads the parsed arguments and returns the exit code."""

import argparse
from collections.abc import Mapping
from pathlib import Path

from cmdbkit import settings
from cmdbkit.batch import run as batch_run


def run(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the batch verb the arguments name."""
    verb, as_json = getattr(arguments, "verb", None), arguments.json
    if verb == "sample":
        return batch_run.draw_sample(
            found,
            arguments.team,
            arguments.types,
            arguments.name,
            Path(arguments.out),
            source,
            arguments.limit,
            arguments.confidence,
            arguments.seed,
            as_json,
        )
    into = Path(arguments.into) if arguments.into else None
    return batch_run.check_sample(found, Path(arguments.workbook), into, as_json)
