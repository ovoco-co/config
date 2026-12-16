"""Get File Status: a branch's files, each with its last change, its arrival, and its audit.

The report joins what the Change, Release, and Pipeline modules read. Its one rule is the
comparison with the build list: a commit whose change the list lacks is named.
"""

from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.change import listing, rule, show
from cmkit.change import paths as item_paths
from cmkit.pipeline import audit
from cmkit.release import contents, history
from cmkit.status import changes
from cmkit.status.traces import Table, Trace
from cmkit.store import store

LOADS = ("work-items", "code")
FILE_COLUMNS = [
    "File",
    "Change",
    "Work items",
    "Pull request",
    "Changed by",
    "Changed",
    "Changes",
    "Build list",
    "Approvers",
    "Audit",
]
BUILD_COLUMNS = ["Change", "Type", "Title", "State", "Iteration"]
OUTSIDE_COLUMNS = ["Commit", "Date", "Author", "Change", "Reason"]
PULL_COLUMNS = ["Pull request", "Title", "Change", "Approvers", "Finding"]
UNREAD_COLUMNS = ["Commit"]
ON, OFF, NONE = "on", "off", "no change"
NO_CHANGE = "names no change"
OFF_THE_LIST = "change off the build list"
COMPLETE = "complete"
NOT_AUDITED = "no completed pull request"


def outside(arrivals: list[dict[str, Any]], build_list: set[int]) -> list[dict[str, Any]]:
    """Return a row for each commit whose change the build list lacks, or that names no change.

    Outcomes: a commit whose change is on the list has no row; one whose change is off it reads
    change off the build list; one with no change reads names no change.
    """
    rows = []
    for arrival in arrivals:
        change = arrival["Change"]
        if change != "" and int(change) in build_list:
            continue
        rows.append(
            {
                "Commit": arrival["Commit"],
                "Date": str(arrival["Date"])[:10],
                "Author": arrival["Author"],
                "Change": change,
                "Reason": OFF_THE_LIST if change != "" else NO_CHANGE,
            }
        )
    return rows


def _build_list(
    settings: settings_module.Settings,
    folder: Path,
    iteration: str | None,
    items: rule.Items,
    titles: dict[int, str],
    approvals: rule.Approvals,
    paths: dict[int, str | None],
    tied: set[int],
) -> list[dict[str, Any]]:
    """Return the build list, in id order.

    Outcomes: with an iteration, the changes planned for it, with or without a commit; with
    none, the approved changes among those the covered commits are tied to.
    """
    if iteration:
        planned = changes.planned(settings, folder, iteration).rows
        return [{column: row[column] for column in BUILD_COLUMNS} for row in planned]
    return [
        {
            "Change": item,
            "Type": items[item][0],
            "Title": titles.get(item, ""),
            "State": items[item][2],
            "Iteration": paths.get(item) or "",
        }
        for item in sorted(tied)
        if item in items and item in approvals
    ]


def _file_rows(
    covered: list[tuple[str, dict[str, Any]]],
    files: dict[str, list[show.FileChange]],
    links: dict[int, list[int]],
    audits: dict[int, dict[str, Any]],
    build_list: set[int],
) -> list[dict[str, Any]]:
    """Return one row for each path, of its latest commit by author date, sorted by path.

    Outcomes: a path's Changes counts the pull requests behind the commits that changed it,
    and a commit that no pull request brought as one of its own.
    """
    latest: dict[str, dict[str, Any]] = {}
    brought: dict[str, set[str]] = {}
    for commit, arrival in sorted(covered, key=lambda pair: (str(pair[1]["Date"]), pair[0])):
        change, pull = arrival["Change"], arrival["Pull request"]
        audited = audits.get(int(pull)) if pull != "" else None
        for file in files.get(commit, []):
            brought.setdefault(file.path, set()).add(f"pull {pull}" if pull != "" else commit)
            latest[file.path] = {
                "File": file.path,
                "Change": change,
                "Work items": ", ".join(str(i) for i in sorted(links.get(int(pull), [])))
                if pull != ""
                else "",
                "Pull request": pull,
                "Changed by": arrival["Author"],
                "Changed": str(arrival["Date"])[:10],
                "Build list": NONE if change == "" else ON if int(change) in build_list else OFF,
                "Approvers": audited["Approvers"] if audited else "",
                "Audit": (audited["Finding"] or COMPLETE) if audited else NOT_AUDITED,
            }
    for path, row in latest.items():
        row["Changes"] = len(brought[path])
    return [{column: latest[path][column] for column in FILE_COLUMNS} for path in sorted(latest)]


def _counted(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def report(
    settings: settings_module.Settings,
    folder: Path,
    tag: str | None,
    since: str | None,
    iteration: str | None,
) -> Trace:
    """Return the report of the integration branch, or of the commits one release adds.

    Outcomes: with a tag, the commits the release adds since the release before it, or since
    the tag given; with an iteration, a build list of the changes planned for it, and with
    none, of the approved changes those commits are tied to; flagged where an arrival does
    not pass, a commit is outside the build list, a pull request has an audit finding, or a
    commit's files are not read; an unknown tag raises NoTag, and an unknown iteration
    UnknownIteration.
    """
    repository = settings.require_repository()
    branch = settings.integration_branch
    arrivals = listing.rows(settings, folder)
    audits = {int(row["Pull request"]): row for row in audit.rows(settings, folder).rows}
    with store.connect(folder) as db:
        as_of = history.as_of(db, (*LOADS, "tags") if tag else LOADS)
        ids = [str(row[0]) for row in listing.commits_on(db, repository, branch)]
        added = contents.span(db, tag, since)[1] if tag else set(ids)
        items, titles, _ = listing.facts(db)
        approvals = listing.approved(db, settings)
        prs, _ = listing.pull_requests(db, repository, settings)
        paths = item_paths.iterations(db)
        covered = [
            (commit, arrival)
            for commit, arrival in zip(ids, arrivals, strict=True)
            if commit in added
        ]
        read = {commit: show.files_of(db, [commit]) for commit, _ in covered}
    shown = [arrival for _, arrival in covered]
    tied = {int(a["Change"]) for a in shown if a["Change"] != ""}
    build = _build_list(settings, folder, iteration, items, titles, approvals, paths, tied)
    on_list = {int(row["Change"]) for row in build}
    files = _file_rows(
        covered,
        {commit: found for commit, (found, _) in read.items()},
        {pr.id: pr.links for pr in prs.values()},
        audits,
        on_list,
    )
    off_list = outside(shown, on_list)
    behind = {int(a["Pull request"]) for a in shown if a["Pull request"] != ""}
    found = [
        {column: row[column] for column in PULL_COLUMNS}
        for pull, row in sorted(audits.items())
        if pull in behind and row["Finding"]
    ]
    unread = [{"Commit": commit[:8]} for commit, (_, missing) in read.items() if missing]
    failing = [a for a in shown if a["Status"] not in listing.PASSING]
    where = f"{repository}, {tag}" if tag else f"{repository}, {branch}"
    statement = (
        f"{where}: {_counted(len(files), 'file', 'files')} in"
        f" {_counted(len(shown), 'commit', 'commits')}."
        f" {_counted(len(failing), 'commit', 'commits')} not authorized,"
        f" {_counted(len(off_list), 'commit', 'commits')} outside the build list,"
        f" {_counted(len(found), 'pull request', 'pull requests')} with a finding, and"
        f" {_counted(len(unread), 'commit', 'commits')} with files not read."
    )
    return Trace(
        as_of,
        ("work-items, code, and tags" if tag else "work-items and code") + " loads",
        statement,
        [
            Table("files", "Files", FILE_COLUMNS, files),
            Table("build-list", "Build List", BUILD_COLUMNS, build),
            Table("arrivals", "Change Arrivals", listing.COLUMNS, shown),
            Table("outside", "Outside The Build List", OUTSIDE_COLUMNS, off_list),
            Table("pull-requests", "Pull Requests With A Finding", PULL_COLUMNS, found),
            Table("unread", "Files Not Read", UNREAD_COLUMNS, unread),
        ],
        flagged=bool(failing or off_list or found or unread),
    )
