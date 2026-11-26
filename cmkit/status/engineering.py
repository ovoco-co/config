"""The engineering metrics: peer review, build health, and requirements test coverage."""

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
from cmkit.change.review import REVIEWED
from cmkit.errors import Failure
from cmkit.status.metrics import Scope, own, percentile, scope_of, shown_time
from cmkit.warehouse import load

Iteration = tuple[str, date | None, date | None]
# A measure's row: repository, build, attempt, kind, part, measure, value.
Measure = tuple[str, str, int, str, str, str, float]
PASSED = frozenset({"Succeeded", "SucceededWithIssues"})
PROGRAM = "Program"
NONE = "none"
LEVELS = (("sys_reqs", "system"), ("hlrs", "high-level"), ("llrs", "low-level"))
TRACE = "traceability-summary"
COVERAGE = "code-coverage-summary"
COVERED = "code_coverage_details.covered_statements"
STATEMENTS = "code_coverage_details.total_statements"
FIGURE_COLUMNS = ["Metric", "Repository", "Figure", "Rule"]
RULES = {
    "Peer review": "Pull requests completed into the integration branch within the days that a"
    " person other than the author approved, over all completed",
    "Review time": "Hours from opened to completed, for the same pull requests",
    "Build health": "ATC runs of the integration branch stored within the days whose job"
    " succeeded, with or without issues, over all such runs",
    "Time to restore": "Hours from each failed run to the next passed run of the same branch",
    "Requirements test coverage": "Requirements with test cases over all requirements, at each"
    " level, from the latest run within the days that has a traceability summary",
    "Statement coverage": "Statements covered over all statements, from the same run's code"
    " coverage summary",
}


@dataclass(frozen=True)
class Review:
    """A pull request as the warehouse keeps it, with its review result and no name."""

    repository: str
    number: int
    target: str
    status: str
    opened: datetime | None
    completed: datetime | None
    result: str
    bypassed: bool


@dataclass(frozen=True)
class Run:
    """An ATC run as the warehouse keeps it."""

    repository: str
    build: str
    attempt: int
    branch: str
    status: str
    stored: datetime | None

    @property
    def passed(self) -> bool:
        """Return whether the job succeeded, with or without issues."""
        return self.status in PASSED


@dataclass(frozen=True)
class Report:
    """The metrics as printed and written: the exit, the heading, the rows, the lines named."""

    code: int
    heading: list[str]
    figures: list[dict[str, Any]]
    named: list[str]


def _branch(name: str) -> str:
    return name.removeprefix("refs/heads/").casefold()


def counted(
    repositories: list[tuple[str, str]], repository: str | None
) -> dict[str, tuple[str, str]]:
    """Return the repositories counted, by their folded name, with their name and branch.

    Outcomes: refused where the repository named is not in the settings file.
    """
    found = {name.casefold(): (name, branch) for name, branch in repositories}
    if repository is None:
        return found
    if repository.casefold() not in found:
        raise Failure(f"Repository {repository} is not in the settings file's code section")
    return {repository.casefold(): found[repository.casefold()]}


def _within(moment: datetime | None, scope: Scope) -> bool:
    return moment is not None and scope.days[0] <= moment.date() <= scope.days[-1]


def _hours(first: datetime, last: datetime) -> float:
    return (last - first).total_seconds() / 3600


def _share(part: int, whole: int) -> str:
    return f"{part / whole:.3f}, {part} of {whole}" if whole else NONE


def _by_repository(
    names: dict[str, tuple[str, str]], rows: dict[str, list[Any]]
) -> list[tuple[str, list[Any]]]:
    """Return each counted repository's rows, then the program's, all of them together."""
    every = [row for found in rows.values() for row in found]
    return [*((name, rows.get(key, [])) for key, (name, _) in names.items()), (PROGRAM, every)]


def completed_reviews(
    reviews: list[Review], names: dict[str, tuple[str, str]], scope: Scope
) -> dict[str, list[Review]]:
    """Return the pull requests completed into each repository's integration branch."""
    found: dict[str, list[Review]] = {}
    for one in reviews:
        held = names.get(one.repository.casefold())
        if held is None or one.status != "completed" or not _within(one.completed, scope):
            continue
        if _branch(one.target) == _branch(held[1]):
            found.setdefault(one.repository.casefold(), []).append(one)
    return found


def integration_runs(runs: list[Run], names: dict[str, tuple[str, str]]) -> dict[str, list[Run]]:
    """Return each repository's runs of its integration branch, oldest first."""
    found: dict[str, list[Run]] = {}
    for one in runs:
        held = names.get(one.repository.casefold())
        if held is not None and one.stored is not None and _branch(one.branch) == _branch(held[1]):
            found.setdefault(one.repository.casefold(), []).append(one)
    return {
        key: sorted(found_runs, key=lambda r: r.stored or datetime.min)
        for key, found_runs in found.items()
    }


def restored(runs: list[Run], failed: Run) -> Run | None:
    """Return the first passed run stored after a failed one, or None."""
    later = [
        r for r in runs if r.passed and r.stored and failed.stored and r.stored > failed.stored
    ]
    return later[0] if later else None


def _coverage(
    runs: list[Run], measures: dict[tuple[str, str, int], dict[tuple[str, str], float]]
) -> tuple[Run | None, Run | None]:
    """Return the latest run with a traceability summary, and the latest run if it has none."""
    latest = runs[-1] if runs else None
    traced = [r for r in runs if any(k == TRACE for k, _ in measures.get(_key(r), {}))]
    found = traced[-1] if traced else None
    return found, latest if latest is not None and latest is not found else None


def _key(run: Run) -> tuple[str, str, int]:
    return (run.repository.casefold(), run.build, run.attempt)


def _levels(values: dict[tuple[str, str], float]) -> list[tuple[str, int, int]]:
    return [
        (
            said,
            int(values.get((TRACE, f"{level}.that.have_test_cases"), 0)),
            int(values.get((TRACE, f"{level}.total"), 0)),
        )
        for level, said in LEVELS
    ]


def _level_text(said: str, part: int, whole: int) -> str:
    return f"{said} {part / whole:.3f} ({part} of {whole})" if whole else f"{said} {NONE}"


def report(
    reviews: list[Review],
    runs: list[Run],
    measures: list[Measure],
    iterations: list[Iteration],
    iteration: str | None,
    period: str | None,
    repositories: list[tuple[str, str]],
    repository: str | None,
    loaded: datetime,
) -> Report:
    """Return the engineering metrics of the scope the options name, from the warehouse's rows.

    Outcomes: exit 1 where a pull request was completed without another person's review, or a
    failed run was not restored; the rest of the lines named leave the exit as it is.
    """
    scope, named_scope = scope_of(iterations, iteration, period, None, loaded)
    names = counted(repositories, repository)
    heading = [
        f"Engineering metrics for {named_scope},"
        f" {'repository ' + names[repository.casefold()][0] if repository else 'all repositories'},"
        f" from the facts load of {shown_time(loaded)}"
    ]
    figures: list[dict[str, Any]] = []
    lines: list[str] = []

    def add(metric: str, rows: list[tuple[str, str]]) -> None:
        figures.extend(
            {"Metric": metric, "Repository": name, "Figure": figure, "Rule": RULES[metric]}
            for name, figure in rows
        )

    done = completed_reviews(reviews, names, scope)
    grouped = _by_repository(names, {k: v for k, v in done.items()})
    add(
        "Peer review",
        [
            (name, _share(sum(1 for r in rows if r.result == REVIEWED), len(rows)))
            for name, rows in grouped
        ],
    )

    def timed(rows: list[Review]) -> str:
        hours = [_hours(r.opened, r.completed) for r in rows if r.opened and r.completed]
        if not hours:
            return NONE
        return (
            f"median {statistics.median(hours):.1f} hours,"
            f" 85th percentile {percentile(hours, 0.85):.1f} hours"
        )

    add("Review time", [(name, timed(rows)) for name, rows in grouped])
    every = sorted(grouped[-1][1], key=lambda r: (r.repository, r.number))
    unreviewed = [r for r in every if r.result != REVIEWED]
    if unreviewed:
        lines.append(
            "Completed without another person's review: "
            + ", ".join(f"{r.repository} {r.number} ({r.result})" for r in unreviewed)
        )
    took = {
        (r.repository, r.number): _hours(r.opened, r.completed)
        for r in every
        if r.opened and r.completed
    }
    if took:
        limit = percentile(list(took.values()), 0.85)
        slow = [f"{repo} {number}" for (repo, number), hours in took.items() if hours > limit]
        if slow:
            lines.append("Past the 85th percentile of review time: " + ", ".join(slow))
    bypassed = [r for r in every if r.bypassed]
    if bypassed:
        lines.append(
            "Completed with its policy bypassed: "
            + ", ".join(f"{r.repository} {r.number}" for r in bypassed)
        )

    branch_runs = integration_runs(runs, names)
    within = {k: [r for r in v if _within(r.stored, scope)] for k, v in branch_runs.items()}
    run_groups = _by_repository(names, within)
    add(
        "Build health",
        [(name, _share(sum(1 for r in rows if r.passed), len(rows))) for name, rows in run_groups],
    )
    restore: dict[str, list[float]] = {}
    not_restored: list[Run] = []
    for key, found in within.items():
        for failed in (r for r in found if not r.passed):
            fixed = restored(branch_runs[key], failed)
            if fixed is None or fixed.stored is None or failed.stored is None:
                not_restored.append(failed)
                continue
            hours = _hours(failed.stored, fixed.stored)
            restore.setdefault(key, []).append(hours)
            lines.append(
                f"Failed: {failed.repository} build {failed.build},"
                f" restored after {hours:.1f} hours"
            )
    add(
        "Time to restore",
        [
            (name, f"median {statistics.median(hours):.1f} hours" if hours else NONE)
            for name, hours in _by_repository(names, restore)
        ],
    )
    if not_restored:
        lines.append(
            "Failed and not restored: "
            + ", ".join(f"{r.repository} build {r.build}" for r in not_restored)
        )

    held: dict[tuple[str, str, int], dict[tuple[str, str], float]] = {}
    for repo, build, attempt, kind, part, measure, value in measures:
        if part == "":
            held.setdefault((repo.casefold(), build, attempt), {})[(kind, measure)] = value
    trace_rows: dict[str, list[tuple[str, int, int]]] = {}
    statement_rows: dict[str, list[tuple[int, int]]] = {}
    traced_text: dict[str, str] = {}
    statement_text: dict[str, str] = {}
    for key, found in within.items():
        traced, lacking = _coverage(found, held)
        if lacking is not None:
            lines.append(
                f"The latest run has no traceability summary: {lacking.repository}"
                f" build {lacking.build}"
            )
        if traced is None:
            continue
        values = held[_key(traced)]
        levels = _levels(values)
        trace_rows[key] = levels
        traced_text[key] = (
            ", ".join(_level_text(*level) for level in levels) + f", build {traced.build}"
        )
        if (COVERAGE, STATEMENTS) in values:
            covered = int(values.get((COVERAGE, COVERED), 0))
            statements = int(values[(COVERAGE, STATEMENTS)])
            statement_rows[key] = [(covered, statements)]
            statement_text[key] = f"{_share(covered, statements)}, build {traced.build}"

    def program_levels() -> str:
        every_level = [lv for rows in trace_rows.values() for lv in rows]
        if not every_level:
            return NONE
        return ", ".join(
            _level_text(
                said,
                sum(p for s, p, _ in every_level if s == said),
                sum(w for s, _, w in every_level if s == said),
            )
            for _, said in LEVELS
        )

    def program_statements() -> str:
        pairs = [pair for rows in statement_rows.values() for pair in rows]
        return _share(sum(p for p, _ in pairs), sum(w for _, w in pairs)) if pairs else NONE

    add(
        "Requirements test coverage",
        [
            *((name, traced_text.get(key, NONE)) for key, (name, _) in names.items()),
            (PROGRAM, program_levels()),
        ],
    )
    add(
        "Statement coverage",
        [
            *((name, statement_text.get(key, NONE)) for key, (name, _) in names.items()),
            (PROGRAM, program_statements()),
        ],
    )
    code = 1 if unreviewed or not_restored else 0
    return Report(code, heading, figures, lines)


def text(made: Report, files: list[Any]) -> str:
    """Return the report as printed: heading, figures, lines named, and the file written."""
    return "\n".join(
        [*made.heading, table.render(made.figures), *made.named, *(f"File: {p}" for p in files)]
    )


REVIEW_COLUMNS = [
    "repository",
    "pull_request_number",
    "target_branch",
    "status",
    "opened_at",
    "completed_at",
    "review",
    "policy_bypassed",
]
RUN_COLUMNS = ["repository", "build_id", "job_attempt", "branch", "job_status", "stored_at"]
MEASURE_COLUMNS = ["repository", "build_id", "job_attempt", "kind", "part", "measure", "value"]


def command(
    settings: settings_module.Settings,
    iteration: str | None,
    period: str | None,
    repository: str | None,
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

        reviews = [
            Review(str(r[0]), int(r[1]), r[2] or "", r[3] or "", r[4], r[5], r[6] or "", bool(r[7]))
            for r in rows("fact_pull_request", REVIEW_COLUMNS)
        ]
        runs = [
            Run(str(r[0]), str(r[1]), int(r[2]), r[3] or "", r[4] or "", r[5])
            for r in rows("fact_atc_run", RUN_COLUMNS)
        ]
        measures = [
            (str(r[0]), str(r[1]), int(r[2]), str(r[3]), r[4] or "", str(r[5]), float(r[6] or 0))
            for r in rows("fact_atc_measure", MEASURE_COLUMNS)
        ]
    loaded = last[0][0]
    made = report(
        reviews,
        runs,
        measures,
        iterations,
        iteration,
        period,
        settings.repositories(),
        repository,
        loaded,
    )
    as_of = shown_time(loaded)
    stamp = csvfile.stamp(datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    files = [
        csvfile.write(
            settings.output_folder, "engineering", FIGURE_COLUMNS, made.figures, as_of, stamp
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
