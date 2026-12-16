"""The runs of a release, and the two reports read from them."""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.atc import atc
from cmkit.database import records
from cmkit.release import history
from cmkit.store import store

LOADS = ("tags", atc.LOADER)
LOADED = "tags and collect loads"
PASS = "PASS"
VERIFIED = "verified"
FAILING = "failing"
UNVERIFIED = "unverified"
UNIMPLEMENTED_COLUMNS = ["Requirement", "Builds", "Reason"]
REQUIREMENT_COLUMNS = [
    "Requirement",
    "Type",
    "State",
    "By hand",
    "Test case",
    "Procedure",
    "Sub-case",
    "Result",
    "Build",
]
TEST_COLUMNS = [
    "Test case",
    "Procedure",
    "Sub-case",
    "Verifies",
    "Result",
    "Status",
    "Type",
    "Environment",
    "Result time",
    "Build",
]
LOOSE_COLUMNS = ["Procedure", "Test case", "Result", "Build"]
TOTAL_COLUMNS = ["Build", "Type", "Name", "Tests", "Passes", "Failures", "Disabled"]


@dataclass
class Table:
    """One table of a trace report: its name in a file name, its title, and its rows."""

    name: str
    title: str
    columns: list[str]
    rows: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class Trace:
    """A trace report: the moment it describes, what it found in a sentence, and its tables."""

    as_of: str
    load: str
    statement: str
    tables: list[Table] = field(default_factory=list)
    flagged: bool = False


@dataclass(frozen=True)
class Run:
    """One loaded run of a release: its folder under the evidence store and its build."""

    folder: str
    build: str
    attempt: int


def order(build: str, attempt: int = 1) -> tuple[int, str, int]:
    """Return the key that puts builds in the order a pipeline numbers them."""
    return (int(build) if build.isdigit() else 0, build, attempt)


def branch_runs(chosen: Callable[[dict[str, Any]], bool]) -> list[Run]:
    """Return the loaded runs of branches that meet a condition, earliest build first.

    A run of a pull request's merge ref is left out, and so is a run whose evidence is not
    loaded.
    """
    facts = records.current().facts
    loaded = {r["folder"] for r in facts.rows("atc_evidence")}
    runs = [
        Run(str(r["folder"]), str(r["build_id"]), int(r["job_attempt"] or 1))
        for r in facts.rows("atc_run")
        if r["folder"] in loaded
        and chosen(r)
        and not str(r["branch"] or "").casefold().startswith(atc.PULL.casefold())
    ]
    return sorted(runs, key=lambda run: order(run.build, run.attempt))


def release_runs(tag: str) -> list[Run]:
    """Return the loaded runs of the commit a tag marks, earliest build first; raises NoTag.

    A run of a pull request's merge ref is left out, and so is a run whose evidence is not
    loaded.
    """
    marked = history.tag_row(tag, "commit_id")
    if marked is None:
        raise history.NoTag(f"Tag {tag} is not in the store; run cm record load tags")
    return branch_runs(lambda r: r["commit_hash"] == marked[0])


def repository_runs(repository: str) -> list[Run]:
    """Return the loaded runs of a repository's branches, earliest build first.

    Outcomes: the runs of each branch of the repository, its name matched whatever the capitals
    of its letters A to Z; a run of a pull request's merge ref, or one whose evidence is not
    loaded, is left out.
    """
    named = settings_module.folded(repository.strip())
    return branch_runs(
        lambda r: settings_module.folded(str(r["repository"] or "").strip()) == named
    )


def _unread(as_of: str, tag: str, word: str) -> Trace:
    statement = (
        f"No build of {tag} has been loaded, so the report lists nothing."
        f" An unread release is not {word} one."
    )
    return Trace(as_of, LOADED, statement, flagged=True)


def _of_runs(runs: list[Run], table: str, columns: tuple[str, ...]) -> list[tuple[Run, Any]]:
    """Return the rows of the runs from one evidence table, earliest build first."""
    facts = records.current().facts
    found = []
    for run in runs:
        found += [
            (run, tuple(r[c] for c in columns)) for r in facts.rows(table, {"folder": run.folder})
        ]
    return found


def _builds(runs: list[Run]) -> str:
    return ", ".join(dict.fromkeys(run.build for run in runs))


def unimplemented(settings: settings_module.Settings, folder: Path, tag: str) -> Trace:
    """Return the requirements a release's runs found no code for, ordered by requirement.

    Outcomes: a row for a requirement with an unimplemented row and no implemented row, with
    the builds that say so and the first reason stated; no row for a requirement a run has
    code for; nothing listed, and flagged, for a release with no loaded run; NoLoad; NoTag.
    """
    with store.connect(folder) as db:
        as_of = history.as_of(db, LOADS)
        runs = release_runs(tag)
        stated = _of_runs(runs, "atc_implementation", ("requirement", "state", "reason"))
    if not runs:
        return _unread(as_of, tag, "an implemented")
    implemented = {sheet.key(name) for _, (name, state, _) in stated if state == "implemented"}
    listed: dict[str, dict[str, Any]] = {}
    for run, (name, _, reason) in stated:
        if sheet.key(name) in implemented:
            continue
        row = listed.setdefault(sheet.key(name), {"Requirement": name, "Builds": [], "Reason": ""})
        row["Builds"].append(run.build)
        row["Reason"] = row["Reason"] or reason or ""
    rows = [{**listed[key], "Builds": ", ".join(listed[key]["Builds"])} for key in sorted(listed)]
    statement = (
        f"{tag}, builds read: {_builds(runs)}. {len(rows)} requirements have no implementation."
    )
    table = Table("requirements", "Requirements With No Implementation", UNIMPLEMENTED_COLUMNS)
    table.rows = rows
    return Trace(as_of, LOADED, statement, [table], bool(rows))


@dataclass
class _Requirement:
    """What the release's runs say of one requirement."""

    name: str
    kind: str = ""
    by_hand: bool = False
    links: dict[tuple[str, str, str], dict[str, Any]] = field(default_factory=dict)

    def state(self) -> str:
        """Return verified, failing, or unverified from the latest result of each test."""
        if not self.links:
            return UNVERIFIED
        return VERIFIED if all(link["Result"] == PASS for link in self.links.values()) else FAILING


def _link(run: Run, row: Any) -> dict[str, Any]:
    _, test_case, procedure, sub_case, _, result, status, test_type, environment, at, _ = row
    return {
        "Test case": test_case,
        "Procedure": procedure,
        "Sub-case": sub_case,
        "Result": result,
        "Status": status,
        "Type": test_type,
        "Environment": environment,
        "Result time": at,
        "Build": run.build,
    }


def _gather(
    links: list[tuple[Run, Any]], named: list[str]
) -> tuple[dict[str, _Requirement], dict[tuple[str, str, str], dict[str, Any]]]:
    """Return each requirement with its latest links, and the tests that name no requirement."""
    found: dict[str, _Requirement] = {}
    loose: dict[tuple[str, str, str], dict[str, Any]] = {}
    for run, row in links:
        link = _link(run, row)
        test = (link["Test case"], link["Procedure"], link["Sub-case"])
        if not row[0]:
            if link["Test case"] or link["Procedure"]:
                loose[test] = link
            continue
        one = found.setdefault(sheet.key(row[0]), _Requirement(row[0]))
        one.kind = row[10] or one.kind
        one.by_hand = one.by_hand or bool(row[4])
        if link["Test case"]:
            one.links[test] = link
    for name in named:
        found.setdefault(sheet.key(name), _Requirement(name))
    return found, loose


def _requirement_rows(found: dict[str, _Requirement]) -> list[dict[str, Any]]:
    rows = []
    for key in sorted(found):
        one = found[key]
        head = {
            "Requirement": one.name,
            "Type": one.kind,
            "State": one.state(),
            "By hand": "yes" if one.by_hand else "",
        }
        blank = dict.fromkeys(REQUIREMENT_COLUMNS[4:], "")
        tests = [one.links[test] for test in sorted(one.links)] or [blank]
        rows += [{**head, **{c: test[c] for c in REQUIREMENT_COLUMNS[4:]}} for test in tests]
    return rows


def _test_rows(found: dict[str, _Requirement]) -> list[dict[str, Any]]:
    tests: dict[tuple[str, str, str], dict[str, Any]] = {}
    for key in sorted(found):
        for test, link in found[key].links.items():
            kept = tests.setdefault(test, {**link, "Verifies": []})
            kept["Verifies"].append(found[key].name)
            if order(link["Build"]) > order(kept["Build"]):
                kept.update(link)
    return [
        {c: ", ".join(tests[t][c]) if c == "Verifies" else tests[t][c] for c in TEST_COLUMNS}
        for t in sorted(tests)
    ]


def _total_rows(totals: list[tuple[Run, Any]]) -> list[dict[str, Any]]:
    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for run, (test_type, name, tests, passes, failures, disabled) in totals:
        values = (run.build, test_type, name, tests, passes, failures, disabled)
        latest[(test_type, name)] = dict(zip(TOTAL_COLUMNS, values, strict=True))
    return [latest[key] for key in sorted(latest)]


def test_trace(settings: settings_module.Settings, folder: Path, tag: str) -> Trace:
    """Return each requirement of a release with the tests that verify it and their results.

    Outcomes per requirement: unverified with no test; verified when the latest result of
    each of its tests is a pass; failing otherwise. Outcomes for the report: its tables,
    flagged for a failing or unverified requirement; nothing listed, and flagged, for a
    release with no loaded run; NoLoad; NoTag.
    """
    with store.connect(folder) as db:
        as_of = history.as_of(db, LOADS)
        runs = release_runs(tag)
        links = _of_runs(
            runs,
            "atc_verification",
            (
                "requirement",
                "test_case",
                "procedure",
                "sub_case",
                "by_hand",
                "result",
                "status",
                "test_type",
                "environment",
                "result_time",
                "requirement_type",
            ),
        )
        named = [row[0] for _, row in _of_runs(runs, "atc_implementation", ("requirement",))]
        totals = _of_runs(
            runs,
            "atc_test_total",
            ("test_type", "name", "tests", "passes", "failures", "disabled"),
        )
    if not runs:
        return _unread(as_of, tag, "a verified")
    found, loose = _gather(links, named)
    states = [one.state() for one in found.values()]
    counts = {state: states.count(state) for state in (VERIFIED, FAILING, UNVERIFIED)}
    statement = (
        f"{tag}, builds read: {_builds(runs)}. {counts[VERIFIED]} requirements verified,"
        f" {counts[FAILING]} failing, {counts[UNVERIFIED]} unverified,"
        f" and {len(loose)} tests ran with no requirement."
    )
    tables = [
        Table("requirements", "Requirements", REQUIREMENT_COLUMNS, _requirement_rows(found)),
        Table("tests", "Tests", TEST_COLUMNS, _test_rows(found)),
        Table(
            "no-requirement",
            "Tests That Ran With No Requirement",
            LOOSE_COLUMNS,
            [{c: loose[test][c] for c in LOOSE_COLUMNS} for test in sorted(loose, key=_by_name)],
        ),
        Table("totals", "Test Results By Type", TOTAL_COLUMNS, _total_rows(totals)),
    ]
    flagged = bool(counts[FAILING] or counts[UNVERIFIED])
    return Trace(as_of, LOADED, statement, tables, flagged)


def _by_name(test: tuple[str, str, str]) -> tuple[str, str, str]:
    return (test[1], test[0], test[2])
