"""The release quality metrics: security and database findings, and the sites' releases."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from kitcore import sqlserver as database

from cmkit import settings as settings_module
from cmkit import table
from cmkit.api import csvfile
from cmkit.errors import Failure
from cmkit.release.shipping import scan_state
from cmkit.status.delivery import (
    ALL_RELEASES,
    INSTALL_COLUMNS,
    RELEASE_COLUMNS,
    Install,
    Release,
    products,
)
from cmkit.status.delivery import typed as typed_releases
from cmkit.status.metrics import own, scope_of, shown_time
from cmkit.warehouse import load

Iteration = tuple[str, date | None, date | None]
ALL_SITES = "All sites"
NONE = "none"
FIGURE_COLUMNS = ["Metric", "Group", "Figure", "Rule"]
RULES = {
    "Security findings": "The findings of each release's scans within the days, those that"
    " block by release.blocking_categories and release.blocking_levels, of all",
    "Scan coverage": "Releases within the days with a scan result of any tool, over those releases",
    "Database findings": "The database design findings of the releases within the days, and the"
    " releases read for their design",
    "Design coverage": "Releases within the days with a design reading of any database, over"
    " those releases",
    "Sites at the expected release": "Site systems whose latest install by the last day counted"
    " is of the release the expected sheet names, over the expected site systems",
}


@dataclass(frozen=True)
class Scan:
    """A release's scan result for one tool and category, as the warehouse keeps it."""

    tag: str
    tool: str
    category: str
    findings: int
    source: str


@dataclass(frozen=True)
class Finding:
    """A release's database design finding, as the warehouse keeps it."""

    tag: str
    database: str
    finding: str


@dataclass(frozen=True)
class Reading:
    """A reading of a release's database design, as the warehouse keeps it."""

    release: str
    database: str
    side: str


@dataclass(frozen=True)
class Expected:
    """The release a site system is expected to run, as the warehouse keeps it."""

    site: str
    system: str
    release: str


@dataclass(frozen=True)
class Report:
    """The metrics as printed and written: the exit, the heading, the rows, the lines named."""

    code: int
    heading: list[str]
    figures: list[dict[str, Any]]
    named: list[str]


def _share(part: int, whole: int) -> str:
    return f"{part / whole:.3f}, {part} of {whole}" if whole else NONE


def _folded(name: str) -> str:
    return name.casefold()


def report(
    releases: list[Release],
    scans: list[Scan],
    findings: list[Finding],
    readings: list[Reading],
    expected: list[Expected],
    installs: list[Install],
    iterations: list[Iteration],
    iteration: str | None,
    period: str | None,
    forms: dict[str, str],
    blocking: list[str],
    levels: list[str],
    loaded: datetime,
) -> Report:
    """Return the release quality metrics of the scope the options name.

    Outcomes: refused where the settings file names no release type; exit 1 where a release
    within the days has a blocking finding.
    """
    if not forms:
        raise Failure(
            "Settings file names no release.types; add a release.types table to settings.toml"
        )
    scope, named_scope = scope_of(iterations, iteration, period, None, loaded)
    heading = [
        f"Release quality metrics for {named_scope}, from the facts load of {shown_time(loaded)}"
    ]
    figures: list[dict[str, Any]] = []
    lines: list[str] = []

    def add(metric: str, rows: list[tuple[str, str]]) -> None:
        figures.extend(
            {"Metric": metric, "Group": group, "Figure": figure, "Rule": RULES[metric]}
            for group, figure in rows
        )

    made = sorted(
        (
            (one, kind)
            for one, kind in typed_releases(releases, forms).values()
            if one.tagged is not None and scope.days[0] <= one.tagged.date() <= scope.days[-1]
        ),
        key=lambda pair: (pair[0].tagged or datetime.min, pair[0].tag),
    )
    groups = [*((t, t) for t in forms), (ALL_RELEASES, None)]

    def of_type(kind: str | None) -> list[Release]:
        return [one for one, t in made if kind is None or t == kind]

    by_tag: dict[str, list[Scan]] = {}
    for scan in scans:
        by_tag.setdefault(_folded(scan.tag), []).append(scan)

    def blocking_of(tag: str) -> tuple[int, int]:
        rows = [(s.category, s.findings, s.source) for s in by_tag.get(_folded(tag), [])]
        _, count = scan_state(rows, blocking, "", levels)
        return count, sum(s.findings for s in by_tag.get(_folded(tag), []))

    def security(kind: str | None) -> str:
        scanned = [r for r in of_type(kind) if _folded(r.tag) in by_tag]
        if not scanned:
            return NONE
        counts = [blocking_of(r.tag) for r in scanned]
        return f"{sum(b for b, _ in counts)} blocking of {sum(a for _, a in counts)}"

    add("Security findings", [(g, security(t)) for g, t in groups])
    add(
        "Scan coverage",
        [
            (g, _share(sum(1 for r in of_type(t) if _folded(r.tag) in by_tag), len(of_type(t))))
            for g, t in groups
        ],
    )
    blocked = False
    for one, _ in made:
        if _folded(one.tag) not in by_tag:
            lines.append(f"Not scanned: {one.tag}")
            continue
        count, whole = blocking_of(one.tag)
        if count:
            blocked = True
            lines.append(f"Blocking findings: {one.tag}, {count} of {whole}")

    read = {_folded(r.release) for r in readings}
    found_by: dict[str, int] = {}
    for finding in findings:
        found_by[_folded(finding.tag)] = found_by.get(_folded(finding.tag), 0) + 1

    def database_findings(kind: str | None) -> str:
        read_here = [r for r in of_type(kind) if _folded(r.tag) in read]
        if not read_here:
            return NONE
        count = sum(found_by.get(_folded(r.tag), 0) for r in of_type(kind))
        return f"{count} findings over {len(read_here)} releases read"

    add("Database findings", [(g, database_findings(t)) for g, t in groups])
    add(
        "Design coverage",
        [
            (g, _share(sum(1 for r in of_type(t) if _folded(r.tag) in read), len(of_type(t))))
            for g, t in groups
        ],
    )
    for one, _ in made:
        if found_by.get(_folded(one.tag)):
            lines.append(f"Database findings: {one.tag}, {found_by[_folded(one.tag)]}")
        if _folded(one.tag) not in read:
            lines.append(f"Design not read: {one.tag}")

    last_day = scope.days[-1]
    latest: dict[tuple[str, str], Install] = {}
    for install in sorted(installs, key=lambda i: i.day or date.min):
        if install.day is not None and install.day <= last_day:
            latest[(_folded(install.site), _folded(install.system))] = install
    sites = sorted({e.site for e in expected})
    at: dict[str, list[bool]] = {}
    for wanted in sorted(expected, key=lambda e: (e.site, e.system)):
        held = latest.get((_folded(wanted.site), _folded(wanted.system)))
        matches = held is not None and _folded(held.release) == _folded(wanted.release)
        at.setdefault(wanted.site, []).append(matches)
        if not matches:
            runs = f"runs {held.release}" if held is not None else "not installed"
            lines.append(
                f"Not at the expected release: {wanted.site}, {wanted.system}"
                f" expects {wanted.release}, {runs}"
            )
    every = [m for found in at.values() for m in found]
    add(
        "Sites at the expected release",
        [
            *((s, _share(sum(at[s]), len(at[s]))) for s in sites),
            (ALL_SITES, _share(sum(every), len(every))),
        ],
    )
    return Report(1 if blocked else 0, heading, figures, lines)


def text(made: Report, files: list[Any]) -> str:
    """Return the report as printed: heading, figures, lines named, and the file written."""
    return "\n".join(
        [*made.heading, table.render(made.figures), *made.named, *(f"File: {p}" for p in files)]
    )


SCAN_COLUMNS = ["tag", "tool", "category", "findings", "source"]
FINDING_COLUMNS = ["tag", "database", "finding"]
READING_COLUMNS = ["release", "database", "side"]
EXPECTED_COLUMNS = ["site", "system", "release"]


def command(
    settings: settings_module.Settings,
    iteration: str | None,
    period: str | None,
    as_json: bool,
    environ: Mapping[str, str],
) -> tuple[int, str]:
    """Read the warehouse, count the metrics, write the CSV file, and return the exit and text."""
    settings.require_warehouse()
    schema = settings.warehouse_schema
    mine = " WHERE [network] = %s AND [workspace] = %s"
    where = (settings.network, settings.name)
    with database.connect(
        settings.warehouse_place, settings.warehouse_database, environ
    ) as connection:
        last = database.query(
            connection,
            f"SELECT [last_run] FROM {load.named(schema, 'load_control')}"
            " WHERE [loader] = 'facts' AND [network] = %s AND [workspace] = %s",
            where,
        )
        if not last or last[0][0] is None:
            raise Failure(
                f"No facts load has run in {settings.warehouse_database} for workspace"
                f" {settings.name}; run cm warehouse facts"
            )
        iterations = own(
            [
                (str(name), start, finish)
                for name, start, finish in database.query(
                    connection,
                    f"SELECT [name], [start], [finish] FROM {load.named(schema, 'dim_iteration')}"
                    " WHERE [is_current] = 1",
                )
            ],
            settings.project,
        )

        def rows(table_name: str, columns: list[str]) -> list[tuple[Any, ...]]:
            return database.query(
                connection,
                f"SELECT {load.listed(columns)} FROM {load.named(schema, table_name)}{mine}",
                where,
            )

        releases = [
            Release(str(r[0]), r[1] or "", r[2]) for r in rows("fact_release", RELEASE_COLUMNS)
        ]
        releases, forms = products(releases, settings.release_types, settings.settings_repository)
        installs = [
            Install(r[0] or "", r[1] or "", r[2] or "", r[3])
            for r in rows("fact_install", INSTALL_COLUMNS)
        ]
        scans = [
            Scan(str(r[0]), r[1] or "", r[2] or "", int(r[3] or 0), r[4] or "")
            for r in rows("fact_release_scan", SCAN_COLUMNS)
        ]
        findings = [
            Finding(str(r[0]), r[1] or "", str(r[2]))
            for r in rows("fact_design_finding", FINDING_COLUMNS)
        ]
        readings = [
            Reading(str(r[0]), str(r[1]), str(r[2]))
            for r in rows("fact_design_reading", READING_COLUMNS)
        ]
        expected = [
            Expected(str(r[0]), str(r[1]), r[2] or "")
            for r in rows("fact_site_expected", EXPECTED_COLUMNS)
        ]
    loaded = last[0][0]
    made = report(
        releases,
        scans,
        findings,
        readings,
        expected,
        installs,
        iterations,
        iteration,
        period,
        forms,
        settings.release_blocking,
        settings.release_blocking_levels,
        loaded,
    )
    as_of = shown_time(loaded)
    stamp = csvfile.stamp(datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    files = [
        csvfile.write(
            settings.output_folder, "release-quality", FIGURE_COLUMNS, made.figures, as_of, stamp
        )
    ]
    if as_json:
        body = {
            "as_of": as_of,
            "heading": made.heading,
            "figures": made.figures,
            "named": made.named,
            "files": [str(path) for path in files],
        }
        return made.code, json.dumps(body, indent=2)
    return made.code, text(made, files)
