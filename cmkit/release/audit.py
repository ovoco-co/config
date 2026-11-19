"""The audit of a release from its tag, its evidence, and its record."""

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmkit import output
from cmkit import settings as settings_module
from cmkit.change import listing, rule
from cmkit.pipeline import policies
from cmkit.record import store
from cmkit.release import contents, history
from cmkit.status import changes, csvfile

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
    "Status",
]
OFF_BRANCH = "off branch"
NOT_MERGED_BACK = "not merged back"


class UnknownRepository(Exception):
    """The tag is in a repository the settings file does not name."""


PASSING = (*listing.PASSING, OFF_BRANCH)


@dataclass
class Report:
    """An audit's rows with its counts and its result."""

    tag: str
    since: str | None
    as_of: str
    rows: list[dict[str, Any]] = field(default_factory=list)
    repository: str = ""
    iteration: str | None = None
    plan: list[str] = field(default_factory=list)
    area: str | None = None

    @property
    def scope(self) -> str:
        """Return what the plan was read from, or blank where no iteration was given.

        Outcomes: the iteration and the area of the tag's repository; the whole iteration, for
        a repository whose table has no area line.
        """
        if not self.iteration:
            return ""
        if self.area:
            return f"iteration {self.iteration}; planned, not delivered for area {self.area} alone"
        return f"the whole iteration {self.iteration}; {self.repository} has no area line"

    @property
    def commits(self) -> int:
        """Return the count of commits the release adds."""
        return len(self.rows)

    @property
    def off_branch(self) -> int:
        """Return the count of added commits off the integration branch of the tag's repository."""
        return sum(1 for r in self.rows if r["Status"] == OFF_BRANCH)

    @property
    def flagged(self) -> int:
        """Count the added commits that are bypassed, unapproved, unlinked, or unauthorized."""
        return sum(1 for r in self.rows if r["Status"] not in PASSING)

    @property
    def result(self) -> str:
        """Return pass when no added commit is flagged, else fail."""
        return "fail" if self.flagged else "pass"

    @property
    def exit(self) -> int:
        """Return the exit code: 1 for fail or for a finding of the plan, else 0."""
        return 1 if self.flagged or self.plan else 0


def rows(
    settings: settings_module.Settings,
    folder: Path,
    tag: str,
    since: str | None,
    iteration: str | None = None,
) -> Report:
    """Return one row per commit the release adds, newest first, off branch commits last.

    With an iteration, the report's plan names each planned change no release up to the tag
    delivers, and each change the tag delivers that the iteration did not plan. A planned
    change no release delivers is named where it is of the area of the tag's repository, where
    its table names one.

    Outcomes: the Change rule's status for a commit on the integration branch of the tag's
    repository, the code section's for a tag stored with no repository, with that branch's
    control and acceptances and that repository's approvers; off branch for a commit not on
    that branch; UnknownRepository for a repository the settings file does not name; NoCommits
    for a branch with no commit stored.
    """
    settings.require_repository()
    with store.connect(folder) as db:
        as_of = history.as_of(db, contents.LOADS)
        earlier, added = contents.span(db, tag, since)
        (stored,) = db.execute("SELECT repository FROM tag WHERE name = ?", (tag,)).fetchone()
        repository = stored or settings.require_repository()
        branch = settings.branch_of(repository)
        if branch is None:
            raise UnknownRepository(
                f"The tag {tag} is in {repository}, which the settings file does not name;"
                " name it under code.repositories, or under repositories in the split layout"
            )
        settings = settings.as_code(repository)
        on_branch = db.execute(
            'SELECT id, author, author_date FROM "commit"'
            " WHERE branch = ? AND repository = ? COLLATE NOCASE ORDER BY author_date DESC, id",
            (branch, repository),
        ).fetchall()
        if not on_branch:
            raise listing.NoCommits(
                f"No commits of {repository} on {branch} in the store; run cm record load code"
            )
        known = [row for row in on_branch if row[0] in added]
        hotfixes: set[int] = set()
        merged: set[int] = set()
        released = listing.release_branches(db, settings, repository)
        if released:
            known += [
                (commit, author, at)
                for commit, author, at, on in db.execute(
                    'SELECT id, author, author_date, branch FROM "commit"'
                    " WHERE repository = ? COLLATE NOCASE",
                    (repository,),
                )
                if on in released and commit in added
            ]
            known.sort(key=lambda row: (str(row[2] or ""), str(row[0])), reverse=True)
            hotfixes, merged = _hotfixes(db, released, branch)
        items, titles, _ = listing.facts(db)
        approvals = listing.approved(db, settings)
        prs, brought = listing.pull_requests(db, repository, settings)
        promoted = listing.promotion_merges(db, settings)
        line = listing.Line(repository, branch)
        control = listing.controlled_from(db, line)
        accepted = listing.accepted_commits(db, line)
        converted = listing.converted_commits(db, line)
        reached_reads = listing.converted_reads(db, line)
        area = settings.area_of(repository) or None
        plan = (
            against(db, tag, items, iteration, settings.change_types, settings, area)
            if iteration
            else []
        )
    judged = listing.judge(
        known,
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
        converted_reads=reached_reads,
    )
    if released:
        merged_changes = {
            change
            for pr_id in merged
            if pr_id in prs
            for change in rule.changes_of(prs[pr_id], items, settings.change_types)
        }
        for row in judged:
            if row["Pull request"] in hotfixes and row["Change"] not in merged_changes:
                row["Status"] = NOT_MERGED_BACK
    report = Report(
        tag,
        earlier,
        as_of,
        [{c: r[c] for c in COLUMNS} for r in judged],
        repository,
        iteration,
        plan,
        area if iteration else None,
    )
    for commit_id in sorted(added - {row[0] for row in known}):
        blank: dict[str, Any] = dict.fromkeys(COLUMNS, "")
        report.rows.append(dict(blank, Commit=commit_id[:8], Status=OFF_BRANCH))
    return report


def _hotfixes(db: Any, released: list[str], integration: str) -> tuple[set[int], set[int]]:
    """Return the hotfixes and the pull requests that could merge one back.

    Outcomes: the completed pull requests into a release branch from a branch that is neither
    the integration branch nor a release branch, and the completed pull requests into the
    integration branch.
    """
    hotfixes: set[int] = set()
    merged: set[int] = set()
    for pr, target, source in db.execute(
        "SELECT id, target_branch, source_branch FROM pull_request WHERE status = 'completed'"
    ):
        if target in released and source != integration and source not in released:
            hotfixes.add(int(pr))
        if target == integration:
            merged.add(int(pr))
    return hotfixes, merged


def against(
    db: Any,
    tag: str,
    items: rule.Items,
    iteration: str,
    kinds: Sequence[str],
    settings: settings_module.Settings | None = None,
    area: str | None = None,
) -> list[str]:
    """Return the findings of a release against the changes planned for the iteration.

    Outcomes: a planned change no release up to the tag delivers reads planned, not delivered;
    a change the tag delivers, being the earliest release to hold it, that the iteration did
    not plan reads delivered, not planned; a change an earlier release delivered reads neither;
    with an area, a planned change whose area path is neither the area nor a path under it
    does not read planned, not delivered, and still counts as planned where the tag delivers it.
    """
    reach, _ = history.read(db)
    prs, brought = listing.pull_requests(db, settings=settings)
    commits: dict[int, set[str]] = {}
    for commit_id, tied in rule.tie(prs, brought).items():
        for pr in (prs[i] for i in tied if prs[i].status == "completed"):
            for change in rule.changes_of(pr, items, kinds):
                commits.setdefault(change, set()).add(commit_id)
    paths = changes.iterations(db)
    changes.known(paths, iteration)
    planned = changes.planned_changes(items, paths, iteration, kinds)
    own = planned
    if area:
        areas = changes.areas(db)
        own = [c for c in planned if changes.under(areas.get(c), area)]
    late = [c for c in own if not commits.get(c, set()) & reach[tag]]
    unplanned = sorted(
        c
        for c, held in commits.items()
        if c not in planned and history.delivering(held, reach) == tag
    )
    return [f"planned, not delivered: {c}" for c in late] + [
        f"delivered, not planned: {c}" for c in unplanned
    ]


def safe(tag: str) -> str:
    """Return the tag as it appears in a file name."""
    return "".join(c if c.isalnum() or c in "._-" else "-" for c in tag)


def record(settings: settings_module.Settings, folder: Path, report: Report, ran_at: str) -> Path:
    """Write the evidence file and the release audit row, and return the file's path."""
    evidence_folder = output.folder(settings.output_folder) / "evidence"
    evidence_folder.mkdir(exist_ok=True)
    with store.connect(folder) as db:
        cursor = db.execute(
            "INSERT INTO release_audit (tag, since_tag, ran_at, commits, flagged, off_branch,"
            " result, evidence, repository) VALUES (?,?,?,?,?,?,?,?,?)",
            (
                report.tag,
                report.since,
                ran_at,
                report.commits,
                report.flagged,
                report.off_branch,
                report.result,
                "",
                report.repository,
            ),
        )
        run = cursor.lastrowid
        stepped = policies.gate_reading(db, report.repository or settings.repository or "")
        name = f"release-audit-{safe(report.tag)}-{csvfile.stamp(ran_at)}-{run}.json"
        path = evidence_folder / name
        path.write_text(
            json.dumps(
                {
                    "workspace": settings.name,
                    "network": settings.network,
                    "project": settings.project,
                    "tag": report.tag,
                    "repository": report.repository,
                    "since": report.since,
                    "as_of": report.as_of,
                    "ran_at": ran_at,
                    "rows": report.rows,
                    "commits": report.commits,
                    "flagged": report.flagged,
                    "off_branch": report.off_branch,
                    "result": report.result,
                    "exit": report.exit,
                    "iteration": report.iteration,
                    "area": report.area,
                    "plan": report.plan,
                    "gate_step": dict(zip(("reading", "detail", "read_at"), stepped, strict=True))
                    if stepped
                    else None,
                },
                indent=2,
            )
        )
        db.execute(
            "UPDATE release_audit SET evidence = ? WHERE id = ?",
            (output.shown(path, folder), run),
        )
    return path
