"""The `cm warehouse` commands: the tables, the dimensions, and the facts."""

import json
import tomllib
from collections.abc import Mapping
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from kitcore import sqlserver as database
from kitcore.sqlserver import Place

from cmkit import output, table
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.errors import Failure
from cmkit.settings import Settings
from cmkit.warehouse import (
    catalog,
    compare,
    export,
    facts,
    history,
    load,
    plan,
    records,
    sql,
    summary,
)
from cmkit.warehouse.sql import quote


def cm_listing(found: Settings, environ: Mapping[str, str]) -> catalog.Listing:
    """Return what the CM database has in the schema of the CM tables."""
    with database.connect(
        found.warehouse_place, found.warehouse_cm_database, environ
    ) as connection:
        return catalog.listing_of(catalog.rows_of(connection, CM_SCHEMA))


def warehouse_listing(found: Settings, environ: Mapping[str, str]) -> catalog.Listing:
    """Return what the warehouse database has in the warehouse's schema."""
    with database.connect(found.warehouse_place, found.warehouse_database, environ) as connection:
        return catalog.listing_of(catalog.rows_of(connection, found.warehouse_schema))


CM_SCHEMA = "cm"


def run_statements(found: Settings, environ: Mapping[str, str], statements: list[str]) -> int:
    """Run the statements in the warehouse database, and return how many ran."""
    with database.connect(found.warehouse_place, found.warehouse_database, environ) as connection:
        return database.run(connection, statements)


def planned_report(name: str, planned: plan.Plan) -> tuple[int, str]:
    """Return the plan's exit code and report: its counts, then each CM table lacking."""
    dimensions = sum(1 for t in planned.tables if t.kind == "dimension")
    facts = sum(1 for t in planned.tables if t.kind == "fact")
    schema = planned.tables[0].schema
    lines = [
        f"{name}: {dimensions} dimensions, {facts} facts, and the load control table in {schema}"
    ]
    return (0 if planned.ready else 1), "\n".join([*lines, *planned.lacking])


def ready(planned: plan.Plan) -> None:
    """Refuse a plan whose dimensions read a CM table the CM database lacks."""
    if not planned.ready:
        raise Failure(f"{planned.lacking[0]}; the plan is not ready, run cm warehouse tables plan")


def whole(planned: plan.Plan, held: catalog.Listing, name: str) -> None:
    """Refuse a warehouse database that lacks part of the plan, or holds an index it replaces."""
    if compare.lacking(planned.tables, held) or compare.replaced(planned.tables, held):
        schema = planned.tables[0].schema
        raise Failure(f"{name} lacks part of the {schema} plan; run cm warehouse tables check")


def checked(
    name: str,
    lacks: list[str],
    describes: list[str],
    differences: list[str],
    replaces: list[str] | None = None,
) -> tuple[int, str]:
    """Return the check's exit code and report: ready, or each thing replaced, lacking, or other."""
    replaces = replaces or []
    if not replaces and not lacks and not describes and not differences:
        return 0, f"{name}: ready"
    lines = [f"{name}:"]
    lines += [f"  replaces: {s}" for s in replaces]
    lines += [f"  lacks: {s.splitlines()[0]}" for s in lacks]
    lines += [f"  describes otherwise: {s}" for s in describes]
    lines += [f"  {d}" for d in differences]
    return (1 if replaces or lacks or differences else 0), "\n".join(lines)


def tables(
    found: Settings,
    action: str,
    empty: bool,
    dry_run: bool,
    environ: Mapping[str, str],
    as_json: bool = False,
    confirm: str | None = None,
) -> tuple[int, str]:
    """Plan, script, check, apply, or drop the warehouse's tables."""
    found.require_warehouse()
    if action == "drop":
        return drop(found, confirm, dry_run, environ, as_json)
    planned = plan.plan(cm_listing(found, environ), found.warehouse_schema)
    if action == "plan":
        if as_json:
            body: dict[str, object] = {
                "database": found.warehouse_database,
                "lacking": planned.lacking,
                "tables": [asdict(t) for t in planned.tables],
            }
            return (0 if planned.ready else 1), json.dumps(body, indent=2)
        return planned_report(found.warehouse_database, planned)
    if action == "apply":
        ready(planned)
    held = catalog.Listing() if empty else warehouse_listing(found, environ)
    statements = compare.statements(planned.tables, held)
    name = found.warehouse_database
    if action == "apply":
        if dry_run:
            return 0, sql.script(statements)
        ran = run_statements(found, environ, statements)
        if as_json:
            return 0, json.dumps({"database": name, "ran": ran}, indent=2)
        return 0, f"{name}: ran {ran} statements"
    if action == "check":
        replaces = compare.replaced(planned.tables, held)
        lacks = compare.lacking(planned.tables, held)
        describes = compare.described(planned.tables, held)
        differences = compare.differences(planned.tables, held)
        code, text = checked(name, lacks, describes, differences, replaces)
        if as_json:
            body = {
                "database": name,
                "ready": not (replaces or lacks or describes or differences),
                "replaces": replaces,
                "lacks": lacks,
                "describes": describes,
                "differences": differences,
            }
            return code, json.dumps(body, indent=2)
        return code, text
    folder = output.folder(found.output_folder) / "scripts"
    folder.mkdir(exist_ok=True)
    path = folder / f"{found.warehouse_database}-{found.warehouse_schema}.sql"
    path.write_text(sql.script(statements), encoding="utf-8", newline="\n")
    return 0, f"Wrote {path}: {len(statements)} statements"


DROP_ORDER = ("fact", "dimension", "control")


def drop(
    found: Settings, confirm: str | None, dry_run: bool, environ: Mapping[str, str], as_json: bool
) -> tuple[int, str]:
    """Drop the tables the plan names that the warehouse database holds, in one transaction."""
    name = found.warehouse_database
    if not found.warehouse_rebuildable:
        raise Failure(
            f"The settings file does not mark {name} rebuildable; the drop needs "
            "warehouse.rebuildable = true"
        )
    if confirm != name:
        raise Failure(f"--confirm names {confirm}, and the settings file names {name}")
    planned = plan.plan(cm_listing(found, environ), found.warehouse_schema)
    held = warehouse_listing(found, environ)
    statements = [
        sql.drop_table(t)
        for kind in DROP_ORDER
        for t in planned.tables
        if t.kind == kind and t.name in held.tables
    ]
    if dry_run:
        return 0, sql.script(statements)
    with database.connect(rebuild_place(found), name, environ, autocommit=False) as connection:
        with database.transaction(connection):
            database.run(connection, statements)
    if as_json:
        return 0, json.dumps({"database": name, "dropped": len(statements)}, indent=2)
    return 0, f"{name}: dropped {len(statements)} tables"


def cm_records(
    found: Settings, environ: Mapping[str, str], planned: plan.Plan
) -> dict[str, list[records.Row]]:
    """Return each dimension's records, read from the CM tables with SELECT alone."""
    schema = quote(CM_SCHEMA)
    found_records: dict[str, list[records.Row]] = {}
    with database.connect(
        found.warehouse_place, found.warehouse_cm_database, environ
    ) as connection:
        names: dict[str, dict[int, str]] = {}
        for dimension in planned.dimensions:
            targets = {t for a in dimension.attributes for _, t in a.targets}
            for target in targets - set(names):
                names[target] = dict(
                    database.query(connection, f"SELECT [id], [name] FROM {schema}.{quote(target)}")
                )
            plain = [
                column
                for a in dimension.attributes
                if a.kind != "references"
                for column in ([c for c, _ in a.targets] if a.kind == "reference" else [a.source])
            ]
            columns = ["id", "name", *plain]
            rows = [
                dict(zip(columns, row, strict=True))
                for row in database.query(
                    connection,
                    f"SELECT {load.listed(columns)} FROM {schema}.{quote(dimension.source)}",
                )
            ]
            links: dict[str, list[records.Row]] = {}
            for attribute in dimension.attributes:
                if attribute.kind == "references":
                    linked = ["source_id", "position", *(c for c, _ in attribute.targets)]
                    links[attribute.source] = [
                        dict(zip(linked, row, strict=True))
                        for row in database.query(
                            connection,
                            f"SELECT {load.listed(linked)} FROM {schema}.{quote(attribute.source)}",
                        )
                    ]
            found_records[dimension.table] = records.records_of(dimension, rows, names, links)
    return found_records


def dimensions(
    found: Settings, dry_run: bool, environ: Mapping[str, str], as_json: bool = False
) -> tuple[int, str]:
    """Bring each dimension to the CM tables in one transaction, keeping the rows it replaces."""
    found.require_warehouse()
    planned = plan.plan(cm_listing(found, environ), found.warehouse_schema)
    ready(planned)
    whole(planned, warehouse_listing(found, environ), found.warehouse_database)
    held = cm_records(found, environ, planned)
    schema = found.warehouse_schema
    result: summary.Counts = {}
    rows: list[str] = []
    listed: dict[str, dict[str, list[Any]]] = {}
    with database.connect(
        found.warehouse_place, found.warehouse_database, environ, autocommit=False
    ) as connection:
        at = database.query(connection, "SELECT SYSUTCDATETIME()")[0][0]
        with database.transaction(connection):
            for dimension in planned.dimensions:
                current = load.current_rows(connection, schema, dimension)
                changes = history.changes(dimension, held[dimension.table], current)
                result[dimension.table] = summary.dimension_counts(changes)
                if dry_run:
                    rows += summary.dry_run_rows(dimension.table, dimension.key, changes, current)
                    names = {row[dimension.key]: row["name"] for row in current.values()}
                    listed[dimension.table] = {
                        "open": changes.opened,
                        "close": [names[k] for k in changes.closed],
                        "retire": [names[k] for k in changes.retired],
                    }
                    continue
                load.add_unknown(connection, schema, dimension.table)
                load.change_dimension(connection, schema, dimension, changes, at)
            if not dry_run:
                load.record_run(
                    connection,
                    schema,
                    "dimensions",
                    at,
                    None,
                    summary.control_message(result),
                    found.network,
                    found.name,
                )
    if as_json:
        body: dict[str, object] = {
            "database": found.warehouse_database,
            "dry_run": dry_run,
            "dimensions": result,
        }
        if dry_run:
            body["rows"] = listed
        return 0, json.dumps(body, indent=2, default=str)
    lines = summary.dimension_lines(result) + rows + ([summary.DRY_RUN] if dry_run else [])
    return 0, "\n".join(lines)


FACTS = (
    ("fact_work_item_transition", ("work_item_number", "revision")),
    ("fact_work_item_revision", ("work_item_number", "revision")),
    ("fact_install", ("install_number",)),
    ("fact_work_item_release", ("work_item_number",)),
    ("fact_pi_objective", ("increment", "area_path", "objective", "loaded_at")),
    ("fact_atc_measure", ("repository", "build_id", "job_attempt", "kind", "part", "measure")),
    ("fact_pull_request", ("repository", "pull_request_number")),
    ("fact_atc_run", ("repository", "build_id", "job_attempt")),
    ("fact_release", ("tag",)),
    ("fact_submission", ("contract", "delivery_order", "deliverable", "due")),
    ("fact_release_scan", ("tag", "tool", "category")),
    ("fact_design_finding", ("tag", "finding")),
    ("fact_design_reading", ("release", "database", "side")),
    ("fact_site_expected", ("site", "system")),
)
# A pull request's review is worked out from its votes, so an export with the pull requests
# and without the votes would read each review as no approval.
VOTES = "pull_request_vote"
OPTIONAL_FACTS = {
    "fact_work_item_release": "work_item_release",
    "fact_pi_objective": "pi_objective",
    "fact_atc_measure": "atc_measure",
    "fact_pull_request": "pull_request",
    "fact_atc_run": "atc_run",
    "fact_release": "tag",
    "fact_submission": "submission",
    "fact_release_scan": "release_scan",
    "fact_design_finding": "design_finding",
    "fact_design_reading": "design_object",
    "fact_site_expected": "site_expected",
}


def load_facts(
    found: Settings, source: Path, dry_run: bool, environ: Mapping[str, str], as_json: bool = False
) -> tuple[int, str]:
    """Load the transitions, the revisions, and the installs from the record export, at once."""
    found.require_warehouse()
    read = export.read(source)
    planned = plan.plan(cm_listing(found, environ), found.warehouse_schema)
    ready(planned)
    whole(planned, warehouse_listing(found, environ), found.warehouse_database)
    schema = found.warehouse_schema
    result: summary.Counts = {}
    opened: summary.Counts = {}
    left: list[tuple[str, str]] = []
    rows: list[str] = []
    listed: dict[str, dict[str, list[list[Any]]]] = {}
    with database.connect(
        found.warehouse_place, found.warehouse_database, environ, autocommit=False
    ) as connection:
        at = database.query(connection, "SELECT SYSUTCDATETIME()")[0][0]
        versions = {t: load.versions(connection, schema, t) for t, _ in facts.JOINS}
        made = {
            "fact_work_item_transition": facts.transitions(
                read.records["work_item"],
                read.records["work_item_state"],
                read.run,
                read.network,
                read.workspace,
            ),
            "fact_work_item_revision": facts.revisions(
                read.records["work_item"], read.run, read.network, read.workspace
            ),
        }
        made["fact_work_item_release"] = facts.releases(
            read.records["work_item_release"], read.run, read.network, read.workspace
        )
        made["fact_pi_objective"] = facts.objectives(
            read.records["pi_objective"], read.run, read.network, read.workspace
        )
        made["fact_atc_measure"] = facts.atc_measures(
            read.records["atc_run"],
            read.records["atc_measure"],
            read.run,
            read.network,
            read.workspace,
        )
        made["fact_pull_request"] = facts.pull_requests(
            read.records["pull_request"],
            read.records["pull_request_vote"],
            read.run,
            read.network,
            read.workspace,
        )
        made["fact_atc_run"] = facts.atc_runs(
            read.records["atc_run"], read.run, read.network, read.workspace
        )
        made["fact_release"] = facts.tags(
            read.records["tag"], read.run, read.network, read.workspace
        )
        made["fact_submission"] = facts.submissions(
            read.records["submission"], read.run, read.network, read.workspace
        )
        for table, made_by, type_name in (
            ("fact_release_scan", facts.release_scans, "release_scan"),
            ("fact_design_finding", facts.design_findings, "design_finding"),
            ("fact_design_reading", facts.design_readings, "design_object"),
            ("fact_site_expected", facts.site_expected, "site_expected"),
        ):
            made[table] = made_by(read.records[type_name], read.run, read.network, read.workspace)
        made["fact_install"], unknown = facts.installs(
            read.records["install"], versions, read.run, read.network, read.workspace
        )
        with database.transaction(connection):
            if not dry_run:
                for table, _ in facts.JOINS:
                    load.add_unknown(connection, schema, table)
            for table, identity in FACTS:
                if OPTIONAL_FACTS.get(table) in read.absent:
                    left.append((table, OPTIONAL_FACTS[table]))
                    continue
                if table == "fact_pull_request" and VOTES in read.absent:
                    left.append((table, VOTES))
                    continue
                found_rows = made[table]
                held = (
                    load.held_facts(
                        connection,
                        schema,
                        table,
                        list(found_rows[0]),
                        identity,
                        read.network,
                        read.workspace,
                    )
                    if found_rows
                    else {}
                )
                diff = facts.changes(found_rows, held, identity)
                result[table] = summary.fact_counts(len(found_rows), diff)
                if dry_run:
                    rows += summary.fact_dry_run_rows(table, diff, identity)
                    listed[table] = {
                        "add": [[row[c] for c in identity] for row in diff.added],
                        "change": [[row[c] for c in identity] for row in diff.changed],
                    }
                else:
                    load.change_facts(
                        connection, schema, table, diff, identity, read.network, read.workspace
                    )
            records = {
                "dim_iteration": facts.iteration_records(
                    read.records["iteration"], found.increments
                ),
                "dim_area_path": facts.area_records(read.records["work_item"]),
            }
            for dimension in planned.from_export:
                if dimension.source in read.absent:
                    left.append((dimension.table, dimension.source))
                    continue
                current = history.of_projects(
                    load.current_rows(connection, schema, dimension), records[dimension.table]
                )
                changes = history.changes(dimension, records[dimension.table], current)
                opened[dimension.table] = summary.dimension_counts(changes)
                if not dry_run:
                    load.add_unknown(connection, schema, dimension.table)
                    load.change_dimension(connection, schema, dimension, changes, at)
            if not dry_run:
                load.record_run(
                    connection,
                    schema,
                    "facts",
                    at,
                    read.exported_at,
                    summary.control_message({**result, **opened}),
                    read.network,
                    read.workspace,
                )
    code = summary.code_of(unknown)
    if as_json:
        body = {
            "database": found.warehouse_database,
            "dry_run": dry_run,
            "export": read.run,
            "facts": result,
            "dimensions": opened,
            "left": [table for table, _ in left],
            "unknown": unknown,
            "not_loaded": read.not_loaded,
        }
        if dry_run:
            body["rows"] = listed
        return code, json.dumps(body, indent=2)
    lines = summary.fact_lines(result, unknown, read.not_loaded, opened, left) + rows
    return code, "\n".join(lines + ([summary.DRY_RUN] if dry_run else []))


CONTROL = ("loader", "network", "workspace", "last_run", "watermark", "message")
CONTROL_HEADINGS = ("Loader", "Network", "Workspace", "Last run", "Watermark", "Message")


def _shown(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat(timespec="seconds") + "Z"
    return "" if value is None else value


def control(found: Settings, environ: Mapping[str, str], as_json: bool = False) -> tuple[int, str]:
    """Print the load control table: each loader's last run in each workspace and network."""
    found.require_warehouse()
    name = load.named(found.warehouse_schema, "load_control")
    with database.connect(found.warehouse_place, found.warehouse_database, environ) as connection:
        held = database.query(
            connection,
            f"SELECT {load.listed(list(CONTROL))} FROM {name}"
            " ORDER BY [loader], [network], [workspace]",
        )
    rows = [dict(zip(CONTROL_HEADINGS, map(_shown, row), strict=True)) for row in held]
    if as_json:
        return 0, json.dumps({"database": found.warehouse_database, "rows": rows}, indent=2)
    if not rows:
        return 0, f"No load has run in {found.warehouse_database}"
    return 0, table.render(rows, limits={"Message": 60})


def _section(given: list[tuple[str, Any]]) -> str:
    """Return a warehouse section with each line given a value."""
    lines = [
        f"{key} = {value if isinstance(value, int) else json.dumps(value)}"
        for key, value in given
        if value is not None
    ]
    return "\n".join(["[warehouse]", *lines])


def _write_joined(
    found: Settings,
    path: Path,
    before: str,
    server: str,
    cm_database: str,
    port: int | None,
    authentication: str | None,
    user: str | None,
    password_variable: str | None,
    database_name: str | None,
    schema: str | None,
    certificate: str | None,
) -> tuple[int, str]:
    """Write the app's warehouse section, and the certificate into the local file."""
    local_path = workspace_module.local_file(found.folder)
    local_before = local_path.read_text(encoding="utf-8") if local_path.is_file() else None
    if certificate is not None and local_before and "warehouse" in tomllib.loads(local_before):
        raise Failure(
            f"{local_path.name} has a warehouse section already; change its lines in a text editor"
        )
    app = _section(
        [
            ("server", server),
            ("port", port),
            ("authentication", authentication),
            ("user", user),
            ("password_variable", password_variable),
            ("cm_database", cm_database),
            ("database", database_name),
            ("schema", schema),
        ]
    )
    path.write_text(before.rstrip("\n") + "\n\n" + app + "\n", encoding="utf-8", newline="\n")
    shown = [f"Added to {path}:", app]
    if certificate is not None:
        local = _section([("certificate", certificate)])
        start = (local_before or "").rstrip("\n")
        local_path.write_text(
            (start + "\n\n" if start else "") + local + "\n", encoding="utf-8", newline="\n"
        )
        shown += [f"Added to {local_path}:", local]
    try:
        settings_module.load_joined(found.folder, lambda *_: None).require_warehouse()
    except (settings_module.BadSettingsFile, settings_module.SettingMissing) as error:
        path.write_text(before, encoding="utf-8", newline="\n")
        if local_before is None:
            local_path.unlink(missing_ok=True)
        else:
            local_path.write_text(local_before, encoding="utf-8", newline="\n")
        raise Failure(f"{error}; the settings files are as they were") from error
    shown.append("Bring the app's file to the settings repository by a pull request, and tag it.")
    return 0, "\n".join(shown)


def rebuild_place(found: Settings) -> Place:
    """Return the warehouse's server and sign-in for a drop, with the rebuild login where named."""
    if not found.warehouse_rebuild_user:
        return found.warehouse_place
    return replace(
        found.warehouse_place,
        user=found.warehouse_rebuild_user,
        password_variable=found.warehouse_rebuild_password_variable,
    )


def write_settings(
    found: Settings,
    server: str,
    cm_database: str,
    port: int | None = None,
    authentication: str | None = None,
    user: str | None = None,
    password_variable: str | None = None,
    database_name: str | None = None,
    schema: str | None = None,
    certificate: str | None = None,
) -> tuple[int, str]:
    """Add the warehouse section to the settings file, and leave the files as they were on a fault.

    With the split layout, the certificate is a path on this computer, so it goes into the
    warehouse section of the local file, and the rest into the app's file.
    """
    path = workspace_module.settings_file(found.folder)
    before = path.read_text(encoding="utf-8")
    if "warehouse" in tomllib.loads(before):
        raise Failure(f"{path} has a warehouse section already; change its lines in a text editor")
    if settings_module.is_app_file(before):
        return _write_joined(
            found,
            path,
            before,
            server,
            cm_database,
            port,
            authentication,
            user,
            password_variable,
            database_name,
            schema,
            certificate,
        )
    given: list[tuple[str, Any]] = [
        ("server", server),
        ("port", port),
        ("authentication", authentication),
        ("user", user),
        ("password_variable", password_variable),
        ("cm_database", cm_database),
        ("database", database_name),
        ("schema", schema),
        ("certificate", certificate),
    ]
    lines = [
        f"{key} = {value if isinstance(value, int) else json.dumps(value)}"
        for key, value in given
        if value is not None
    ]
    section = "\n".join(["[warehouse]", *lines])
    path.write_text(before.rstrip("\n") + "\n\n" + section + "\n", encoding="utf-8", newline="\n")
    try:
        settings_module.load(found.folder).require_warehouse()
    except (settings_module.BadSettingsFile, settings_module.SettingMissing) as error:
        path.write_text(before, encoding="utf-8", newline="\n")
        raise Failure(f"{error}; the settings file is as it was") from error
    return 0, f"Added to {path}:\n{section}"
