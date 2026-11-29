"""The code loader: the branch's commits and pull requests into the store."""

import json
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from kitcore import credentials

from cmkit import branching, output
from cmkit import settings as settings_module
from cmkit import workspace as workspace_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.errors import Failure
from cmkit.record import report
from cmkit.store import store

__all__ = ["Client", "CodeReader", "command", "load"]

LOADER = "code"
TABLES = [
    "commit",
    "pull_request",
    "pull_request_work_item",
    "pull_request_vote",
    "pull_request_commit",
]


class CodeReader(Protocol):
    """What the code loader needs from the server."""

    def repository(self, project: str, name: str) -> tuple[str, str]:
        """Return the repository id and the project id."""
        ...

    def history(self, project: str, repository_id: str, commit: str) -> list[dict[str, Any]]:
        """Return the commits one commit reaches, itself first."""
        ...

    def branch_names(self, project: str, repository_id: str) -> list[str]:
        """Return the name of each branch of the repository."""
        ...

    def commits(self, project: str, repository_id: str, branch: str) -> list[dict[str, Any]]:
        """Return every commit on the branch."""
        ...

    def pull_requests(self, project: str, repository_id: str, target: str) -> list[dict[str, Any]]:
        """Return every pull request into the branch."""
        ...

    def pull_request(self, project: str, repository_id: str, pr: int) -> dict[str, Any]:
        """Return one pull request with its closer."""
        ...

    def pull_request_work_items(self, project: str, repository_id: str, pr: int) -> list[int]:
        """Return the linked work item ids."""
        ...

    def pull_request_reviewers(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        """Return the reviewers with votes."""
        ...

    def pull_request_commits(self, project: str, repository_id: str, pr: int) -> list[str]:
        """Return the commits the pull request brought."""
        ...

    def pull_request_threads(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        """Return each comment thread's kind, first author, and time."""
        ...

    def pull_request_iterations(self, project: str, repository_id: str, pr: int) -> list[str]:
        """Return when each push to the source branch was made."""
        ...

    def commits_added(self, project: str, repository_id: str, before: str, after: str) -> list[str]:
        """Return the commits one commit reaches that an earlier one does not."""
        ...


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _name(value: Any) -> str | None:
    if isinstance(value, dict):
        name = value.get("displayName") or value.get("name")
        return str(name) if name is not None else None
    return str(value) if value is not None else None


def _branch(ref: Any) -> str:
    return str(ref or "").removeprefix("refs/heads/")


def _instant(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def vote_times(threads: list[dict[str, Any]]) -> dict[str, str]:
    """Return each voter's id with the time of their latest vote thread.

    Outcomes: a voter with several vote threads has the latest one's time; a reviewer no vote
    thread names is absent; a thread of another kind, or with no author or time, is skipped.
    """
    times: dict[str, str] = {}
    for thread in threads:
        voter, at = thread.get("author"), thread.get("at")
        if thread.get("kind") != "VoteUpdate" or not voter or not at:
            continue
        if voter not in times or _instant(at) > _instant(times[voter]):
            times[voter] = at
    return times


LISTED_DESCRIPTION = 400
"""The length the server cuts a pull request's description to in its list of pull requests."""
TEMPLATE_VALUE = re.compile(r"<[^<>\s]+>")
TASK_ITEM = re.compile(r"^\s*[-*]\s*\[( |x|X)\]\s*(.*)$", re.MULTILINE)


def definition_of_done(
    description: str | None, pattern: str
) -> tuple[int | None, int | None, int | None]:
    """Return the checked and open task items of a description, and whether one names the test.

    Outcomes: a description with no task item gives three empties; otherwise the counts of
    checked and open items, and 1 where a checked item contains the pattern, ignoring capitals,
    and has no template value left in angle brackets, or 0 where none does.
    """
    items = TASK_ITEM.findall(description or "")
    if not items:
        return None, None, None
    checked = [text for mark, text in items if mark in "xX"]
    named = any(
        pattern.casefold() in text.casefold() and not TEMPLATE_VALUE.search(text)
        for text in checked
    )
    return len(checked), len(items) - len(checked), 1 if named else 0


def _counts(db: Any) -> dict[str, int]:
    return {t: db.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in TABLES}


def _converted(
    db: Any,
    reader: CodeReader,
    project: str,
    repository_id: str,
    line: branching.Line,
    listed: set[str],
) -> int | None:
    """Keep the history of the branch's control commit as its converted commits.

    Outcomes: the count kept; 0, with no history read, where the control commit is not among
    the commits the server listed on the branch; None where no control commit stands, one
    withdrawn included, and none is kept.
    """
    try:
        held = db.execute(
            f"SELECT commit_id FROM control_commit WHERE {branching.ON_LINE}"
            " AND withdrawn_at IS NULL",
            line,
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    db.execute(f"DELETE FROM converted_commit WHERE {branching.ON_LINE}", line)
    if held is None:
        return None
    if held[0] not in listed:
        return 0
    reached = [str(c["commitId"]) for c in reader.history(project, repository_id, held[0])]
    db.executemany(
        "INSERT OR IGNORE INTO converted_commit (repository, branch, commit_id) VALUES (?,?,?)",
        [(*line, c) for c in reached],
    )
    return len(reached)


def _closed(
    db: Any,
    reader: CodeReader,
    project: str,
    repository_id: str,
    line: branching.Line,
    listed: set[str],
) -> None:
    """Keep the history of the branch's newest closed release's commit as its closed commits.

    Outcomes: none kept with no close not withdrawn, or where its commit is not among the
    commits the server listed on the branch, which the gate then stops on.
    """
    try:
        held = db.execute(
            f"SELECT commit_id FROM closed_release WHERE {branching.ON_LINE}"
            " AND withdrawn_at IS NULL ORDER BY recorded_at DESC, tag DESC LIMIT 1",
            line,
        ).fetchone()
    except sqlite3.OperationalError:
        return
    db.execute(f"DELETE FROM closed_commit WHERE {branching.ON_LINE}", line)
    if held is None or held[0] not in listed:
        return
    reached = [str(c["commitId"]) for c in reader.history(project, repository_id, held[0])]
    db.executemany(
        "INSERT OR IGNORE INTO closed_commit (repository, branch, commit_id) VALUES (?,?,?)",
        [(*line, c) for c in reached],
    )


def load(
    settings: settings_module.Settings,
    reader: CodeReader,
    folder: Path,
    dry_run: bool,
    completed_only: bool = False,
    protected: bool = False,
) -> report.Report:
    """Read each repository's commits and the pull requests into its integration branch.

    Outcomes: each commit and pull request is written with its repository, a commit once for
    each repository it is on; a commit table keyed by id alone is made again with the
    repository in its key, its rows kept; the load writes the settings file's spelling on rows
    whose name differs in the capitals of the letters A to Z alone; a commit the server lists
    on a branch, stored there under another repository's name, is written under the repository
    the settings file names for that branch; with more than one repository the counts read are
    named for each; each pull request keeps its last push and its definition of done, and each
    vote its time and the groups it counted for, a group's own reviewer row left out; a
    release branch named outright that the server answers 404 for is counted as fitting no
    branch, and the load goes on; with completed_only, an active or abandoned pull request is
    written from the list with no detail read; with protected, each protected branch that is
    no release branch is read as a release branch is, and one the server lacks is passed over;
    a fault on a read leaves the store as it was.
    """
    _, default = settings.require_work_tracking()
    settings.require_repository()
    started = _now()
    read = []
    for repository, branch in settings.repositories():
        project = settings.project_of(repository) or default
        repository_id, _ = reader.repository(project, repository)
        commits = reader.commits(project, repository_id, branch)
        pulls = reader.pull_requests(project, repository_id, branch)
        read.append((repository, branch, repository_id, commits, pulls))
    releases = []
    unfitted: list[tuple[str, str]] = []
    for repository, repository_id in [(r, i) for r, _, i, _, _ in read]:
        fitting_none: list[str] = []
        project = settings.project_of(repository) or default
        scheme = branching.of(settings, repository)
        named = _release_branches(scheme, reader, project, repository_id, fitting_none)
        alone = _protected_alone(scheme, reader, project, repository_id) if protected else []
        for release_branch in [*named, *alone]:
            try:
                on_release = reader.commits(project, repository_id, release_branch)
            except ServerError as error:
                if " 404 " not in str(error):
                    raise
                if release_branch in named:
                    fitting_none.append(release_branch)
                continue
            releases.append(
                (
                    repository,
                    release_branch,
                    repository_id,
                    on_release,
                    reader.pull_requests(project, repository_id, release_branch),
                )
            )
        unfitted += [(repository, item) for item in fitting_none]
    with store.connect(folder) as db:
        store.require_later_keys(db)
        db.execute("BEGIN IMMEDIATE")
        store.rekey(db, "commit", keep=True)
        for repository, branch, _, commits, _ in read:
            for table in ("commit", "pull_request"):
                store.respell(db, table, repository)
            _claim(db, repository, branch, [str(c["commitId"]) for c in commits])
        before = _counts(db)
        reached_each = [
            _write(
                db,
                reader,
                settings.project_of(each[0]) or default,
                *each,
                evidence=settings.unit_test_evidence,
                completed_only=completed_only,
            )
            for each in read
        ]
        for released in releases:
            _write(
                db,
                reader,
                settings.project_of(released[0]) or default,
                *released,
                evidence=settings.unit_test_evidence,
                keep_known=True,
                completed_only=completed_only,
            )
        db.executemany(
            "INSERT OR REPLACE INTO managed_repository"
            " (name, project, integration_branch, loaded_at) VALUES (?,?,?,?)",
            [
                (repository, settings.project_of(repository) or default, branch, started)
                for repository, branch, _, _, _ in read
            ],
        )
        after = _counts(db)
        new = {t: after[t] - before[t] for t in TABLES}
        result = report.Report(
            loader=LOADER,
            started=started,
            finished=_now(),
            dry_run=dry_run,
            read={
                **_read_counts(read, reached_each),
                **_release_counts(releases, unfitted),
            },
            new=new,
        )
        if dry_run:
            db.rollback()
            return result
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run) VALUES (?,?,?,?,0)",
            (LOADER, started, result.finished, json.dumps({"read": result.read, "new": new})),
        )
        db.commit()
    return result


def _release_branches(
    scheme: branching.Scheme,
    reader: CodeReader,
    project: str,
    repository_id: str,
    unfitted: list[str],
) -> list[str]:
    """Return the release branches the scheme names, each once, in its items' order.

    Outcomes: where no item ends in a star, the items themselves, the integration branch
    aside, and the server's branch list is not read; else each branch of the server an item
    fits, with each item that fits none added to the unfitted list.
    """
    if not any(item.endswith("*") for item in scheme.release):
        return scheme.release_branches(())
    listed = reader.branch_names(project, repository_id)
    unfitted += scheme.unfitted(listed)
    return scheme.release_branches(listed)


def _protected_alone(
    scheme: branching.Scheme, reader: CodeReader, project: str, repository_id: str
) -> list[str]:
    """Return the protected branches the scheme names that are no release branches.

    Outcomes: none, with no server read, where each protected item is a release item; the
    items themselves where none ends in a star; else each branch of the server an item fits.
    """
    items = [item for item in scheme.protected if item not in scheme.release]
    if not items:
        return []
    if not any(item.endswith("*") for item in items):
        return scheme.protected_alone(())
    return scheme.protected_alone(reader.branch_names(project, repository_id))


def _claim(db: Any, repository: str, branch: str, ids: list[str]) -> None:
    """Write the repository's name on each commit the server listed on its branch.

    Outcomes: a listed commit stored on the branch under another repository's name keeps
    one row, under this repository's name; a commit the server did not list keeps the
    repository it has.
    """
    listed = set(ids)
    held = db.execute(
        'SELECT repository, id FROM "commit" WHERE branch = ? AND repository <> ?',
        (branch, repository),
    ).fetchall()
    for was, commit in [(str(r[0]), str(r[1])) for r in held if r[1] in listed]:
        db.execute(
            'UPDATE OR IGNORE "commit" SET repository = ? WHERE repository = ? AND id = ?',
            (repository, was, commit),
        )
        db.execute('DELETE FROM "commit" WHERE repository = ? AND id = ?', (was, commit))


def _read_counts(
    read: list[tuple[str, str, str, list[dict[str, Any]], list[dict[str, Any]]]],
    reached_each: list[int | None],
) -> dict[str, int]:
    """Return the counts read, each named for its repository when there is more than one."""
    counts: dict[str, int] = {}
    for (repository, _, _, commits, pulls), reached in zip(read, reached_each, strict=True):
        suffix = f" in {repository}" if len(read) > 1 else ""
        counts[f"commit{suffix}"] = len(commits)
        counts[f"pull_request{suffix}"] = len(pulls)
        if reached is not None:
            counts[f"converted_commit{suffix}"] = reached
    return counts


def _release_counts(
    releases: list[tuple[str, str, str, list[dict[str, Any]], list[dict[str, Any]]]],
    unfitted: list[tuple[str, str]],
) -> dict[str, int]:
    """Return the counts read on each release branch, and 0 for each item that fits no branch.

    Outcomes: a count named for its branch, or for its item; one named for its repository too
    where two repositories have a branch, or an item, of that name.
    """
    branches = [branch for _, branch, _, _, _ in releases]
    items = [item for _, item in unfitted]
    counts: dict[str, int] = {}
    for repository, branch, _, commits, pulls in releases:
        suffix = f" in {repository}" if branches.count(branch) > 1 else ""
        counts[f"commit on {branch}{suffix}"] = len(commits)
        counts[f"pull_request on {branch}{suffix}"] = len(pulls)
    for repository, item in unfitted:
        suffix = f" in {repository}" if items.count(item) > 1 else ""
        counts[f"release branch fitting {item}{suffix}"] = 0
    return counts


def _write_listed(
    db: Any, repository: str, p: dict[str, Any], options: dict[str, Any], done: tuple[Any, ...]
) -> None:
    """Write a pull request from the server's list, keeping the details a full load stored.

    Outcomes: a pull request the store lacks is written with what the list gives; one it has
    takes the list's status, title, and merge values, and keeps its closer, last push,
    definition of done, links, and votes.
    """
    db.execute(
        "INSERT INTO pull_request (id, repository, status, title, source_branch, target_branch,"
        " created_by, created_at, closed_by, closed_at, merge_commit, source_commit,"
        " bypass_policy, merge_strategy, last_push_at, dod_checked, dod_open, dod_unit_test)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
        " ON CONFLICT(id) DO UPDATE SET repository=excluded.repository,"
        " status=excluded.status, title=excluded.title,"
        " merge_commit=excluded.merge_commit, source_commit=excluded.source_commit,"
        " bypass_policy=excluded.bypass_policy, merge_strategy=excluded.merge_strategy",
        (
            int(p["pullRequestId"]),
            repository,
            p.get("status"),
            p.get("title"),
            _branch(p.get("sourceRefName")),
            _branch(p.get("targetRefName")),
            _name(p.get("createdBy")),
            p.get("creationDate"),
            _name(p.get("closedBy")),
            p.get("closedDate"),
            (p.get("lastMergeCommit") or {}).get("commitId"),
            (p.get("lastMergeSourceCommit") or {}).get("commitId"),
            1 if options.get("bypassPolicy") else 0,
            options.get("mergeStrategy"),
            None,
            *done,
        ),
    )


def _write(
    db: Any,
    reader: CodeReader,
    project: str,
    repository: str,
    branch: str,
    repository_id: str,
    commits: list[dict[str, Any]],
    pulls: list[dict[str, Any]],
    evidence: str = "unit test",
    keep_known: bool = False,
    completed_only: bool = False,
) -> int | None:
    """Write one repository's commits and pull requests, and keep its converted commits.

    Outcomes: the count of converted commits kept, or None where the branch has no control
    commit; with keep_known, a commit the store has keeps its branch, as the release branch's
    commits that the integration branch shares do; with completed_only, a pull request that is
    not completed is written from the list, with no detail read.
    """
    conflict = "DO NOTHING" if keep_known else "DO UPDATE SET branch = excluded.branch"
    db.executemany(
        f'INSERT INTO "commit" VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(repository, id) {conflict}',
        [
            (
                c["commitId"],
                repository,
                branch,
                _name(c.get("author")),
                (c.get("author") or {}).get("date"),
                _name(c.get("committer")),
                (c.get("committer") or {}).get("date"),
                ",".join(c.get("parents") or []),
                c.get("comment"),
            )
            for c in commits
        ],
    )
    for p in pulls:
        brief = completed_only and p.get("status") != "completed"
        cut = len(p.get("description") or "") >= LISTED_DESCRIPTION
        if brief:
            cut = False
        elif cut or (p.get("status") != "active" and not p.get("closedBy")):
            single = reader.pull_request(project, repository_id, int(p["pullRequestId"]))
            p = dict(
                p,
                closedBy=p.get("closedBy") or single.get("closedBy"),
                closedDate=p.get("closedDate") or single.get("closedDate"),
                description=single.get("description") if cut else p.get("description"),
            )
        options = p.get("completionOptions") or {}
        pr = int(p["pullRequestId"])
        pushes = [] if brief else reader.pull_request_iterations(project, repository_id, pr)
        last_push = max(pushes, key=_instant) if pushes else None
        done = definition_of_done(p.get("description"), evidence)
        if brief:
            _write_listed(db, repository, p, options, done)
            continue
        db.execute(
            "INSERT INTO pull_request (id, repository, status, title, source_branch, target_branch,"
            " created_by, created_at, closed_by, closed_at, merge_commit, source_commit,"
            " bypass_policy, merge_strategy, last_push_at, dod_checked, dod_open, dod_unit_test)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
            " ON CONFLICT(id) DO UPDATE SET repository=excluded.repository,"
            " status=excluded.status, title=excluded.title,"
            " closed_by=excluded.closed_by, closed_at=excluded.closed_at,"
            " merge_commit=excluded.merge_commit, source_commit=excluded.source_commit,"
            " bypass_policy=excluded.bypass_policy, merge_strategy=excluded.merge_strategy,"
            " last_push_at=excluded.last_push_at, dod_checked=excluded.dod_checked,"
            " dod_open=excluded.dod_open, dod_unit_test=excluded.dod_unit_test",
            (
                int(p["pullRequestId"]),
                repository,
                p.get("status"),
                p.get("title"),
                _branch(p.get("sourceRefName")),
                _branch(p.get("targetRefName")),
                _name(p.get("createdBy")),
                p.get("creationDate"),
                _name(p.get("closedBy")),
                p.get("closedDate"),
                (p.get("lastMergeCommit") or {}).get("commitId"),
                (p.get("lastMergeSourceCommit") or {}).get("commitId"),
                1 if options.get("bypassPolicy") else 0,
                options.get("mergeStrategy"),
                last_push,
                *done,
            ),
        )
        db.execute("DELETE FROM pull_request_work_item WHERE pull_request_id = ?", (pr,))
        db.execute("DELETE FROM pull_request_vote WHERE pull_request_id = ?", (pr,))
        db.executemany(
            "INSERT OR IGNORE INTO pull_request_work_item VALUES (?,?)",
            [(pr, wi) for wi in reader.pull_request_work_items(project, repository_id, pr)],
        )
        times = vote_times(reader.pull_request_threads(project, repository_id, pr))
        db.executemany(
            "INSERT OR IGNORE INTO pull_request_vote"
            " (pull_request_id, reviewer, vote, required, voted_at, voted_for)"
            " VALUES (?,?,?,?,?,?)",
            [
                (
                    pr,
                    r.get("displayName"),
                    int(r.get("vote", 0)),
                    1 if r.get("isRequired") else 0,
                    times.get(str(r.get("id"))),
                    ";".join(g for g in r.get("votedFor", []) if g) or None,
                )
                for r in reader.pull_request_reviewers(project, repository_id, pr)
                if not r.get("isContainer")
            ],
        )
        db.executemany(
            "INSERT OR IGNORE INTO pull_request_commit VALUES (?,?)",
            [(pr, c) for c in reader.pull_request_commits(project, repository_id, pr)],
        )
        merged = (p.get("lastMergeCommit") or {}).get("commitId")
        target = (p.get("lastMergeTargetCommit") or {}).get("commitId")
        if p.get("status") == "completed" and merged and target:
            db.executemany(
                "INSERT OR IGNORE INTO pull_request_commit VALUES (?,?)",
                [(pr, c) for c in reader.commits_added(project, repository_id, target, merged)],
            )
    listed = {str(c["commitId"]) for c in commits}
    line = branching.Line(repository, branch)
    _closed(db, reader, project, repository_id, line, listed)
    return _converted(db, reader, project, repository_id, line, listed)


def command(settings: settings_module.Settings, dry_run: bool, as_json: bool) -> tuple[int, str]:
    """Run the code load from the command."""
    try:
        collection, _ = settings.require_work_tracking()
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = credentials.secret(settings.token_variable)
    if not token:
        raise Failure(credentials.missing(settings.token_variable))
    client = Client(collection, token)
    try:
        if workspace_module.store(settings.folder).is_file():
            store.create(settings.folder)
        result = load(settings, client, settings.folder, dry_run)
    except (
        CredentialRefused,
        Unreachable,
        ServerError,
        store.NoStore,
        store.NotAStore,
        store.StoreBusy,
    ) as error:
        raise Failure(str(error)) from error
    note = ""
    if not dry_run:
        note = output.keep(
            settings.output_folder, result.loader, result.started, report.as_json(result)
        )
    return 0, report.as_json(result) if as_json else output.with_note(report.text(result), note)
