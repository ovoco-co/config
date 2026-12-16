"""The branch list: one row per commit with its status."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from cmkit import branching
from cmkit import settings as settings_module
from cmkit.branching import ON_LINE as ON_LINE
from cmkit.branching import Line as Line
from cmkit.branching import line_of as line_of
from cmkit.change import approval, rule
from cmkit.database import acceptances, records
from cmkit.database.code import same
from cmkit.errors import Failure
from cmkit.store import store


class NoWorkItems(Failure):
    """The store has no work items."""


class NoCommits(Failure):
    """The store has no commit of the repository on its integration branch."""


class UnknownRepository(Failure):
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


def facts() -> tuple[rule.Items, dict[int, str], rule.Approvals]:
    """Return the latest revision of each work item, its title, and its latest change of state."""
    held = records.current().work_items
    items: rule.Items = {}
    titles: dict[int, str] = {}
    for revision in held.latest():
        items[revision.id] = (revision.type or "", revision.parent_id, revision.state or "")
        titles[revision.id] = revision.title or ""
    approvals: rule.Approvals = {}
    for change in held.states():
        approvals[change.work_item_id] = (change.changed_by, change.changed_at)  # type: ignore[assignment]
    return items, titles, approvals


def approved(db: Any, settings: settings_module.Settings) -> rule.Approvals:
    """Return each work item with a standing approval by a person who may approve.

    A person may approve where the approvers line names their display name or their account.
    """
    standing = approval.standing(settings.approved_state, settings.withdrawn_states)
    return {
        item: (found.by, found.at)
        for item, found in standing.items()
        if approval.allowed(found.by, settings.approvers, found.account)
    }


def commits_on(repository: str | None, branch: str) -> list[tuple[str, str | None, str | None]]:
    """Return each commit kept on a repository's branch, newest first."""
    found = records.current().code.commits(repository, branch)
    ordered = sorted(found, key=lambda c: (c.author_date or "", c.id), reverse=True)
    return [(c.id, c.author, c.author_date) for c in ordered]


def pull_requests(
    repository: str | None = None, settings: settings_module.Settings | None = None
) -> tuple[dict[int, rule.PullRequest], dict[int, list[str]]]:
    """Read the pull requests with their links and the commits they brought.

    Outcomes: with a repository given, that repository's pull requests and those kept with no
    repository; with none, every pull request. With settings that name a release branch, a
    promotion from the integration branch into it is left out, since it is no change, and a
    merge back from it ties its own merge commit alone, since each commit it carried came by a
    pull request of its own.
    """
    code = records.current().code
    prs: dict[int, rule.PullRequest] = {}
    for pull in code.pull_requests():
        if repository and pull.repository and not same(pull.repository, repository):
            continue
        prs[pull.id] = rule.PullRequest(
            pull.id, pull.status or "", pull.merge_commit, bool(pull.bypass_policy)
        )
    for pr_id, work_item_id in code.pull_request_work_items():
        if pr_id in prs:
            prs[pr_id].links.append(work_item_id)
    brought: dict[int, list[str]] = {}
    for pr_id, commit_id in code.pull_request_commits():
        brought.setdefault(pr_id, []).append(commit_id)
    if settings is not None:
        promotions, merge_backs = _crossings(settings)
        for promotion in promotions:
            prs.pop(promotion, None)
            brought.pop(promotion, None)
        for merge_back in merge_backs:
            brought.pop(merge_back, None)
    return prs, brought


def release_branches(
    settings: settings_module.Settings, repository: str | None = None
) -> list[str]:
    """Return the release branches of a repository that the facts have, by its scheme.

    Outcomes: the branches the facts have a commit or a pull request for that a release item
    fits, and each item with no star; the code section's repository where none is named.
    """
    named = repository or settings.repository or ""
    code = records.current().code
    known = sorted(
        {c.branch for c in code.commits(named) if c.branch}
        | {
            p.target_branch
            for p in code.pull_requests()
            if p.target_branch and (not p.repository or same(p.repository, named))
        }
    )
    return branching.of(settings, named).release_branches(known)


def _crossings(settings: settings_module.Settings) -> tuple[set[int], set[int]]:
    """Return the promotions into a release branch and the merge backs from one.

    Outcomes: a promotion is a pull request into a release branch from the integration branch
    or from another release branch; a merge back is one from a release branch into the
    integration branch; each pull request is judged by the branches of its own repository,
    and one kept with no repository by those of the settings' own.
    """
    promotions: set[int] = set()
    merge_backs: set[int] = set()
    default = settings_module.folded(settings.repository or "")
    pulls = records.current().code.pull_requests()
    for name, integration in settings.repositories():
        released = release_branches(settings, name)
        for pull in pulls if released else []:
            kept_in = settings_module.folded(pull.repository) if pull.repository else default
            if kept_in != settings_module.folded(name):
                continue
            target, source = pull.target_branch, pull.source_branch
            if target in released and (source == integration or source in released):
                promotions.add(pull.id)
            if target == integration and source in released:
                merge_backs.add(pull.id)
    return promotions, merge_backs


def promotion_merges(settings: settings_module.Settings) -> set[str]:
    """Return the merge commits of the completed promotions into the release branch."""
    promotions, _ = _crossings(settings)
    return {
        str(p.merge_commit)
        for p in records.current().code.pull_requests()
        if p.status == "completed" and p.id in promotions and p.merge_commit
    }


PROMOTION = "promotion"
BEFORE_CONTROL = "before control"
ACCEPTED = "accepted"
CLOSED = "closed"
PASSING = ("authorized", BEFORE_CONTROL, ACCEPTED, PROMOTION, CLOSED)


def controlled_from(line: Line) -> str | None:
    """Return the day from which the rule governs the branch, or None when none is recorded."""
    held = records.current().controls.get(*line)
    return held.controlled_from if held else None


def judge(
    commits: list[tuple[str, str | None, str | None]],
    items: rule.Items,
    titles: dict[int, str],
    approvals: rule.Approvals,
    prs: dict[int, rule.PullRequest],
    brought: dict[int, list[str]],
    control: str | None = None,
    accepted: set[str] | None = None,
    *,
    kinds: Sequence[str],
    promoted: set[str] | None = None,
    closed: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Return one row per commit given, in the order given, each with its status.

    Outcomes per commit: before control, when a control day is given and the commit was
    authored before it; accepted, for a flagged commit a person accepted; the rule's status
    otherwise; promotion, for the merge commit of a promotion into the release
    branch; closed, for a commit the newest closed release reaches whose status does not pass.
    """
    ties = rule.tie(prs, brought)
    result = []
    for commit_id, author, date in commits:
        before = bool(control and date and str(date)[:10] < control)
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


def closed_commits(line: Line) -> set[str]:
    """Return the ids of the commits the branch's newest closed release reaches, as kept."""
    return set(records.current().code.closed(*line))


def accepted_commits(line: Line) -> set[str]:
    """Return the ids of the commits on the branch under an acceptance in effect.

    Outcomes: a commit an approved or closed acceptance covers, unless it is withdrawn, as the
    records the command was given hold them.
    """
    return set(acceptances.in_effect(records.current().acceptances.on_branch(*line)))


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
    and closed commits, or with own, with no acceptance and no close; a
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
        commits = commits_on(named_repository, branch)
        if not commits:
            raise NoCommits(
                f"No commits of {named_repository} on {branch} in the store;"
                " run cm record load code"
            )
        items, titles, _ = facts()
        approvals = approved(db, settings)
        if not items:
            raise NoWorkItems("No work items in the store; run cm record load work-items")
        prs, brought = pull_requests(named_repository, settings)
        promoted = promotion_merges(settings)
        line = Line(str(named_repository), branch)
        control = controlled_from(line)
        accepted = accepted_commits(line)
        closed = set() if own else closed_commits(line)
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
        kinds=settings.change_types,
        promoted=promoted,
        closed=closed,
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
    day, accepted commits, and closed commits; the merge commit of a
    promotion reads promotion; no row where the store keeps no commit on the branch.
    """
    repository = settings.require_repository()
    integration = settings.integration_branch
    with store.connect(folder) as db:
        commits = commits_on(repository, branch)
        items, titles, _ = facts()
        approvals = approved(db, settings)
        prs, brought = pull_requests(repository, settings)
        promoted = promotion_merges(settings)
        line = Line(repository, integration)
        control = controlled_from(line)
        accepted = accepted_commits(line)
        closed = closed_commits(line)
    return judge(
        commits,
        items,
        titles,
        approvals,
        prs,
        brought,
        control,
        accepted,
        kinds=settings.change_types,
        promoted=promoted,
        closed=closed,
    )


def covering(line: Line) -> dict[str, str]:
    """Return the acceptance in effect for each commit it covers, by the commit's short id."""
    found = acceptances.in_effect(records.current().acceptances.on_branch(*line))
    return {commit[:8]: held for commit, held in found.items()}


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
    held = covering(line_of(named))
    return [
        {
            **r,
            "Own status": own.get(r["Commit"], r["Status"]),
            "Acceptance": held.get(r["Commit"], ""),
        }
        for r in rows
    ]


def flagged(rows: list[dict[str, Any]]) -> bool:
    """Return whether any row is other than authorized, before control, or accepted."""
    return any(r["Status"] not in PASSING for r in rows)
