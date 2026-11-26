"""Stand-ins for the server, built from the recorded fixtures."""

import json
from pathlib import Path
from typing import Any

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    """Return the parsed JSON fixture."""
    return json.loads((FIXTURES / name).read_text())


class FakeReader:
    """Answers the three calls from the fixtures, with revisions recorded for three items."""

    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = fixture("work-items.json")["value"]
        self.revs: dict[int, list[dict[str, Any]]] = {
            i: fixture(f"revisions-{i}.json")["value"] for i in (216, 217, 221)
        }
        self.calls: list[str] = []
        self.seeded: dict[int, dict[str, Any]] = {}
        self.created: list[dict[str, Any]] = []
        self.branches: dict[str, str] = {}
        self.relations: dict[int, list[tuple[str, str, str]]] = {}
        self.ref_commit: str | None = "abc123"
        self.refuse_numbers: dict[str, str] = {}
        self.fields: list[tuple[str, str]] = [
            ("Title", "System.Title"),
            ("Change Number", "Custom.ChangeNumber"),
            ("CR Number", "Custom.Number"),
            ("Kind", "Custom.Kind"),
            ("Priority", "Custom.Priority"),
            ("Site", "Custom.Site"),
        ]
        self.kinds: list[str] = ["Feature"]
        self.next_id = 1000
        self.code_commits: list[dict[str, Any]] = fixture("code/commits.json")["value"]
        self.branch_commits: dict[str, list[dict[str, Any]]] = {}
        self.branch_pull_requests: dict[str, list[dict[str, Any]]] = {}
        recorded = json.dumps(fixture("policies/configurations.json")["value"])
        self.policies: list[dict[str, Any]] = json.loads(
            recorded.replace("a5f7ca57-30eb-45b8-8c77-70a828fa37f2", "repo-id")
        )
        self.identities: dict[str, str] = {
            i["id"]: i["providerDisplayName"] for i in fixture("policies/identities.json")["value"]
        }
        self.definitions: dict[int, str] = {
            14: fixture("policies/build-definition-14.json")["name"]
        }
        self.pipeline_file = PIPELINE_FILE
        self.branch_files: dict[str, str | None] = {}
        self.reach: dict[str, list[str]] = {}
        self.code_history: dict[str, list[str]] = {}
        self.created_policies: list[dict[str, Any]] = []
        self.repositories: dict[str, dict[str, Any]] = {}
        self.code_pull_requests: list[dict[str, Any]] = fixture("code/pull-requests.json")["value"]
        self.code_links: dict[str, list[str]] = fixture("code/pull-request-work-items.json")
        self.code_votes: dict[str, list[dict[str, Any]]] = fixture(
            "code/pull-request-reviewers.json"
        )
        self.code_pr_commits: dict[str, list[str]] = fixture("code/pull-request-commits.json")
        self.code_threads: dict[str, list[dict[str, Any]]] = fixture(
            "code/pull-request-threads.json"
        )
        self.code_iterations: dict[str, list[str]] = fixture("code/pull-request-iterations.json")
        self.code_added: dict[tuple[str, str], list[str]] = {}
        self.code_by_id: dict[str, dict[str, Any]] = fixture("code/pull-request-by-id.json")
        self.code_tags: dict[str, Any] = fixture("code/tags.json")
        self.code_changes: dict[str, list[dict[str, Any]]] = fixture("code/commit-changes.json")
        self.people_groups: dict[str, list[str]] = {
            "Build Administrators": [],
            "Contributors": ["u;ana", "u;lee", "g;Example Team", "s;build"],
            "Example Team": ["u;ana"],
            "Readers": ["u;sam"],
        }
        self.people_accounts: dict[str, tuple[str, str]] = {
            "u;ana": ("Ana Diaz", "EXAMPLE\\ana.diaz"),
            "u;lee": ("Lee Park", "EXAMPLE\\lee.park"),
            "u;sam": ("Sam Roe", "EXAMPLE\\sam.roe"),
            "s;build": (
                "Example-Project Build Service",
                "Build\\0f0f0f0f-1111-2222-3333-444444444444",
            ),
        }

    def iterations(self, project: str) -> dict[str, Any]:
        self.calls.append("iterations")
        return dict(fixture("iterations.json"))

    def work_item_type_states(self, project: str, kind: str) -> list[dict[str, Any]]:
        self.calls.append(f"work_item_type_states {kind}")
        return list(fixture("work-item-type-states.json").get(kind, []))

    def pull_request(self, project: str, repository_id: str, pr: int) -> dict[str, Any]:
        self.calls.append(f"pull_request {pr}")
        every = [
            *self.code_pull_requests,
            *(p for b in self.branch_pull_requests.values() for p in b),
        ]
        listed = next(p for p in every if p["pullRequestId"] == pr)
        return dict(listed, **self.code_by_id.get(str(pr), {}))

    def add_pull_request(self, pr: int, source: str, target: str) -> None:
        """Put an active pull request on the server, as a developer would."""
        self.code_pull_requests.append(
            {
                "pullRequestId": pr,
                "status": "active",
                "title": f"Pull request {pr}",
                "sourceRefName": f"refs/heads/{source}",
                "targetRefName": f"refs/heads/{target}",
                "createdBy": {"displayName": "cm-lead"},
                "creationDate": "2026-10-10T20:00:00Z",
            }
        )

    def work_item_relations(self, work_item_id: int) -> dict[str, Any]:
        self.calls.append(f"work_item_relations {work_item_id}")
        items = {i["id"]: i for i in self.items}
        if work_item_id not in items:
            from cmkit import ado

            raise ado.ServerError(
                f"http://server/DefaultCollection answered 404 for {work_item_id}"
            )
        relations = [
            {"rel": rel, "url": url, "attributes": {"name": name}}
            for rel, url, name in self.relations.get(work_item_id, [])
        ]
        return {"id": work_item_id, "fields": items[work_item_id]["fields"], "relations": relations}

    def other(self, repository_id: str) -> dict[str, Any] | None:
        """Return the recorded answers of another code repository by its id, `id-<name>`."""
        if not repository_id.startswith("id-"):
            return None
        return self.repositories.get(repository_id[len("id-") :])

    def branch_names(self, project: str, repository_id: str) -> list[str]:
        self.calls.append("branch_names")
        other = self.other(repository_id)
        return list(other.get("branches", [])) if other else sorted(self.branch_commits)

    def commits(self, project: str, repository_id: str, branch: str) -> list[dict[str, Any]]:
        self.calls.append(f"commits {branch}")
        other = self.other(repository_id)
        if other and other.get("fault"):
            raise other["fault"]
        if not other and branch in self.branch_commits:
            return list(self.branch_commits[branch])
        return list(other.get("commits", [])) if other else self.code_commits

    def history(self, project: str, repository_id: str, commit: str) -> list[dict[str, Any]]:
        """Answer as the server lists the commits one commit reaches, its own id first."""
        self.calls.append(f"history {commit}")
        other = self.other(repository_id)
        known = other.get("history", {}) if other else self.code_history
        return [{"commitId": found} for found in known.get(commit, [])]

    def pull_requests(self, project: str, repository_id: str, target: str) -> list[dict[str, Any]]:
        self.calls.append(f"pull_requests {target}")
        other = self.other(repository_id)
        if not other and target in self.branch_pull_requests:
            return list(self.branch_pull_requests[target])
        return list(other.get("pull_requests", [])) if other else self.code_pull_requests

    def pull_request_work_items(self, project: str, repository_id: str, pr: int) -> list[int]:
        return [int(i) for i in self.code_links.get(str(pr), [])]

    def commit_changes(
        self, project: str, repository_id: str, commit_id: str
    ) -> list[dict[str, Any]]:
        self.calls.append(f"commit_changes {commit_id[:8]}")
        return self.code_changes.get(commit_id, [])

    def tags(self, project: str, repository_id: str) -> list[dict[str, Any]]:
        self.calls.append("tags")
        other = self.other(repository_id)
        refs: list[dict[str, Any]] = (
            other.get("tags", {}).get("refs", []) if other else self.code_tags["refs"]
        )
        return refs

    def annotated_tag(self, project: str, repository_id: str, object_id: str) -> dict[str, Any]:
        self.calls.append(f"annotated_tag {object_id[:8]}")
        tag: dict[str, Any] = self.code_tags["annotated"][object_id]
        return tag

    def tag_commits(self, project: str, repository_id: str, tag: str) -> list[dict[str, Any]]:
        self.calls.append(f"tag_commits {tag}")
        other = self.other(repository_id)
        commits = other.get("commits", []) if other else self.code_commits
        reached = (other.get("tags", {}) if other else self.code_tags)["commits"][tag]
        known = {c["commitId"]: c for c in commits}
        return [
            known.get(i, {"commitId": i, "committer": {"date": "2026-10-11T08:00:00Z"}})
            for i in reached
        ]

    def pull_request_reviewers(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        return self.code_votes.get(str(pr), [])

    def pull_request_commits(self, project: str, repository_id: str, pr: int) -> list[str]:
        return self.code_pr_commits.get(str(pr), [])

    def pull_request_threads(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        return self.code_threads.get(str(pr), [])

    def pull_request_iterations(self, project: str, repository_id: str, pr: int) -> list[str]:
        return self.code_iterations.get(str(pr), [])

    def commits_added(self, project: str, repository_id: str, before: str, after: str) -> list[str]:
        return self.code_added.get((before, after), [])

    def commit_reach(self, project: str, repository_id: str, commit: str) -> list[str]:
        if commit in self.reach:
            return list(self.reach[commit])
        ids = [str(c["commitId"]) for c in self.code_commits]
        return ids[ids.index(commit) :] if commit in ids else []

    def seed_feature(self, work_item_id: int, fields: dict[str, Any]) -> None:
        """Put a Feature on the server as if someone had created it by hand."""
        self.seeded[work_item_id] = fields

    def find_by_field(
        self, project: str, kind: str, name: str, values: list[str]
    ) -> dict[str, int]:
        self.calls.append("find_by_field")
        found: dict[str, int] = {}
        for work_item_id, fields in list(self.seeded.items()) + [
            (c["id"], c["fields"]) for c in self.created
        ]:
            value = fields.get(name)
            if value in values and value not in found:
                found[str(value)] = work_item_id
        return found

    def create_work_item(self, project: str, kind: str, fields: dict[str, Any]) -> int:
        from cmkit import ado

        self.calls.append("create_work_item")
        for value in fields.values():
            if str(value) in self.refuse_numbers:
                raise ado.ServerError(self.refuse_numbers[str(value)])
        self.next_id += 1
        self.created.append({"id": self.next_id, "type": kind, "fields": dict(fields)})
        return self.next_id

    def add_relation(self, work_item_id: int, rel: str, url: str, name: str) -> None:
        self.relations.setdefault(work_item_id, []).append((rel, url, name))

    def type_fields(self, project: str, kind: str) -> list[dict[str, Any]]:
        from cmkit.ado import NoWorkItemType

        if kind not in self.kinds:
            raise NoWorkItemType(f"Project {project} has no work item type {kind}")
        self.calls.append("type_fields")
        return [{"name": name, "referenceName": reference} for name, reference in self.fields]

    def repository(self, project: str, name: str) -> tuple[str, str]:
        return (f"id-{name}" if name in self.repositories else "repo-id", "proj-id")

    def policy_configurations(self, project: str) -> list[dict[str, Any]]:
        self.calls.append(f"policies {project}")
        return self.policies

    def identity_names(self, ids: list[str]) -> dict[str, str]:
        return {i: self.identities[i] for i in ids if i in self.identities}

    def build_definition_name(self, project: str, definition_id: int) -> str:
        return self.definitions[definition_id]

    def policy_types(self, project: str) -> list[dict[str, Any]]:
        return [
            {"id": p["type"]["id"], "displayName": p["type"]["displayName"]} for p in self.policies
        ] + [{"id": "merge-type", "displayName": "Require a merge strategy"}]

    def build_definition_id(self, project: str, name: str) -> int | None:
        return next((i for i, n in self.definitions.items() if n == name), None)

    def build_definition(self, project: str, name: str) -> dict[str, Any] | None:
        found = self.build_definition_id(project, name)
        if found is None:
            return None
        return {"id": found, "name": name, "process": {"yamlFilename": "cm-pipeline.yml"}}

    def file_text(self, project: str, repository_id: str, path: str, branch: str) -> str | None:
        if branch in self.branch_files:
            return self.branch_files[branch]
        return self.pipeline_file if path == "cm-pipeline.yml" else None

    def group_id(self, project: str, group: str) -> str | None:
        wanted = f"[{project}]\\{group}".casefold()
        return next((i for i, n in self.identities.items() if n.casefold() == wanted), None)

    def project_scope(self, project: str) -> tuple[str, str]:
        self.calls.append(f"project_scope {project}")
        return "scope-id", "S-1-9-1"

    def groups(self, scope: str) -> list[tuple[str, str, str, tuple[str, ...]]]:
        return [(f"id-{name}", f"g;{name}", name, ()) for name in self.people_groups]

    def group_members(self, ids: list[str]) -> dict[str, tuple[str, ...]]:
        return {i: tuple(self.people_groups[i.removeprefix("id-")]) for i in ids}

    def accounts(self, descriptors: list[str]) -> dict[str, tuple[str, str]]:
        return {d: self.people_accounts[d] for d in descriptors if d in self.people_accounts}

    def create_policy(self, project: str, body: dict[str, Any]) -> None:
        self.created_policies.append(body)

    def ref(self, project: str, repository_id: str, branch: str) -> str | None:
        if branch in self.branches:
            return self.branches[branch]
        if branch.isdigit():
            return None
        return self.ref_commit

    def create_branch(self, project: str, repository_id: str, name: str, commit: str) -> None:
        self.branches[name] = commit

    def remove(self, work_item_id: int) -> None:
        """Drop one item from the server, as a deletion would."""
        self.items = [i for i in self.items if i["id"] != work_item_id]
        self.revs.pop(work_item_id, None)

    def clear(self) -> None:
        """Leave the project with no work items."""
        self.items = []
        self.revs = {}

    def query_ids(self, project: str) -> list[int]:
        self.calls.append("query_ids")
        return [i["id"] for i in self.items]

    def work_items(self, ids: list[int], fields: list[str]) -> list[dict[str, Any]]:
        self.calls.append("work_items")
        self.fields_asked = list(fields)
        return [i for i in self.items if i["id"] in ids]

    def revisions(self, project: str, work_item_id: int) -> list[dict[str, Any]]:
        self.calls.append(f"revisions {work_item_id}")
        if work_item_id in self.revs:
            return self.revs[work_item_id]
        item = next(i for i in self.items if i["id"] == work_item_id)
        return [
            {"id": work_item_id, "rev": r, "fields": dict(item["fields"], **{"System.Rev": r})}
            for r in range(1, item["rev"] + 1)
        ]


class FakeClient:
    """Stands in for the server client inside the load command."""

    made: list["FakeClient"] = []
    failure: Exception | None = None
    prepare: Any = None

    def __init__(self, collection: str, token: str, bearer: bool = False) -> None:
        self.collection = collection
        self.token = token
        self.bearer = bearer
        self.threads: list[dict[str, Any]] = []
        self.reader = FakeReader()
        if FakeClient.prepare:
            FakeClient.prepare(self.reader)
        FakeClient.made.append(self)

    @classmethod
    def reset(cls) -> None:
        """Forget the clients made and any scripted failure or preparation."""
        cls.made = []
        cls.failure = None
        cls.prepare = None

    def query_ids(self, project: str) -> list[int]:
        if FakeClient.failure:
            raise FakeClient.failure
        return self.reader.query_ids(project)

    def work_items(self, ids: list[int], fields: list[str]) -> list[dict[str, Any]]:
        return self.reader.work_items(ids, fields)

    def revisions(self, project: str, work_item_id: int) -> list[dict[str, Any]]:
        return self.reader.revisions(project, work_item_id)

    def work_item_type_states(self, project: str, kind: str) -> list[dict[str, Any]]:
        return self.reader.work_item_type_states(project, kind)

    def iterations(self, project: str) -> dict[str, Any]:
        return self.reader.iterations(project)

    def find_by_field(
        self, project: str, kind: str, name: str, values: list[str]
    ) -> dict[str, int]:
        if FakeClient.failure:
            raise FakeClient.failure
        return self.reader.find_by_field(project, kind, name, values)

    def create_work_item(self, project: str, kind: str, fields: dict[str, Any]) -> int:
        return self.reader.create_work_item(project, kind, fields)

    def add_relation(self, work_item_id: int, rel: str, url: str, name: str) -> None:
        self.reader.add_relation(work_item_id, rel, url, name)

    def finding_threads(self, project: str, repository_id: str, pr: int) -> list[dict[str, Any]]:
        return self.threads

    def post_thread(
        self,
        project: str,
        repository_id: str,
        pr: int,
        content: str,
        path: str | None,
        line: int | None,
    ) -> None:
        self.threads.append({"status": "active", "comments": [{"content": content}]})

    def type_fields(self, project: str, kind: str) -> list[dict[str, Any]]:
        return self.reader.type_fields(project, kind)

    def repository(self, project: str, name: str) -> tuple[str, str]:
        return self.reader.repository(project, name)

    def ref(self, project: str, repository_id: str, branch: str) -> str | None:
        return self.reader.ref(project, repository_id, branch)

    def branch_names(self, project: str, repository_id: str) -> list[str]:
        return self.reader.branch_names(project, repository_id)

    def policy_configurations(self, project: str) -> list[dict[str, Any]]:
        if FakeClient.failure:
            raise FakeClient.failure
        return self.reader.policy_configurations(project)

    def identity_names(self, ids: list[str]) -> dict[str, str]:
        return self.reader.identity_names(ids)

    def build_definition_name(self, project: str, definition_id: int) -> str:
        return self.reader.build_definition_name(project, definition_id)

    def policy_types(self, project: str) -> list[dict[str, Any]]:
        return self.reader.policy_types(project)

    def build_definition_id(self, project: str, name: str) -> int | None:
        return self.reader.build_definition_id(project, name)

    def build_definition(self, project: str, name: str) -> dict[str, Any] | None:
        return self.reader.build_definition(project, name)

    def file_text(self, project: str, repository_id: str, path: str, branch: str) -> str | None:
        return self.reader.file_text(project, repository_id, path, branch)

    def group_id(self, project: str, group: str) -> str | None:
        return self.reader.group_id(project, group)

    def create_policy(self, project: str, body: dict[str, Any]) -> None:
        if FakeClient.failure:
            raise FakeClient.failure
        self.reader.create_policy(project, body)

    def create_branch(self, project: str, repository_id: str, name: str, commit: str) -> None:
        self.reader.create_branch(project, repository_id, name, commit)

    def commits(self, project: str, repository_id: str, branch: str) -> list[dict[str, Any]]:
        return self.reader.commits(project, repository_id, branch)

    def history(self, project: str, repository_id: str, commit: str) -> list[dict[str, Any]]:
        return self.reader.history(project, repository_id, commit)

    def pull_requests(self, project: str, repository_id: str, target: str) -> list[dict[str, Any]]:
        return self.reader.pull_requests(project, repository_id, target)

    def pull_request(self, project: str, repository_id: str, pr: int) -> dict[str, Any]:
        return self.reader.pull_request(project, repository_id, pr)

    def pull_request_work_items(self, project: str, repository_id: str, pr: int) -> list[int]:
        return self.reader.pull_request_work_items(project, repository_id, pr)

    def commit_changes(
        self, project: str, repository_id: str, commit_id: str
    ) -> list[dict[str, Any]]:
        return self.reader.commit_changes(project, repository_id, commit_id)

    def tags(self, project: str, repository_id: str) -> list[dict[str, Any]]:
        return self.reader.tags(project, repository_id)

    def annotated_tag(self, project: str, repository_id: str, object_id: str) -> dict[str, Any]:
        return self.reader.annotated_tag(project, repository_id, object_id)

    def tag_commits(self, project: str, repository_id: str, tag: str) -> list[dict[str, Any]]:
        return self.reader.tag_commits(project, repository_id, tag)

    def work_item_relations(self, work_item_id: int) -> dict[str, Any]:
        return self.reader.work_item_relations(work_item_id)

    def pull_request_reviewers(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        return self.reader.pull_request_reviewers(project, repository_id, pr)

    def pull_request_commits(self, project: str, repository_id: str, pr: int) -> list[str]:
        return self.reader.pull_request_commits(project, repository_id, pr)

    def pull_request_threads(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        return self.reader.pull_request_threads(project, repository_id, pr)

    def pull_request_iterations(self, project: str, repository_id: str, pr: int) -> list[str]:
        return self.reader.pull_request_iterations(project, repository_id, pr)

    def commits_added(self, project: str, repository_id: str, before: str, after: str) -> list[str]:
        return self.reader.commits_added(project, repository_id, before, after)

    def commit_reach(self, project: str, repository_id: str, commit: str) -> list[str]:
        return self.reader.commit_reach(project, repository_id, commit)

    def project_scope(self, project: str) -> tuple[str, str]:
        if FakeClient.failure:
            raise FakeClient.failure
        return self.reader.project_scope(project)

    def groups(self, scope: str) -> list[tuple[str, str, str, tuple[str, ...]]]:
        return self.reader.groups(scope)

    def group_members(self, ids: list[str]) -> dict[str, tuple[str, ...]]:
        return self.reader.group_members(ids)

    def accounts(self, descriptors: list[str]) -> dict[str, tuple[str, str]]:
        return self.reader.accounts(descriptors)


BENEATH = ("d4208c47", "252eb124", "0ad769a7")
PIPELINE_FILE = """trigger: none
steps:
  - script: $(CM_ENV)/bin/cm pipeline link --pull-request $(System.PullRequest.PullRequestId)
    displayName: Link the pull request to its change

  - script: $(CM_ENV)/bin/cm pipeline gate --commit $(Build.SourceVersion)
    displayName: Stop the build when the change is not approved
    env:
      CM_TOKEN: $(cm-token)
"""


def accept_beneath(
    folder: Path, branch: str = "DevMaster", workspace: str = "Demo", network: str = "north"
) -> None:
    """Write a decisions file that accepts the flagged rehearsal commits under pull request 34."""
    ids = [str(c["commitId"]) for c in FakeReader().code_commits]
    accepted = [
        {"commit": i, "by": "Dana Lead", "reason": "Reviewed", "at": "2026-10-11T00:00:00Z"}
        for i in ids
        if i.startswith(BENEATH)
    ]
    body = {
        "workspace": workspace,
        "network": network,
        "branch": branch,
        "controlled_from": None,
        "accepted": accepted,
    }
    (folder / "cm-decisions.json").write_text(json.dumps(body))
