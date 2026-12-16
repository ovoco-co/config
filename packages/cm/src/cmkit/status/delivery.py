"""The release and delivery metrics: releases, their failures, lead time, and deliverables."""

import json
import statistics
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from kitcore import sqlserver as database

from cmkit import settings as settings_module
from cmkit import table
from cmkit.api import csvfile
from cmkit.errors import Failure
from cmkit.record.kinds import kind
from cmkit.status.metrics import (
    REVISION_COLUMNS,
    Scope,
    at_end,
    histories,
    own,
    percentile,
    revision_of,
    scope_of,
    shown_time,
)
from cmkit.warehouse import load

Iteration = tuple[str, date | None, date | None]
ALL_RELEASES = "All releases"
ALL_CONTRACTS = "All contracts"
NO_CONTRACT = "no contract"
NONE = "none"
ACCEPTS = frozenset({"approved", "approved with comments"})
FIGURE_COLUMNS = ["Metric", "Group", "Figure", "Rule"]
RULES = {
    "Release frequency": "Tags made within the days whose name matches a form of the settings"
    " file's release.types, by the form's name",
    "Change failure rate": "Releases that a defect names as its found-in release, at its latest"
    " revision, over those releases",
    "Delivery lead time": "Days from the release's tag to each install within the days",
    "On-time delivery": "Submissions due within the days that were submitted on or before the"
    " due day, over those due; one unsubmitted past its due day is late",
    "Acceptance": "Decisions within the days that read approved or approved with comments, over"
    " all decisions within the days",
}


@dataclass(frozen=True)
class Release:
    """A tag as the warehouse keeps it."""

    tag: str
    repository: str
    tagged: datetime | None


@dataclass(frozen=True)
class Install:
    """An install as the warehouse keeps it."""

    site: str
    system: str
    release: str
    day: date | None


@dataclass(frozen=True)
class Submission:
    """A submission of a deliverable as the warehouse keeps it."""

    contract: str
    delivery_order: str
    deliverable: str
    revision: str
    due: date
    submitted: date | None
    decision: str | None
    decided: date | None
    document: str = ""

    @property
    def named(self) -> str:
        """Return the deliverable as the report names it: contract, number, revision, document."""
        said = f"{self.contract or NO_CONTRACT} {self.deliverable} revision {self.revision}"
        return f"{said} ({self.document})" if self.document else said


@dataclass(frozen=True)
class Report:
    """The metrics as printed and written: the exit, the heading, the rows, the lines named."""

    code: int
    heading: list[str]
    figures: list[dict[str, Any]]
    named: list[str]


def _within(day: date | None, scope: Scope) -> bool:
    return day is not None and scope.days[0] <= day <= scope.days[-1]


def _share(part: int, whole: int) -> str:
    return f"{part / whole:.3f}, {part} of {whole}" if whole else NONE


def _count(found: int) -> str:
    return NONE if not found else f"{found} release" + ("" if found == 1 else "s")


def _times(days: list[float], unit: str) -> str:
    if not days:
        return NONE
    return (
        f"median {statistics.median(days):.1f} {unit},"
        f" 85th percentile {percentile(days, 0.85):.1f} {unit}"
    )


def products(
    releases: list[Release], forms: dict[str, str], settings_repository: str
) -> tuple[list[Release], dict[str, str]]:
    """Return the releases and the types the product measures read.

    Outcomes: the settings repository's tags are left out, since a settings release is no
    product release; a type that only its tags fit is left out too, and every other type stays,
    with or without releases.
    """
    name = settings_repository.casefold()
    mine = [r for r in releases if r.repository.casefold() == name]
    kept = [r for r in releases if r.repository.casefold() != name]
    theirs = {kind(r.tag, forms) for r in mine} - {None}
    ours = {kind(r.tag, forms) for r in kept} - {None}
    return kept, {n: f for n, f in forms.items() if n not in theirs or n in ours}


def typed(releases: list[Release], forms: dict[str, str]) -> dict[str, tuple[Release, str]]:
    """Return each release by its folded tag, with its type; a tag of no type is left out."""
    found: dict[str, tuple[Release, str]] = {}
    for one in releases:
        named = kind(one.tag, forms)
        if named:
            found[one.tag.casefold()] = (one, named)
    return found


def found_in_release(revisions: list[Any], defect_types: list[str], day: date) -> dict[int, str]:
    """Return each defect's found-in release at its latest revision by the end of a day."""
    found: dict[int, str] = {}
    wanted = {t.casefold() for t in defect_types}
    for number, history in histories(revisions).items():
        latest = at_end(history, day)
        if latest and latest.kind.casefold() in wanted and latest.found_in_release:
            found[number] = latest.found_in_release
    return found


def report(
    releases: list[Release],
    found_in: dict[int, str],
    installs: list[Install],
    submissions: list[Submission],
    iterations: list[Iteration],
    iteration: str | None,
    period: str | None,
    forms: dict[str, str],
    loaded: datetime,
) -> Report:
    """Return the release and delivery metrics of the scope the options name.

    Outcomes: refused where the settings file names no release type; exit 1 where a submission
    due within the days is late or overdue, or a deliverable's latest decision within the days
    did not accept.
    """
    if not forms:
        raise Failure(
            "Settings file names no release.types; add a release.types table to settings.toml"
        )
    scope, named_scope = scope_of(iterations, iteration, period, None, loaded)
    heading = [
        f"Release and delivery metrics for {named_scope},"
        f" from the facts load of {shown_time(loaded)}"
    ]
    figures: list[dict[str, Any]] = []
    lines: list[str] = []

    def add(metric: str, rows: list[tuple[str, str]]) -> None:
        figures.extend(
            {"Metric": metric, "Group": group, "Figure": figure, "Rule": RULES[metric]}
            for group, figure in rows
        )

    types = list(forms)
    known = typed(releases, forms)
    made = [
        (one, named)
        for one, named in known.values()
        if one.tagged is not None and _within(one.tagged.date(), scope)
    ]
    made.sort(key=lambda pair: (pair[0].tagged or datetime.min, pair[0].tag))
    by_release: dict[str, list[int]] = {}
    for number, release_name in found_in.items():
        by_release.setdefault(release_name.casefold(), []).append(number)
    failed = {one.tag for one, _ in made if one.tag.casefold() in by_release}

    def of_type(named: str | None) -> list[Release]:
        return [one for one, t in made if named is None or t == named]

    groups = [*((t, t) for t in types), (ALL_RELEASES, None)]
    add("Release frequency", [(g, _count(len(of_type(t)))) for g, t in groups])
    add(
        "Change failure rate",
        [
            (g, _share(sum(1 for r in of_type(t) if r.tag in failed), len(of_type(t))))
            for g, t in groups
        ],
    )
    lines += [
        f"Failed: {one.tag}, found in it: "
        + ", ".join(str(n) for n in sorted(by_release[one.tag.casefold()]))
        for one, _ in made
        if one.tag in failed
    ]

    lead: dict[str, list[float]] = {}
    for install in sorted(installs, key=lambda i: (i.day or date.min, i.site, i.system)):
        if not _within(install.day, scope) or install.day is None:
            continue
        held = known.get(install.release.casefold())
        if held is None or held[0].tagged is None:
            lines.append(
                f"Installed with no release tag: {install.release} at {install.site},"
                f" {install.system} on {install.day}"
            )
            continue
        days = float((install.day - held[0].tagged.date()).days)
        lead.setdefault(held[1], []).append(days)
    every_lead = [d for found in lead.values() for d in found]
    add(
        "Delivery lead time",
        [
            *((t, _times(lead.get(t, []), "days")) for t in types),
            (ALL_RELEASES, _times(every_lead, "days")),
        ],
    )

    contracts = sorted({s.contract or NO_CONTRACT for s in submissions})
    last_day = loaded.date()
    due = [
        s
        for s in submissions
        if _within(s.due, scope) and (s.submitted is not None or s.due < last_day)
    ]
    on_time = [s for s in due if s.submitted is not None and s.submitted <= s.due]

    def per_contract(rows: list[Submission], part: list[Submission]) -> list[tuple[str, str]]:
        def counted(group: str | None) -> str:
            whole = [s for s in rows if group is None or (s.contract or NO_CONTRACT) == group]
            kept = [s for s in part if group is None or (s.contract or NO_CONTRACT) == group]
            return _share(len(kept), len(whole))

        return [*((c, counted(c)) for c in contracts), (ALL_CONTRACTS, counted(None))]

    add("On-time delivery", per_contract(due, on_time))
    late = [s for s in due if s not in on_time]
    for one in sorted(late, key=lambda s: (s.due, s.named)):
        if one.submitted is None:
            lines.append(f"Overdue: {one.named}, due {one.due}")
        else:
            lines.append(f"Late: {one.named}, due {one.due}, submitted {one.submitted}")

    decided = [s for s in submissions if _within(s.decided, scope) and s.decision]
    accepted = [s for s in decided if (s.decision or "").casefold() in ACCEPTS]
    add("Acceptance", per_contract(decided, accepted))
    refused = [s for s in decided if s not in accepted]
    lines += [
        f"Not accepted: {s.named}, {s.decision} on {s.decided}"
        for s in sorted(refused, key=lambda s: (s.decided or date.min, s.named))
    ]
    latest: dict[tuple[str, str, str], Submission] = {}
    for one in sorted(decided, key=lambda s: s.decided or date.min):
        latest[(one.contract, one.delivery_order, one.deliverable)] = one
    standing = [s for s in latest.values() if s not in accepted]
    code = 1 if late or standing else 0
    return Report(code, heading, figures, lines)


def text(made: Report, files: list[Any]) -> str:
    """Return the report as printed: heading, figures, lines named, and the file written."""
    return "\n".join(
        [*made.heading, table.render(made.figures), *made.named, *(f"File: {p}" for p in files)]
    )


RELEASE_COLUMNS = ["tag", "repository", "tagged_at"]
INSTALL_COLUMNS = ["site", "site_system", "release", "installed_on"]
SUBMISSION_COLUMNS = [
    "contract",
    "delivery_order",
    "deliverable",
    "revision",
    "due",
    "submitted",
    "decision",
    "decided",
    "document",
]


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
        submissions = [
            Submission(
                r[0] or "", r[1] or "", r[2] or "", r[3] or "", r[4], r[5], r[6], r[7], r[8] or ""
            )
            for r in rows("fact_submission", SUBMISSION_COLUMNS)
        ]
        revisions = [revision_of(r) for r in rows("fact_work_item_revision", REVISION_COLUMNS)]
    loaded = last[0][0]
    made = report(
        releases,
        found_in_release(revisions, settings.defect_types, loaded.date()),
        installs,
        submissions,
        iterations,
        iteration,
        period,
        forms,
        loaded,
    )
    as_of = shown_time(loaded)
    stamp = csvfile.stamp(datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    files = [
        csvfile.write(
            settings.output_folder, "delivery", FIGURE_COLUMNS, made.figures, as_of, stamp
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
