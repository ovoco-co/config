"""The `cm cmdb tables` commands: plan, script, check, and apply."""

from collections.abc import Mapping
from dataclasses import asdict

from kitcore.sqlserver_tables import quote

from cmdbkit import database, model, settings
from cmdbkit.report import FOUND, OK, show
from cmdbkit.sets import guard
from cmdbkit.tables import compare, listing, plan, removed, sql, staged


def planned(found: settings.Settings) -> plan.Plan:
    """Return the table plan of the model the settings file names."""
    return plan.plan(model.load(found.model_folder))


def counted(found_plan: plan.Plan) -> str:
    """Return the count of tables and link tables a plan states."""
    types = [t for t in found_plan.tables if t.kind == "type"]
    links = [t for t in found_plan.tables if t.kind == "link"]
    return f"{len(types)} tables and {len(links)} link tables"


def read_listing(found: settings.Settings, environ: Mapping[str, str]) -> listing.Listing:
    """Return what the CM database has in its schema."""
    with database.connect(found, found.database, environ) as connection:
        return listing.read(connection, plan.SCHEMA)


def show_plan(found: settings.Settings, as_json: bool) -> int:
    """Print the tables the model needs, and the attributes that do not map."""
    found_plan = planned(found)
    name = found.database
    result = {
        "unmapped": found_plan.unmapped,
        "tables": [{"database": name, **asdict(t)} for t in found_plan.tables],
    }
    lines = [f"{name}: {counted(found_plan)} in {plan.SCHEMA}", *found_plan.unmapped]
    show(as_json, result, lines)
    return OK if found_plan.ready else FOUND


def write_script(
    found: settings.Settings,
    empty: bool,
    environ: Mapping[str, str],
    as_json: bool,
) -> int:
    """Write the script of what the CM database lacks under the output folder."""
    held = listing.Listing() if empty else read_listing(found, environ)
    statements = compare.lacking(planned(found), held)
    folder = found.folder / "output" / "scripts"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{found.database}.sql"
    path.write_text(sql.script(statements), encoding="utf-8", newline="\n")
    show(
        as_json,
        {"database": found.database, "file": str(path), "statements": len(statements)},
        [f"Wrote {path}: {len(statements)} statements"],
    )
    return OK


def check(found: settings.Settings, environ: Mapping[str, str], as_json: bool) -> int:
    """Report what the CM database lacks and where it states otherwise than the plan."""
    held = read_listing(found, environ)
    found_plan = planned(found)
    statements = compare.lacking(found_plan, held)
    differences = compare.differences(found_plan, held)
    ready = not statements and not differences
    name = found.database
    lines = [f"{name}: ready" if ready else f"{name}:"]
    lines += [f"  lacks: {s.splitlines()[0]}" for s in statements]
    lines += [f"  {d}" for d in differences]
    show(
        as_json,
        {"database": name, "ready": ready, "lacks": statements, "differences": differences},
        lines,
    )
    return OK if ready else FOUND


def count_of(connection: object, text: str) -> int:
    """Return the one count a query gives."""
    return int(database.query(connection, text)[0][0])


def apply(
    found: settings.Settings,
    dry_run: bool,
    environ: Mapping[str, str],
    as_json: bool,
    backup_check: bool = True,
) -> int:
    """Create what the CM database lacks, or with a dry run print the statements.

    Outcomes: a required column on a table with rows comes in nullable and waits, and becomes
    NOT NULL on a later apply once no row leaves it empty; a column of another type stops the
    apply after the additions, exit 1; a table or column of what the kit removed is dropped, and
    past the cutover one with rows stops the apply instead; after the cutover, refused where the
    database has no full backup since its last write, unless the backup check is off.
    """
    found_plan = planned(found)
    if not found_plan.ready:
        raise settings.Refused("The model does not map to the plan; run cm cmdb tables plan")
    name = found.database
    schema = plan.SCHEMA
    with database.connect(found, name, environ) as connection:
        held = listing.read(connection, schema)
        rows = {
            t: count_of(connection, f"SELECT COUNT_BIG(*) FROM {quote(schema)}.{quote(t)};")
            for t in staged.growing(found_plan.tables, held)
        }
        empty = {
            (t, c): count_of(
                connection,
                f"SELECT COUNT_BIG(*) FROM {quote(schema)}.{quote(t)} WHERE {quote(c)} IS NULL;",
            )
            for t, c in staged.nullable_required(found_plan.tables, held)
        }
        stage = staged.stage(found_plan.tables, held, rows, empty)
        gone = removed.read(found.model_folder)
        held_columns = {t: set(listed.columns) for t, listed in held.tables.items()}
        drop = removed.drops(
            gone,
            schema,
            held_columns,
            {
                t: count_of(connection, f"SELECT COUNT_BIG(*) FROM {quote(schema)}.{quote(t)};")
                for t in gone.tables
                if t in held.tables
            },
            {
                (t, c): count_of(
                    connection,
                    f"SELECT COUNT_BIG(*) FROM {quote(schema)}.{quote(t)} "
                    f"WHERE {quote(c)} IS NOT NULL;",
                )
                for t, c in gone.columns
                if c in held_columns.get(t, set())
            },
            bool(guard.read_cutover(connection)),
            {t.name: {c.name for c in t.columns} for t in found_plan.tables},
        )
        dropped = [f"{schema}.{t} is in" for t in drop.tables] + [
            f"{schema}.{t}.{c} is in" for t, c in drop.columns
        ]
        stage.stopped = [
            line for line in stage.stopped if not line.startswith(tuple(dropped))
        ] + drop.stopped
        statements = [
            *stage.alters,
            *compare.lacking(plan.Plan(stage.tables), held),
            *drop.statements,
        ]
        if dry_run:
            print(sql.script(statements))
            return FOUND if stage.stopped else OK
        if statements and guard.read_cutover(connection):
            refusal = guard.backup_refusal(
                name, guard.times(connection, found_plan, name), True, backup_check
            )
            if refusal:
                raise settings.Refused(refusal)
        ran = database.run(connection, statements)
    lines = [f"{name}: ran {ran} statements"]
    lines += [f"{schema}.{t}: dropped, the kit removed it" for t in sorted(drop.tables)]
    lines += [f"{schema}.{t}.{c}: dropped, the kit removed it" for t, c in sorted(drop.columns)]
    lines += [*stage.waiting, *stage.stopped]
    result = {"database": name, "ran": ran, "waiting": stage.waiting, "stopped": stage.stopped}
    show(as_json, result, lines)
    return FOUND if stage.stopped else OK
