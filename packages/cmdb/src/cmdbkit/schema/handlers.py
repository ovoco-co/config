"""Run the cm cmdb model verbs: each reads the parsed arguments and returns the exit code."""

import argparse
from collections.abc import Mapping
from pathlib import Path

from cmdbkit import model_upgrade, settings, uaf_mapping
from cmdbkit.schema import run as schema


def model(
    found: settings.Settings,
    arguments: argparse.Namespace,
    environ: Mapping[str, str],
    source: Path | None,
) -> int:
    """Run the model verb the arguments name: the schema files."""
    verb, as_json = getattr(arguments, "verb", None), arguments.json
    if verb == "check":
        return schema.check_model(found, as_json)
    if verb == "mapping":
        return uaf_mapping.show(found)
    if verb == "upgrade":
        return model_upgrade.upgrade_model(found, arguments.dry_run, as_json)
    return schema.describe_types(found, arguments.types, Path(arguments.out), as_json)
