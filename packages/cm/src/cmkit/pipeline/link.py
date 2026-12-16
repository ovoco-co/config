"""The link step: link a pull request to the change its branch names."""

import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any, Protocol

from cmkit import branching, signin
from cmkit import settings as settings_module
from cmkit.ado import Client, CredentialRefused, ServerError, Unreachable
from cmkit.change import rule
from cmkit.errors import Failure
from cmkit.pipeline import comments

__all__ = ["Client", "Linker", "Result", "command", "run"]

FIELDS = ["System.WorkItemType", "System.State", "System.Parent"]


class Linker(Protocol):
    """What the link step needs from the server."""

    def repository(self, project: str, name: str) -> tuple[str, str]:
        """Return the repository id and the project id."""
        ...

    def pull_request(self, project: str, repository_id: str, pr: int) -> dict[str, Any]:
        """Return one pull request."""
        ...

    def work_items(self, ids: list[int], fields: list[str]) -> list[dict[str, Any]]:
        """Return the items with the fields."""
        ...

    def work_item_relations(self, work_item_id: int) -> dict[str, Any]:
        """Return the work item with its relations."""
        ...

    def pull_request_work_items(self, project: str, repository_id: str, pr: int) -> list[int]:
        """Return the ids of the work items linked to the pull request."""
        ...

    def add_relation(self, work_item_id: int, rel: str, url: str, name: str) -> None:
        """Add a relation to the work item."""
        ...


@dataclass
class Result:
    """What the link step did."""

    pull_request: int
    branch: str
    outcome: str
    work_item: int | None = None
    kind: str = ""
    change: int | None = None


def _items(linker: Linker, start: int) -> rule.Items:
    """Read the item and its parents, as far as the walk goes, from the server."""
    items: rule.Items = {}
    current: int | None = start
    for _ in range(rule.WALK_LIMIT):
        if current is None or current in items:
            break
        found = linker.work_items([current], FIELDS)
        if not found:
            break
        fields = found[0].get("fields", {})
        parent = fields.get("System.Parent")
        items[current] = (
            str(fields.get("System.WorkItemType", "")),
            int(parent) if parent is not None else None,
            str(fields.get("System.State", "")),
        )
        current = items[current][1]
    return items


def _by_hand(
    linker: Linker, project: str, repository_id: str, pr: int, kinds: Sequence[str]
) -> Result | None:
    """Return the result for a pull request a person linked to work under a change."""
    for linked in linker.pull_request_work_items(project, repository_id, pr):
        items = _items(linker, linked)
        change = rule.walk(linked, items, kinds)
        if change is not None:
            return Result(pr, "", "linked by hand", linked, items[linked][0], change)
    return None


def run(settings: settings_module.Settings, linker: Linker, pr: int, dry_run: bool) -> Result:
    """Link the pull request to the change its branch names, or pass one linked by hand.

    The branch names a work item where its name is the item's number, or where the scheme's
    pattern finds the number in the name.
    """
    _, project = settings.require_work_tracking()
    repository_id, project_id = linker.repository(project, settings.require_repository())
    branch = str(
        linker.pull_request(project, repository_id, pr).get("sourceRefName", "")
    ).removeprefix("refs/heads/")
    by_hand = _by_hand(linker, project, repository_id, pr, settings.change_types)
    named = branching.of(settings, settings.require_repository()).work_item_of(branch)
    if by_hand is not None and by_hand.work_item != named:
        by_hand.branch = branch
        return by_hand
    if named is None:
        return Result(pr, branch, "no work item named")
    work_item = named
    items = _items(linker, work_item)
    if work_item not in items:
        return Result(pr, branch, "no work item named", work_item)
    kind = items[work_item][0]
    change = rule.walk(work_item, items, settings.change_types)
    if change != work_item:
        if by_hand is not None:
            by_hand.branch = branch
            return by_hand
        return Result(pr, branch, "not a change", work_item, kind, change)
    url = f"vstfs:///Git/PullRequestId/{project_id}%2F{repository_id}%2F{pr}"
    relations = linker.work_item_relations(work_item).get("relations", [])
    if any(str(r.get("url", "")).lower() == url.lower() for r in relations):
        return Result(pr, branch, "already linked", work_item, kind, change)
    if dry_run:
        return Result(pr, branch, "would link", work_item, kind, change)
    linker.add_relation(work_item, "ArtifactLink", url, "Pull Request")
    return Result(pr, branch, "linked", work_item, kind, change)


FIXES = {
    "no work item named": (
        "Name the branch by its Feature's id, or link the pull request to its change by hand."
    ),
    "not a change": "Link the pull request by hand to its change, the Feature the product owner"
    " approves.",
}


def findings(result: Result) -> list[comments.Finding]:
    """Return the link step's finding for the pull request, or none where it is linked."""
    fix = FIXES.get(result.outcome)
    if fix is None:
        return []
    return [comments.Finding("link", "", result.outcome, 0, text(result), fix)]


def comment_client(
    collection: str, token: str, environment: Mapping[str, str], bearer: bool = False
) -> Client:
    """Return the client that posts comments: the build's identity in a build, else the token's."""
    job = environment.get("SYSTEM_ACCESSTOKEN")
    return Client(collection, job, bearer=True) if job else Client(collection, token, bearer=bearer)


def post_findings(
    server: comments.Threads, project: str, repository_id: str, result: Result, limit: int
) -> str:
    """Post the result's findings on its pull request; return the line that says what was done.

    Outcomes: the count of comments posted; or the reason they were not, the link step's
    result standing as it is.
    """
    try:
        posted = comments.post(
            server, project, repository_id, result.pull_request, findings(result), set(), limit
        )
    except (CredentialRefused, Unreachable, ServerError) as error:
        return f"Comments not posted: {error}"
    return f"Comments posted: {posted}"


def text(result: Result) -> str:
    """Render the result for a person."""
    if result.outcome == "linked":
        return f"Pull request {result.pull_request} linked to {result.work_item} ({result.kind})"
    if result.outcome == "already linked":
        return f"Pull request {result.pull_request} is linked to {result.work_item} already"
    if result.outcome == "linked by hand":
        return (
            f"Pull request {result.pull_request} is linked to {result.work_item} by hand;"
            f" its change is {result.change}"
        )
    if result.outcome == "would link":
        return f"Would link pull request {result.pull_request} to {result.work_item}"
    if result.outcome == "not a change":
        return (
            f"{result.work_item} is {rule.named(result.kind)};"
            f" its change is {result.change or 'none'};"
            " link the pull request by hand"
        )
    return f"Branch {result.branch} names no work item"


def command(
    settings: settings_module.Settings,
    pr: int,
    dry_run: bool,
    as_json: bool,
    repository: str | None = None,
) -> tuple[int, str]:
    """Run the link step from the command, in the repository given, else the build's."""
    try:
        settings = settings.as_code(settings_module.chosen(repository, os.environ))
        collection, _ = settings.require_work_tracking()
        settings.require_repository()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = signin.token(settings.auth, settings.token_variable)
    if not token:
        raise Failure(signin.missing(settings.auth, settings.token_variable))
    try:
        client = Client(collection, token, bearer=signin.bearer(settings.auth))
        result = run(settings, client, pr, dry_run)
        note = ""
        if findings(result) and not dry_run:
            _, project = settings.require_work_tracking()
            repository_id, _ = client.repository(project, settings.require_repository())
            poster = comment_client(collection, token, os.environ, signin.bearer(settings.auth))
            note = post_findings(poster, project, repository_id, result, settings.comment_limit)
    except (CredentialRefused, Unreachable, ServerError) as error:
        raise Failure(str(error)) from error
    code = (
        0 if result.outcome in ("linked", "already linked", "linked by hand", "would link") else 1
    )
    shown = json.dumps(asdict(result), indent=2) if as_json else text(result)
    return code, f"{shown}\n{note}" if note and not as_json else shown
