import base64
import json
import urllib.error
from typing import Any

import pytest

from cmkit import ado

COLLECTION = "http://server/DefaultCollection"


class Recorder:
    """A stand-in for urlopen that records requests and answers from a script."""

    def __init__(self, answers: list[Any]) -> None:
        self.answers = answers
        self.requests: list[Any] = []

    def __call__(self, request: Any, timeout: float = 0) -> Any:
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer

        class Response:
            def __enter__(self) -> "Response":
                return self

            def __exit__(self, *args: object) -> None:
                return None

            def read(self) -> bytes:
                return json.dumps(answer).encode()

        return Response()


def client(answers: list[Any], monkeypatch: pytest.MonkeyPatch) -> tuple[ado.Client, Recorder]:
    recorder = Recorder(answers)
    monkeypatch.setattr(ado, "urlopen", recorder)
    return ado.Client(COLLECTION, "secret-token"), recorder


def test_query_ids_posts_the_wiql_and_returns_the_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"workItems": [{"id": 3}, {"id": 5}]}], monkeypatch)
    assert c.query_ids("Example-Project") == [3, 5]
    request = rec.requests[0]
    assert request.full_url == f"{COLLECTION}/Example-Project/_apis/wit/wiql?api-version=7.0"
    assert request.get_method() == "POST"
    assert json.loads(request.data)["query"].startswith("SELECT [System.Id] FROM WorkItems")


def test_work_items_batches_ids_by_200_and_returns_the_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ids = list(range(1, 402))
    answers = [
        {"value": [{"id": i, "rev": 1, "fields": {"System.Id": i}} for i in chunk]}
        for chunk in (ids[:200], ids[200:400], ids[400:])
    ]
    c, rec = client(answers, monkeypatch)
    items = c.work_items(ids, ["System.Id"])
    assert [i["id"] for i in items] == ids
    assert len(rec.requests) == 3
    assert "ids=1%2C2%2C" in rec.requests[0].full_url or "ids=1,2," in rec.requests[0].full_url
    assert "fields=System.Id" in rec.requests[0].full_url
    assert rec.requests[0].get_method() == "GET"


def test_revisions_pages_with_top_and_skip_until_a_short_page(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    page = [{"id": 7, "rev": n, "fields": {}} for n in range(1, 201)]
    tail = [{"id": 7, "rev": 201, "fields": {}}]
    c, rec = client([{"value": page}, {"value": tail}], monkeypatch)
    revs = c.revisions("Example-Project", 7)
    assert [r["rev"] for r in revs] == list(range(1, 202))
    assert "$top=200" in rec.requests[0].full_url and "$skip=0" in rec.requests[0].full_url
    assert "$skip=200" in rec.requests[1].full_url


def test_revisions_read_each_revision_s_relations(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"value": []}], monkeypatch)
    c.revisions("Example-Project", 7)
    assert "$expand=relations" in rec.requests[0].full_url


def test_authorization_is_basic_with_an_empty_user_and_the_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"workItems": []}], monkeypatch)
    c.query_ids("Example-Project")
    header = rec.requests[0].get_header("Authorization")
    assert header == "Basic " + base64.b64encode(b":secret-token").decode()


def test_401_raises_credential_refused_and_a_connection_error_raises_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    refused = urllib.error.HTTPError(COLLECTION, 401, "Unauthorized", {}, None)  # type: ignore[arg-type]
    c, _ = client([refused], monkeypatch)
    with pytest.raises(ado.CredentialRefused) as caught:
        c.query_ids("Example-Project")
    assert COLLECTION in str(caught.value) and "401" in str(caught.value)
    c, _ = client([urllib.error.URLError("connection refused")], monkeypatch)
    with pytest.raises(ado.Unreachable) as caught2:
        c.query_ids("Example-Project")
    assert COLLECTION in str(caught2.value) and "connection refused" in str(caught2.value)
    c, _ = client([urllib.error.HTTPError(COLLECTION, 500, "Server Error", {}, None)], monkeypatch)  # type: ignore[arg-type]
    with pytest.raises(ado.ServerError):
        c.query_ids("Example-Project")


def test_find_by_field_posts_the_wiql_with_the_in_list_and_returns_number_to_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client(
        [
            {"workItems": [{"id": 300}, {"id": 301}]},
            {
                "value": [
                    {"id": 300, "fields": {"Custom.Number": "A-1"}},
                    {"id": 301, "fields": {"Custom.Number": "A-2"}},
                ]
            },
        ],
        monkeypatch,
    )
    found = c.find_by_field("Example-Project", "Feature", "Custom.Number", ["A-1", "A-2", "A-3"])
    assert found == {"A-1": 300, "A-2": 301}
    query = json.loads(rec.requests[0].data)["query"]
    assert "[System.WorkItemType] = 'Feature'" in query
    assert "[Custom.Number] IN ('A-1', 'A-2', 'A-3')" in query
    assert "fields=Custom.Number" in rec.requests[1].full_url


def test_create_work_item_posts_the_patch_document_with_the_content_type(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"id": 400, "rev": 1, "fields": {"System.Title": "A-1 Title"}}], monkeypatch)
    item_id = c.create_work_item(
        "Example-Project", "Feature", {"System.Title": "A-1 Title", "Custom.Number": "A-1"}
    )
    assert item_id == 400
    request = rec.requests[0]
    assert (
        request.full_url
        == f"{COLLECTION}/Example-Project/_apis/wit/workitems/$Feature?api-version=7.0"
    )
    assert request.get_header("Content-type") == "application/json-patch+json"
    assert json.loads(request.data) == [
        {"op": "add", "path": "/fields/System.Title", "value": "A-1 Title"},
        {"op": "add", "path": "/fields/Custom.Number", "value": "A-1"},
    ]


def test_ref_reads_the_commit_and_create_branch_posts_the_zeros_update(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client(
        [
            {"value": [{"name": "refs/heads/DevMaster", "objectId": "abc123"}]},
            {"value": [{"name": "refs/heads/400", "updateStatus": "succeeded", "success": True}]},
            {
                "value": [
                    {
                        "name": "refs/heads/401",
                        "updateStatus": "createBranchPermissionRequired",
                        "success": False,
                    }
                ]
            },
        ],
        monkeypatch,
    )
    assert c.ref("Example-Project", "repo-id", "DevMaster") == "abc123"
    assert "filter=heads/DevMaster" in rec.requests[0].full_url
    c.create_branch("Example-Project", "repo-id", "400", "abc123")
    assert json.loads(rec.requests[1].data) == [
        {"name": "refs/heads/400", "oldObjectId": "0" * 40, "newObjectId": "abc123"}
    ]
    with pytest.raises(ado.BranchRefused) as caught:
        c.create_branch("Example-Project", "repo-id", "401", "abc123")
    assert "createBranchPermissionRequired" in str(caught.value)


def test_add_relation_patches_the_artifact_link_with_the_branch_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"id": 400, "rev": 2}], monkeypatch)
    url = "vstfs:///Git/Ref/proj%2Frepo%2FGB400"
    c.add_relation(400, "ArtifactLink", url, "Branch")
    request = rec.requests[0]
    assert request.get_method() == "PATCH"
    assert request.full_url == f"{COLLECTION}/_apis/wit/workitems/400?api-version=7.0"
    assert json.loads(request.data) == [
        {
            "op": "add",
            "path": "/relations/-",
            "value": {"rel": "ArtifactLink", "url": url, "attributes": {"name": "Branch"}},
        }
    ]


def test_repository_and_project_id_read_the_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client(
        [{"id": "repo-id", "name": "Example-Project", "project": {"id": "proj-id"}}], monkeypatch
    )
    assert c.repository("Example-Project", "Example-Project") == ("repo-id", "proj-id")
    assert (
        rec.requests[0].full_url
        == f"{COLLECTION}/Example-Project/_apis/git/repositories/Example-Project?api-version=7.0"
    )


def test_commits_pages_the_branch_with_top_and_skip(monkeypatch: pytest.MonkeyPatch) -> None:
    page = [{"commitId": f"{n:040x}", "comment": "c"} for n in range(200)]
    c, rec = client(
        [{"value": page}, {"value": [{"commitId": "f" * 40, "comment": "last"}]}], monkeypatch
    )
    commits = c.commits("Example-Project", "repo-id", "DevMaster")
    assert len(commits) == 201
    assert "searchCriteria.itemVersion.version=DevMaster" in rec.requests[0].full_url
    assert "searchCriteria.$top=200" in rec.requests[0].full_url
    assert "searchCriteria.$skip=200" in rec.requests[1].full_url


def test_pull_requests_pages_with_status_all_and_the_target_branch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"value": [{"pullRequestId": 1}]}], monkeypatch)
    assert c.pull_requests("Example-Project", "repo-id", "DevMaster") == [{"pullRequestId": 1}]
    url = rec.requests[0].full_url
    assert "searchCriteria.status=all" in url
    assert "searchCriteria.targetRefName=refs/heads/DevMaster" in url
    assert "$top=200" in url and "$skip=0" in url


def test_pull_request_work_items_reviewers_and_commits_read_their_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client(
        [
            {"value": [{"id": "217"}]},
            {
                "value": [
                    {
                        "id": "u-1",
                        "displayName": "Lead",
                        "vote": 10,
                        "isRequired": True,
                        "votedFor": [{"id": "g-1", "displayName": "[Example-Project]\\Team Leads"}],
                    },
                    {
                        "id": "g-1",
                        "displayName": "[Example-Project]\\Team Leads",
                        "isContainer": True,
                    },
                ]
            },
            {"value": [{"commitId": "a" * 40}]},
        ],
        monkeypatch,
    )
    assert c.pull_request_work_items("Example-Project", "repo-id", 34) == [217]
    assert c.pull_request_reviewers("Example-Project", "repo-id", 34) == [
        {
            "id": "u-1",
            "displayName": "Lead",
            "vote": 10,
            "isRequired": True,
            "isContainer": False,
            "votedFor": ["[Example-Project]\\Team Leads"],
        },
        {
            "id": "g-1",
            "displayName": "[Example-Project]\\Team Leads",
            "vote": 0,
            "isRequired": False,
            "isContainer": True,
            "votedFor": [],
        },
    ]
    assert c.pull_request_commits("Example-Project", "repo-id", 34) == ["a" * 40]
    assert rec.requests[0].full_url.endswith("/pullRequests/34/workitems?api-version=7.0")
    assert rec.requests[1].full_url.endswith("/pullRequests/34/reviewers?api-version=7.0")
    assert "/pullRequests/34/commits?" in rec.requests[2].full_url


def test_work_item_relations_reads_the_item_with_expand_relations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client(
        [
            {
                "id": 219,
                "fields": {
                    "System.WorkItemType": "Feature",
                    "System.State": "New",
                    "System.Parent": None,
                },
                "relations": [
                    {
                        "rel": "ArtifactLink",
                        "url": "vstfs:///Git/Ref/x",
                        "attributes": {"name": "Branch"},
                    }
                ],
            }
        ],
        monkeypatch,
    )
    item = c.work_item_relations(219)
    assert item["fields"]["System.WorkItemType"] == "Feature"
    assert item["relations"][0]["attributes"]["name"] == "Branch"
    assert (
        rec.requests[0].full_url
        == f"{COLLECTION}/_apis/wit/workitems/219?$expand=relations&api-version=7.0"
    )


def test_the_commits_of_a_pull_request_are_read_page_by_page(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    full = {"value": [{"commitId": f"c{n}"} for n in range(1000)]}
    c, recorder = client([full, {"value": [{"commitId": "last"}]}], monkeypatch)
    assert len(c.pull_request_commits("P", "R", 7)) == 1001
    assert "$skip=1000" in recorder.requests[1].full_url
    c, recorder = client([full, {"value": [{"commitId": "last"}]}], monkeypatch)
    assert c.commits_added("P", "R", "a", "b")[-1] == "last"
    assert json.loads(recorder.requests[1].data)["$skip"] == 1000


def test_history_lists_the_commits_one_commit_reaches_with_that_commit_as_the_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reached = [{"commitId": f"{n:040x}"} for n in (4, 3, 1)]
    c, rec = client([{"value": reached}], monkeypatch)
    assert c.history("Example-Project", "repo-id", "4" * 40) == reached
    url = rec.requests[0].full_url
    assert f"searchCriteria.itemVersion.version={'4' * 40}" in url
    assert "searchCriteria.itemVersion.versionType=commit" in url


def test_pull_request_threads_give_each_threads_kind_first_author_and_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client(
        [
            {
                "value": [
                    {
                        "id": 218,
                        "publishedDate": "2026-10-21T22:48:08.383Z",
                        "properties": {"CodeReviewThreadType": {"$value": "VoteUpdate"}},
                        "comments": [{"author": {"id": "u-1"}, "content": "Lead voted 10"}],
                    },
                    {"id": 219, "publishedDate": "2026-10-21T22:48:13Z", "comments": []},
                ]
            }
        ],
        monkeypatch,
    )
    assert c.pull_request_threads("Example-Project", "repo-id", 149) == [
        {"kind": "VoteUpdate", "author": "u-1", "at": "2026-10-21T22:48:08.383Z"},
        {"kind": None, "author": None, "at": "2026-10-21T22:48:13Z"},
    ]
    assert rec.requests[0].full_url.endswith("/pullRequests/149/threads?api-version=7.0")


def test_pull_request_iterations_give_each_pushs_time(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client(
        [{"value": [{"id": 1, "createdDate": "2026-10-21T22:45:43Z"}, {"id": 2}]}],
        monkeypatch,
    )
    assert c.pull_request_iterations("Example-Project", "repo-id", 149) == ["2026-10-21T22:45:43Z"]
    assert rec.requests[0].full_url.endswith("/pullRequests/149/iterations?api-version=7.0")


def test_policy_configurations_give_the_projects_configurations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"count": 1, "value": [{"id": 9, "isEnabled": True}]}], monkeypatch)
    assert c.policy_configurations("Example-Project") == [{"id": 9, "isEnabled": True}]
    assert rec.requests[0].full_url.endswith(
        "/Example-Project/_apis/policy/configurations?api-version=7.0"
    )
    assert rec.requests[0].get_method() == "GET"


def test_identity_names_give_each_identitys_name_by_its_id(monkeypatch: pytest.MonkeyPatch) -> None:
    answer = {"value": [{"id": "g-1", "providerDisplayName": "[Example-Project]\\Team Leads"}]}
    c, rec = client([answer], monkeypatch)
    assert c.identity_names(["g-1", "g-2"]) == {"g-1": "[Example-Project]\\Team Leads"}
    assert rec.requests[0].full_url.endswith(
        "/DefaultCollection/_apis/identities?identityIds=g-1,g-2&api-version=7.0"
    )


def test_identity_names_of_no_identity_ask_the_server_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([], monkeypatch)
    assert c.identity_names([]) == {}
    assert rec.requests == []


def test_build_definition_name_gives_the_pipelines_name(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"id": 14, "name": "pull request build"}], monkeypatch)
    assert c.build_definition_name("Example-Project", 14) == "pull request build"
    assert rec.requests[0].full_url.endswith(
        "/Example-Project/_apis/build/definitions/14?api-version=7.0"
    )


def test_identity_names_leave_out_an_id_the_server_does_not_know(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answer = {"value": [None, {"id": "g-2", "providerDisplayName": "[P]\\Leads"}]}
    c, _ = client([answer], monkeypatch)
    assert c.identity_names(["g-1", "g-2"]) == {"g-2": "[P]\\Leads"}


def test_type_fields_asks_for_each_fields_allowed_values(monkeypatch: pytest.MonkeyPatch) -> None:
    found = [{"name": "CR Type", "referenceName": "Custom.CRType", "allowedValues": ["A", "B"]}]
    c, rec = client([{"value": found}], monkeypatch)
    assert c.type_fields("Example-Project", "Feature") == found
    assert "$expand=allowedValues" in rec.requests[0].full_url


PROCESS = f"{COLLECTION}/_apis/work/processes/p1"


@pytest.mark.parametrize(
    ("call", "answer", "url", "returned"),
    [
        (
            lambda c: c.project_process("Demo Project"),
            {"capabilities": {"processTemplate": {"templateTypeId": "p1"}}},
            f"{COLLECTION}/_apis/projects/Demo%20Project?includeCapabilities=true&api-version=7.0",
            "p1",
        ),
        (
            lambda c: c.process("p1"),
            {"name": "Agile"},
            f"{PROCESS}?$expand=projects&api-version=7.0",
            {"name": "Agile"},
        ),
        (
            lambda c: c.process_types("p1"),
            {"value": [{"name": "Bug"}]},
            f"{PROCESS}/workitemtypes?api-version=7.0",
            [{"name": "Bug"}],
        ),
        (
            lambda c: c.process_states("p1", "Demo.Bug"),
            {"value": [{"name": "New"}]},
            f"{PROCESS}/workitemtypes/Demo.Bug/states?api-version=7.0",
            [{"name": "New"}],
        ),
        (
            lambda c: c.process_fields("p1", "Demo.Bug"),
            {"value": [{"referenceName": "System.Title"}]},
            f"{PROCESS}/workitemtypes/Demo.Bug/fields?api-version=7.0",
            [{"referenceName": "System.Title"}],
        ),
        (
            lambda c: c.process_rules("p1", "Demo.Bug"),
            {"value": [{"name": "a rule"}]},
            f"{PROCESS}/workitemtypes/Demo.Bug/rules?api-version=7.0",
            [{"name": "a rule"}],
        ),
        (
            lambda c: c.fields(),
            {"value": [{"referenceName": "Custom.A"}]},
            f"{COLLECTION}/_apis/wit/fields?api-version=7.0",
            [{"referenceName": "Custom.A"}],
        ),
        (
            lambda c: c.layout("p1", "Demo.Bug"),
            {"pages": []},
            f"{PROCESS}/workitemtypes/Demo.Bug/layout?api-version=7.0",
            {"pages": []},
        ),
    ],
)
def test_the_process_reads_ask_the_processes_api(
    monkeypatch: pytest.MonkeyPatch, call: Any, answer: Any, url: str, returned: Any
) -> None:
    c, rec = client([answer], monkeypatch)
    assert call(c) == returned
    assert (rec.requests[0].full_url, rec.requests[0].get_method()) == (url, "GET")


def test_the_group_id_is_the_identity_the_server_names_with_the_project(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    found = {"value": [{"id": "g1", "providerDisplayName": "[Demo]\\Product Owners"}]}
    c, rec = client([found], monkeypatch)
    assert c.group_id("Demo", "Product Owners") == "g1"
    assert rec.requests[0].full_url == (
        f"{COLLECTION}/_apis/identities?searchFilter=General"
        "&filterValue=%5BDemo%5D%5CProduct%20Owners&queryMembership=None&api-version=7.0"
    )


def test_the_group_id_is_none_where_the_server_has_no_such_group(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, _ = client([{"value": []}], monkeypatch)
    assert c.group_id("Demo", "Product Owners") is None


@pytest.mark.parametrize(
    ("call", "url", "body"),
    [
        (
            lambda c: c.make_type("p1", "Service Change"),
            f"{PROCESS}/workitemtypes?api-version=7.0",
            {
                "name": "Service Change",
                "color": "f6546a",
                "icon": "icon_clipboard",
                "isDisabled": False,
            },
        ),
        (
            lambda c: c.add_state("p1", "Demo.Bug", "Approved", "Proposed"),
            f"{PROCESS}/workitemtypes/Demo.Bug/states?api-version=7.0",
            {"name": "Approved", "stateCategory": "Proposed", "color": "b2b2b2"},
        ),
        (
            lambda c: c.make_field("Design", "Custom.Design"),
            f"{COLLECTION}/_apis/wit/fields?api-version=7.0",
            {
                "name": "Design",
                "referenceName": "Custom.Design",
                "type": "string",
                "usage": "workItem",
            },
        ),
        (
            lambda c: c.add_field("p1", "Demo.Bug", "Custom.Design"),
            f"{PROCESS}/workitemtypes/Demo.Bug/fields?api-version=7.0",
            {"referenceName": "Custom.Design", "required": False, "readOnly": False},
        ),
        (
            lambda c: c.add_rule("p1", "Demo.Bug", "Approved", "g1"),
            f"{PROCESS}/workitemtypes/Demo.Bug/rules?api-version=7.0",
            {
                "name": "Only the approver group moves a change to Approved",
                "conditions": [
                    {"conditionType": "whenCurrentUserIsNotMemberOfGroup", "value": "g1"}
                ],
                "actions": [
                    {
                        "actionType": "disallowValue",
                        "targetField": "System.State",
                        "value": "Approved",
                    }
                ],
                "isDisabled": False,
            },
        ),
        (
            lambda c: c.add_control("p1", "Demo.Bug", "g9", "Custom.Design"),
            f"{PROCESS}/workitemtypes/Demo.Bug/layout/groups/g9/controls?api-version=7.0",
            {"id": "Custom.Design", "label": "Design", "visible": True, "readOnly": False},
        ),
    ],
)
def test_the_process_writes_post_their_bodies(
    monkeypatch: pytest.MonkeyPatch, call: Any, url: str, body: Any
) -> None:
    c, rec = client([{"referenceName": "Demo.Made", "id": "x"}], monkeypatch)
    call(c)
    request = rec.requests[0]
    assert (request.full_url, request.get_method()) == (url, "POST")
    assert json.loads(request.data) == body


BUG = {"referenceName": "Microsoft.Bug", "color": "CC293D", "icon": "icon_insect"}


def test_a_copy_takes_its_parents_color_and_icon_which_the_server_requires(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"value": [BUG]}, {"referenceName": "Demo.Bug"}], monkeypatch)
    c.copy_type("p1", "Microsoft.Bug")
    request = rec.requests[1]
    assert (request.full_url, request.get_method()) == (
        f"{PROCESS}/workitemtypes?api-version=7.0",
        "POST",
    )
    assert json.loads(request.data) == {
        "inheritsFrom": "Microsoft.Bug",
        "color": "CC293D",
        "icon": "icon_insect",
        "isDisabled": False,
    }


def test_a_copy_and_a_new_type_return_the_reference_name_the_server_gives(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, _ = client(
        [{"value": [BUG]}, {"referenceName": "Demo.Bug"}, {"referenceName": "Demo.Made"}],
        monkeypatch,
    )
    assert (c.copy_type("p1", "Microsoft.Bug"), c.make_type("p1", "Made")) == (
        "Demo.Bug",
        "Demo.Made",
    )


def test_a_form_group_is_made_on_the_page_and_section_and_its_id_returned(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"id": "g9"}], monkeypatch)
    assert (
        c.add_form_group("p1", "Demo.Bug", "page", "Section1", "Configuration management") == "g9"
    )
    request = rec.requests[0]
    assert request.full_url == (
        f"{PROCESS}/workitemtypes/Demo.Bug/layout/pages/page/sections/Section1/groups?api-version=7.0"
    )
    assert json.loads(request.data) == {"label": "Configuration management", "visible": True}


def test_the_policy_types_are_read_from_the_project(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"value": [{"id": "t", "displayName": "Build"}]}], monkeypatch)
    assert c.policy_types("Demo") == [{"id": "t", "displayName": "Build"}]
    assert rec.requests[0].full_url == f"{COLLECTION}/Demo/_apis/policy/types?api-version=7.0"


def test_a_policy_is_posted_to_the_configurations(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"id": 9}], monkeypatch)
    c.create_policy("Demo", {"isEnabled": True})
    request = rec.requests[0]
    assert (request.full_url, request.get_method()) == (
        f"{COLLECTION}/Demo/_apis/policy/configurations?api-version=7.0",
        "POST",
    )
    assert json.loads(request.data) == {"isEnabled": True}


def test_a_pipelines_id_is_found_by_its_name(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"value": [{"id": 17, "name": "Checks"}]}, {"value": []}], monkeypatch)
    assert c.build_definition_id("Demo", "checks") == 17
    assert c.build_definition_id("Demo", "other") is None
    assert rec.requests[0].full_url == (
        f"{COLLECTION}/Demo/_apis/build/definitions?name=checks&api-version=7.0"
    )


def test_a_files_text_is_read_on_the_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"content": "pool: Builders\n"}], monkeypatch)
    assert c.file_text("Demo", "r-1", "/cm-pipeline.yml", "cm") == "pool: Builders\n"
    assert rec.requests[0].full_url == (
        f"{COLLECTION}/Demo/_apis/git/repositories/r-1/items?path=/cm-pipeline.yml"
        "&versionDescriptor.version=cm&versionDescriptor.versionType=branch"
        "&includeContent=true&api-version=7.0"
    )


def test_a_file_the_branch_lacks_reads_none(monkeypatch: pytest.MonkeyPatch) -> None:
    missing = urllib.error.HTTPError("u", 404, "Not Found", {}, None)  # type: ignore[arg-type]
    c, _ = client([missing], monkeypatch)
    assert c.file_text("Demo", "r-1", "/cm-pipeline.yml", "cm") is None


def test_a_pools_queue_is_found_by_the_pools_name(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"value": [{"id": 5, "name": "Builders"}]}, {"value": []}], monkeypatch)
    assert c.queue_id("Demo", "Builders") == 5
    assert c.queue_id("Demo", "Other") is None
    assert rec.requests[0].full_url == (
        f"{COLLECTION}/Demo/_apis/distributedtask/queues?queueName=Builders&api-version=7.0"
    )


def test_the_iteration_list_is_read_as_a_tree_ten_levels_deep(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"name": "Demo", "children": []}], monkeypatch)
    assert c.iterations("Demo") == {"name": "Demo", "children": []}
    assert rec.requests[0].full_url == (
        f"{COLLECTION}/Demo/_apis/wit/classificationnodes/Iterations?$depth=10&api-version=7.0"
    )


def test_a_types_states_are_read_with_their_categories(monkeypatch: pytest.MonkeyPatch) -> None:
    states = [{"name": "Resolved", "category": "Resolved"}]
    c, rec = client([{"value": states}], monkeypatch)
    assert c.work_item_type_states("Demo", "User Story") == states
    assert rec.requests[0].full_url == (
        f"{COLLECTION}/Demo/_apis/wit/workitemtypes/User%20Story/states?api-version=7.0"
    )


def test_a_pipeline_is_read_whole_by_its_name(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"value": [{"id": 17, "name": "cm"}]}, {"id": 17, "process": {}}], monkeypatch)
    assert c.build_definition("Demo", "cm") == {"id": 17, "process": {}}
    assert (
        rec.requests[1].full_url == f"{COLLECTION}/Demo/_apis/build/definitions/17?api-version=7.0"
    )


def test_a_pipeline_the_project_lacks_reads_none(monkeypatch: pytest.MonkeyPatch) -> None:
    c, _ = client([{"value": []}], monkeypatch)
    assert c.build_definition("Demo", "cm") is None


def test_a_pipeline_is_made_on_the_file_branch_and_queue(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"id": 17}], monkeypatch)
    assert c.create_definition("Demo", "cm", "r-1", "cm", 5, "/cm-pipeline.yml") == 17
    request = rec.requests[0]
    assert request.full_url == f"{COLLECTION}/Demo/_apis/build/definitions?api-version=7.0"
    assert json.loads(request.data) == {
        "name": "cm",
        "repository": {"id": "r-1", "type": "TfsGit", "defaultBranch": "refs/heads/cm"},
        "process": {"type": 2, "yamlFilename": "/cm-pipeline.yml"},
        "queue": {"id": 5},
        "triggers": [
            {
                "triggerType": "continuousIntegration",
                "settingsSourceType": 2,
                "branchFilters": [],
                "pathFilters": [],
                "batchChanges": False,
                "maxConcurrentBuildsPerBranch": 1,
            }
        ],
    }


def test_a_pipeline_is_changed_by_putting_it_whole_at_its_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"id": 17, "revision": 3}], monkeypatch)
    c.update_definition("Demo", {"id": 17, "revision": 2, "triggers": []})
    request = rec.requests[0]
    assert (request.full_url, request.get_method()) == (
        f"{COLLECTION}/Demo/_apis/build/definitions/17?api-version=7.0",
        "PUT",
    )
    assert json.loads(request.data) == {"id": 17, "revision": 2, "triggers": []}


def test_a_pools_grant_is_read_and_given_with_the_preview_api(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"pipelines": []}, {"pipelines": [{"id": 17}]}], monkeypatch)
    assert c.pool_grant("Demo", 5) == {"pipelines": []}
    c.grant_pool("Demo", 5, 17)
    url = f"{COLLECTION}/Demo/_apis/pipelines/pipelinePermissions/queue/5?api-version=7.0-preview.1"
    assert [(r.full_url, r.get_method()) for r in rec.requests] == [(url, "GET"), (url, "PATCH")]
    assert json.loads(rec.requests[1].data) == {"pipelines": [{"id": 17, "authorized": True}]}


def test_a_tags_builds_and_a_builds_artifacts_and_items_read_their_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    items = {"value": [{"path": "drop/_manifest", "itemType": "folder"}]}
    c, rec = client([{"value": [{"id": 9}]}, {"value": [{"name": "drop"}]}, items], monkeypatch)
    assert c.tag_builds("Example-Project", "Release-1.0") == [{"id": 9}]
    assert c.build_artifacts("Example-Project", 9) == [{"name": "drop"}]
    assert c.container_items(14, "drop") == items["value"]
    assert [r.full_url for r in rec.requests] == [
        f"{COLLECTION}/Example-Project/_apis/build/builds?branchName=refs%2Ftags%2FRelease-1.0"
        "&queryOrder=queueTimeDescending&api-version=7.0",
        f"{COLLECTION}/Example-Project/_apis/build/builds/9/artifacts?api-version=7.0",
        f"{COLLECTION}/_apis/resources/Containers/14?itemPath=drop&api-version=7.0-preview",
    ]


@pytest.mark.parametrize("encoding", ["gzip", ""])
def test_a_container_file_is_read_as_bytes_and_unzipped_where_the_server_zipped_it(
    monkeypatch: pytest.MonkeyPatch, encoding: str
) -> None:
    import gzip

    body = b'{"spdxVersion": "SPDX-2.2"}'
    sent = gzip.compress(body) if encoding else body
    requests: list[Any] = []

    class Response:
        headers = {"Content-Encoding": encoding} if encoding else {}

        def __enter__(self) -> "Response":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return sent

    def opened(request: Any, timeout: float = 0) -> Response:
        requests.append(request)
        return Response()

    monkeypatch.setattr(ado, "urlopen", opened)
    c = ado.Client(COLLECTION, "secret-token")
    assert c.container_file(14, "drop/_manifest/spdx_2.2/manifest.spdx.json") == body
    assert requests[0].get_header("Accept") == "application/octet-stream"
    assert requests[0].full_url == (
        f"{COLLECTION}/_apis/resources/Containers/14"
        "?itemPath=drop%2F_manifest%2Fspdx_2.2%2Fmanifest.spdx.json&api-version=7.0-preview"
    )


def test_project_scope_reads_the_projects_valid_users_group(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    found = {
        "providerDisplayName": "[Example-Project]\\Project Valid Users",
        "descriptor": "Microsoft.TeamFoundation.Identity;S-1-9-10-20-30-40-50-0-0-0-0-3",
        "properties": {"ScopeId": {"$type": "System.Guid", "$value": "scope-id"}},
    }
    c, rec = client([{"value": [found]}], monkeypatch)
    assert c.project_scope("Example-Project") == ("scope-id", "S-1-9-10-20-30-40-50")
    assert "filterValue=%5BExample-Project%5D%5CProject%20Valid%20Users" in rec.requests[0].full_url


def test_groups_list_the_scopes_groups_with_their_names_and_memberships(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    group = {
        "id": "g-1",
        "descriptor": "d;g-1",
        "properties": {"Account": {"$type": "System.String", "$value": "DBA"}},
    }
    c, rec = client(
        [{"value": [group]}, {"value": [{"id": "g-1", "memberOf": ["d;contributors"]}]}],
        monkeypatch,
    )
    assert c.groups("scope-id") == [("g-1", "d;g-1", "DBA", ("d;contributors",))]
    assert rec.requests[0].full_url.endswith("/_apis/groups?scopeIds=scope-id&api-version=7.0")
    assert rec.requests[1].full_url.endswith(
        "/_apis/identities?identityIds=g-1&queryMembership=Direct&api-version=7.0"
    )


def test_make_group_posts_the_group_in_the_scope_and_returns_its_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"value": [{"id": "new-id"}]}], monkeypatch)
    assert c.make_group("scope-id", "d;new", "DBA", "The DBA group") == "new-id"
    request = rec.requests[0]
    assert request.full_url.endswith("/_apis/groups?api-version=7.0")
    text = {"$type": "System.String", "$value": "DBA"}
    assert json.loads(request.data) == {
        "scopeId": "scope-id",
        "groups": [
            {
                "descriptor": "d;new",
                "providerDisplayName": "DBA",
                "isContainer": True,
                "properties": {
                    "Account": text,
                    "Description": {"$type": "System.String", "$value": "The DBA group"},
                },
            }
        ],
    }


def test_add_member_puts_the_member_in_the_group(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([True], monkeypatch)
    c.add_member("c-id", "g-id")
    request = rec.requests[0]
    assert request.get_method() == "PUT"
    assert request.full_url.endswith(
        "/_apis/identities/c-id/members/g-id?api-version=7.0-preview.1"
    )


def test_identity_descriptor_finds_the_user_by_its_display_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    found = {
        "descriptor": "Microsoft.TeamFoundation.ServiceIdentity;h:Build:p",
        "providerDisplayName": "p",
        "customDisplayName": "Example-Project Build Service (DefaultCollection)",
    }
    c, _ = client([{"value": [found]}], monkeypatch)
    name = "Example-Project Build Service (DefaultCollection)"
    assert c.identity_descriptor(name) == found["descriptor"]
    c, _ = client([{"value": []}], monkeypatch)
    assert c.identity_descriptor(name) is None


def test_descriptor_names_give_the_display_name_or_the_users_own(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answer = {
        "value": [
            {"descriptor": "d;1", "providerDisplayName": "[P]\\Readers"},
            {"descriptor": "d;2", "providerDisplayName": "p", "customDisplayName": "P Build"},
            None,
        ]
    }
    c, rec = client([answer], monkeypatch)
    assert c.descriptor_names(["d;1", "d;2", "d;3"]) == {"d;1": "[P]\\Readers", "d;2": "P Build"}
    assert "descriptors=d%3B1,d%3B2,d%3B3" in rec.requests[0].full_url


def test_acl_reads_each_holders_entry_on_the_token(monkeypatch: pytest.MonkeyPatch) -> None:
    aces = {
        "d;1": {
            "descriptor": "d;1",
            "allow": 34,
            "deny": 0,
            "extendedInfo": {"effectiveAllow": 50},
        },
        "d;2": {"descriptor": "d;2", "allow": 0, "deny": 8, "extendedInfo": {}},
    }
    c, rec = client([{"value": [{"token": "repoV2/p/r", "acesDictionary": aces}]}], monkeypatch)
    assert c.acl("repoV2/p/r", ["d;1", "d;2"]) == {"d;1": (34, 0, 50), "d;2": (0, 8, 0)}
    url = rec.requests[0].full_url
    assert "/_apis/accesscontrollists/2e9eb7ed-3c0a-47d4-87c1-0ffdd275fd87?token=repoV2/p/r" in url
    assert "&descriptors=d%3B1,d%3B2&includeExtendedInfo=true" in url


def test_acl_of_a_token_with_no_list_is_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    c, _ = client([{"value": []}], monkeypatch)
    assert c.acl("repoV2/p") == {}


def test_grant_merges_the_permissions_into_the_holders_entry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"value": []}], monkeypatch)
    c.grant("repoV2/p/r", "d;1", 34)
    request = rec.requests[0]
    assert request.full_url.endswith(
        "/_apis/accesscontrolentries/2e9eb7ed-3c0a-47d4-87c1-0ffdd275fd87?api-version=7.0"
    )
    assert json.loads(request.data) == {
        "token": "repoV2/p/r",
        "merge": True,
        "accessControlEntries": [{"descriptor": "d;1", "allow": 34, "deny": 0}],
    }


def test_group_members_gives_each_groups_direct_members_by_the_groups_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    found = [{"id": "g-1", "members": ["u;ana", "g;team"]}, {"id": "g-2", "members": []}]
    c, rec = client([{"value": found}], monkeypatch)
    assert c.group_members(["g-1", "g-2"]) == {"g-1": ("u;ana", "g;team"), "g-2": ()}
    assert rec.requests[0].get_method() == "GET"
    assert rec.requests[0].full_url.endswith(
        "/_apis/identities?identityIds=g-1,g-2&queryMembership=Direct&api-version=7.0"
    )


def test_group_members_asks_for_fifty_groups_in_a_request_and_nothing_for_no_group(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ids = [f"g-{n}" for n in range(51)]
    answers = [
        {"value": [{"id": i, "members": []} for i in ids[:50]]},
        {"value": [{"id": ids[50], "members": ["u;ana"]}]},
    ]
    c, rec = client(answers, monkeypatch)
    assert c.group_members(ids)["g-50"] == ("u;ana",)
    assert len(rec.requests) == 2
    assert c.group_members([]) == {} and len(rec.requests) == 2


def _identity(descriptor: str, shown: str, **properties: str) -> dict[str, Any]:
    return {
        "descriptor": descriptor,
        "providerDisplayName": shown,
        "properties": {
            name: {"$type": "System.String", "$value": value} for name, value in properties.items()
        },
    }


def test_accounts_gives_each_members_display_name_and_unique_name_and_leaves_out_a_group(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ana = _identity("u;ana", "Ana Diaz", Domain="EXAMPLE", Account="ana.diaz", Mail="a@example.com")
    team = {**_identity("g;team", "[Demo]\\Team", Account="Team"), "isContainer": True}
    c, rec = client([{"value": [ana, team, None]}], monkeypatch)
    assert c.accounts(["u;ana", "g;team", "u;gone"]) == {"u;ana": ("Ana Diaz", "EXAMPLE\\ana.diaz")}
    assert rec.requests[0].get_method() == "GET"
    assert rec.requests[0].full_url.endswith(
        "/_apis/identities?descriptors=u%3Bana,g%3Bteam,u%3Bgone&api-version=7.0"
    )


def test_an_accounts_display_name_is_the_one_the_person_set_where_there_is_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lee = {**_identity("u;lee", "Park, Lee", Domain="EXAMPLE", Account="lee.park")}
    lee["customDisplayName"] = "Lee Park"
    c, _ = client([{"value": [lee]}], monkeypatch)
    assert c.accounts(["u;lee"]) == {"u;lee": ("Lee Park", "EXAMPLE\\lee.park")}


def test_an_account_with_no_domain_has_its_account_alone_as_its_unique_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, _ = client([{"value": [_identity("u;sam", "Sam Roe", Account="sam.roe")]}], monkeypatch)
    assert c.accounts(["u;sam"]) == {"u;sam": ("Sam Roe", "sam.roe")}


def test_accounts_asks_for_twenty_descriptors_in_a_request_and_nothing_for_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    descriptors = [f"u;{n}" for n in range(21)]
    answers = [{"value": []}, {"value": [_identity("u;20", "Kim Vale", Account="kim.vale")]}]
    c, rec = client(answers, monkeypatch)
    assert c.accounts(descriptors) == {"u;20": ("Kim Vale", "kim.vale")}
    assert len(rec.requests) == 2
    assert c.accounts([]) == {} and len(rec.requests) == 2


def test_descriptor_names_ask_for_twenty_holders_in_a_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    holders = [f"d;{n}" for n in range(45)]
    answers = [
        {"value": [{"descriptor": d, "providerDisplayName": f"Holder {d}"} for d in chunk]}
        for chunk in (holders[:20], holders[20:40], holders[40:])
    ]
    c, rec = client(answers, monkeypatch)
    names = c.descriptor_names(holders)
    assert len(names) == 45 and names["d;44"] == "Holder d;44"
    asked = [r.full_url.split("descriptors=")[1].split("&")[0].count(",") + 1 for r in rec.requests]
    assert asked == [20, 20, 5]


def test_repository_list_gives_each_name_and_default_branch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client(
        [{"value": [{"name": "A", "defaultBranch": "refs/heads/main"}, {"name": "B"}]}],
        monkeypatch,
    )
    assert c.repository_list("P") == [("A", "main")]
    assert rec.requests[0].full_url == f"{COLLECTION}/P/_apis/git/repositories?api-version=7.0"


def test_groups_named_gives_each_group_of_that_name_with_its_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answer = {
        "value": [
            {"id": "g-1", "isContainer": True, "providerDisplayName": "[P]\\Team Leads"},
            {"id": "u-1", "isContainer": False, "providerDisplayName": "Team Leads Bot"},
            {"id": "g-2", "isContainer": True, "providerDisplayName": "[Q]\\Team Leads"},
            {"id": "g-3", "isContainer": True, "providerDisplayName": "[Q]\\Team Leads Old"},
        ]
    }
    c, rec = client([answer], monkeypatch)
    assert c.groups_named("Team Leads") == [("[P]\\Team Leads", "g-1"), ("[Q]\\Team Leads", "g-2")]
    assert "searchFilter=General" in rec.requests[0].full_url


def test_people_in_counts_the_people_of_a_groups_expanded_membership(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client(
        [
            {"value": [{"id": "g-1", "members": ["d-1", "d-2", "d-3"]}]},
            {
                "value": [
                    {"descriptor": "d-1", "isContainer": False, "providerDisplayName": "A"},
                    {"descriptor": "d-2", "isContainer": True, "providerDisplayName": "G"},
                    {"descriptor": "d-3", "isContainer": False, "providerDisplayName": "B"},
                ]
            },
        ],
        monkeypatch,
    )
    assert c.people_in("g-1") == 2
    assert "queryMembership=Expanded" in rec.requests[0].full_url


def test_people_in_reads_0_for_a_group_with_no_member(monkeypatch: pytest.MonkeyPatch) -> None:
    c, _ = client([{"value": [{"id": "g-1", "members": []}]}], monkeypatch)
    assert c.people_in("g-1") == 0


def test_branch_builds_gives_the_newest_build_ids_of_a_branch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"value": [{"id": 9}, {"id": 7}]}], monkeypatch)
    assert c.branch_builds("P", 386, "Dev") == [9, 7]
    assert "definitions=386" in rec.requests[0].full_url
    assert "branchName=refs%2Fheads%2FDev" in rec.requests[0].full_url


def test_gate_settings_reads_the_settings_table_of_a_builds_gate_evidence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, _ = client(
        [
            {"value": [{"name": "cm-evidence", "resource": {"data": "#/3282/cm-evidence"}}]},
            {"value": [{"path": "cm-evidence"}, {"path": "cm-evidence/gate-a-1.json"}]},
            {"settings": {"definition_version": "4", "compliance_tag": "none"}},
        ],
        monkeypatch,
    )
    assert c.gate_settings("P", 9) == {"definition_version": "4", "compliance_tag": "none"}


def test_gate_settings_is_none_for_a_build_with_no_evidence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, _ = client([{"value": []}], monkeypatch)
    assert c.gate_settings("P", 9) is None


def test_checks_reads_a_resources_checks_with_their_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    c, rec = client([{"value": [{"id": 9}]}], monkeypatch)
    assert c.checks("P", "repository", "p.r") == [{"id": 9}]
    assert "resourceType=repository&resourceId=p.r&$expand=settings" in rec.requests[0].full_url


def test_add_check_posts_the_body(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"id": 9}], monkeypatch)
    c.add_check("P", {"type": {"name": "ExtendsCheck"}})
    assert rec.requests[0].get_method() == "POST"
    assert json.loads(rec.requests[0].data) == {"type": {"name": "ExtendsCheck"}}


def test_update_check_saves_the_check_by_its_id(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"id": 9}], monkeypatch)
    c.update_check("P", {"id": 9, "settings": {}})
    assert rec.requests[0].get_method() == "PATCH"
    assert "/checks/configurations/9?" in rec.requests[0].full_url


def test_post_thread_anchors_a_comment_to_a_files_line(monkeypatch: pytest.MonkeyPatch) -> None:
    c, rec = client([{"id": 1}, {"id": 2}], monkeypatch)
    c.post_thread("P", "r", 7, "text", "/src/a.py", 3)
    c.post_thread("P", "r", 7, "general", None, None)
    anchored = json.loads(rec.requests[0].data)
    assert anchored["threadContext"]["filePath"] == "/src/a.py"
    assert anchored["threadContext"]["rightFileStart"] == {"line": 3, "offset": 1}
    assert "threadContext" not in json.loads(rec.requests[1].data)


def test_finding_threads_reads_each_thread(monkeypatch: pytest.MonkeyPatch) -> None:
    c, _ = client([{"value": [{"id": 1, "status": "closed"}]}], monkeypatch)
    assert c.finding_threads("P", "r", 7) == [{"id": 1, "status": "closed"}]


def test_a_build_identitys_token_signs_in_as_a_bearer(monkeypatch: pytest.MonkeyPatch) -> None:
    recorder = Recorder([{"value": []}])
    monkeypatch.setattr(ado, "urlopen", recorder)
    ado.Client(COLLECTION, "job-token", bearer=True).finding_threads("P", "r", 7)
    assert recorder.requests[0].get_header("Authorization") == "Bearer job-token"


def test_a_folders_files_are_listed_on_the_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    listing = {
        "value": [
            {"path": "/cm-decisions", "isFolder": True},
            {"path": "/cm-decisions/acceptance-a-1.json", "gitObjectType": "blob"},
            {"path": "/cm-decisions/excerpt-mark-b.json", "gitObjectType": "blob"},
        ]
    }
    c, rec = client([listing], monkeypatch)
    assert c.folder_files("Demo", "r-1", "/cm-decisions", "main") == [
        "/cm-decisions/acceptance-a-1.json",
        "/cm-decisions/excerpt-mark-b.json",
    ]
    assert rec.requests[0].full_url == (
        f"{COLLECTION}/Demo/_apis/git/repositories/r-1/items?scopePath=/cm-decisions"
        "&recursionLevel=OneLevel&versionDescriptor.version=main"
        "&versionDescriptor.versionType=branch&api-version=7.0"
    )


def test_a_folder_the_branch_lacks_lists_no_file(monkeypatch: pytest.MonkeyPatch) -> None:
    missing = urllib.error.HTTPError("u", 404, "Not Found", {}, None)  # type: ignore[arg-type]
    c, _ = client([missing], monkeypatch)
    assert c.folder_files("Demo", "r-1", "/cm-decisions", "main") == []
