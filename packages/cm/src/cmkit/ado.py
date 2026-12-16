"""The work tracking server through its own REST calls."""

import base64
import email.utils
import gzip
import json
import random
import time
import urllib.error
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen

from cmkit import waits

__all__ = ["BranchRefused", "Client", "CredentialRefused", "ServerError", "Unreachable", "urlopen"]

API = "api-version=7.0"
BATCH = 200
PAGE = 200
# A list paged by continuation token is read to this many pages at most.
PAGES = 1000
COMMITS = 1000
GROUPS = 50
ACCOUNTS = 20
TIMEOUT = 60.0
# One request is tried at most this many times, and waits at most this many seconds in all.
ATTEMPTS = 6
LIMIT = 300.0


def retry_after(value: object, now: float) -> float | None:
    """Return the seconds a Retry-After header asks for, as seconds or an HTTP date, or None.

    An HTTP date is read against the wall clock; `now` is the client's clock, which a date
    can't be compared with, so a date's wait is the date less the time it is now.
    """
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.isdigit():
        return float(text)
    try:
        when = email.utils.parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return max(0.0, (when - datetime.now(UTC)).total_seconds())


GIT_SECURITY = "2e9eb7ed-3c0a-47d4-87c1-0ffdd275fd87"


def part(name: str) -> str:
    """Return a project's or a repository's name for an address, encoded once.

    Outcomes: a name typed with its space and one typed with its code, such as %20, give the
    same text, so a settings file may have either.
    """
    return quote(unquote(name))


def address(collection: str) -> str:
    """Return a collection's address with its path encoded once and no slash at its end."""
    found = urlsplit(collection.rstrip("/"))
    return found._replace(path=quote(unquote(found.path))).geturl()


class CredentialRefused(Exception):
    """The server refused the credential."""


class Unreachable(Exception):
    """The server could not be reached."""


class NoWorkItemType(Exception):
    """The project has no work item type of that name."""


class ServerError(Exception):
    """The server answered with an error."""


class BranchRefused(Exception):
    """The server refused to create the branch; the message names its reason."""


ZERO = "0" * 40

# A pipeline made over the REST API has no trigger, and the server then reads no `trigger` line of
# its file. This one, of source 2, has the server read the branches from the file.
FILE_TRIGGER: dict[str, Any] = {
    "triggerType": "continuousIntegration",
    "settingsSourceType": 2,
    "branchFilters": [],
    "pathFilters": [],
    "batchChanges": False,
    "maxConcurrentBuildsPerBranch": 1,
}


class Client:
    """The calls the kit makes to the server's REST API."""

    def __init__(
        self,
        collection: str,
        token: str,
        bearer: bool = False,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        jitter: Callable[[], float] = random.random,
    ) -> None:
        """Keep the collection address, the header built from the token, and how to wait.

        The clock, the sleep and the jitter are passed in so a test runs with no waiting.
        """
        self.collection = address(collection)
        basic = "Basic " + base64.b64encode(f":{token}".encode()).decode()
        self._auth = f"Bearer {token}" if bearer else basic
        self._clock = clock
        self._sleep = sleep
        self._jitter = jitter
        self._not_before = 0.0
        # each wait this client made, with its reason, for the command to report
        self.waits: list[tuple[str, float]] = []

    def _call(
        self,
        url: str,
        body: object = None,
        method: str | None = None,
        content_type: str = "application/json",
    ) -> dict[str, Any]:
        data = json.dumps(body).encode() if body is not None else None
        request = Request(url, data=data, method=method or ("POST" if body is not None else "GET"))
        if body is not None:
            request.add_header("Content-Type", content_type)
        answer: dict[str, Any] = json.loads(self._send(request, "application/json"))
        return answer

    def _wait(self, seconds: float, reason: str) -> None:
        if seconds > 0:
            self.waits.append((reason, seconds))
            waits.WAITED.append((reason, seconds))
            self._sleep(seconds)

    def _send(self, request: Request, accept: str) -> bytes:
        """Return the answer's bytes, unzipped where the server zipped them."""
        return self._exchange(request, accept)[0]

    def _exchange(self, request: Request, accept: str) -> tuple[bytes, Any]:
        """Return the answer's bytes, unzipped where the server zipped them, and its headers.

        Outcomes, as Microsoft advises for Azure DevOps: a Retry-After on any answer is waited
        out (before the next request where the answer was a 200); a 429 or 503 without one is
        tried again after 2, 4, 8 ... seconds with jitter; at most ATTEMPTS tries and LIMIT
        seconds of waiting, after which ServerError names the waits; CredentialRefused for a
        401 or 403 and ServerError for another 4xx, at once; Unreachable where no answer came.
        """
        request.add_header("Authorization", self._auth)
        request.add_header("Accept", accept)
        url = request.full_url
        started = self._clock()
        self._wait(self._not_before - started, "the server asked the kit to slow down")
        waited: list[float] = []
        for attempt in range(1, ATTEMPTS + 1):
            try:
                with urlopen(request, timeout=TIMEOUT) as response:
                    read: bytes = response.read()
                    headers = getattr(response, "headers", None) or {}
                    after = retry_after(headers.get("Retry-After"), self._clock())
                    if after:
                        # a throttled answer can still be a 200; the next request waits
                        self._not_before = self._clock() + after
                    if str(headers.get("Content-Encoding", "")).lower() == "gzip":
                        return gzip.decompress(read), headers
                    return read, headers
            except urllib.error.HTTPError as error:
                if error.code in (401, 403):
                    raise CredentialRefused(
                        f"{self.collection} refused the credential ({error.code})"
                    ) from error
                headers = error.headers
                after = retry_after(
                    headers.get("Retry-After") if headers is not None else None, self._clock()
                )
                if error.code not in (429, 503) and after is None:
                    raise ServerError(self._said(error, url)) from error
                pause = after if after is not None else 2.0**attempt + self._jitter()
                used = self._clock() - started
                if attempt == ATTEMPTS or used + pause > LIMIT:
                    raise ServerError(
                        f"{self._said(error, url)}; gave up after {attempt} tries and"
                        f" {round(sum(waited))} s of waiting"
                    ) from error
                waited.append(pause)
                self._wait(pause, f"the server answered {error.code}")
            except urllib.error.URLError as error:
                raise Unreachable(f"Could not reach {self.collection}: {error.reason}") from error
        raise ServerError(f"{self.collection} gave no answer for {url}")

    def _said(self, error: urllib.error.HTTPError, url: str) -> str:
        detail = ""
        try:
            detail = json.loads(error.read()).get("message", "")
        except (ValueError, AttributeError, OSError):
            detail = ""
        return f"{self.collection} answered {error.code} for {url}" + (
            f": {detail}" if detail else ""
        )

    def query_ids(self, project: str) -> list[int]:
        """Return every work item id in the project."""
        url = f"{self.collection}/{part(project)}/_apis/wit/wiql?{API}"
        query = "SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project"
        answer = self._call(url, {"query": query})
        return [int(item["id"]) for item in answer.get("workItems", [])]

    def work_items(self, ids: list[int], fields: list[str]) -> list[dict[str, Any]]:
        """Return the items with the fields, in batches of at most 200 ids."""
        items: list[dict[str, Any]] = []
        for start in range(0, len(ids), BATCH):
            chunk = ",".join(str(i) for i in ids[start : start + BATCH])
            url = (
                f"{self.collection}/_apis/wit/workitems?ids={chunk}"
                f"&fields={','.join(fields)}&errorPolicy=Omit&{API}"
            )
            items.extend(self._call(url).get("value", []))
        return items

    def iterations(self, project: str) -> dict[str, Any]:
        """Return the project's iteration list as a tree, each node with its days."""
        url = f"{self.collection}/{part(project)}/_apis/wit/classificationnodes/Iterations"
        return self._call(f"{url}?$depth=10&{API}")

    def areas(self, project: str) -> dict[str, Any]:
        """Return the project's area tree, each node with its name and the nodes under it."""
        url = f"{self.collection}/{part(project)}/_apis/wit/classificationnodes/Areas"
        return self._call(f"{url}?$depth=100&{API}")

    def work_item_type_states(self, project: str, kind: str) -> list[dict[str, Any]]:
        """Return the type's states in the project, each with its category."""
        url = (
            f"{self.collection}/{part(project)}/_apis/wit/workitemtypes/{quote(kind)}/states?{API}"
        )
        return list(self._call(url)["value"])

    def revisions(self, project: str, work_item_id: int) -> list[dict[str, Any]]:
        """Return every revision of the item with its relations, reading every page."""
        revisions: list[dict[str, Any]] = []
        skip = 0
        while True:
            url = (
                f"{self.collection}/{part(project)}/_apis/wit/workItems/{work_item_id}/revisions"
                f"?$top={PAGE}&$skip={skip}&$expand=relations&{API}"
            )
            page = self._call(url).get("value", [])
            revisions.extend(page)
            if len(page) < PAGE:
                return revisions
            skip += PAGE

    def find_by_field(
        self, project: str, kind: str, name: str, values: list[str]
    ) -> dict[str, int]:
        """Return value to id for the work items of the type whose field has one of the values."""
        if not values:
            return {}
        quoted = ", ".join("'" + v.replace("'", "''") + "'" for v in values)
        query = (
            f"SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project"
            f" AND [System.WorkItemType] = '{kind}' AND [{name}] IN ({quoted})"
        )
        url = f"{self.collection}/{part(project)}/_apis/wit/wiql?{API}"
        ids = [int(item["id"]) for item in self._call(url, {"query": query}).get("workItems", [])]
        found: dict[str, int] = {}
        for item in self.work_items(ids, [name]):
            value = item.get("fields", {}).get(name)
            if value is not None and str(value) not in found:
                found[str(value)] = int(item["id"])
        return found

    def create_work_item(self, project: str, kind: str, fields: dict[str, Any]) -> int:
        """Create a work item of the type with the fields and return its id."""
        url = f"{self.collection}/{part(project)}/_apis/wit/workitems/${quote(kind)}?{API}"
        patch = [
            {"op": "add", "path": f"/fields/{name}", "value": value}
            for name, value in fields.items()
        ]
        answer = self._call(url, patch, content_type="application/json-patch+json")
        return int(answer["id"])

    def add_relation(self, work_item_id: int, rel: str, url: str, name: str) -> None:
        """Add a relation to the work item, such as the branch link."""
        target = f"{self.collection}/_apis/wit/workitems/{work_item_id}?{API}"
        patch = [
            {
                "op": "add",
                "path": "/relations/-",
                "value": {"rel": rel, "url": url, "attributes": {"name": name}},
            }
        ]
        self._call(target, patch, method="PATCH", content_type="application/json-patch+json")

    def type_fields(self, project: str, kind: str) -> list[dict[str, Any]]:
        """Return the fields of a work item type, each with its name, reference name, and values."""
        url = (
            f"{self.collection}/{part(project)}/_apis/wit/workitemtypes/{quote(kind)}/fields"
            f"?$expand=allowedValues&{API}"
        )
        try:
            return list(self._call(url)["value"])
        except ServerError as error:
            if "404" in str(error):
                raise NoWorkItemType(f"Project {project} has no work item type {kind}") from error
            raise

    def repository(self, project: str, name: str) -> tuple[str, str]:
        """Return the repository's id and its project's id."""
        url = f"{self.collection}/{part(project)}/_apis/git/repositories/{part(name)}?{API}"
        answer = self._call(url)
        return str(answer["id"]), str(answer["project"]["id"])

    def ref(self, project: str, repository_id: str, branch: str) -> str | None:
        """Return the commit the branch points at, or None when there is no such branch."""
        url = (
            f"{self.collection}/{part(project)}/_apis/git/repositories/{repository_id}/refs"
            f"?filter=heads/{quote(branch)}&{API}"
        )
        for ref in self._call(url).get("value", []):
            if ref.get("name") == f"refs/heads/{branch}":
                return str(ref["objectId"])
        return None

    def branch_names(self, project: str, repository_id: str) -> list[str]:
        """Return the name of each branch of the repository, without refs/heads/."""
        url = (
            f"{self.collection}/{part(project)}/_apis/git/repositories/{repository_id}/refs"
            f"?filter=heads/&{API}"
        )
        start = "refs/heads/"
        return sorted(
            str(ref["name"])[len(start) :]
            for ref in self._call(url).get("value", [])
            if str(ref.get("name", "")).startswith(start)
        )

    def create_branch(self, project: str, repository_id: str, name: str, commit: str) -> None:
        """Create the branch at the commit, raising BranchRefused with the server's status."""
        url = f"{self.collection}/{part(project)}/_apis/git/repositories/{repository_id}/refs?{API}"
        body = [{"name": f"refs/heads/{name}", "oldObjectId": ZERO, "newObjectId": commit}]
        for result in self._call(url, body).get("value", []):
            if not result.get("success"):
                raise BranchRefused(
                    f"Branch {name} refused: {result.get('updateStatus')}"
                    + (f" ({result['customMessage']})" if result.get("customMessage") else "")
                )

    def _continued(self, url: str) -> list[dict[str, Any]]:
        """Return every item of a list the server pages by continuation token.

        The token comes in the x-ms-continuationtoken header or as continuationToken in the
        body; the next page is asked for with it, until a page brings none. Outcomes: the
        items of every page; ServerError where the pages don't end by PAGES.
        """
        items: list[dict[str, Any]] = []
        token = ""
        for _ in range(PAGES):
            asked = f"{url}&continuationToken={quote(token, safe='')}" if token else url
            body, headers = self._exchange(Request(asked, method="GET"), "application/json")
            answer = json.loads(body)
            items.extend(answer.get("value", []))
            token = str(
                (headers.get("x-ms-continuationtoken") if headers else None)
                or answer.get("continuationToken")
                or ""
            )
            if not token:
                return items
        raise ServerError(f"{self.collection} gave more than {PAGES} pages for {url}")

    def first_page(self, url: str) -> tuple[dict[str, Any], bool]:
        """Return a list's first page as the server gave it, and whether it named a next one.

        For `tools/capture_reporting.py`, which records a server's answers as they come.
        """
        body, headers = self._exchange(Request(url, method="GET"), "application/json")
        answer: dict[str, Any] = json.loads(body)
        more = bool(
            (headers.get("x-ms-continuationtoken") if headers else None)
            or answer.get("continuationToken")
        )
        return answer, more

    def _paged(self, url: str, top_name: str, skip_name: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        skip = 0
        while True:
            page = self._call(f"{url}&{top_name}={PAGE}&{skip_name}={skip}&{API}").get("value", [])
            items.extend(page)
            if len(page) < PAGE:
                return items
            skip += PAGE

    def _repo(self, project: str, repository_id: str) -> str:
        return f"{self.collection}/{part(project)}/_apis/git/repositories/{repository_id}"

    def commits(self, project: str, repository_id: str, branch: str) -> list[dict[str, Any]]:
        """Return every commit on the branch, reading every page."""
        url = (
            f"{self._repo(project, repository_id)}/commits"
            f"?searchCriteria.itemVersion.version={quote(branch)}"
        )
        return self._paged(url, "searchCriteria.$top", "searchCriteria.$skip")

    def history(self, project: str, repository_id: str, commit: str) -> list[dict[str, Any]]:
        """Return the commits one commit reaches, itself first, reading every page."""
        url = (
            f"{self._repo(project, repository_id)}/commits"
            f"?searchCriteria.itemVersion.version={quote(commit)}"
            "&searchCriteria.itemVersion.versionType=commit"
        )
        return self._paged(url, "searchCriteria.$top", "searchCriteria.$skip")

    def pull_requests(self, project: str, repository_id: str, target: str) -> list[dict[str, Any]]:
        """Return every pull request into the target branch, of every status."""
        url = (
            f"{self._repo(project, repository_id)}/pullrequests?searchCriteria.status=all"
            f"&searchCriteria.targetRefName=refs/heads/{quote(target)}"
        )
        return self._paged(url, "$top", "$skip")

    def pull_request(self, project: str, repository_id: str, pr: int) -> dict[str, Any]:
        """Return one pull request, which carries the closer the list leaves out."""
        return self._call(f"{self._repo(project, repository_id)}/pullrequests/{pr}?{API}")

    def pull_request_work_items(self, project: str, repository_id: str, pr: int) -> list[int]:
        """Return the ids of the work items linked to the pull request."""
        url = f"{self._repo(project, repository_id)}/pullRequests/{pr}/workitems?{API}"
        return [int(item["id"]) for item in self._call(url).get("value", [])]

    def pull_request_reviewers(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        """Return the pull request's reviewers with their votes and the groups each counted for.

        A group is a reviewer too, with `isContainer` true; a member's vote names it in
        `votedFor`.
        """
        url = f"{self._repo(project, repository_id)}/pullRequests/{pr}/reviewers?{API}"
        return [
            {
                "id": r.get("id"),
                "displayName": r.get("displayName"),
                "vote": r.get("vote", 0),
                "isRequired": bool(r.get("isRequired", False)),
                "isContainer": bool(r.get("isContainer", False)),
                "votedFor": [g.get("displayName") for g in r.get("votedFor", [])],
            }
            for r in self._call(url).get("value", [])
        ]

    def pull_request_threads(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        """Return each comment thread's kind, its first comment's author id, and its time."""
        url = f"{self._repo(project, repository_id)}/pullRequests/{pr}/threads?{API}"
        threads = []
        for t in self._call(url).get("value", []):
            kind = ((t.get("properties") or {}).get("CodeReviewThreadType") or {}).get("$value")
            first = (t.get("comments") or [{}])[0]
            author = (first.get("author") or {}).get("id")
            threads.append({"kind": kind, "author": author, "at": t.get("publishedDate")})
        return threads

    def finding_threads(self, project: str, repository_id: str, pr: int) -> list[dict[str, Any]]:
        """Return each comment thread of a pull request, with its status and its comments."""
        url = f"{self._repo(project, repository_id)}/pullRequests/{pr}/threads?{API}"
        return list(self._call(url).get("value", []))

    def post_thread(
        self,
        project: str,
        repository_id: str,
        pr: int,
        content: str,
        path: str | None,
        line: int | None,
    ) -> None:
        """Post a comment on a pull request, on a file's line where one is given."""
        body: dict[str, Any] = {
            "comments": [{"parentCommentId": 0, "content": content, "commentType": 1}],
            "status": "active",
        }
        if path is not None and line is not None:
            body["threadContext"] = {
                "filePath": path,
                "rightFileStart": {"line": line, "offset": 1},
                "rightFileEnd": {"line": line, "offset": 1},
            }
        url = f"{self._repo(project, repository_id)}/pullRequests/{pr}/threads?{API}"
        self._call(url, body, "POST")

    def pull_request_iterations(self, project: str, repository_id: str, pr: int) -> list[str]:
        """Return when each push to the pull request's source branch was made."""
        url = f"{self._repo(project, repository_id)}/pullRequests/{pr}/iterations?{API}"
        return [
            str(i["createdDate"]) for i in self._call(url).get("value", []) if i.get("createdDate")
        ]

    def pull_request_commits(self, project: str, repository_id: str, pr: int) -> list[str]:
        """Return the ids of the commits the pull request brought."""
        found: list[str] = []
        while True:
            url = (
                f"{self._repo(project, repository_id)}/pullRequests/{pr}/commits"
                f"?$top={COMMITS}&$skip={len(found)}&{API}"
            )
            page = [str(c["commitId"]) for c in self._call(url).get("value", [])]
            found += page
            if len(page) < COMMITS:
                return found

    def commits_added(self, project: str, repository_id: str, before: str, after: str) -> list[str]:
        """Return the ids of the commits one commit reaches that an earlier one does not."""
        url = f"{self._repo(project, repository_id)}/commitsbatch?{API}"
        found: list[str] = []
        while True:
            body = {
                "itemVersion": {"version": before, "versionType": "commit"},
                "compareVersion": {"version": after, "versionType": "commit"},
                "$top": COMMITS,
                "$skip": len(found),
            }
            page = [str(c["commitId"]) for c in self._call(url, body).get("value", [])]
            found += page
            if len(page) < COMMITS:
                return found

    def commit_changes(
        self, project: str, repository_id: str, commit_id: str
    ) -> list[dict[str, Any]]:
        """Return every change the commit made, reading every page."""
        changes: list[dict[str, Any]] = []
        while True:
            url = (
                f"{self._repo(project, repository_id)}/commits/{commit_id}/changes"
                f"?top={PAGE}&skip={len(changes)}&{API}"
            )
            page = self._call(url).get("changes", [])
            changes.extend(page)
            if len(page) < PAGE:
                return changes

    def tags(self, project: str, repository_id: str) -> list[dict[str, Any]]:
        """Return every tag ref, with the commit of an annotated tag as its peeled id."""
        url = f"{self._repo(project, repository_id)}/refs?filter=tags/&peelTags=true&{API}"
        return list(self._call(url).get("value", []))

    def annotated_tag(self, project: str, repository_id: str, object_id: str) -> dict[str, Any]:
        """Return an annotated tag with its tagger, time, and message."""
        return self._call(f"{self._repo(project, repository_id)}/annotatedtags/{object_id}?{API}")

    def tag_commits(self, project: str, repository_id: str, tag: str) -> list[dict[str, Any]]:
        """Return every commit the tag reaches, newest first, reading every page."""
        url = (
            f"{self._repo(project, repository_id)}/commits"
            f"?searchCriteria.itemVersion.version={quote(tag, safe='')}"
            "&searchCriteria.itemVersion.versionType=tag"
        )
        return self._paged(url, "searchCriteria.$top", "searchCriteria.$skip")

    def commit_reach(self, project: str, repository_id: str, commit: str) -> list[str]:
        """Return the id of every commit the commit reaches, itself included."""
        url = (
            f"{self._repo(project, repository_id)}/commits"
            f"?searchCriteria.itemVersion.version={quote(commit, safe='')}"
            "&searchCriteria.itemVersion.versionType=commit"
        )
        found = self._paged(url, "searchCriteria.$top", "searchCriteria.$skip")
        return [str(c["commitId"]) for c in found]

    def policy_configurations(self, project: str) -> list[dict[str, Any]]:
        """Return the project's branch policy configurations as the server gives them."""
        url = f"{self.collection}/{part(project)}/_apis/policy/configurations?{API}"
        return self._continued(url)

    def identity_names(self, ids: list[str]) -> dict[str, str]:
        """Return each identity's name by its id, asking the server nothing for no id."""
        if not ids:
            return {}
        url = f"{self.collection}/_apis/identities?identityIds={','.join(ids)}&{API}"
        return {
            str(found["id"]): str(found["providerDisplayName"])
            for found in self._call(url).get("value", [])
            if found
        }

    def policy_types(self, project: str) -> list[dict[str, Any]]:
        """Return the project's branch policy types, each with its id and name."""
        url = f"{self.collection}/{part(project)}/_apis/policy/types?{API}"
        return list(self._call(url).get("value", []))

    def create_policy(self, project: str, body: dict[str, Any]) -> None:
        """Add a branch policy configuration."""
        self._call(f"{self.collection}/{part(project)}/_apis/policy/configurations?{API}", body)

    def tag_builds(self, project: str, tag: str) -> list[dict[str, Any]]:
        """Return the builds whose source is the tag, newest first."""
        url = (
            f"{self.collection}/{part(project)}/_apis/build/builds"
            f"?branchName={quote('refs/tags/' + tag, safe='')}&queryOrder=queueTimeDescending&{API}"
        )
        return self._continued(url)

    def build_artifacts(self, project: str, build: int) -> list[dict[str, Any]]:
        """Return a build's artifacts."""
        url = f"{self.collection}/{part(project)}/_apis/build/builds/{build}/artifacts?{API}"
        return list(self._call(url).get("value", []))

    def _container(self, container: int, path: str) -> str:
        return (
            f"{self.collection}/_apis/resources/Containers/{container}"
            f"?itemPath={quote(path, safe='')}&api-version=7.0-preview"
        )

    def container_items(self, container: int, path: str) -> list[dict[str, Any]]:
        """Return the items of an artifact's container under the path."""
        return list(self._call(self._container(container, path)).get("value", []))

    def container_file(self, container: int, path: str) -> bytes:
        """Return the bytes of one file of an artifact's container."""
        return self._send(Request(self._container(container, path)), "application/octet-stream")

    def repository_list(self, project: str) -> list[tuple[str, str]]:
        """Return each repository of the project with its default branch, one with none left out."""
        found = self._call(f"{self.collection}/{part(project)}/_apis/git/repositories?{API}")
        return [
            (str(r["name"]), str(r["defaultBranch"]).removeprefix("refs/heads/"))
            for r in found.get("value", [])
            if r.get("defaultBranch")
        ]

    def groups_named(self, name: str) -> list[tuple[str, str]]:
        """Return each group named so, in full or after its backslash, with its id."""
        url = (
            f"{self.collection}/_apis/identities?searchFilter=General"
            f"&filterValue={quote(name)}&{API}"
        )
        wanted = name.casefold()
        found: list[tuple[str, str]] = []
        for one in self._call(url).get("value", []):
            shown = str(one.get("providerDisplayName", ""))
            if one.get("isContainer") and (
                shown.casefold() == wanted or shown.casefold().endswith("\\" + wanted)
            ):
                found.append((shown, str(one["id"])))
        return found

    def people_in(self, group_id: str) -> int:
        """Return how many people a group has, its nested groups' members counted."""
        url = f"{self.collection}/_apis/identities?identityIds={group_id}&queryMembership=Expanded"
        found = self._call(f"{url}&{API}").get("value", [])
        members = [str(m) for m in (found[0].get("members") or [])] if found and found[0] else []
        if not members:
            return 0
        people = 0
        for start in range(0, len(members), ACCOUNTS):
            chunk = ",".join(quote(d, safe="") for d in members[start : start + ACCOUNTS])
            for one in self._call(
                f"{self.collection}/_apis/identities?descriptors={chunk}&{API}"
            ).get("value", []):
                if one and not one.get("isContainer"):
                    people += 1
        return people

    def branch_builds(self, project: str, definition: int, branch: str) -> list[int]:
        """Return the ids of a pipeline's builds of a branch, newest first."""
        url = (
            f"{self.collection}/{part(project)}/_apis/build/builds?definitions={definition}"
            f"&branchName={quote('refs/heads/' + branch, safe='')}"
            f"&queryOrder=queueTimeDescending&$top=10&{API}"
        )
        return [int(b["id"]) for b in self._call(url).get("value", [])]

    def gate_settings(self, project: str, build: int) -> dict[str, str] | None:
        """Return the settings table of a build's gate evidence, or None where it has none."""
        for artifact in self.build_artifacts(project, build):
            if artifact.get("name") != "cm-evidence":
                continue
            container = int(str(artifact["resource"]["data"]).split("/")[1])
            for item in self.container_items(container, "cm-evidence"):
                path = str(item.get("path", ""))
                if "/gate-" not in path or not path.endswith(".json"):
                    continue
                body = self.container_file(container, path)
                if body[:2] == b"\x1f\x8b":
                    body = gzip.decompress(body)
                found = json.loads(body).get("settings")
                return dict(found) if isinstance(found, dict) else None
        return None

    def checks(self, project: str, kind: str, resource: str) -> list[dict[str, Any]]:
        """Return the checks on a resource of a kind, such as a repository, with their settings."""
        url = (
            f"{self.collection}/{part(project)}/_apis/pipelines/checks/configurations"
            f"?resourceType={kind}&resourceId={resource}&$expand=settings&api-version=7.0-preview.1"
        )
        return list(self._call(url).get("value", []))

    def add_check(self, project: str, body: dict[str, Any]) -> None:
        """Make a check on the resource the body names."""
        url = (
            f"{self.collection}/{part(project)}/_apis/pipelines/checks/configurations"
            "?api-version=7.0-preview.1"
        )
        self._call(url, body, "POST")

    def update_check(self, project: str, body: dict[str, Any]) -> None:
        """Save a check the server has again, with the settings the body gives."""
        url = (
            f"{self.collection}/{part(project)}/_apis/pipelines/checks/configurations/{body['id']}"
            "?api-version=7.0-preview.1"
        )
        self._call(url, body, "PATCH")

    def build_definition_id(self, project: str, name: str) -> int | None:
        """Return the id of the pipeline of that name, or None where the project has none."""
        url = f"{self.collection}/{part(project)}/_apis/build/definitions?name={quote(name)}&{API}"
        for found in self._call(url).get("value", []):
            if str(found.get("name", "")).casefold() == name.casefold():
                return int(found["id"])
        return None

    def file_text(self, project: str, repository_id: str, path: str, branch: str) -> str | None:
        """Return a file's text on the branch, or None where the branch lacks it."""
        url = (
            f"{self._repo(project, repository_id)}/items?path={quote(path)}"
            f"&versionDescriptor.version={quote(branch)}&versionDescriptor.versionType=branch"
            f"&includeContent=true&{API}"
        )
        try:
            return str(self._call(url)["content"])
        except ServerError as error:
            if " 404 " in str(error):
                return None
            raise

    def folder_files(self, project: str, repository_id: str, path: str, branch: str) -> list[str]:
        """Return the paths of the files in a folder on the branch, or none where it lacks one."""
        url = (
            f"{self._repo(project, repository_id)}/items?scopePath={quote(path)}"
            f"&recursionLevel=OneLevel&versionDescriptor.version={quote(branch)}"
            f"&versionDescriptor.versionType=branch&{API}"
        )
        try:
            found = self._call(url).get("value", [])
        except ServerError as error:
            if " 404 " in str(error):
                return []
            raise
        return [str(i["path"]) for i in found if not i.get("isFolder")]

    def queue_id(self, project: str, pool: str) -> int | None:
        """Return the id of the project's queue for the agent pool, or None where it has none."""
        url = (
            f"{self.collection}/{part(project)}/_apis/distributedtask/queues"
            f"?queueName={quote(pool)}&{API}"
        )
        for found in self._call(url).get("value", []):
            if str(found.get("name", "")).casefold() == pool.casefold():
                return int(found["id"])
        return None

    def build_definition(self, project: str, name: str) -> dict[str, Any] | None:
        """Return the whole pipeline of that name, or None where the project has none."""
        found = self.build_definition_id(project, name)
        if found is None:
            return None
        return self._call(
            f"{self.collection}/{part(project)}/_apis/build/definitions/{found}?{API}"
        )

    def create_definition(
        self, project: str, name: str, repository_id: str, branch: str, queue: int, path: str
    ) -> int:
        """Make a pipeline on the repository's pipeline file and the queue; return its id."""
        body = {
            "name": name,
            "repository": {
                "id": repository_id,
                "type": "TfsGit",
                "defaultBranch": f"refs/heads/{branch}",
            },
            "process": {"type": 2, "yamlFilename": path},
            "queue": {"id": queue},
            "triggers": [FILE_TRIGGER],
        }
        url = f"{self.collection}/{part(project)}/_apis/build/definitions?{API}"
        return int(self._call(url, body)["id"])

    def update_definition(self, project: str, definition: dict[str, Any]) -> None:
        """Save the pipeline as given, over the one of its id."""
        url = f"{self.collection}/{part(project)}/_apis/build/definitions/{definition['id']}?{API}"
        self._call(url, definition, method="PUT")

    def _grant(self, project: str, queue: int) -> str:
        return (
            f"{self.collection}/{part(project)}/_apis/pipelines/pipelinePermissions/queue/{queue}"
            "?api-version=7.0-preview.1"
        )

    def pool_grant(self, project: str, queue: int) -> dict[str, Any]:
        """Return which pipelines may use the queue's agent pool."""
        return self._call(self._grant(project, queue))

    def grant_pool(self, project: str, queue: int, pipeline: int) -> None:
        """Let the pipeline use the queue's agent pool."""
        body = {"pipelines": [{"id": pipeline, "authorized": True}]}
        self._call(self._grant(project, queue), body, method="PATCH")

    def last_branch_build(
        self, project: str, repository_id: str, branch: str
    ) -> dict[str, Any] | None:
        """Return the newest finished build of a repository's branch by any pipeline, or None."""
        url = (
            f"{self.collection}/{part(project)}/_apis/build/builds?repositoryId={repository_id}"
            f"&repositoryType=TfsGit&branchName={quote('refs/heads/' + branch, safe='')}"
            f"&statusFilter=completed&queryOrder=finishTimeDescending&$top=1&{API}"
        )
        found = self._call(url).get("value", [])
        return dict(found[0]) if found else None

    def timeline(self, project: str, build: int) -> list[dict[str, Any]]:
        """Return the records of a build's timeline: its stages, jobs, and steps."""
        url = f"{self.collection}/{part(project)}/_apis/build/builds/{build}/timeline?{API}"
        return list(self._call(url).get("records", []))

    def build_log(self, project: str, build: int, log: int) -> str:
        """Return the text of one of a build's logs."""
        url = f"{self.collection}/{part(project)}/_apis/build/builds/{build}/logs/{log}?{API}"
        return self._send(Request(url), "text/plain").decode("utf-8", "replace")

    def project_names(self) -> list[str]:
        """Return the name of each project on the collection."""
        url = f"{self.collection}/_apis/projects?$top=1000&{API}"
        return [str(p["name"]) for p in self._continued(url)]

    def definitions(self, project: str) -> list[dict[str, Any]]:
        """Return the summary of each pipeline of a project."""
        url = f"{self.collection}/{part(project)}/_apis/build/definitions?{API}"
        return self._continued(url)

    def definition(self, project: str, definition_id: int) -> dict[str, Any]:
        """Return a whole pipeline: its repository, its file, and its process."""
        url = f"{self.collection}/{part(project)}/_apis/build/definitions/{definition_id}?{API}"
        return self._call(url)

    def build_definition_name(self, project: str, definition_id: int) -> str:
        """Return the name of the pipeline the build definition is."""
        url = f"{self.collection}/{part(project)}/_apis/build/definitions/{definition_id}?{API}"
        return str(self._call(url)["name"])

    def project_process(self, project: str) -> str:
        """Return the id of the process the project is on."""
        url = f"{self.collection}/_apis/projects/{part(project)}?includeCapabilities=true&{API}"
        return str(self._call(url)["capabilities"]["processTemplate"]["templateTypeId"])

    def _process(self, process: str) -> str:
        return f"{self.collection}/_apis/work/processes/{process}"

    def process(self, process: str) -> dict[str, Any]:
        """Return the process with its name, its customization, and the projects on it."""
        return self._call(f"{self._process(process)}?$expand=projects&{API}")

    def process_types(self, process: str) -> list[dict[str, Any]]:
        """Return the process's work item types as the server gives them."""
        return list(self._call(f"{self._process(process)}/workitemtypes?{API}")["value"])

    def _of_type(self, process: str, kind: str, part: str) -> list[dict[str, Any]]:
        url = f"{self._process(process)}/workitemtypes/{kind}/{part}?{API}"
        return list(self._call(url)["value"])

    def process_states(self, process: str, kind: str) -> list[dict[str, Any]]:
        """Return a work item type's states in the process."""
        return self._of_type(process, kind, "states")

    def process_fields(self, process: str, kind: str) -> list[dict[str, Any]]:
        """Return a work item type's fields in the process."""
        return self._of_type(process, kind, "fields")

    def process_rules(self, process: str, kind: str) -> list[dict[str, Any]]:
        """Return a work item type's rules in the process."""
        return self._of_type(process, kind, "rules")

    def fields(self) -> list[dict[str, Any]]:
        """Return the collection's fields."""
        return list(self._call(f"{self.collection}/_apis/wit/fields?{API}")["value"])

    def layout(self, process: str, kind: str) -> dict[str, Any]:
        """Return a work item type's form, its pages, sections, and groups."""
        return self._call(f"{self._process(process)}/workitemtypes/{kind}/layout?{API}")

    def group_id(self, project: str, group: str) -> str | None:
        """Return the id of the project's group of that name, or None where it has none."""
        name = f"[{project}]\\{group}"
        url = (
            f"{self.collection}/_apis/identities?searchFilter=General"
            f"&filterValue={quote(name)}&queryMembership=None&{API}"
        )
        for found in self._call(url).get("value", []):
            if str(found.get("providerDisplayName", "")).casefold() == name.casefold():
                return str(found["id"])
        return None

    def copy_type(self, process: str, parent: str) -> str:
        """Copy a parent's type into the process, in its color and icon; return the copy's name."""
        found = next(t for t in self.process_types(process) if t["referenceName"] == parent)
        body = {
            "inheritsFrom": parent,
            "color": found["color"],
            "icon": found["icon"],
            "isDisabled": False,
        }
        return str(
            self._call(f"{self._process(process)}/workitemtypes?{API}", body)["referenceName"]
        )

    def make_type(self, process: str, name: str) -> str:
        """Make a work item type of the process's own; return its reference name."""
        body = {"name": name, "color": "f6546a", "icon": "icon_clipboard", "isDisabled": False}
        return str(
            self._call(f"{self._process(process)}/workitemtypes?{API}", body)["referenceName"]
        )

    def add_state(self, process: str, kind: str, name: str, category: str) -> None:
        """Add a state to a work item type, in the category given."""
        url = f"{self._process(process)}/workitemtypes/{kind}/states?{API}"
        self._call(url, {"name": name, "stateCategory": category, "color": "b2b2b2"})

    def make_field(self, name: str, reference: str) -> None:
        """Make a text field in the collection."""
        body = {"name": name, "referenceName": reference, "type": "string", "usage": "workItem"}
        self._call(f"{self.collection}/_apis/wit/fields?{API}", body)

    def add_field(self, process: str, kind: str, reference: str) -> None:
        """Add a collection field to a work item type."""
        url = f"{self._process(process)}/workitemtypes/{kind}/fields?{API}"
        self._call(url, {"referenceName": reference, "required": False, "readOnly": False})

    def add_rule(self, process: str, kind: str, state: str, group: str) -> None:
        """Add the rule that refuses a move into the state by a person outside the group."""
        body = {
            "name": f"Only the approver group moves a change to {state}",
            "conditions": [{"conditionType": "whenCurrentUserIsNotMemberOfGroup", "value": group}],
            "actions": [
                {"actionType": "disallowValue", "targetField": "System.State", "value": state}
            ],
            "isDisabled": False,
        }
        self._call(f"{self._process(process)}/workitemtypes/{kind}/rules?{API}", body)

    def add_form_group(self, process: str, kind: str, page: str, section: str, label: str) -> str:
        """Make a group on a form's page and section; return its id."""
        url = (
            f"{self._process(process)}/workitemtypes/{kind}/layout/pages/{page}"
            f"/sections/{section}/groups?{API}"
        )
        return str(self._call(url, {"label": label, "visible": True})["id"])

    def add_control(self, process: str, kind: str, group: str, reference: str) -> None:
        """Put a field on a form group, labelled with its name."""
        url = f"{self._process(process)}/workitemtypes/{kind}/layout/groups/{group}/controls?{API}"
        label = reference.split(".", 1)[-1]
        self._call(url, {"id": reference, "label": label, "visible": True, "readOnly": False})

    def add_html_group(
        self, process: str, kind: str, page: str, section: str, reference: str
    ) -> None:
        """Make a form group that holds an HTML field alone, the one way the server takes one."""
        url = (
            f"{self._process(process)}/workitemtypes/{kind}/layout/pages/{page}"
            f"/sections/{section}/groups?{API}"
        )
        label = reference.split(".")[-1]
        control = {"id": reference, "label": label, "visible": True, "isContribution": False}
        self._call(url, {"label": label, "visible": True, "controls": [control]})

    def _search(self, name: str) -> list[dict[str, Any]]:
        url = (
            f"{self.collection}/_apis/identities?searchFilter=General"
            f"&filterValue={quote(name)}&{API}"
        )
        return [found for found in self._call(url).get("value", []) if found]

    def project_scope(self, project: str) -> tuple[str, str]:
        """Return the project's group scope and the security identifier its groups start with."""
        found = self._search(f"[{project}]\\Project Valid Users")[0]
        sid = str(found["descriptor"]).split(";", 1)[1].rsplit("-", 5)[0]
        return str(found["properties"]["ScopeId"]["$value"]), sid

    def groups(self, scope: str) -> list[tuple[str, str, str, tuple[str, ...]]]:
        """Return each group of the scope: its id, descriptor, name, and its groups' descriptors."""
        found = self._call(f"{self.collection}/_apis/groups?scopeIds={scope}&{API}")["value"]
        ids = ",".join(str(g["id"]) for g in found)
        url = f"{self.collection}/_apis/identities?identityIds={ids}&queryMembership=Direct&{API}"
        member_of = {
            str(m["id"]): tuple(str(d) for d in m.get("memberOf") or [])
            for m in (self._call(url).get("value", []) if found else [])
            if m
        }
        return [
            (
                str(g["id"]),
                str(g["descriptor"]),
                str(g["properties"]["Account"]["$value"]),
                member_of.get(str(g["id"]), ()),
            )
            for g in found
        ]

    def group_members(self, ids: list[str]) -> dict[str, tuple[str, ...]]:
        """Return each group's direct members' descriptors by the group's id."""
        members: dict[str, tuple[str, ...]] = {}
        for start in range(0, len(ids), GROUPS):
            chunk = ",".join(ids[start : start + GROUPS])
            url = f"{self.collection}/_apis/identities?identityIds={chunk}"
            for found in self._call(f"{url}&queryMembership=Direct&{API}").get("value", []):
                if found:
                    members[str(found["id"])] = tuple(str(m) for m in found.get("members") or [])
        return members

    def accounts(self, descriptors: list[str]) -> dict[str, tuple[str, str]]:
        """Return each account's display name and unique name by its descriptor, a group left out.

        The display name is the person's own where they set one. The unique name is the domain
        and the account joined by a backslash, or the account alone where there is no domain.
        """
        accounts: dict[str, tuple[str, str]] = {}
        for start in range(0, len(descriptors), ACCOUNTS):
            chunk = ",".join(quote(d, safe="") for d in descriptors[start : start + ACCOUNTS])
            url = f"{self.collection}/_apis/identities?descriptors={chunk}&{API}"
            for found in self._call(url).get("value", []):
                if not found or found.get("isContainer"):
                    continue
                properties = found.get("properties") or {}
                domain = str((properties.get("Domain") or {}).get("$value") or "")
                account = str((properties.get("Account") or {}).get("$value") or "")
                shown = found.get("customDisplayName") or found["providerDisplayName"]
                unique = f"{domain}\\{account}" if domain else account
                accounts[str(found["descriptor"])] = (str(shown), unique)
        return accounts

    def make_group(self, scope: str, descriptor: str, name: str, description: str) -> str:
        """Make a group in the scope under the descriptor given; return its id."""

        def text(value: str) -> dict[str, str]:
            return {"$type": "System.String", "$value": value}

        group = {
            "descriptor": descriptor,
            "providerDisplayName": name,
            "isContainer": True,
            "properties": {"Account": text(name), "Description": text(description)},
        }
        body = {"scopeId": scope, "groups": [group]}
        return str(self._call(f"{self.collection}/_apis/groups?{API}", body)["value"][0]["id"])

    def add_member(self, group: str, member: str) -> None:
        """Make the member a member of the group."""
        url = (
            f"{self.collection}/_apis/identities/{group}/members/{member}?api-version=7.0-preview.1"
        )
        self._call(url, method="PUT")

    def identity_descriptor(self, name: str) -> str | None:
        """Return the descriptor of the identity of that display name, or None."""
        for found in self._search(name):
            shown = (found.get("customDisplayName"), found.get("providerDisplayName"))
            if any(str(s or "").casefold() == name.casefold() for s in shown):
                return str(found["descriptor"])
        return None

    def descriptor_names(self, descriptors: list[str]) -> dict[str, str]:
        """Return each identity's display name by its descriptor, a user's own where it has one."""
        names: dict[str, str] = {}
        for start in range(0, len(descriptors), ACCOUNTS):
            chunk = ",".join(quote(d, safe="") for d in descriptors[start : start + ACCOUNTS])
            url = f"{self.collection}/_apis/identities?descriptors={chunk}&{API}"
            for found in self._call(url).get("value", []):
                if found:
                    shown = found.get("customDisplayName") or found["providerDisplayName"]
                    names[str(found["descriptor"])] = str(shown)
        return names

    def acl(
        self, token: str, descriptors: list[str] | None = None
    ) -> dict[str, tuple[int, int, int]]:
        """Return each holder's allowed, denied, and effective permissions on the token."""
        chosen = (
            "&descriptors=" + ",".join(quote(d, safe="") for d in descriptors)
            if descriptors
            else ""
        )
        url = (
            f"{self.collection}/_apis/accesscontrollists/{GIT_SECURITY}?token={token}"
            f"{chosen}&includeExtendedInfo=true&{API}"
        )
        entries: dict[str, tuple[int, int, int]] = {}
        for found in self._call(url).get("value", []):
            for descriptor, ace in (found.get("acesDictionary") or {}).items():
                effective = (ace.get("extendedInfo") or {}).get("effectiveAllow", 0)
                entries[str(descriptor)] = (int(ace["allow"]), int(ace["deny"]), int(effective))
        return entries

    def grant(self, token: str, descriptor: str, bits: int) -> None:
        """Add the permissions to the holder's entry on the token, keeping its others."""
        body = {
            "token": token,
            "merge": True,
            "accessControlEntries": [{"descriptor": descriptor, "allow": bits, "deny": 0}],
        }
        self._call(f"{self.collection}/_apis/accesscontrolentries/{GIT_SECURITY}?{API}", body)

    def work_item_relations(self, work_item_id: int) -> dict[str, Any]:
        """Return the work item with its fields and its relations."""
        return self._call(
            f"{self.collection}/_apis/wit/workitems/{work_item_id}?$expand=relations&{API}"
        )


def clients_of(
    servers: Callable[[str], tuple[str, str]],
    secret: Callable[[str], str | None],
    bearer: bool = False,
) -> Callable[[str], "Client"]:
    """Return each repository's client, one for each collection and token, made when first asked.

    `servers` gives a repository's collection and token variable (`Settings.server_of`), and
    `secret` a variable's token. Outcomes: the repository's client; MissingToken naming the
    variable where it holds no token.
    """
    made: dict[tuple[str, str], Client] = {}

    def client(repository: str) -> Client:
        collection, variable = servers(repository)
        if (collection, variable) not in made:
            token = secret(variable)
            if not token:
                raise MissingToken(variable)
            made[(collection, variable)] = Client(collection, token, bearer=bearer)
        return made[(collection, variable)]

    return client


class MissingToken(Exception):
    """No token is held for a variable a repository's server needs; its name is the message."""
