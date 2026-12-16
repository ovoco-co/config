"""Run the database verbs: each takes the parsed arguments and returns the exit code and text."""

import argparse
import json
import os

from kitcore import schema_migrations, sqlserver

from cmkit import api, table
from cmkit import settings as settings_module
from cmkit.database import counts, schema, setup


def _at(args: argparse.Namespace, counted: bool = False) -> tuple[str, int, dict[str, int]]:
    """Return the CM database's name, its records schema's migration, and its counts if asked."""
    found = api.settings_of(args)
    name = found.require_cm_database()
    with sqlserver.connect(found.cm_database_place, name, os.environ) as connection:
        at = schema_migrations.applied(connection, schema.SCHEMA)
        rows = counts.counts(connection, found.name) if counted and at else {}
        return name, at, rows


def status(args: argparse.Namespace) -> tuple[int, str]:
    """Print the records schema's migration, the kit's latest, the ones waiting, and counts."""
    name, at, rows = _at(args, args.counts)
    waiting = schema_migrations.pending(at, schema.MIGRATIONS, schema.KIT)
    latest = len(schema.MIGRATIONS)
    if args.json:
        body: dict[str, object] = {
            "database": name,
            "schema": schema.SCHEMA,
            "at": at,
            "latest": latest,
        }
        if args.counts:
            body["counts"] = rows
        return (1 if waiting else 0), json.dumps(body, indent=2)
    lines = [f"{name}: {schema.SCHEMA} is at migration {at}; {schema.KIT} knows {latest}"]
    lines += [f"Waiting: {m.number}, {m.name}" for m in waiting]
    if waiting:
        lines.append("Run cm database upgrade")
    if rows:
        lines.append(table.render([{"Table": n, "Rows": c} for n, c in rows.items()]))
    return (1 if waiting else 0), "\n".join(lines)


def upgrade(args: argparse.Namespace) -> tuple[int, str]:
    """Run the migrations the records schema lacks, in one transaction, or list them."""
    found = api.settings_of(args)
    name = found.require_cm_database()
    if args.dry_run:
        _, at, _ = _at(args)
        waiting = schema_migrations.pending(at, schema.MIGRATIONS, schema.KIT)
        lines = [f"Would run migration {m.number}, {m.name}" for m in waiting]
        return 0, "\n".join(lines or [f"{name}: {schema.SCHEMA} is at the latest migration"])
    with sqlserver.connect(
        found.cm_database_place, name, os.environ, autocommit=False
    ) as connection:
        ran = schema_migrations.apply(connection, schema.SCHEMA, schema.MIGRATIONS, schema.KIT)
    lines = [f"Ran migration {m.number}, {m.name}" for m in ran]
    return 0, "\n".join(lines or [f"{name}: {schema.SCHEMA} is at the latest migration"])


def settings(args: argparse.Namespace) -> tuple[int, str]:
    """Add the database section to the settings files."""
    return setup.write(
        settings_module.workspace_folder(args.workspace),
        args.server,
        args.cm_database,
        args.port,
        args.authentication,
        args.user,
        args.password_variable,
        args.certificate,
    )
