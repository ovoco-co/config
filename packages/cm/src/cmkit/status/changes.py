"""The change status report and the approved changes report."""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.api import moment
from cmkit.change import listing, rule
from cmkit.change import paths as item_paths
from cmkit.database import records
from cmkit.report import Report
from cmkit.store import store

LOAD = "work-items"
COLUMNS = [
    "Change",
    "Type",
    "Title",
    "Change request",
    "State",
    "Since",
    "Days",
    "Approved by",
    "Approved at",
    "Pull requests",
    "Commits",
]
PLANNED_COLUMNS = ["Change", "Type", "Title", "Change request", "State", "Iteration"]
APPROVED_COLUMNS = [
    "Change",
    "Type",
    "Title",
    "Change request",
    "Approved by",
    "Approved at",
    "Days",
]


def _counts(db: Any, items: rule.Items, settings: settings_module.Settings) -> tuple[Any, Any]:
    """Return each change's completed pull requests and its commits on each repository's branch."""
    prs, _ = listing.pull_requests(settings=settings)
    pull_requests: dict[int, int] = {}
    for pr in prs.values():
        if pr.status == "completed":
            for change in set(rule.changes_of(pr, items, settings.change_types)):
                pull_requests[change] = pull_requests.get(change, 0) + 1
    commits: dict[int, int] = {}
    for repository, branch in settings.repositories():
        own, own_brought = listing.pull_requests(repository, settings)
        ties = rule.tie(own, own_brought)
        for commit_id in (
            c.id
            for c in records.current().code.commits(
                repository, branch or settings.integration_branch
            )
        ):
            tied = [own[i] for i in ties.get(commit_id, []) if own[i].status == "completed"]
            for change in {
                c for pr in tied for c in rule.changes_of(pr, items, settings.change_types)
            }:
                commits[change] = commits.get(change, 0) + 1
    return pull_requests, commits


def rows(
    settings: settings_module.Settings,
    folder: Path,
    kind: str | None = None,
    state: str | None = None,
) -> Report:
    """Return one row per change, a Feature or a parentless Bug, in id order.

    Outcomes: a row per change; no row for work under a change; blanks for a change with no
    state row; only the rows of the type or the state asked for; NoLoad with no work-items load.
    """
    with store.connect(folder) as db:
        as_of = moment.of(db, LOAD)
        items, titles, latest = listing.facts()
        approvals = listing.approved(db, settings)
        numbers = {
            int(feature): number
            for number, feature in (
                (r["number"], r["feature_id"])
                for r in records.current().facts.rows("change_request")
                if r["feature_id"] is not None
            )
        }
        pull_requests, commits = _counts(db, items, settings)
    report = Report(as_of, LOAD)
    for change in sorted(items):
        item_kind, _, item_state = items[change]
        if rule.walk(change, items, settings.change_types) != change:
            continue
        unlike = state and sheet.key(item_state or "") != sheet.key(state)
        other = kind and sheet.key(item_kind or "") != sheet.key(kind)
        if other or unlike:
            continue
        _, since = latest.get(change, ("", ""))
        by, at = approvals.get(change, ("", ""))
        report.rows.append(
            {
                "Change": change,
                "Type": item_kind,
                "Title": titles.get(change, ""),
                "Change request": numbers.get(change, ""),
                "State": item_state,
                "Since": since or "",
                "Days": moment.days(since or "", as_of),
                "Approved by": by,
                "Approved at": at,
                "Pull requests": pull_requests.get(change, 0),
                "Commits": commits.get(change, 0),
            }
        )
    return report


def approved(
    settings: settings_module.Settings, folder: Path, iteration: str | None = None
) -> Report:
    """Return the changes in the approved state whose approval counts, oldest approval first.

    With an iteration, only the changes whose iteration path is under it.
    """
    full = rows(settings, folder, state=settings.approved_state)
    standing = [r for r in full.rows if r["Approved at"]]
    if iteration is not None:
        paths = item_paths.iterations()
        item_paths.known(paths, iteration)
        standing = [r for r in standing if item_paths.under(paths.get(int(r["Change"])), iteration)]
    ordered = sorted(standing, key=lambda r: (str(r["Approved at"]), int(r["Change"])))
    return Report(full.as_of, full.load, [{c: r[c] for c in APPROVED_COLUMNS} for r in ordered])


def planned(settings: settings_module.Settings, folder: Path, iteration: str) -> Report:
    """Return the changes planned for the iteration, in id order.

    Outcomes: a change under the iteration has a row, with its change request's number where
    it has one; a change under another iteration, work under a change, and a work item with no
    iteration path have none; UnknownIteration where no work item is in the iteration; NoLoad
    with no work-items load.
    """
    with store.connect(folder) as db:
        as_of = moment.of(db, LOAD)
        items, titles, _ = listing.facts()
        paths = item_paths.iterations()
        item_paths.known(paths, iteration)
        numbers = {
            int(feature): number
            for number, feature in (
                (r["number"], r["feature_id"])
                for r in records.current().facts.rows("change_request")
                if r["feature_id"] is not None
            )
        }
    report = Report(as_of, LOAD)
    for change in item_paths.planned_changes(items, paths, iteration, settings.change_types):
        kind, _, state = items[change]
        report.rows.append(
            {
                "Change": change,
                "Type": kind,
                "Title": titles.get(change, ""),
                "Change request": numbers.get(change, ""),
                "State": state,
                "Iteration": paths.get(change) or "",
            }
        )
    return report
