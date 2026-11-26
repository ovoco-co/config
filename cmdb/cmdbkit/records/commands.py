"""The `cmdb records` commands: check, move, load, and add."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any

from cmdbkit import attest, database, model, settings
from cmdbkit.names import name_of
from cmdbkit.records import add, approvals, changes, check, files, held, load, move, rows
from cmdbkit.report import FOUND, OK, show
from cmdbkit.sets import export, guard
from cmdbkit.tables import compare, listing, plan
from cmdbkit.workbooks import provenance, questions, teams
from cmdbkit.workbooks.commands import entries_of


@dataclass
class Prepared:
    """The records, the rows they make, the rows the database has, and the changes between."""

    model: model.Model
    plan: plan.Plan
    wanted: rows.Rows
    held: held.Held
    changes: changes.Changes


def read_records(
    found: settings.Settings, source: Path | None = None
) -> tuple[model.Model, files.Found, list[files.Finding]]:
    """Return the model, the records in a folder or the data folder, and the check's findings."""
    found_model = model.load(found.model_folder)
    found_records = (
        files.read_over(found_model, source, found.data_folder)
        if source
        else files.read(found_model, found.data_folder)
    )
    return found_model, found_records, check.findings(found_model, found_records)


def checked_records(
    found: settings.Settings, source: Path | None = None
) -> tuple[model.Model, files.Found]:
    """Return the model and the records, refusing records the check faults."""
    found_model, found_records, findings = read_records(found, source)
    if findings:
        plural = "s" if len(findings) > 1 else ""
        raise settings.Refused(
            f"The records have {len(findings)} finding{plural}; "
            f"run cmdb records check{f' --from {source}' if source else ''}"
        )
    return found_model, found_records


def prepare(
    connection: Any, found: settings.Settings, found_model: model.Model, found_records: files.Found
) -> Prepared:
    """Return what a load would change, refusing a database that lacks part of the table plan."""
    found_plan = plan.plan(found_model)
    lacking = compare.lacking(found_plan, listing.read(connection, plan.SCHEMA))
    if lacking:
        raise settings.Refused(
            f"{found.database} lacks {len(lacking)} statements of the table "
            "plan; run cmdb tables check"
        )
    wanted = rows.wanted(found_model, found_records)
    have = held.read(connection, found_plan)
    return Prepared(found_model, found_plan, wanted, have, changes.changes(wanted, have.rows))


def change_lines(database_name: str, prepared: Prepared, removing: bool = False) -> list[str]:
    """Return a line per table that changes, a line per row the files lack, and the totals."""
    found = prepared.changes
    lines = []
    for type_name in prepared.model.types():
        table = name_of(type_name)
        added = len(found.added.get(table, []))
        changed = len(found.changed.get(table, {}))
        linked = sum(len(v) for k, v in found.links.items() if prepared.wanted.sources[k] == table)
        if added or changed or linked:
            lines.append(f"{table}: added {added}, changed {changed}, links {linked}")
    word = "removed" if removing else "not in the files"
    lines += [
        f"{table} {name}: {word}" for table, names in found.unrecorded.items() for name in names
    ]
    removed = sum(len(v) for v in found.unrecorded.values()) if removing else 0
    if found.empty and not removed:
        return [*lines, f"{database_name}: no change"]
    totals = (
        f"{database_name}: added {sum(len(v) for v in found.added.values())}, "
        f"changed {sum(len(v) for v in found.changed.values())}, "
        f"links {sum(len(v) for v in found.links.values())}"
    )
    return [*lines, totals + (f", removed {removed}" if removing else "")]


def result_of(
    database_name: str, dry_run: bool, ran: int, found: changes.Changes
) -> dict[str, Any]:
    """Return a load's result for JSON."""
    return {
        "database": database_name,
        "dry_run": dry_run,
        "ran": ran,
        "added": found.added,
        "changed": {t: list(v) for t, v in found.changed.items()},
        "links": found.links,
        "unrecorded": found.unrecorded,
    }


def grade_mix(
    found_model: model.Model,
    records: dict[str, list[files.Record]],
    source: Path | None,
    base: Path,
) -> dict[str, dict[str, int]]:
    """Return each type's count of records at each grade, and with none, for types with records.

    A record's grade comes from the folder the records were read from, else from the data folder.
    """
    lists = set(teams.load(found_model).lookups)
    mix: dict[str, dict[str, int]] = {}
    for type_name in found_model.types():
        held = records.get(type_name, [])
        if not held or type_name in lists:
            continue
        entries = entries_of(source, base, type_name)
        counts = dict.fromkeys([*provenance.GRADES, "none"], 0)
        for record in held:
            grade = entries.get(str(record.get("Name")), provenance.Entry()).grade
            counts[grade if grade in provenance.GRADES else "none"] += 1
        mix[type_name] = {k: v for k, v in counts.items() if v}
    return mix


def plural(count: int, word: str) -> str:
    """Return a count with its word, the word with an s unless the count is one."""
    return f"{count} {word}{'' if count == 1 else 's'}"


def measures_of(
    found_model: model.Model,
    records: dict[str, list[files.Record]],
    source: Path | None,
    base: Path,
    trial: Path,
    cycles_folder: Path,
) -> dict[str, dict[str, Any]]:
    """Return each keeping team's measures: records, values stated and sourced, grades, and open
    questions, with each Source from the folder the records were read from, else the data folder."""
    found_teams = teams.load(found_model)
    cycles = attest.load(cycles_folder)
    today = date.today()
    asked_before = questions.held(trial) if (trial / questions.FILE).is_file() else []
    result: dict[str, dict[str, Any]] = {}
    for team in found_teams.teams():
        types = [t for t in found_teams.types_of(team) if not found_teams.is_lookup(t)]
        entries = {t: entries_of(source, base, t) for t in types}
        held = {t: records.get(t, []) for t in types}
        stated = sourced = 0
        grades = dict.fromkeys([*provenance.GRADES, "none"], 0)
        for type_name, kept in held.items():
            for record in kept:
                entry = entries[type_name].get(str(record.get("Name")), provenance.Entry())
                grades[entry.grade if entry.grade in provenance.GRADES else "none"] += 1
                for attribute, value in record.items():
                    if attribute == "Name" or value in (None, "", []):
                        continue
                    stated += 1
                    sourced += bool(entry.source or entry.values.get(attribute))
        due = attest.due(found_model, {**records, **held}, types, cycles, today)
        result[team] = {
            "records": sum(len(k) for k in held.values()),
            "attested": sum(len(k) for k in held.values()) - len(due),
            "stated": stated,
            "sourced": sourced,
            "grades": {k: v for k, v in grades.items() if v},
            "questions": len(questions.asked(found_model, held, entries, asked_before)),
        }
    return result


def show_measures(found: settings.Settings, source: Path | None, as_json: bool) -> int:
    """Print each keeping team's measures of the collection."""
    found_model, found_records, _ = read_records(found, source)
    measured = measures_of(
        found_model,
        found_records.records,
        source,
        found.data_folder,
        found.folder / "trial",
        found.model_folder,
    )
    lines = []
    for team, counts in measured.items():
        share = round(100 * counts["sourced"] / counts["stated"]) if counts["stated"] else 0
        grades = ", ".join(f"{k} {v}" for k, v in counts["grades"].items()) or "none"
        lines.append(
            f"{team}: {plural(counts['records'], 'record')}; "
            f"{counts['attested']} attested within their cycle; "
            f"{plural(counts['stated'], 'value')}, {share} percent with a source; "
            f"grades {grades}; {plural(counts['questions'], 'open question')}"
        )
    show(as_json, measured, lines)
    return OK


def show_approvals(
    found: settings.Settings,
    source: Path | None,
    window: str,
    with_missing: bool,
    today_text: str | None,
    as_json: bool,
) -> int:
    """Print the software approvals that lapse within the window, and with_missing the versions
    a baseline lists with no approval that stands; FOUND where it prints a row."""
    if not window.isdigit():
        raise settings.Refused(f"--expiring takes a whole number of days, not {window}")
    try:
        today = date.fromisoformat(today_text) if today_text else date.today()
    except ValueError as error:
        raise settings.Refused(
            f"--today takes a day written 2026-11-15, not {today_text}"
        ) from error
    found_model, found_records, _ = read_records(found, source)
    soon = approvals.expiring(found_model, found_records, today, int(window))
    lacking = approvals.missing(found_model, found_records, today) if with_missing else None
    result: dict[str, Any] = {"expiring": [asdict(r) for r in soon]}
    if lacking is not None:
        result["missing"] = [asdict(m) for m in lacking]
    show(as_json, result, approvals.report(soon, lacking, False).splitlines())
    return FOUND if soon or lacking else OK


def check_records(
    found: settings.Settings, source: Path | None, as_json: bool, grades: bool = False
) -> int:
    """Print each record that breaks a rule, and the count of records; with grades, the mix."""
    found_model, found_records, findings = read_records(found, source)
    count = found_records.count
    lines = [f"{f.type} {f.name}: {f.rule}: {f.detail}".strip() for f in findings]
    result: dict[str, Any] = {"records": count, "findings": [asdict(f) for f in findings]}
    if grades:
        mix = grade_mix(found_model, found_records.records, source, found.data_folder)
        lines += [
            f"{t}: " + ", ".join(f"{k} {v}" for k, v in counts.items()) for t, counts in mix.items()
        ]
        result["grades"] = mix
    lines.append(
        f"{count} records, {len(findings) or 'no'} finding{'s' if len(findings) > 1 else ''}"
    )
    show(as_json, result, lines)
    return FOUND if findings else OK


def move_records(
    found: settings.Settings, model_folder: Path, out: Path, dry_run: bool, as_json: bool
) -> int:
    """Move the workspace's records onto a new model by its map, and print the report."""
    the_map = move.read_map(model_folder)
    if out.exists() and not dry_run:
        raise settings.Refused(f"{out} already exists; name a new folder for the moved model")
    old = model.load(found.model_folder)
    new = model.load(model_folder)
    faults = move.map_faults(the_map, old, new)
    if faults:
        raise settings.Refused("The map names what the models lack: " + "; ".join(faults))
    seeded = move.seeded_of(new, move.lists_of(new, model_folder / "data"))
    found_records = files.read(old, found.data_folder)
    moved = move.move_all(old, found_records.records, new, seeded, the_map, found.name)
    lines = [
        line
        for section, held_lines in moved.report.items()
        for line in (f"{section}:", *(f"  {h}" for h in held_lines))
    ]
    placed = "Not placed" not in moved.report
    if not placed:
        lines.append(
            f"Moved nothing: {len(moved.report['Not placed'])} records or values have no place"
        )
    elif dry_run:
        lines.append(f"Would move {moved.count} records")
    else:
        move.write_folder(moved, model_folder, out)
        lines.append(f"Moved {moved.count} records into {out}")
    show(as_json, {"report": moved.report, "records": moved.count, "out": str(out)}, lines)
    return OK if placed else FOUND


def load_records(
    found: settings.Settings, dry_run: bool, environ: Mapping[str, str], as_json: bool
) -> int:
    """Make the tables match the records in one transaction, or with a dry run print the changes."""
    found_model, found_records = checked_records(found)
    with database.connect(found, found.database, environ, autocommit=False) as connection:
        cutover = guard.read_cutover(connection)
        if cutover:
            raise settings.Refused(
                f"{found.database} passed {cutover}; the data files are no "
                "longer the record. Amend from a working set with cmdb sets "
                "amend --from <working-set-folder>"
            )
        prepared = prepare(connection, found, found_model, found_records)
        ran = 0
        if not dry_run:
            with database.transaction(connection):
                ran = load.apply(
                    connection, found_model, prepared.wanted, prepared.held, prepared.changes
                )
                if ran:
                    database.run(connection, [guard.stamp_statement()])
    lines = change_lines(found.database, prepared)
    show(
        as_json,
        result_of(found.database, dry_run, ran, prepared.changes),
        ["Would change:", *lines] if dry_run else lines,
    )
    return OK


def add_lines(database_name: str, planned: add.Planned) -> list[str]:
    """Return a line per file, a line per value kept as text, and the totals."""
    lines = [
        f"{o.file}: {o.result} {o.type} {o.name}".rstrip() + (f": {o.reason}" if o.reason else "")
        for o in planned.outcomes
    ]
    lines += [
        f"{u.file}: {u.attribute} {u.value} matches no {u.target}, kept as text"
        for u in planned.unresolved
    ]
    tally = {r: sum(o.result == r for o in planned.outcomes) for r in add.RESULTS}
    return [
        *lines,
        f"{database_name}: "
        + ", ".join(f"{r} {n}" for r, n in tally.items())
        + f", kept as text {len(planned.unresolved)}",
    ]


def insert_added(
    connection: Any,
    found_model: model.Model,
    existing: dict[str, list[files.Record]],
    have: held.Held,
    added: dict[str, list[files.Record]],
) -> int:
    """Insert the added records' rows and links alone, and return the count of statements."""
    joined = files.Found(
        records={t: [*existing.get(t, []), *added.get(t, [])] for t in found_model.types()}
    )
    wanted = rows.wanted(found_model, joined)
    new = {name_of(t): [str(r["Name"]) for r in listed] for t, listed in added.items()}
    only = changes.Changes(
        added=new,
        links={
            link: [s for s in sources if s in new.get(wanted.sources[link], [])]
            for link, sources in changes.changes(wanted, have.rows).links.items()
            if any(s in new.get(wanted.sources[link], []) for s in sources)
        },
    )
    return load.apply(connection, found_model, wanted, have, only)


def add_records(
    found: settings.Settings,
    source: Path,
    dry_run: bool,
    environ: Mapping[str, str],
    as_json: bool,
) -> int:
    """Enter the decision files of a folder by adding records, and print what each file did."""
    found_model = model.load(found.model_folder)
    decisions, unread = add.read_folder(source)
    with database.connect(found, found.database, environ, autocommit=False) as connection:
        cutover = guard.read_cutover(connection)
        if cutover:
            found_plan = plan.plan(found_model)
            lacking = compare.lacking(found_plan, listing.read(connection, plan.SCHEMA))
            if lacking:
                raise settings.Refused(
                    f"{found.database} lacks {len(lacking)} statements of the table "
                    "plan; run cmdb tables check"
                )
            have = held.read(connection, found_plan)
            existing = export.records_of(found_model, have.rows)
        else:
            existing = files.read(found_model, found.data_folder).records
        planned = add.planned(found_model, existing, decisions)
        planned.outcomes[:0] = unread
        if planned.added and not dry_run:
            if cutover:
                with database.transaction(connection):
                    insert_added(connection, found_model, existing, have, planned.added)
                    database.run(connection, [guard.stamp_statement()])
            else:
                add.write_together(
                    found.data_folder,
                    {t: [*existing.get(t, []), *listed] for t, listed in planned.added.items()},
                )
    lines = add_lines(found.database, planned)
    result = {
        "database": found.database,
        "dry_run": dry_run,
        "cutover": bool(cutover),
        "outcomes": [asdict(o) for o in planned.outcomes],
        "kept_as_text": [asdict(u) for u in planned.unresolved],
        "added": {t: [r["Name"] for r in listed] for t, listed in planned.added.items()},
    }
    show(as_json, result, ["Would add:", *lines] if dry_run else lines)
    return planned.code
