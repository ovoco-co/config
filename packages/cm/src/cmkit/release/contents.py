"""The changes a release installs since the release before it."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.change import listing, rule, show
from cmkit.database import records
from cmkit.release import history
from cmkit.store import store

LOADS = ("tags", "work-items", "code")
COLUMNS = [
    "Change",
    "Type",
    "Title",
    "Change request",
    "State",
    "Approved by",
    "Approved at",
    "Pull requests",
    "Commits",
]


FILE_COLUMNS = ["Change", "Path", "Change kind", "Commit"]


@dataclass
class Report:
    """A release's rows with the tags they lie between and the moment they describe."""

    tag: str
    since: str | None
    as_of: str
    rows: list[dict[str, Any]] = field(default_factory=list)


def span(db: Any, tag: str, since: str | None) -> tuple[str | None, set[str]]:
    """Return the earlier tag, named or found, and the commits the release adds."""
    reach, marks = history.read()
    history.added(tag, since, reach)
    earlier = since if since else history.previous(tag, reach, marks, history.made())
    return earlier, history.added(tag, earlier, reach)


def rows(settings: settings_module.Settings, folder: Path, tag: str, since: str | None) -> Report:
    """Return one row per change the added commits were made for, in id order.

    Outcomes: a promotion's pull request left out, and a merge back's tied to its own merge
    commit, so a change counts by the pull request that brought it; an approval counted by the
    approvers of the tag's repository, the code section's where the settings file lacks it.
    """
    settings.require_repository()
    with store.connect(folder) as db:
        as_of = history.as_of(db, LOADS)
        earlier, added = span(db, tag, since)
        items, titles, _ = listing.facts()
        (stored,) = history.require_tag_row(tag, "repository")
        if stored and settings.branch_of(stored) is not None:
            settings = settings.as_code(stored)
        approvals = listing.approved(db, settings)
        prs, brought = listing.pull_requests(settings=settings)
        numbers = {
            int(feature): number
            for number, feature in (
                (r["number"], r["feature_id"])
                for r in records.current().facts.rows("change_request")
                if r["feature_id"] is not None
            )
        }
    ties = rule.tie(prs, brought)
    commits: dict[int, int] = {}
    pull_requests: dict[int, set[int]] = {}
    for commit_id in added:
        tied = [prs[i] for i in ties.get(commit_id, []) if prs[i].status == "completed"]
        for change in {c for pr in tied for c in rule.changes_of(pr, items, settings.change_types)}:
            commits[change] = commits.get(change, 0) + 1
        for pr in tied:
            for change in rule.changes_of(pr, items, settings.change_types):
                pull_requests.setdefault(change, set()).add(pr.id)
    report = Report(tag, earlier, as_of)
    for change in sorted(commits):
        kind, _, state = items[change]
        by, at = approvals.get(change, ("", ""))
        report.rows.append(
            {
                "Change": change,
                "Type": kind,
                "Title": titles.get(change, ""),
                "Change request": numbers.get(change, ""),
                "State": state,
                "Approved by": by or "",
                "Approved at": at or "",
                "Pull requests": len(pull_requests.get(change, ())),
                "Commits": commits[change],
            }
        )
    return report


@dataclass
class FileReport:
    """A release's files, one row per change and file, with the commits whose files are unread."""

    tag: str
    since: str | None
    as_of: str
    rows: list[dict[str, Any]] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)


def file_rows(
    settings: settings_module.Settings, folder: Path, tag: str, since: str | None
) -> FileReport:
    """Return one row per change and file the release's added commits altered, in change order.

    Outcomes: each change's files from its added commits, a path once with its latest change;
    the added commits whose files the files load has not read are listed once.
    """
    settings.require_repository()
    with store.connect(folder) as db:
        as_of = history.as_of(db, LOADS)
        earlier, added = span(db, tag, since)
        items, _, _ = listing.facts()
        prs, brought = listing.pull_requests(settings=settings)
        ties = rule.tie(prs, brought)
        commits: dict[int, list[str]] = {}
        for commit_id in sorted(added):
            tied = [prs[i] for i in ties.get(commit_id, []) if prs[i].status == "completed"]
            for change in {
                c for pr in tied for c in rule.changes_of(pr, items, settings.change_types)
            }:
                commits.setdefault(change, []).append(commit_id)
        report = FileReport(tag, earlier, as_of)
        for change in sorted(commits):
            files, unread = show.files_of(commits[change])
            report.rows += [
                {"Change": change, "Path": f.path, "Change kind": f.change, "Commit": f.commit[:8]}
                for f in files
            ]
            report.unread += [c for c in unread if c not in report.unread]
    return report
