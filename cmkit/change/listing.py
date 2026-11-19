"""The branch list: one row per commit with its status."""

import sqlite3
from collections.abc import Sequence
from pathlib import Path
from typing import Any, NamedTuple

from cmkit import branching
from cmkit import settings as settings_module
from cmkit.change import approval, rule
from cmkit.record import store


class Line(NamedTuple):
    """A repository's integration branch, which the records of the branch's decisions name."""

    repository: str
    branch: str


ON_LINE = "repository = ? COLLATE NOCASE AND branch = ?"


def line_of(settings: settings_module.Settings) -> Line:
    """Return the integration branch of the repository the settings name, with the repository."""
    return Line(settings.require_repository(), settings.integration_branch)


class NoWorkItems(Exception):
    """The store has no work items."""


class NoCommits(Exception):
    """The store has no commit of the repository on its integration branch."""


class UnknownRepository(Exception):
    """The settings file names no such repository."""


COLUMNS = [
    "Commit",
    "Author",
    "Date",
    "Pull request",
    "Change",
    "Type",
    "Title",
    "State",
    "Approved by",
    "Approved at",
    "Status",
]


def facts(db: Any) -> tuple[rule.Items, dict[int, str], rule.Approvals]:
    """Read the latest revision of each work item and its latest state row."""
    items: rule.Items = {}
    titles: dict[int, str] = {}
    for item_id, kind, title, state, parent in db.execute(
        "SELECT w.id, w.type, w.title, w.state, w.parent_id FROM work_item w"
        " WHERE w.rev = (SELECT MAX(rev) FROM work_item WHERE id = w.id)"
    ):
        items[int(item_id)] = (kind, int(parent) if parent is not None else None, state)
        titles[int(item_id)] = title
    approvals: rule.Approvals = {}
    for item_id, changed_by, changed_at in db.execute(
        "SELECT s.work_item_id, s.changed_by, s.changed_at FROM work_item_state s"
        " WHERE s.rev = (SELECT MAX(rev) FROM work_item_state WHERE work_item_id = s.work_item_id)"
    ):
        approvals[int(item_id)] = (changed_by, changed_at)
    return items, titles, approvals


def approved(db: Any, settings: settings_module.Settings) -> rule.Approvals:
    """Return each work item with a standing approval by a person who may approve."""
    standing = approval.standing(db, settings.approved_state, settings.withdrawn_states)
    return {
        item: (by, at)
        for item, (by, at) in standing.items()
        if approval.allowed(by, settings.approvers)
    }


def pull_requests(
    db: Any, repository: str | None = None, settings: settings_module.Settings | None = None
) -> tuple[dict[int, rule.PullRequest], dict[int, list[str]]]:
    """Read the pull requests with their links and the commits they brought.

    Outcomes: with a repository given, that repository's pull requests and those kept with no
    repository; with none, every pull request. With settings that name a release branch, a
    promotion from the integration branch into it is left out, since it is no change, and a
    merge back from it ties its own merge commit alone, since each commit it carried came by a
    pull request of its own.
    """
    prs: dict[int, rule.PullRequest] = {}
    where = " WHERE repository IS NULL OR repository = ? COLLATE NOCASE" if repository else ""
    for pr_id, status, merge_commit, bypass in db.execute(
        "SELECT id, status, merge_commit, bypass_policy FROM pull_request" + where,
        (repository,) if repository else (),
    ):
        prs[int(pr_id)] = rule.PullRequest(int(pr_id), status, merge_commit, bool(bypass))
    for pr_id, work_item_id in db.execute(
        "SELECT pull_request_id, work_item_id FROM pull_request_work_item"
    ):
        if int(pr_id) in prs:
            prs[int(pr_id)].links.append(int(work_item_id))
    brought: dict[int, list[str]] = {}
    for pr_id, commit_id in db.execute(
        "SELECT pull_request_id, commit_id FROM pull_request_commit"
    ):
        brought.setdefault(int(pr_id), []).append(commit_id)
    if settings is not None:
        promotions, merge_backs = _crossings(db, settings)
        for promotion in promotions:
            prs.pop(promotion, None)
            brought.pop(promotion, None)
        for merge_back in merge_backs:
            brought.pop(merge_back, None)
    return prs, brought


def release_branches(
    db: Any, settings: settings_module.Settings, repository: str | None = None
) -> list[str]:
    """Return the release branches of a repository that the store has, by its scheme.

    Outcomes: the branches the store has a commit or a pull request for that a release item
    fits, and each item with no star; the code section's repository where none is named.
    """
    named = repository or settings.repository or ""
    known = [
        str(b)
        for (b,) in db.execute(
            'SELECT branch FROM "commit" WHERE repository = ? COLLATE NOCASE'
            " UNION SELECT target_branch FROM pull_request"
            " WHERE repository IS NULL OR repository = ? COLLATE NOCASE",
            (named, named),
        )
        if b
    ]
    return branching.of(settings, named).release_branches(known)


def _crossings(db: Any, settings: settings_module.Settings) -> tuple[set[int], set[int]]:
    """Return the promotions into a release branch and the merge backs from one.

    Outcomes: a promotion is a pull request into a release branch from the integration branch
    or from another release branch; a merge back is one from a release branch into the
    integration branch; each pull request is judged by the branches of its own repository,
    and one kept with no repository by those of the settings' own.
    """
    promotions: set[int] = set()
    merge_backs: set[int] = set()
    default = settings_module.folded(settings.repository or "")
    pulls = db.execute(
        "SELECT id, target_branch, source_branch, repository FROM pull_request"
    ).fetchall()
    for name, integration in settings.repositories():
        released = release_branches(db, settings, name)
        for pr, target, source, repository in pulls if released else []:
            kept_in = settings_module.folded(str(repository)) if repository else default
            if kept_in != settings_module.folded(name):
                continue
            if target in released and (source == integration or source in released):
                promotions.add(int(pr))
            if target == integration and source in released:
                merge_backs.add(int(pr))
    return promotions, merge_backs


def promotion_merges(db: Any, settings: settings_module.Settings) -> set[str]:
    """Return the merge commits of the completed promotions into the release branch."""
    promotions, _ = _crossings(db, settings)
    return {
        str(commit)
        for pr, commit in db.execute(
            "SELECT id, merge_commit FROM pull_request WHERE status = 'completed'"
        )
        if int(pr) in promotions and commit
    }


PROMOTION = "promotion"
BEFORE_CONTROL = "before control"
CONVERTED = "converted"
ACCEPTED = "accepted"
CLOSED = "closed"
PASSING = ("authorized", BEFORE_CONTROL, ACCEPTED, CONVERTED, PROMOTION, CLOSED)


def controlled_from(db: Any, line: Line) -> str | None:
    """Return the day from which the rule governs the branch, or None when none is recorded."""
    try:
        row = db.execute(
            f"SELECT controlled_from FROM control_change WHERE {ON_LINE}", line
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    return str(row[0]) if row else None


def judge(
    commits: list[tuple[str, str | None, str | None]],
    items: rule.Items,
    titles: dict[int, str],
    approvals: rule.Approvals,
    prs: dict[int, rule.PullRequest],
    brought: dict[int, list[str]],
    control: str | None = None,
    accepted: set[str] | None = None,
    converted: set[str] | None = None,
    *,
    kinds: Sequence[str],
    promoted: set[str] | None = None,
    closed: set[str] | None = None,
    converted_reads: str = CONVERTED,
) -> list[dict[str, Any]]:
    """Return one row per commit given, in the order given, each with its status.

    Outcomes per commit: before control, when a control day is given and the commit was
    authored before it; accepted, for a flagged commit a person accepted; converted, or before
    control where the control commit is an audited release's, for a commit the branch's control
    commit reaches, where the control day does not apply; the
    rule's status otherwise; promotion, for the merge commit of a promotion into the release
    branch; closed, for a commit the newest closed release reaches whose status does not pass.
    """
    ties = rule.tie(prs, brought)
    result = []
    for commit_id, author, date in commits:
        before = not converted and bool(control and date and str(date)[:10] < control)
        verdict = rule.status([prs[i] for i in ties.get(commit_id, [])], items, approvals, kinds)
        change = verdict.change
        kind, _, state = items.get(change, ("", None, "")) if change else ("", None, "")
        by, at = approvals.get(change, ("", "")) if change else ("", "")
        result.append(
            {
                "Commit": commit_id[:8],
                "Author": author or "",
                "Date": date or "",
                "Pull request": verdict.pull_request if verdict.pull_request else "",
                "Change": change if change else "",
                "Type": kind,
                "Title": titles.get(change, "") if change else "",
                "State": state,
                "Approved by": by or "",
                "Approved at": at or "",
                "Status": PROMOTION
                if commit_id in (promoted or set())
                else converted_reads
                if commit_id in (converted or set())
                else _reads(
                    before,
                    verdict.status,
                    commit_id in (accepted or set()),
                    commit_id in (closed or set()),
                ),
            }
        )
    return result


def _reads(before: bool, status: str, accepted: bool, closed: bool = False) -> str:
    if before:
        return BEFORE_CONTROL
    if status == "authorized":
        return status
    if accepted:
        return ACCEPTED
    return CLOSED if closed else status


CONTROL = ("commit_id", "decided_by", "reason", "recorded_at", "kind", "tag", "audit", "plan")


def control_commit(db: Any, line: Line) -> dict[str, Any] | None:
    """Return the branch's control commit that stands, or None.

    Outcomes: the control commit not withdrawn, its kind converted where the row has none;
    None with no such row, with each row withdrawn, and for a store with no such table; the
    one row of a store made before a control commit could be withdrawn.
    """
    select = f"SELECT {', '.join(CONTROL)} FROM control_commit WHERE {ON_LINE}"
    try:
        found = db.execute(select + " AND withdrawn_at IS NULL", line).fetchone()
    except sqlite3.OperationalError:
        try:
            found = db.execute(select, line).fetchone()
        except sqlite3.OperationalError:
            return None
    if not found:
        return None
    held = dict(zip(CONTROL, found, strict=True))
    return {**held, "kind": held["kind"] or CONVERTED}


def converted_reads(db: Any, line: Line) -> str:
    """Return what a commit the control commit reaches reads: before control for an audit."""
    held = control_commit(db, line)
    return BEFORE_CONTROL if held and held["kind"] == "audited release" else CONVERTED


def converted_commits(db: Any, line: Line) -> set[str]:
    """Return the ids of the commits the branch's control commit reaches, which the load kept."""
    try:
        found = db.execute(f"SELECT commit_id FROM converted_commit WHERE {ON_LINE}", line)
        return {str(row[0]) for row in found}
    except sqlite3.OperationalError:
        return set()


def closed_commits(db: Any, line: Line) -> set[str]:
    """Return the ids of the commits the branch's newest closed release reaches, as kept."""
    try:
        found = db.execute(f"SELECT commit_id FROM closed_commit WHERE {ON_LINE}", line)
        return {str(row[0]) for row in found}
    except sqlite3.OperationalError:
        return set()


def accepted_commits(db: Any, line: Line) -> set[str]:
    """Return the ids of the commits on the branch under an acceptance in effect.

    Outcomes: a commit an approved or closed acceptance covers, unless it is withdrawn, and a
    commit an earlier kit accepted on its own, unless that is withdrawn.
    """
    try:
        found = db.execute(
            "SELECT c.commit_id FROM commit_acceptance c LEFT JOIN acceptance a"
            " ON a.repository = c.repository AND a.branch = c.branch"
            " AND a.acceptance_id = c.acceptance_id"
            " WHERE c.repository = ? COLLATE NOCASE AND c.branch = ?"
            " AND ((COALESCE(c.acceptance_id, '') = ''"
            " AND c.withdrawn_at IS NULL) OR (a.disposition IN ('approved', 'closed')"
            " AND a.withdrawn_at IS NULL))",
            line,
        )
        return {str(row[0]) for row in found}
    except sqlite3.OperationalError:
        return set()


def rows(
    settings: settings_module.Settings, folder: Path, repository: str | None = None
) -> list[dict[str, Any]]:
    """Return one row per commit on a repository's integration branch, newest first."""
    return rows_of(settings, folder, repository)


def rows_of(
    settings: settings_module.Settings,
    folder: Path,
    repository: str | None = None,
    own: bool = False,
) -> list[dict[str, Any]]:
    """Return one row per commit on a repository's integration branch, newest first.

    Outcomes: with no repository given, the code section's branch; with one, that repository's
    branch and its approvers; either branch judged with its own control day, accepted commits,
    converted commits, and closed commits, or with own, with no acceptance and no close; a
    repository the settings file lacks raises UnknownRepository; no commits raises NoCommits;
    no work items raises NoWorkItems.
    """
    settings.require_repository()
    branch = settings.integration_branch
    named_repository = repository or settings.repository
    if repository is not None:
        named = settings.branch_of(repository)
        if named is None:
            raise UnknownRepository(
                f"Settings file names no repository {repository}; list it under code.repositories,"
                " or under repositories in the split layout's settings.toml"
            )
        branch = named
        settings = settings.as_code(repository)
    with store.connect(folder) as db:
        commits = db.execute(
            'SELECT id, author, author_date FROM "commit"'
            " WHERE branch = ? AND repository = ? COLLATE NOCASE ORDER BY author_date DESC",
            (branch, named_repository),
        ).fetchall()
        if not commits:
            raise NoCommits(
                f"No commits of {named_repository} on {branch} in the store;"
                " run cm record load code"
            )
        items, titles, _ = facts(db)
        approvals = approved(db, settings)
        if not items:
            raise NoWorkItems("No work items in the store; run cm record load work-items")
        prs, brought = pull_requests(db, named_repository, settings)
        promoted = promotion_merges(db, settings)
        line = Line(str(named_repository), branch)
        control = controlled_from(db, line)
        accepted = accepted_commits(db, line)
        converted = converted_commits(db, line)
        closed = set() if own else closed_commits(db, line)
        reached_reads = converted_reads(db, line)
        if own:
            accepted = set()
    return judge(
        commits,
        items,
        titles,
        approvals,
        prs,
        brought,
        control,
        accepted,
        converted,
        kinds=settings.change_types,
        promoted=promoted,
        closed=closed,
        converted_reads=reached_reads,
    )


def branches_kept(db: Any, repository: str) -> list[str]:
    """Return the branches the store has a commit of the repository on."""
    return [
        str(b)
        for (b,) in db.execute(
            'SELECT DISTINCT branch FROM "commit" WHERE repository = ? COLLATE NOCASE',
            (repository,),
        )
        if b
    ]


def rows_on(settings: settings_module.Settings, folder: Path, branch: str) -> list[dict[str, Any]]:
    """Return one row per commit kept on a release or protected branch, newest first.

    Outcomes: each commit of the settings' repository that the store keeps on the branch,
    judged by the rule as a commit of the integration branch is, with that branch's control
    day, accepted commits, converted commits, and closed commits; the merge commit of a
    promotion reads promotion; no row where the store keeps no commit on the branch.
    """
    repository = settings.require_repository()
    integration = settings.integration_branch
    with store.connect(folder) as db:
        commits = db.execute(
            'SELECT id, author, author_date FROM "commit"'
            " WHERE branch = ? AND repository = ? COLLATE NOCASE ORDER BY author_date DESC",
            (branch, repository),
        ).fetchall()
        items, titles, _ = facts(db)
        approvals = approved(db, settings)
        prs, brought = pull_requests(db, repository, settings)
        promoted = promotion_merges(db, settings)
        line = Line(repository, integration)
        control = controlled_from(db, line)
        accepted = accepted_commits(db, line)
        converted = converted_commits(db, line)
        closed = closed_commits(db, line)
        reached_reads = converted_reads(db, line)
    return judge(
        commits,
        items,
        titles,
        approvals,
        prs,
        brought,
        control,
        accepted,
        converted,
        kinds=settings.change_types,
        promoted=promoted,
        closed=closed,
        converted_reads=reached_reads,
    )


def covering(db: Any, line: Line) -> dict[str, str]:
    """Return the acceptance in effect for each commit it covers, `earlier` for an earlier kit's."""
    try:
        found = db.execute(
            "SELECT c.commit_id, COALESCE(c.acceptance_id, '') FROM commit_acceptance c"
            " LEFT JOIN acceptance a ON a.repository = c.repository AND a.branch = c.branch"
            " AND a.acceptance_id = c.acceptance_id"
            " WHERE c.repository = ? COLLATE NOCASE AND c.branch = ?"
            " AND ((COALESCE(c.acceptance_id, '') = ''"
            " AND c.withdrawn_at IS NULL) OR (a.disposition IN ('approved', 'closed')"
            " AND a.withdrawn_at IS NULL))",
            line,
        )
        return {str(c)[:8]: str(a) or "earlier" for c, a in found}
    except sqlite3.OperationalError:
        return {}


def each(
    settings: settings_module.Settings, folder: Path
) -> list[tuple[str, str, list[dict[str, Any]]]]:
    """Return each repository's name, integration branch, and rows, in the settings file's order.

    Outcomes: a repository with no commit on its branch gives no rows, and the others are read;
    NoWorkItems where no work-items load ran.
    """
    found = []
    for name, branch in settings.repositories():
        try:
            listed = rows(settings, folder, name)
        except NoCommits:
            listed = []
        found.append((name, branch, listed))
    return found


def beside(
    settings: settings_module.Settings,
    folder: Path,
    rows: list[dict[str, Any]],
    repository: str | None = None,
) -> list[dict[str, Any]]:
    """Return the rows, each with its own status, judged with no acceptance or close.

    Outcomes: each row gains Own status and Acceptance, the acceptance in effect covering it.
    """
    own = {r["Commit"]: r["Status"] for r in rows_of(settings, folder, repository, own=True)}
    named = settings.as_code(repository) if repository else settings
    with store.connect(folder) as db:
        held = covering(db, line_of(named))
    return [
        {
            **r,
            "Own status": own.get(r["Commit"], r["Status"]),
            "Acceptance": held.get(r["Commit"], ""),
        }
        for r in rows
    ]


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether any row is other than authorized, before control, accepted, or converted."""
    return any(r["Status"] not in PASSING for r in rows)
