"""The change status report and the approved changes report."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit import sheet
from cmkit.change import listing, rule
from cmkit.record import store
from cmkit.status import moment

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


class UnknownIteration(Exception):
    """No work item is in the iteration path given."""


@dataclass
class Report:
    """A report's rows with the moment they describe and the load that set it."""

    as_of: str
    load: str
    rows: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _counts(db: Any, items: rule.Items, settings: settings_module.Settings) -> tuple[Any, Any]:
    """Return each change's completed pull requests and its commits on each repository's branch."""
    prs, _ = listing.pull_requests(db, settings=settings)
    pull_requests: dict[int, int] = {}
    for pr in prs.values():
        if pr.status == "completed":
            for change in set(rule.changes_of(pr, items, settings.change_types)):
                pull_requests[change] = pull_requests.get(change, 0) + 1
    commits: dict[int, int] = {}
    for repository, branch in settings.repositories():
        own, own_brought = listing.pull_requests(db, repository, settings)
        ties = rule.tie(own, own_brought)
        for (commit_id,) in db.execute(
            'SELECT id FROM "commit" WHERE branch = ? AND repository = ? COLLATE NOCASE',
            (branch or settings.integration_branch, repository),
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
        items, titles, latest = listing.facts(db)
        approvals = listing.approved(db, settings)
        numbers = {
            int(feature): number
            for number, feature in db.execute(
                "SELECT number, feature_id FROM change_request WHERE feature_id IS NOT NULL"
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
        with store.connect(folder) as db:
            paths = iterations(db)
        known(paths, iteration)
        standing = [r for r in standing if under(paths.get(int(r["Change"])), iteration)]
    ordered = sorted(standing, key=lambda r: (str(r["Approved at"]), int(r["Change"])))
    return Report(full.as_of, full.load, [{c: r[c] for c in APPROVED_COLUMNS} for r in ordered])


def under(path: str | None, iteration: str) -> bool:
    """Return whether an iteration path is the iteration or one below it, ignoring capitals.

    Outcomes: the same path, or one that goes on from it after a backslash, is under it; a path
    that only starts with the same letters, or no path, is not.
    """
    if not path:
        return False
    have, wanted = path.casefold(), iteration.casefold().rstrip("\\")
    return have == wanted or have.startswith(wanted + "\\")


def iterations(db: Any) -> dict[int, str | None]:
    """Return each work item's iteration path as of its latest revision."""
    return {
        int(item_id): path
        for item_id, path in db.execute(
            "SELECT w.id, w.iteration_path FROM work_item w"
            " WHERE w.rev = (SELECT MAX(rev) FROM work_item WHERE id = w.id)"
        )
    }


def areas(db: Any) -> dict[int, str | None]:
    """Return each work item's area path as of its latest revision."""
    return {
        int(item_id): path
        for item_id, path in db.execute(
            "SELECT w.id, w.area_path FROM work_item w"
            " WHERE w.rev = (SELECT MAX(rev) FROM work_item WHERE id = w.id)"
        )
    }


def planned(settings: settings_module.Settings, folder: Path, iteration: str) -> Report:
    """Return the changes planned for the iteration, in id order.

    Outcomes: a change under the iteration has a row, with its change request's number where
    it has one; a change under another iteration, work under a change, and a work item with no
    iteration path have none; UnknownIteration where no work item is in the iteration; NoLoad
    with no work-items load.
    """
    with store.connect(folder) as db:
        as_of = moment.of(db, LOAD)
        items, titles, _ = listing.facts(db)
        paths = iterations(db)
        known(paths, iteration)
        numbers = {
            int(feature): number
            for number, feature in db.execute(
                "SELECT number, feature_id FROM change_request WHERE feature_id IS NOT NULL"
            )
        }
    report = Report(as_of, LOAD)
    for change in planned_changes(items, paths, iteration, settings.change_types):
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


def planned_changes(
    items: rule.Items, paths: dict[int, str | None], iteration: str, kinds: Sequence[str]
) -> list[int]:
    """Return the ids of the changes planned for the iteration, in id order."""
    return [
        change
        for change in sorted(items)
        if rule.walk(change, items, kinds) == change and under(paths.get(change), iteration)
    ]


def known(paths: dict[int, str | None], iteration: str) -> None:
    """Raise UnknownIteration where no work item's iteration path is under the iteration."""
    if not any(under(path, iteration) for path in paths.values()):
        raise UnknownIteration(
            f"No work item is in the iteration {iteration}; give the path as the server shows"
            " it, the project's name then each level after a backslash"
        )
