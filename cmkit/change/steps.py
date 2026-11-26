"""The walk's steps for checking a branch and tracing its changes."""

from cmkit.change import listing, rule
from cmkit.record.walk import (
    DONE,
    ELSEWHERE,
    FINDINGS,
    KIT,
    Folder,
    State,
    Step,
    code,
    code_loaded,
    counted,
    page,
    run,
)


def branch(found: Folder) -> State:
    """Return the state of the branch check: the code load, then each commit's finding."""
    finished = found.loaded("code")
    if not finished:
        return run("cm record load code")
    try:
        rows = listing.rows(found.settings, found.path)
    except listing.NoCommits:
        return State(DONE, f"code load finished {finished}, 0 commits")
    except listing.NoWorkItems:
        return run("cm record load work-items")
    shown = f"code load finished {finished}, {len(rows)} commits"
    flagged = [r["Status"] for r in rows if r["Status"] not in listing.PASSING]
    return State(FINDINGS, shown, counted(flagged, "commits")) if flagged else State(DONE, shown)


def traced(found: Folder) -> State:
    """Return the state of tracing each completed pull request to its change."""
    items, _, _ = listing.facts(found.db)
    prs, _ = listing.pull_requests(found.db, settings=found.settings)
    completed = found.rows(
        "SELECT id FROM pull_request WHERE status = 'completed' AND target_branch = ?"
        " AND (repository IS NULL OR repository = ? COLLATE NOCASE)"
        " ORDER BY closed_at DESC, id DESC",
        (found.settings.integration_branch, found.settings.repository),
    )
    for (pr_id,) in completed:
        changes = rule.changes_of(prs[int(pr_id)], items, found.settings.change_types)
        if changes:
            return State(DONE, f"pull request {pr_id}, change {changes[0]}")
    return page()


STEPS: tuple[Step, ...] = (
    Step(
        "S5",
        "Change Control",
        KIT,
        code,
        branch,
        heading="Branch List",
        was="Check A Branch Before Integration Testing",
    ),
    Step(
        "S16",
        "Development",
        ELSEWHERE,
        code_loaded,
        traced,
        heading="Branch And Pull Request",
        was="Branch And Open A Pull Request That Traces",
    ),
)
