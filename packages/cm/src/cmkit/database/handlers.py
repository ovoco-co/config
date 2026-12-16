"""Run the database verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
import json
import os

from kitcore import schema_migrations, sqlserver

from cmkit import api
from cmkit.database import schema


def _at(args: argparse.Namespace) -> tuple[str, int]:
    """Return the CM database's name and the migration its records schema is at."""
    found = api.settings_of(args)
    name = found.require_cm_database()
    with sqlserver.connect(found.cm_database_place, name, os.environ) as connection:
        return name, schema_migrations.applied(connection, schema.SCHEMA)


def status(args: argparse.Namespace) -> tuple[int, str]:
    """Print the records schema's migration, the kit's latest, and the ones waiting."""
    name, at = _at(args)
    waiting = schema_migrations.pending(at, schema.MIGRATIONS, schema.KIT)
    latest = len(schema.MIGRATIONS)
    if args.json:
        body = {"database": name, "schema": schema.SCHEMA, "at": at, "latest": latest}
        return (1 if waiting else 0), json.dumps(body, indent=2)
    lines = [f"{name}: {schema.SCHEMA} is at migration {at}; {schema.KIT} knows {latest}"]
    lines += [f"Waiting: {m.number}, {m.name}" for m in waiting]
    if waiting:
        lines.append("Run cm database upgrade")
    return (1 if waiting else 0), "\n".join(lines)


def upgrade(args: argparse.Namespace) -> tuple[int, str]:
    """Run the migrations the records schema lacks, in one transaction, or list them."""
    found = api.settings_of(args)
    name = found.require_cm_database()
    if args.dry_run:
        _, at = _at(args)
        waiting = schema_migrations.pending(at, schema.MIGRATIONS, schema.KIT)
        lines = [f"Would run migration {m.number}, {m.name}" for m in waiting]
        return 0, "\n".join(lines or [f"{name}: {schema.SCHEMA} is at the latest migration"])
    with sqlserver.connect(
        found.cm_database_place, name, os.environ, autocommit=False
    ) as connection:
        ran = schema_migrations.apply(connection, schema.SCHEMA, schema.MIGRATIONS, schema.KIT)
    lines = [f"Ran migration {m.number}, {m.name}" for m in ran]
    return 0, "\n".join(lines or [f"{name}: {schema.SCHEMA} is at the latest migration"])
