"""Run the release commands: render, write the file or the evidence."""

import base64
import json
import os
from collections.abc import Callable, Mapping
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet, table
from cmkit import workspace as workspace_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.change import listing as change_listing
from cmkit.errors import Failure
from cmkit.governance import measures
from cmkit.record import numstat, store
from cmkit.release import (
    audit,
    baseline,
    contents,
    design,
    history,
    kinds,
    listing,
    sarif,
    sbom,
    shipping,
    svd,
    values,
)
from cmkit.status import changes, csvfile, moment
from cmkit.transfer import manifest
from cmkit.warehouse import database as sql

LIMITS = {"Title": 40}


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _build[Built](build: Callable[[], Built]) -> Built:
    try:
        return build()
    except (
        moment.NoLoad,
        changes.UnknownIteration,
        history.NoTag,
        audit.UnknownRepository,
        change_listing.NoCommits,
        kinds.BadForm,
        shipping.Refused,
        design.Refused,
        numstat.NotAClone,
        settings_module.SettingMissing,
        sarif.Refused,
        sbom.Refused,
        baseline.NoArea,
        baseline.NoDeclaration,
        CredentialRefused,
        ServerError,
        Unreachable,
        manifest.NoItems,
        sheet.NoFile,
        sheet.NoColumn,
        store.NoStore,
        store.NotAStore,
        store.StoreBusy,
    ) as error:
        raise Failure(str(error)) from error


def _span(tag: str, since: str | None, as_of: str) -> str:
    return f"Release {tag} since {since or 'the start'}, as of {as_of}"


def releases(settings: settings_module.Settings, as_json: bool) -> tuple[int, str]:
    """List the releases; exit 1 when forms are stated and a tag matches none."""
    report = _build(lambda: listing.rows(settings, settings.folder))
    code = 1 if listing.flagged(report.rows, settings.release_types) else 0
    if as_json:
        body: dict[str, Any] = {"as_of": report.as_of, "load": report.load, "rows": report.rows}
        return code, json.dumps(body, indent=2)
    return code, f"As of {report.as_of} ({report.load} load)\n" + table.render(report.rows)


def installs(
    settings: settings_module.Settings,
    tag: str,
    since: str | None,
    as_json: bool,
    files: bool = False,
) -> tuple[int, str]:
    """List the changes a release installs and write them as a CSV file.

    With files, one row per change and file, and a line for each commit whose files are unread.
    """
    if files:
        return _files(settings, tag, since, as_json)
    report = _build(lambda: contents.rows(settings, settings.folder, tag, since))
    path = csvfile.write(
        settings.output_folder,
        f"contents-{audit.safe(tag)}",
        contents.COLUMNS,
        report.rows,
        report.as_of,
        csvfile.stamp(_now()),
        kind="release",
    )
    if as_json:
        body = {
            "tag": report.tag,
            "since": report.since,
            "as_of": report.as_of,
            "file": str(path),
            "rows": report.rows,
        }
        return 0, json.dumps(body, indent=2)
    lines = [
        _span(report.tag, report.since, report.as_of),
        table.render(report.rows, limits=LIMITS),
        f"File: {path}",
    ]
    return 0, "\n".join(lines)


def _files(
    settings: settings_module.Settings, tag: str, since: str | None, as_json: bool
) -> tuple[int, str]:
    report = _build(lambda: contents.file_rows(settings, settings.folder, tag, since))
    path = csvfile.write(
        settings.output_folder,
        f"contents-files-{audit.safe(tag)}",
        contents.FILE_COLUMNS,
        report.rows,
        report.as_of,
        csvfile.stamp(_now()),
        kind="release",
    )
    if as_json:
        body = {
            "tag": report.tag,
            "since": report.since,
            "as_of": report.as_of,
            "file": str(path),
            "rows": report.rows,
            "unread": report.unread,
        }
        return 0, json.dumps(body, indent=2)
    lines = [
        _span(report.tag, report.since, report.as_of),
        table.render(report.rows, limits=LIMITS),
        *(f"Files not read for commit {c[:8]}; run cm record load files" for c in report.unread),
        f"File: {path}",
    ]
    return 0, "\n".join(lines)


def audits(
    settings: settings_module.Settings,
    tag: str,
    since: str | None,
    as_json: bool,
    iteration: str | None = None,
) -> tuple[int, str]:
    """Audit a release, write its evidence and its record; exit 1 when it fails.

    With an iteration, it also compares the release with the changes planned for it.
    """
    _ready(settings)
    report = _build(lambda: audit.rows(settings, settings.folder, tag, since, iteration))
    path = audit.record(settings, settings.folder, report, _now())
    line = change_listing.line_of(settings.as_code(report.repository))
    with store.connect(settings.folder) as db:
        measures.note(db, line, [r for r in report.rows if r["Status"] != audit.OFF_BRANCH], _now())
    if as_json:
        body = {
            "tag": report.tag,
            "repository": report.repository,
            "since": report.since,
            "as_of": report.as_of,
            "result": report.result,
            "commits": report.commits,
            "flagged": report.flagged,
            "off_branch": report.off_branch,
            "evidence": str(path),
            "rows": report.rows,
            "iteration": report.iteration,
            "area": report.area,
            "plan": report.plan,
        }
        return report.exit, json.dumps(body, indent=2)
    counts = f"commits {report.commits}, flagged {report.flagged}, off branch {report.off_branch}"
    named = (
        f"{report.tag} in {report.repository}" if len(settings.repositories()) > 1 else report.tag
    )
    lines = [
        _span(named, report.since, report.as_of),
        table.render(report.rows, limits=LIMITS),
        *([f"Plan scope: {report.scope}"] if report.scope else []),
        *(f"Plan: {finding}" for finding in report.plan),
        f"Result: {report.result}; {counts}",
        f"Evidence: {path}",
    ]
    return report.exit, "\n".join(lines)


DRY = "Dry run: nothing written"


def _ready(settings: settings_module.Settings) -> None:
    if workspace_module.store(settings.folder).is_file():
        store.create(settings.folder)


def medias(
    settings: settings_module.Settings, tag: str, folder: str, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Record the files of a release's media with their hashes, naming a record it replaces."""
    earlier: list[str | None] = []

    def build() -> list[dict[str, Any]]:
        _ready(settings)
        earlier.append(shipping.recorded_at(settings.folder, tag))
        return shipping.record_media(settings, settings.folder, tag, Path(folder), _now(), dry_run)

    found = _build(build)
    rows = [{"Item": i["path"], "Size": i["size"], "Hash": i["sha256"]} for i in found]
    if as_json:
        return 0, json.dumps(rows, indent=2)
    first = f"Media of {tag} {'to record' if dry_run else 'recorded'}"
    if earlier and earlier[0]:
        first += f", in place of the record of {earlier[0]}"
    return 0, "\n".join([first, *([DRY] if dry_run else []), table.render(rows)])


def verifies(
    settings: settings_module.Settings, tag: str, folder: str, as_json: bool
) -> tuple[int, str]:
    """Compare a copy of a release's media with the record; exit 1 unless it is intact."""
    rows = _build(lambda: shipping.verify(settings.folder, tag, Path(folder)))
    result = "intact" if all(r["Result"] == "intact" for r in rows) else "differs"
    code = 0 if result == "intact" else 1
    if as_json:
        return code, json.dumps({"result": result, "rows": rows}, indent=2)
    return code, "\n".join([table.render(rows), f"Result: {result}"])


def scanned(
    settings: settings_module.Settings,
    tag: str,
    files: list[str],
    dry_run: bool,
    as_json: bool,
    day: str | None = None,
) -> tuple[int, str]:
    """Load a release's scan results from a sheet or a SARIF file; exit 1 for a skipped row."""

    def build() -> shipping.Loaded:
        _ready(settings)
        return shipping.load_scans(
            settings, settings.folder, tag, [Path(f) for f in files], _now(), dry_run, day
        )

    report = _build(build)
    code = 1 if report.flagged() else 0
    if as_json:
        body = {"tag": tag, "read": report.read, "kept": report.kept, "skipped": report.skipped}
        return code, json.dumps(body, indent=2)
    skipped = ", ".join(f"line {line} ({reason})" for line, reason in report.skipped) or "none"
    blocked = bool(report.skipped)
    lines = [
        f"Scans of {tag} {'loaded' if report.written else 'to load'}",
        *([DRY] if dry_run else []),
        *([sheet.WOULD if dry_run else sheet.NOTHING] if blocked else []),
        f"Read: {report.read}",
        *([] if blocked else [f"Kept: {report.kept}"]),
        f"Skipped: {skipped}",
    ]
    return code, "\n".join(lines)


def decides(
    settings: settings_module.Settings, tag: str, kind: str, by: str, text: str, dry_run: bool
) -> tuple[int, str]:
    """Record a named person's promotion decision or scan exception for a release.

    Outcomes: exit 1, recording nothing, for a promotion of a release whose baseline is not
    confirmed; Failure for an exception to scans that do not read blocked.
    """

    def build() -> None:
        _ready(settings)
        if kind == "promotion":
            baseline.require_confirmed(settings.folder, tag)
        else:
            shipping.require_blocked(settings, settings.folder, tag)
        shipping.decide(settings, settings.folder, tag, kind, by, text, _now(), dry_run)

    try:
        _build(build)
    except baseline.Refused as error:
        return 1, str(error)
    name = "Promotion decision" if kind == "promotion" else "Scan exception"
    line = f"{name} for {tag} {'to record' if dry_run else 'recorded'}, by {by}"
    return 0, "\n".join([line, *([DRY] if dry_run else [])])


def confirms(
    settings: settings_module.Settings, tag: str, by: str, reason: str, dry_run: bool
) -> tuple[int, str]:
    """Record the baseline's confirmation; exit 1, recording nothing, while it may not ship."""

    def build() -> str:
        _ready(settings)
        return baseline.confirm(settings, settings.folder, tag, by, reason, _now(), dry_run)

    try:
        commit = _build(build)
    except baseline.Refused as error:
        return 1, str(error)
    line = f"Baseline of {tag} {'to confirm' if dry_run else 'confirmed'}, by {by}, at commit"
    return 0, "\n".join([f"{line} {commit[:8]}", *([DRY] if dry_run else [])])


PROBLEM_COLUMNS = ["Work item", "Type", "Category", "Title", "State at delivery"]


def _require_area(settings: settings_module.Settings, area: str) -> None:
    """Raise NoArea where the server's area tree of the project has no such area path."""
    collection, project = settings.require_work_tracking()
    token = os.environ.get(settings.token_variable)
    if not token:
        raise Failure(f"Environment variable {settings.token_variable} is not set")
    if not baseline.known_area(baseline.area_paths(Client(collection, token).areas(project)), area):
        raise baseline.NoArea(
            f"The project {project} has no area {area}; give the path as a work item's Area"
            " field shows it, the project's name then each level after a backslash"
        )


def declares(
    settings: settings_module.Settings,
    tag: str,
    dry_run: bool,
    as_json: bool,
    area: str | None = None,
    again: baseline.Again | None = None,
) -> tuple[int, str]:
    """Declare the problems a release ships with; list the declaration with states now.

    With an area, the declaration has the problems of that area path and the paths under it.
    With none, the area is the one the settings file gives the tag's repository, if any. An
    area is checked against the server's area tree before a declaration is made. With again,
    a release that has a declaration declares anew, and the earlier one stays, withdrawn.
    """

    def build() -> baseline.Declaration:
        _ready(settings)
        folder = settings.folder
        named = area or baseline.area_of(settings, folder, tag)
        if named and (again is not None or baseline.declaration(folder, tag) is None):
            _require_area(settings, named)
        return baseline.declare(settings, folder, tag, _now(), dry_run, named, again)

    made = _build(build)
    area = made.area or None
    earlier = [
        f"Declaration {w.number} of {w.day}, {w.problems} problems, withdrawn by {w.by}: {w.reason}"
        for w in made.withdrawn
    ]
    rows = [
        {
            "Work item": p.number,
            "Type": p.kind,
            "Category": p.category,
            "Title": p.title,
            "State at delivery": p.state,
            **({} if made.recorded else {"State now": made.now.get(p.number, "")}),
        }
        for p in made.problems
    ]
    if as_json:
        body = {
            "tag": tag,
            "declared_on": made.day,
            "source": made.source,
            "recorded": made.recorded and not dry_run,
            "declaration": made.number,
            **({"area": area} if area else {}),
            "problems": rows,
            "duplicates": made.duplicates,
            "withdrawn": [asdict(w) | {"withdrawn_by": w.by} for w in made.withdrawn],
        }
        return 0, json.dumps(body, indent=2)
    source = "the baseline's confirmation" if made.source == baseline.CONFIRMED else "its tag"
    if made.recorded:
        head = [
            f"Problems of {tag} {'to declare' if dry_run else 'declared'}"
            f"{' again' if again else ''},"
            f"{' area ' + area + ',' if area else ''} as open on {made.day},"
            f" the day of {source}",
            f"Problems: {len(rows) or 'none open on ' + made.day}",
        ]
    else:
        head = [
            f"{tag} declared its problems{' of area ' + area if area else ''} on {made.day},"
            f" the day of {source}; the store is left as it was",
            f"Problems: {len(rows) or 'none open on ' + made.day}",
        ]
    lines = [*head, *([table.render(rows)] if rows else []), *earlier]
    if made.duplicates:
        lines.append("Duplicates left out: " + ", ".join(str(n) for n in made.duplicates))
    return 0, "\n".join([*lines, *([DRY] if dry_run and made.recorded else [])])


def loads_values(
    settings: settings_module.Settings, path: str, dry_run: bool, as_json: bool
) -> tuple[int, str]:
    """Load the CMDB's release values sheet; exit 1 where a row is skipped."""

    def build() -> values.Loaded:
        _ready(settings)
        return values.load(settings, settings.folder, Path(path), _now(), dry_run)

    report = _build(build)
    code = 1 if report.skipped else 0
    if as_json:
        body = {
            "read": report.read,
            "kept": report.kept,
            "by_tag": report.by_tag,
            "skipped": report.skipped,
        }
        return code, json.dumps(body, indent=2)
    skipped = ", ".join(f"line {line} ({why})" for line, why in report.skipped) or "none"
    lines = [
        f"Release values {'loaded' if report.written else 'to load'} from {path}",
        *([DRY] if dry_run else []),
        *([sheet.WOULD if dry_run else sheet.NOTHING] if report.skipped else []),
        f"Read: {report.read}",
        *(f"{tag}: {count}" for tag, count in sorted(report.by_tag.items())),
        f"Skipped: {skipped}",
    ]
    return code, "\n".join(lines)


def svds(settings: settings_module.Settings, tag: str, as_json: bool) -> tuple[int, str]:
    """Write a release's SVD, or name what it lacks and write nothing; exit 1 for the second."""

    def build() -> svd.Inputs:
        _ready(settings)
        return svd.gather(settings, settings.folder, tag)

    made = _build(build)
    missing = svd.absent(made)
    if not settings.svd_sections_folder:
        missing.insert(0, "absent: svd.sections_folder in the settings file")
    path = None if missing else svd.write(settings, settings.folder, made, _now())
    if as_json:
        body = {
            "tag": tag,
            "values": {name: {"value": v, "from": r} for name, (v, r) in made.fields.items()},
            "absent": missing,
            "file": str(path) if path else None,
        }
        return (1 if missing else 0), json.dumps(body, indent=2)
    lines = [f"Software Version Description of {tag}"]
    lines += [
        f"{name}: {value}, from {record}" for name, (value, record) in sorted(made.fields.items())
    ]
    if missing:
        return 1, "\n".join([*lines, *missing, "No document written"])
    return 0, "\n".join([*lines, f"Wrote {path}"])


def _bill_lines(bill: sbom.Bill) -> list[str]:
    packages = [
        {
            "Package": p.name,
            "Version": p.version,
            "Supplier": p.supplier,
            "License": p.license,
            "Package URL": p.purl,
            "Described": "yes" if p.described else "",
        }
        for p in bill.packages
    ]
    advisories = [
        {
            "Package": a.package,
            "Version": a.version,
            "Advisory": a.identifier,
            "Severity": a.severity,
            "Summary": a.summary,
        }
        for a in bill.advisories
    ]
    return [
        f"SHA-256: {bill.sha256}",
        f"Format: {bill.form} {bill.version}",
        f"Created: {bill.created}",
        f"Creators: {bill.creators}",
        f"Packages: {len(bill.packages)}",
        *([table.render(packages)] if packages else []),
        f"Files: {len(bill.files)}",
        f"Advisories: {len(bill.advisories)}",
        *([table.render(advisories)] if advisories else []),
    ]


def _kept_bill(settings: settings_module.Settings, tag: str) -> sbom.Bill:
    kept = sbom.recorded(settings.folder, tag)
    if kept is None:
        raise Failure(f"No bill of materials is recorded for {tag}; run cm release sbom {tag}")
    return kept.bill


def _compared(
    settings: settings_module.Settings,
    tag: str,
    as_json: bool,
    compare: str | None,
    check: bool,
) -> tuple[int, str]:
    """Run the one comparison asked for, on the recorded bill of materials."""
    _ready(settings)
    bill = _kept_bill(settings, tag)
    if compare:
        rows = sbom.compare(_kept_bill(settings, compare).packages, bill.packages)
        heading, verdict, code = f"against {compare}", "", 0
    elif check:
        found = sbom.values_of(settings.folder, tag)
        if not found:
            raise Failure(f"No release values are loaded for {tag}; run cm release values")
        rows = sbom.check(bill.packages, found)
        heading, code = "against the CMDB", 1 if rows else 0
        verdict = f"Result: {'differs from' if rows else 'matches'} the CMDB"
    else:
        media = sbom.media_of(settings.folder, tag)
        if not media:
            raise Failure(f"No media is recorded for {tag}; run cm release media")
        rows = sbom.against_media(bill.files, media)
        heading, code = "against the media", 1 if rows else 0
        verdict = f"Result: {'differs from' if rows else 'matches'} the media"
    if as_json:
        return code, json.dumps({"tag": tag, "rows": rows, "result": verdict}, indent=2)
    lines = [
        f"Bill of materials of {tag} {heading}",
        table.render(rows) if rows else "No difference",
        *([verdict] if verdict else []),
    ]
    return code, "\n".join(lines)


def sboms(
    settings: settings_module.Settings,
    tag: str,
    path: str | None,
    dry_run: bool,
    as_json: bool,
    compare: str | None = None,
    check: bool = False,
    media: bool = False,
) -> tuple[int, str]:
    """Record a release's bill of materials, or compare the recorded one.

    Outcomes: the file recorded and printed; the comparison asked for, exit 1 where the check or
    the media comparison finds a difference; Failure for a comparison given with a file.
    """
    asked = sum([bool(compare), check, media])
    if asked > 1 or (asked and (path or dry_run)):
        raise Failure("Give a file to record, or one of --compare, --check, and --media")
    if asked:
        return _build(lambda: _compared(settings, tag, as_json, compare, check))

    def build() -> tuple[sbom.Bill, str]:
        _ready(settings)
        if path is None:
            collection, project = settings.require_work_tracking()
            token = os.environ.get(settings.token_variable)
            if not token:
                raise Failure(f"Environment variable {settings.token_variable} is not set")
            data, source = sbom.from_build(Client(collection, token), project, tag)
        else:
            given = Path(path)
            if not given.is_file():
                raise sheet.NoFile(f"No file: {given}")
            data, source = given.read_bytes(), str(given)
        bill = sbom.read(data)
        sbom.record(settings.folder, tag, bill, source, _now(), dry_run)
        return bill, source

    bill, source = _build(build)
    if as_json:
        body = {"tag": tag, "source": source, "dry_run": dry_run, **asdict(bill)}
        return 0, json.dumps(body, indent=2)
    first = f"Bill of materials of {tag} {'to record' if dry_run else 'recorded'}"
    return 0, "\n".join(
        [first, *([DRY] if dry_run else []), f"Source: {source}", *_bill_lines(bill)]
    )


def statuses(settings: settings_module.Settings, tag: str, as_json: bool) -> tuple[int, str]:
    """Print a release's scans, media, and promotion; exit 1 when scans block or ATC failed."""
    rows = _build(lambda: shipping.status(settings, settings.folder, tag))
    return (1 if shipping.blocked(rows) else 0), table.render(rows, as_json=as_json)


def designs(
    settings: settings_module.Settings,
    tag: str,
    database: str,
    side: str,
    dry_run: bool,
    environ: Mapping[str, str],
    as_json: bool,
) -> tuple[int, str]:
    """Read one side of a database's design from its catalog, and keep it as the tag's reading."""

    def build() -> tuple[list[design.DesignObject], bool]:
        found = settings.require_design(database)
        _ready(settings)
        design.require_tag(settings.folder, tag)
        name = found.designed if side == "designed" else found.delivered
        with sql.connect(found.place, name, environ) as connection:
            rows = sql.query(connection, design.CATALOG)
        reading = design.reading_of(rows, name, found.place.server)
        replaced = design.keep(settings.folder, database, side, tag, reading, _now(), dry_run)
        return reading, replaced

    reading, replaced = _build(build)
    if as_json:
        body = {
            "database": database,
            "side": side,
            "release": tag,
            "counts": design.tally(reading),
            "kept": "dry run" if dry_run else "replaced" if replaced else "kept",
        }
        return 0, json.dumps(body, indent=2)
    kept = DRY if dry_run else "Replaced the earlier reading" if replaced else "Kept"
    return 0, f"Read {database} {side} at {tag}: {design.counts(reading)}\n{kept}"


def design_checks(
    settings: settings_module.Settings, tag: str, database: str, as_json: bool
) -> tuple[int, str]:
    """Compare the designed and delivered readings of a tag; exit 1 where they differ."""

    def build() -> tuple[list[design.Difference], str]:
        settings.require_design(database)
        _ready(settings)
        found = design.compare(settings.folder, database, tag)
        at = _now()
        design.keep_findings(
            settings.folder, tag, database, "check", design.check_findings(database, found), at
        )
        return found, at

    found, at = _build(build)
    path = design.evidence(settings.output_folder, database, tag, found, at)
    code = 1 if found else 0
    if as_json:
        body = {
            "database": database,
            "release": tag,
            "result": "differ" if found else "same",
            "differences": [asdict(d) for d in found],
            "evidence": str(path),
        }
        return code, json.dumps(body, indent=2)
    if not found:
        first = f"{database} at {tag}: the design and delivered databases are the same"
        return code, f"{first}\nEvidence: {path}"
    rows = [
        {
            "Object type": d.object_type,
            "Table": d.parent_object,
            "Object": d.object_name,
            "Designed": d.designed,
            "Delivered": d.delivered,
        }
        for d in found
    ]
    count = f"{len(found)} difference{'' if len(found) == 1 else 's'}"
    return code, f"{database} at {tag}: {count}\n{table.render(rows)}\nEvidence: {path}"


def _clone(settings: settings_module.Settings, tag: str) -> Path:
    """Return the clone of the repository the tag is in, or the default's where the store lacks it.

    Outcomes: the folder; SettingMissing where that repository's table has no clone line.
    """
    with store.connect(settings.folder) as db:
        found = db.execute("SELECT repository FROM tag WHERE name = ?", (tag,)).fetchone()
    if found is not None and settings.branch_of(str(found[0])) is not None:
        settings = settings.as_code(str(found[0]))
    if not settings.code_clone:
        raise settings_module.SettingMissing(
            f"Settings file names no clone for {settings.repository}; add a clone line to its"
            " table under code.repositories, or list the clone under clones in cm-local.toml"
        )
    clone = Path(settings.code_clone)
    return clone if clone.is_absolute() else settings.folder / clone


def _requested_rows(found: list[design.Credited], named: bool) -> list[dict[str, str]]:
    return [
        {
            **({"Change": a.change} if named else {}),
            "Commit": a.commit,
            "Object type": a.request.object_type,
            "Table": a.request.parent_object,
            "Object": a.request.object_name,
            "Action": a.request.action,
        }
        for a in found
    ]


def design_audits(
    settings: settings_module.Settings,
    tag: str,
    database: str,
    as_json: bool,
    environ: Mapping[str, str],
    earlier: str | None = None,
) -> tuple[int, str]:
    """Audit a release's database design against what its scripts asked for; exit 1 on a gap."""

    def build() -> tuple[str, design.Audit, str]:
        folders = list(settings.require_folders(database))
        clone = _clone(settings, tag)
        _ready(settings)
        since, commits = design.release_commits(settings, settings.folder, tag, earlier)
        if since is None:
            raise design.Refused(f"No release before {tag}; the audit compares two releases")
        before = design.reading(settings.folder, database, "delivered", since)
        after = design.reading(settings.folder, database, "delivered", tag)
        numstat.check(clone)
        token = environ.get(settings.token_variable, "")
        header = "Authorization: Basic " + base64.b64encode(f":{token}".encode()).decode()
        asked, data = design.requested(
            commits,
            lambda c: numstat.shown(
                clone, c, header if token else None, design.script_paths(folders)
            ),
        )
        found = design.audited(before, after, asked, data)
        at = _now()
        design.keep_findings(
            settings.folder, tag, database, "audit", design.audit_findings(database, found), at
        )
        return since, found, at

    since, found, at = _build(build)
    path = design.audit_evidence(settings.output_folder, database, tag, since, found, at)
    if as_json:
        body = json.loads(path.read_text())
        return found.exit, json.dumps({**body, "evidence": str(path)}, indent=2)
    unrequested = sum(1 for c in found.changes if not c.requested_by)
    count = f"{len(found.changes)} change{'' if len(found.changes) == 1 else 's'}"
    lines = [
        f"{database} from {since} to {tag}: {count}, {unrequested} not requested,"
        f" {len(found.not_shown)} not shown"
    ]
    if found.changes:
        lines.append(
            table.render(
                [
                    {
                        "Change": c.kind,
                        "Object type": c.object_type,
                        "Table": c.parent_object,
                        "Object": c.object_name,
                        "Before": c.before,
                        "After": c.after,
                        "Requested by": ", ".join(c.requested_by) or "not requested",
                    }
                    for c in found.changes
                ]
            )
        )
    for heading, rows in (
        ("Requested and not shown:", _requested_rows(found.not_shown, True)),
        ("Asked for by a commit made for no change:", _requested_rows(found.unlinked, False)),
        (
            "Not in a design reading:",
            [{"Change": d.change, "Commit": d.commit, "File": d.file} for d in found.data],
        ),
    ):
        if rows:
            lines += [heading, table.render(rows)]
    return found.exit, "\n".join([*lines, f"Evidence: {path}"])
