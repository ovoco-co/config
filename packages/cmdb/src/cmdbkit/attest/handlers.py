"""Run the cm cmdb attest verbs: each reads the parsed arguments and returns the exit code."""

import argparse
from collections.abc import Mapping
from pathlib import Path

from cmdbkit import settings
from cmdbkit.attest import run as attest_run


def run(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the attest verb the arguments name."""
    return attest_run.list_due(found, arguments.team, arguments.types, source, arguments.json)
