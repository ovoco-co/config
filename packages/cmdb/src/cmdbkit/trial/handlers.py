"""Run the cm cmdb trial verbs: each reads the parsed arguments and returns the exit code."""

import argparse
from collections.abc import Mapping
from pathlib import Path

from cmdbkit import settings
from cmdbkit.sources import commands as sources
from cmdbkit.trial import run as trial_run


def run(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the trial verb the arguments name."""
    verb, as_json = getattr(arguments, "verb", None), arguments.json
    if verb == "text":
        return sources.write_text(found, as_json)
    if verb == "tables":
        return sources.write_tables(found, arguments.team, arguments.types, as_json)
    if verb == "rows":
        return sources.make_rows(found, as_json)
    if verb == "check":
        return sources.check_values(found, as_json)
    if verb == "prompt":
        return sources.write_prompt(
            found,
            arguments.file,
            arguments.team,
            arguments.types,
            as_json,
            arguments.second,
            arguments.lines,
            not arguments.no_examples,
        )
    if verb == "alike":
        return sources.list_alike(found, arguments.types, as_json)
    if verb == "take":
        return sources.take_answer(found, arguments.file, as_json)
    return trial_run.show_gaps(found, Path(arguments.source), arguments.types, as_json)
