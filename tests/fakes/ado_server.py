"""A fake Azure DevOps server for the manual's pages: an HTTP server on this computer.

It answers what a page's commands ask of the server, from what a test states: a project's
repositories and their files, and a small history (commits on the integration branch, the
pull requests that brought them, tags, and work items). The shapes are those the kit's client
reads, from Microsoft's REST reference for Git and Work Item Tracking, version 7.0. A file a
branch lacks is 404, as on the server. Any other request is 404 too, and is recorded, so a page
that starts asking for more shows in the test that runs it.
"""

import json
import re
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

PROJECT_ID = "6f1c8a2e-0000-4000-8000-000000000001"
Body = dict[str, Any]


@dataclass
class Commit:
    """A commit: its id, message, parents, author and time."""

    id: str
    comment: str
    parents: tuple[str, ...] = ()
    author: str = "Morgan Lee"
    at: str = "2026-01-06T10:00:00Z"

    def body(self) -> Body:
        """Return the commit as the commits list gives it."""
        person = {"name": self.author, "email": "morgan.lee@example.com", "date": self.at}
        return {
            "commitId": self.id,
            "comment": self.comment,
            "parents": list(self.parents),
            "author": person,
            "committer": person,
        }


@dataclass
class PullRequest:
    """A completed pull request: what it merged, its votes, and its work items."""

    id: int
    title: str
    source: str
    merge_commit: str
    commits: tuple[str, ...]
    work_items: tuple[int, ...] = ()
    reviewers: tuple[tuple[str, int], ...] = (("Alex Kim", 10),)
    created: str = "2026-01-06T09:00:00Z"
    closed: str = "2026-01-06T10:00:00Z"

    def body(self, repository: str, target: str) -> Body:
        """Return the pull request as the list and the single read give it."""
        creator = {"id": "u-morgan", "displayName": "Morgan Lee", "uniqueName": "morgan"}
        return {
            "pullRequestId": self.id,
            "title": self.title,
            "status": "completed",
            "sourceRefName": f"refs/heads/{self.source}",
            "targetRefName": f"refs/heads/{target}",
            "creationDate": self.created,
            "closedDate": self.closed,
            "createdBy": creator,
            "closedBy": creator,
            "lastMergeCommit": {"commitId": self.merge_commit},
            "repository": {"id": repository, "name": repository},
            "reviewers": self.reviewer_bodies(),
        }

    def reviewer_bodies(self) -> list[Body]:
        """Return each reviewer with the vote, as the reviewers read gives them."""
        return [
            {"id": f"u-{name.split()[0].lower()}", "displayName": name, "vote": vote}
            for name, vote in self.reviewers
        ]


@dataclass
class WorkItem:
    """A work item: its id, type and title, and its states in order, each with who and when.

    The default history is the approval the kit's rule asks for: proposed, approved by a
    person, then closed once the work is in.
    """

    id: int
    kind: str
    title: str
    history: tuple[tuple[str, str, str], ...] = (
        ("New", "Morgan Lee", "2026-01-05T09:00:00Z"),
        ("Approved", "Alex Kim", "2026-01-05T15:00:00Z"),
        ("Closed", "Morgan Lee", "2026-01-07T11:00:00Z"),
    )

    def fields(self, rev: int | None = None) -> Body:
        """Return the work item's fields by reference name, at a revision or the latest."""
        state, by, at = self.history[(rev or len(self.history)) - 1]
        person = {"displayName": by, "uniqueName": f"{by.split()[0].lower()}@example.com"}
        return {
            "System.Id": self.id,
            "System.WorkItemType": self.kind,
            "System.Title": self.title,
            "System.State": state,
            "System.TeamProject": "Demo",
            "System.ChangedBy": person,
            "System.ChangedDate": at,
            "System.CreatedDate": self.history[0][2],
        }

    def revisions(self) -> list[Body]:
        """Return each revision, as the revisions read gives them."""
        return [
            {"id": self.id, "rev": rev, "fields": self.fields(rev)}
            for rev in range(1, len(self.history) + 1)
        ]


@dataclass
class FakeAdo:
    """What the server holds, and every request it was sent."""

    repositories: list[str] = field(default_factory=list)
    files: dict[tuple[str, str], str] = field(default_factory=dict)
    branch: str = "main"
    commits: list[Commit] = field(default_factory=list)
    pull_requests: list[PullRequest] = field(default_factory=list)
    tags: dict[str, str] = field(default_factory=dict)
    work_items: list[WorkItem] = field(default_factory=list)
    requests: list[str] = field(default_factory=list)
    unanswered: list[str] = field(default_factory=list)

    def reached(self, commit: str) -> list[Commit]:
        """Return the commits a commit reaches, itself first, newest first."""
        by_id = {c.id: c for c in self.commits}
        found, waiting = [], [commit]
        while waiting:
            at = waiting.pop(0)
            if at in by_id and by_id[at] not in found:
                found.append(by_id[at])
                waiting += list(by_id[at].parents)
        return sorted(found, key=lambda c: c.at, reverse=True)

    def head(self) -> str | None:
        """Return the commit the integration branch points at: the newest."""
        return self.commits[-1].id if self.commits else None

    def routes(self) -> list[tuple[str, Callable[..., tuple[int, Body]]]]:
        """Return each path pattern the fake answers, with its answer."""
        repo = r"/_apis/git/repositories/(?P<repo>[^/]+)"
        return [
            (r"/_apis/git/repositories", self._repositories),
            (repo, self._repository),
            (repo + r"/items", self._item),
            (repo + r"/refs", self._refs),
            (repo + r"/commits", self._commits),
            (repo + r"/commits/(?P<commit>[0-9a-f]+)/changes", self._changes),
            (repo + r"/pullrequests", self._pull_requests),
            (repo + r"/pullrequests/(?P<pr>\d+)", self._pull_request),
            (repo + r"/pullrequests/(?P<pr>\d+)/(?P<part>\w+)", self._pull_request_part),
            (r"/_apis/wit/wiql", self._wiql),
            (r"/_apis/wit/workitemsbatch", self._work_items_batch),
            (r"/_apis/wit/workitems", self._work_items),
            (r"/_apis/wit/workitems/(?P<item>\d+)/revisions", self._revisions),
            (r"/_apis/wit/workitemtypes/(?P<kind>[^/]+)/states", self._states),
            (r"/_apis/wit/classificationnodes/(?P<tree>Iterations|Areas)", self._tree),
        ]

    def answer(self, path: str, query: dict[str, list[str]], body: Body) -> tuple[int, Body]:
        """Return the status and the JSON body for one request."""
        for pattern, answered in self.routes():
            found = re.search(pattern + "$", path, re.IGNORECASE)
            if found:
                return answered(query=query, body=body, **found.groupdict())
        self.unanswered.append(path)
        return 404, {"message": "not known to the fake server"}

    def _listed(self, items: list[Body]) -> tuple[int, Body]:
        return 200, {"count": len(items), "value": items}

    def _repositories(self, **_: Any) -> tuple[int, Body]:
        return self._listed([self._repository_body(name) for name in self.repositories])

    def _repository_body(self, name: str) -> Body:
        return {
            "id": name,
            "name": name,
            "defaultBranch": f"refs/heads/{self.branch}",
            "project": {"id": PROJECT_ID, "name": "Demo"},
        }

    def _repository(self, repo: str, **_: Any) -> tuple[int, Body]:
        if repo not in self.repositories:
            return 404, {"message": f"TF401019: The Git repository {repo} does not exist"}
        return 200, self._repository_body(repo)

    def _item(self, repo: str, query: dict[str, list[str]], **_: Any) -> tuple[int, Body]:
        wanted = query.get("path", [""])[0]
        content = self.files.get((repo.casefold(), wanted))
        if content is None:
            return 404, {"message": f"TF401174: The item '{wanted}' could not be found"}
        return 200, {"path": wanted, "content": content}

    def _refs(self, query: dict[str, list[str]], **_: Any) -> tuple[int, Body]:
        wanted = query.get("filter", [""])[0]
        heads = {f"refs/heads/{self.branch}": self.head()} if self.head() else {}
        tags = {f"refs/tags/{name}": commit for name, commit in self.tags.items()}
        refs = [
            {"name": name, "objectId": commit}
            for name, commit in {**heads, **tags}.items()
            if name.startswith(f"refs/{wanted}")
        ]
        return self._listed(refs)

    def _version(self, query: dict[str, list[str]]) -> str | None:
        version = query.get("searchCriteria.itemVersion.version", [self.branch])[0]
        kind = query.get("searchCriteria.itemVersion.versionType", ["branch"])[0]
        if kind == "tag":
            return self.tags.get(version)
        if kind == "commit":
            return version
        return self.head() if version == self.branch else None

    def _commits(self, query: dict[str, list[str]], **_: Any) -> tuple[int, Body]:
        start = self._version(query)
        if start is None:
            return 404, {"message": "TF401175: The version descriptor could not be resolved"}
        skip = int(query.get("searchCriteria.$skip", ["0"])[0])
        top = int(query.get("searchCriteria.$top", ["100"])[0])
        return self._listed([c.body() for c in self.reached(start)][skip : skip + top])

    def _changes(self, **_: Any) -> tuple[int, Body]:
        return 200, {"changeCounts": {}, "changes": []}

    def _pull_requests(self, query: dict[str, list[str]], repo: str, **_: Any) -> tuple[int, Body]:
        target = query.get("searchCriteria.targetRefName", [""])[0].removeprefix("refs/heads/")
        skip = int(query.get("$skip", ["0"])[0])
        if target != self.branch or skip:
            return self._listed([])
        return self._listed([pr.body(repo, self.branch) for pr in self.pull_requests])

    def _pull_request_of(self, pr: str) -> PullRequest | None:
        return next((p for p in self.pull_requests if p.id == int(pr)), None)

    def _pull_request(self, repo: str, pr: str, **_: Any) -> tuple[int, Body]:
        found = self._pull_request_of(pr)
        if found is None:
            return 404, {"message": f"TF401180: The pull request {pr} was not found"}
        return 200, found.body(repo, self.branch)

    def _pull_request_part(
        self, pr: str, part: str, query: dict[str, list[str]], **_: Any
    ) -> tuple[int, Body]:
        found = self._pull_request_of(pr)
        if found is None:
            return 404, {"message": f"TF401180: The pull request {pr} was not found"}
        if part.lower() == "workitems":
            return self._listed([{"id": str(i)} for i in found.work_items])
        if part.lower() == "reviewers":
            return self._listed(found.reviewer_bodies())
        if part.lower() == "threads":
            return self._listed([])
        if part.lower() == "iterations":
            return self._listed([{"id": 1, "createdDate": found.created}])
        if part.lower() == "commits":
            skip = int(query.get("$skip", ["0"])[0])
            return self._listed([{"commitId": c} for c in found.commits][skip:])
        self.unanswered.append(f"pull request {pr} {part}")
        return 404, {"message": "not known to the fake server"}

    def _wiql(self, **_: Any) -> tuple[int, Body]:
        return 200, {"workItems": [{"id": w.id} for w in self.work_items]}

    def _work_item_bodies(self, ids: list[int]) -> list[Body]:
        return [
            {"id": w.id, "rev": len(w.history), "fields": w.fields()}
            for w in self.work_items
            if w.id in ids
        ]

    def _work_items_batch(self, body: Body, **_: Any) -> tuple[int, Body]:
        return self._listed(self._work_item_bodies([int(i) for i in body.get("ids", [])]))

    def _work_items(self, query: dict[str, list[str]], **_: Any) -> tuple[int, Body]:
        ids = [int(i) for i in query.get("ids", [""])[0].split(",") if i]
        return self._listed(self._work_item_bodies(ids))

    def _states(self, **_: Any) -> tuple[int, Body]:
        states = [("New", "Proposed"), ("Active", "InProgress"), ("Closed", "Completed")]
        return self._listed([{"name": n, "category": c} for n, c in states])

    def _tree(self, tree: str, **_: Any) -> tuple[int, Body]:
        kind = tree[:-1]
        return 200, {
            "id": 1,
            "name": "Demo",
            "structureType": kind.lower(),
            "path": f"\\Demo\\{kind}",
            "children": [],
        }

    def _revisions(self, item: str, query: dict[str, list[str]], **_: Any) -> tuple[int, Body]:
        skip = int(query.get("$skip", ["0"])[0])
        found = next((w for w in self.work_items if w.id == int(item)), None)
        if found is None:
            return 404, {"message": f"TF401232: Work item {item} does not exist"}
        return self._listed(found.revisions()[skip:])


def demo(fake: FakeAdo, repository: str = "app") -> FakeAdo:
    """Give the fake a release's history: three commits through two pull requests, tagged.

    The first commit came before the control day. The two after it each came through a
    completed pull request linked to a change (a Feature, and a Bug with no parent) that a
    person moved to Approved; the tag v1.0 is on the newest. Then a fix was pushed straight to
    the branch, with no pull request, and tagged v1.1: the commit an audit of v1.1 flags.
    """
    fake.repositories = [repository]
    fake.commits = [
        Commit("a" * 40, "Start the program", at="2026-01-02T10:00:00Z"),
        Commit("b" * 40, "Merged PR 1: Add the billing interface", ("a" * 40,)),
        Commit(
            "c" * 40, "Merged PR 2: Fix the ledger rounding", ("b" * 40,), at="2026-01-07T10:00:00Z"
        ),
        Commit("d" * 40, "Fix the invoice total", ("c" * 40,), at="2026-01-08T16:00:00Z"),
    ]
    fake.pull_requests = [
        PullRequest(
            1, "Add the billing interface", "feature/billing", "b" * 40, ("b" * 40,), (101,)
        ),
        PullRequest(
            2,
            "Fix the ledger rounding",
            "fix/rounding",
            "c" * 40,
            ("c" * 40,),
            (102,),
            created="2026-01-07T09:00:00Z",
            closed="2026-01-07T10:00:00Z",
        ),
    ]
    fake.tags = {"v1.0": "c" * 40, "v1.1": "d" * 40}
    fake.work_items = [
        WorkItem(101, "Feature", "Bill a customer"),
        WorkItem(102, "Bug", "The ledger rounds half down"),
    ]
    return fake


def handler_of(fake: FakeAdo) -> type[BaseHTTPRequestHandler]:
    """Return the request handler that answers from the fake."""

    class Handler(BaseHTTPRequestHandler):
        def _answer(self, body: Body) -> None:
            found = urlparse(self.path)
            fake.requests.append(f"{self.command} {self.path}")
            status, answer = fake.answer(found.path, parse_qs(found.query), body)
            data = json.dumps(answer).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            self._answer({})

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            text = self.rfile.read(length).decode() if length else ""
            self._answer(json.loads(text) if text else {})

        def log_message(self, *_: object) -> None:
            return

    return Handler


@contextmanager
def serving(fake: FakeAdo) -> Iterator[str]:
    """Serve the fake on a free port of 127.0.0.1; yield its collection's address."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_of(fake))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/collection"
    finally:
        server.shutdown()
        server.server_close()


def main(argv: list[str]) -> int:
    """Serve the demo history on every address of this host, at the port given, until stopped.

    Run alone, it stands in for Azure DevOps in a cluster CI makes (Phase 11, step 11.3):

        python ado_server.py 8080
    """
    port = int(argv[0]) if argv else 8080
    server = ThreadingHTTPServer(("0.0.0.0", port), handler_of(demo(FakeAdo())))
    print(f"The fake Azure DevOps serves http://0.0.0.0:{port}/collection", flush=True)
    server.serve_forever()
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main(sys.argv[1:]))
