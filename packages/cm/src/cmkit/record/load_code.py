"""The code loader: the branch's commits and pull requests into the store."""

import re
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from typing import Any, Protocol

from cmkit import branching, output, signin
from cmkit import settings as settings_module
from cmkit.ado import CredentialRefused, MissingToken, ServerError, Unreachable, clients_of
from cmkit.database import closed_releases, records
from cmkit.database.code import Code, Commit, ManagedRepository, PullRequest, Vote
from cmkit.database.excerpt_marks import collection_of
from cmkit.errors import Failure
from cmkit.record import report

__all__ = ["CodeReader", "command", "load"]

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


def _closed(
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
    session = records.current()
    held = closed_releases.newest(session.closed_releases.on_branch(*line))
    if held is None or held.commit_id not in listed:
        session.code.replace_closed(*line, [])
        return
    reached = [str(c["commitId"]) for c in reader.history(project, repository_id, held.commit_id)]
    session.code.replace_closed(*line, reached)


def load(
    settings: settings_module.Settings,
    readers: Callable[[str], CodeReader],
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
        reader = readers(repository)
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
        reader = readers(repository)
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
    session = records.current()

    def code_of(repository: str) -> Code:
        """Return the code facts of the repository's collection, where its facts are kept."""
        return session.code_in(collection_of(settings.server_of(repository)[0]))

    ports = {collection_of(settings.server_of(r)[0]): code_of(r) for r, *_ in read}
    for repository, branch, _, commits, _ in read:
        code_of(repository).respell(repository)
        code_of(repository).claim(repository, branch, {str(c["commitId"]) for c in commits})
    before = _counted(ports.values())
    for each in read:
        _write(
            readers(each[0]),
            code_of(each[0]),
            settings.project_of(each[0]) or default,
            *each,
            evidence=settings.unit_test_evidence,
            completed_only=completed_only,
        )
    for released in releases:
        _write(
            readers(released[0]),
            code_of(released[0]),
            settings.project_of(released[0]) or default,
            *released,
            evidence=settings.unit_test_evidence,
            keep_known=True,
            completed_only=completed_only,
        )
    for repository, branch, _, _, _ in read:
        code_of(repository).put_repositories(
            [
                ManagedRepository(
                    repository, settings.project_of(repository) or default, branch, started
                )
            ]
        )
    after = _counted(ports.values())
    new = {kind: after[kind] - before[kind] for kind in TABLES}
    result = report.Report(
        loader=LOADER,
        started=started,
        finished=_now(),
        dry_run=dry_run,
        read={
            **_read_counts(read),
            **_release_counts(releases, unfitted),
        },
        new=new,
    )
    if dry_run:
        session.rollback()
        return result
    session.load_runs.record(LOADER, started, result.finished, {"read": result.read, "new": new})
    session.commit()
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


def _read_counts(
    read: list[tuple[str, str, str, list[dict[str, Any]], list[dict[str, Any]]]],
) -> dict[str, int]:
    """Return the counts read, each named for its repository when there is more than one."""
    counts: dict[str, int] = {}
    for repository, _, _, commits, pulls in read:
        suffix = f" in {repository}" if len(read) > 1 else ""
        counts[f"commit{suffix}"] = len(commits)
        counts[f"pull_request{suffix}"] = len(pulls)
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


def _pull_request(
    repository: str,
    p: dict[str, Any],
    options: dict[str, Any],
    last_push: str | None,
    done: tuple[Any, ...],
) -> PullRequest:
    """Return a pull request as the server gave it."""
    return PullRequest(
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
    )


def _counted(ports: Iterable[Code]) -> dict[str, int]:
    """Return each kind of code fact's rows, over the collections' facts."""
    found: dict[str, int] = {}
    for port in ports:
        for kind, count in port.counts().items():
            found[kind] = found.get(kind, 0) + count
    return found


def _write(
    reader: CodeReader,
    code: Code,
    project: str,
    repository: str,
    branch: str,
    repository_id: str,
    commits: list[dict[str, Any]],
    pulls: list[dict[str, Any]],
    evidence: str = "unit test",
    keep_known: bool = False,
    completed_only: bool = False,
) -> None:
    """Write one repository's commits and pull requests.

    Outcomes: with keep_known, a commit kept keeps its branch, as the release branch's commits
    that the integration branch shares do; with completed_only, a pull request that is not
    completed is written from the list, with no detail read, keeping the details a full load
    kept.
    """
    code.put_commits(
        [
            Commit(
                str(c["commitId"]),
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
        keep_known,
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
        code.put_pull_request(_pull_request(repository, p, options, last_push, done), brief)
        if brief:
            continue
        times = vote_times(reader.pull_request_threads(project, repository_id, pr))
        code.replace_links(
            pr,
            reader.pull_request_work_items(project, repository_id, pr),
            [
                Vote(
                    pr,
                    str(r.get("displayName")),
                    int(r.get("vote", 0)),
                    1 if r.get("isRequired") else 0,
                    times.get(str(r.get("id"))),
                    ";".join(g for g in r.get("votedFor", []) if g) or None,
                )
                for r in reader.pull_request_reviewers(project, repository_id, pr)
                if not r.get("isContainer")
            ],
        )
        code.add_pull_request_commits(pr, reader.pull_request_commits(project, repository_id, pr))
        merged = (p.get("lastMergeCommit") or {}).get("commitId")
        target = (p.get("lastMergeTargetCommit") or {}).get("commitId")
        if p.get("status") == "completed" and merged and target:
            code.add_pull_request_commits(
                pr, reader.commits_added(project, repository_id, target, merged)
            )
    listed = {str(c["commitId"]) for c in commits}
    _closed(reader, project, repository_id, branching.Line(repository, branch), listed)


def command(settings: settings_module.Settings, dry_run: bool, as_json: bool) -> tuple[int, str]:
    """Run the code load from the command."""
    try:
        settings.require_work_tracking()
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    try:
        result = load(
            settings,
            clients_of(
                settings.server_of,
                lambda variable: signin.token(settings.auth, variable),
                signin.bearer(settings.auth),
            ),
            dry_run,
        )
    except MissingToken as error:
        raise Failure(signin.missing(settings.auth, str(error))) from error
    except (CredentialRefused, Unreachable, ServerError) as error:
        raise Failure(str(error)) from error
    note = ""
    if not dry_run:
        note = output.keep(
            settings.output_folder, result.loader, result.started, report.as_json(result)
        )
    return 0, report.as_json(result) if as_json else output.with_note(report.text(result), note)
