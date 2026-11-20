"""The branch policies the server applies, compared with those the settings file states."""

from typing import Any

from cmkit.pipeline import policies
from cmkit.settings import Policies

BRANCH = "DevMaster"


def entry(ref: str | None = "refs/heads/DevMaster", kind: str = "Exact", repo: Any = "r-1") -> Any:
    found: dict[str, Any] = {"repositoryId": repo}
    if ref is not None:
        found |= {"refName": ref, "matchKind": kind}
    return found


def test_a_scope_naming_the_repository_and_the_branch_exactly_covers_it() -> None:
    assert policies.covers(entry(), "r-1", BRANCH)


def test_a_scope_naming_another_branch_or_another_repository_does_not_cover_it() -> None:
    assert not policies.covers(entry("refs/heads/main"), "r-1", BRANCH)
    assert not policies.covers(entry("refs/heads/DevMaster-old"), "r-1", BRANCH)
    assert not policies.covers(entry(repo="r-2"), "r-1", BRANCH)


def test_a_scope_with_a_prefix_the_branchs_ref_begins_with_covers_it() -> None:
    assert policies.covers(entry("refs/heads/", "Prefix"), "r-1", BRANCH)
    assert policies.covers(entry("refs/heads/Dev", "Prefix"), "r-1", BRANCH)
    assert not policies.covers(entry("refs/heads/release/", "Prefix"), "r-1", BRANCH)


def test_a_scope_with_no_repository_or_no_branch_covers_it() -> None:
    assert policies.covers(entry(repo=None), "r-1", BRANCH)
    assert policies.covers({"refName": "refs/heads/DevMaster", "matchKind": "Exact"}, "r-1", BRANCH)
    assert policies.covers(entry(None), "r-1", BRANCH)


REVIEWERS = "Minimum number of reviewers"
RELIED_ON = {
    "minimumApproverCount": 1,
    "creatorVoteCounts": False,
    "resetOnSourcePush": True,
    "blockLastPusherVote": True,
}


def found(
    kind: str,
    settings: dict[str, Any] | None = None,
    names: tuple[str, ...] = (),
    number: int = 1,
    enabled: bool = True,
    blocking: bool = True,
) -> policies.Branch:
    return policies.Branch(number, kind, enabled, blocking, settings or {}, names)


def results(stated: list[policies.Stated], branch: list[policies.Branch]) -> list[tuple[str, ...]]:
    compared = policies.compare("Repo", stated, branch)
    assert {r.repository for r in compared} <= {"Repo"}
    return [(r.policy, r.result, r.detail) for r in compared]


def test_the_stated_policies_are_the_kits_four_with_the_values_it_relies_on() -> None:
    from cmkit.settings import Policies

    assert policies.stated(Policies(build="pr build")) == [
        policies.Stated(REVIEWERS, "", RELIED_ON),
        policies.Stated("Work item linking", "", {}),
        policies.Stated("Build", "pr build", {}),
    ]


def test_the_teams_policies_are_stated_only_where_a_line_states_them() -> None:
    from cmkit.settings import Policies, RequiredReviewer

    stated = policies.stated(
        Policies(
            build="b",
            merge_strategy={"allowSquash": True},
            required_reviewers=[RequiredReviewer("Leads", ("/db/*",))],
        )
    )
    assert stated[3:] == [
        policies.Stated("Require a merge strategy", "", {"allowSquash": True}),
        policies.Stated(
            "Required reviewers",
            "Leads",
            {"filenamePatterns": ["/db/*"], "creatorVoteCounts": False},
        ),
    ]


def test_a_stated_policy_with_no_policy_of_its_kind_reads_absent() -> None:
    assert results([policies.Stated("Work item linking", "", {})], []) == [
        ("Work item linking", "absent", "")
    ]


def test_a_policy_on_blocking_and_equal_in_each_stated_setting_reads_present() -> None:
    server = found(REVIEWERS, {**RELIED_ON, "allowDownvotes": False, "scope": []})
    assert results([policies.Stated(REVIEWERS, "", RELIED_ON)], [server]) == [
        (REVIEWERS, "present", "")
    ]


def test_a_policy_that_differs_in_a_setting_reads_different_naming_both_values() -> None:
    server = found(REVIEWERS, {**RELIED_ON, "creatorVoteCounts": True, "resetOnSourcePush": False})
    assert results([policies.Stated(REVIEWERS, "", RELIED_ON)], [server]) == [
        (
            REVIEWERS,
            "different",
            "creatorVoteCounts true on the server, false in the settings file;"
            " resetOnSourcePush false on the server, true in the settings file",
        )
    ]


def test_a_policy_that_is_off_or_not_blocking_reads_different_naming_which() -> None:
    off = found("Work item linking", enabled=False, blocking=False)
    assert results([policies.Stated("Work item linking", "", {})], [off]) == [
        ("Work item linking", "different", "isEnabled false; isBlocking false")
    ]


def test_a_policy_that_is_a_candidate_for_no_stated_policy_reads_not_stated() -> None:
    other = found("Comment requirements", number=12)
    linking = found("Work item linking", number=9)
    assert results([policies.Stated("Work item linking", "", {})], [other, linking]) == [
        ("Work item linking", "present", ""),
        ("Comment requirements", "not stated", "policy 12"),
    ]


def test_a_build_is_a_candidate_only_where_its_pipelines_name_matches_ignoring_capitals() -> None:
    builds = [
        found("Build", names=("Nightly",), number=1),
        found("Build", names=("PR Build",), number=2),
    ]
    assert results([policies.Stated("Build", "pr build", {})], builds) == [
        ("Build pr build", "present", ""),
        ("Build Nightly", "not stated", "policy 1"),
    ]
    assert results([policies.Stated("Build", "other", {})], builds[1:]) == [
        ("Build other", "absent", ""),
        ("Build PR Build", "not stated", "policy 2"),
    ]


def test_a_required_reviewer_matches_its_group_by_name_and_its_paths_as_a_set() -> None:
    server = found(
        "Required reviewers",
        {"filenamePatterns": ["/b/*", "/a/*"], "creatorVoteCounts": True},
        names=("[Example-Project]\\Team Leads", "[Example-Project]\\Admins"),
    )
    leads = policies.Stated(
        "Required reviewers", "team leads", {"filenamePatterns": ["/a/*", "/b/*"]}
    )
    admins = policies.Stated(
        "Required reviewers", "[Example-Project]\\Admins", {"filenamePatterns": []}
    )
    assert results([leads, admins], [server]) == [
        ("Required reviewers team leads", "present", ""),
        (
            "Required reviewers [Example-Project]\\Admins",
            "different",
            'filenamePatterns ["/a/*", "/b/*"] on the server, [] in the settings file',
        ),
    ]


def test_a_required_reviewer_with_no_paths_matches_a_policy_with_none() -> None:
    server = found("Required reviewers", {}, names=("[P]\\Team Leads",))
    stated = policies.Stated("Required reviewers", "Team Leads", {"filenamePatterns": []})
    assert results([stated], [server]) == [("Required reviewers Team Leads", "present", "")]


def test_the_merge_strategy_compares_only_the_stated_lines_a_missing_one_reading_false() -> None:
    server = found("Require a merge strategy", {"allowSquash": True, "allowRebase": True})
    squash = policies.Stated("Require a merge strategy", "", {"allowSquash": True})
    assert results([squash], [server]) == [("Require a merge strategy", "present", "")]
    merge = policies.Stated("Require a merge strategy", "", {"allowNoFastForward": True})
    assert results([merge], [server]) == [
        (
            "Require a merge strategy",
            "different",
            "allowNoFastForward false on the server, true in the settings file",
        )
    ]


def test_the_exit_is_0_with_each_stated_policy_present_and_1_with_one_absent_or_different() -> None:
    def row(result: str) -> policies.Result:
        return policies.Result("Repo", "P", result, "")

    assert policies.exit_code([row("present"), row("not stated")]) == 0
    assert policies.exit_code([row("present"), row("absent")]) == 1
    assert policies.exit_code([row("different")]) == 1


def test_a_required_reviewers_policy_not_stated_names_its_groups() -> None:
    server = found("Required reviewers", {}, names=("[P]\\Team Leads", "[P]\\Admins"), number=10)
    assert results([], [server]) == [
        ("Required reviewers [P]\\Team Leads, [P]\\Admins", "not stated", "policy 10")
    ]


SCOPE = [{"repositoryId": "r-1", "refName": "refs/heads/DevMaster", "matchKind": "Exact"}]


def test_a_policy_body_is_on_blocking_scoped_to_the_branch_with_the_stated_settings() -> None:
    want = policies.Stated(policies.REVIEWERS, "", {"minimumApproverCount": 1})
    assert policies.body(want, "t-1", "r-1", BRANCH, None) == {
        "isEnabled": True,
        "isBlocking": True,
        "type": {"id": "t-1"},
        "settings": {"minimumApproverCount": 1, "scope": SCOPE},
    }


def test_a_build_body_names_the_pipeline_and_queues_on_each_update() -> None:
    want = policies.Stated(policies.BUILD, "checks", {})
    assert policies.body(want, "t-1", "r-1", BRANCH, 17)["settings"] == {
        "buildDefinitionId": 17,
        "queueOnSourceUpdateOnly": True,
        "manualQueueOnly": False,
        "displayName": None,
        "validDuration": 0,
        "scope": SCOPE,
    }


def test_a_required_reviewer_body_names_the_group_and_its_paths() -> None:
    want = policies.Stated(policies.REQUIRED, "DBA", {"filenamePatterns": ["/db/*"]})
    assert policies.body(want, "t-1", "r-1", BRANCH, "g-1")["settings"] == {
        "requiredReviewerIds": ["g-1"],
        "filenamePatterns": ["/db/*"],
        "scope": SCOPE,
    }


class Writer:
    """A server with a pipeline and a group, which records the policies made."""

    def __init__(self) -> None:
        self.made: list[dict[str, Any]] = []

    def policy_types(self, project: str) -> list[dict[str, Any]]:
        return [
            {"id": f"type-{name}", "displayName": name}
            for name in (policies.REVIEWERS, policies.LINKING, policies.BUILD, policies.REQUIRED)
        ]

    def build_definition_id(self, project: str, name: str) -> int | None:
        return 17 if name == "checks" else None

    def group_id(self, project: str, group: str) -> str | None:
        return "g-1" if group == "DBA" else None

    def create_policy(self, project: str, body: dict[str, Any]) -> None:
        self.made.append(body)

    def add_check(self, project: str, body: dict[str, Any]) -> None:
        self.made.append(body)

    def update_check(self, project: str, body: dict[str, Any]) -> None:
        self.made.append(body)


def test_an_absent_policy_is_added_and_reads_added() -> None:
    wanted = [
        policies.Stated(policies.LINKING, "", {}),
        policies.Stated(policies.BUILD, "checks", {}),
    ]
    rows = policies.compare("Example", wanted, [])
    writer = Writer()
    added = policies.add("Demo", wanted, rows, "r-1", BRANCH, writer)
    assert [(r.policy, r.result) for r in added] == [
        (policies.LINKING, policies.ADDED),
        ("Build checks", policies.ADDED),
    ]
    assert [m["type"]["id"] for m in writer.made] == ["type-Work item linking", "type-Build"]
    assert writer.made[1]["settings"]["buildDefinitionId"] == 17


def test_a_build_whose_pipeline_the_server_lacks_stays_absent_naming_it() -> None:
    wanted = [policies.Stated(policies.BUILD, "missing", {})]
    writer = Writer()
    added = policies.add(
        "Demo", wanted, policies.compare("Example", wanted, []), "r-1", BRANCH, writer
    )
    assert (added[0].result, added[0].detail) == (
        policies.ABSENT,
        "make the pipeline missing first",
    )
    assert writer.made == []


def test_a_required_reviewer_whose_group_the_server_lacks_stays_absent_naming_it() -> None:
    wanted = [policies.Stated(policies.REQUIRED, "Leads", {"filenamePatterns": []})]
    writer = Writer()
    added = policies.add(
        "Demo", wanted, policies.compare("Example", wanted, []), "r-1", BRANCH, writer
    )
    assert (added[0].result, added[0].detail) == (
        policies.ABSENT,
        "make the group [Demo]\\Leads first",
    )
    assert writer.made == []


def test_a_present_different_or_not_stated_policy_is_left_as_it_is() -> None:
    wanted = [policies.Stated(policies.REVIEWERS, "", {"minimumApproverCount": 2})]
    on = policies.Branch(1, policies.REVIEWERS, True, True, {"minimumApproverCount": 1}, ())
    other = policies.Branch(2, policies.LINKING, True, True, {}, ())
    rows = policies.compare("Example", wanted, [on, other])
    writer = Writer()
    assert policies.add("Demo", wanted, rows, "r-1", BRANCH, writer) == rows
    assert writer.made == []


def test_an_added_policy_does_not_fail_the_check() -> None:
    row = policies.Result("Example", policies.LINKING, policies.ADDED, "")
    assert policies.exit_code([row]) == 0


GATE = "  - script: cm pipeline gate --commit $(Build.SourceVersion)\n    displayName: Gate\n"


def test_a_pipeline_file_with_the_gate_step_reads_present() -> None:
    assert policies.gate_step("steps:\n" + GATE) == ("present", "")


def test_a_windows_step_that_runs_cm_exe_reads_present() -> None:
    text = 'steps:\n  - powershell: |\n      & "$(env)\\Scripts\\cm.exe" pipeline gate --commit x\n'
    assert policies.gate_step(text)[0] == "present"


def test_a_pipeline_file_with_no_gate_step_reads_absent() -> None:
    text = "steps:\n  - script: cm pipeline link --pull-request 3\n  # cm pipeline gate\n"
    assert policies.gate_step(text) == ("absent", "no step runs cm pipeline gate")


def test_a_gate_step_that_continues_on_error_reads_so() -> None:
    text = "steps:\n" + GATE + "    continueOnError: true\n  - script: echo next\n"
    assert policies.gate_step(text) == (
        "continues on error",
        "the step that runs cm pipeline gate has continueOnError: true",
    )


def test_a_later_steps_continue_on_error_leaves_the_gate_step_present() -> None:
    text = "steps:\n" + GATE + "  - script: echo next\n    continueOnError: true\n"
    assert policies.gate_step(text)[0] == "present"


def test_a_required_reviewer_group_does_not_count_the_authors_own_vote() -> None:
    from cmkit.settings import Policies, RequiredReviewer

    stated = policies.stated(Policies(required_reviewers=[RequiredReviewer("DBA", ("/db/*",))]))
    assert stated[-1] == policies.Stated(
        "Required reviewers", "DBA", {"filenamePatterns": ["/db/*"], "creatorVoteCounts": False}
    )


def test_a_required_reviewer_policy_that_counts_the_authors_vote_reads_different() -> None:
    server = found(
        "Required reviewers",
        {"filenamePatterns": ["/db/*"], "creatorVoteCounts": True},
        names=("[P]\\DBA",),
    )
    want = policies.Stated(
        "Required reviewers", "DBA", {"filenamePatterns": ["/db/*"], "creatorVoteCounts": False}
    )
    assert results([want], [server]) == [
        (
            "Required reviewers DBA",
            "different",
            "creatorVoteCounts true on the server, false in the settings file",
        )
    ]


def _reviewer_policy(group_id: str, ref: str = "refs/heads/main") -> dict[str, Any]:
    return {
        "id": 7,
        "type": {"displayName": "Required reviewers"},
        "isEnabled": True,
        "isBlocking": True,
        "settings": {
            "requiredReviewerIds": [group_id],
            "creatorVoteCounts": False,
            "scope": [entry(ref, repo="s-1")],
        },
    }


CM = {"g-1": "[CM-System]\\Configuration Management", "g-2": "[CM-System]\\Team Leads"}


def test_the_settings_repository_reads_present_with_the_cm_group_as_reviewer() -> None:
    rows = policies.settings_repository_rows(
        "CM-Settings", "s-1", "main", [_reviewer_policy("g-1")], CM, Policies()
    )
    assert rows == [
        policies.Result("CM-Settings", "Required reviewers Configuration Management", "present", "")
    ]


def test_the_settings_repository_reads_absent_without_the_cm_group() -> None:
    rows = policies.settings_repository_rows(
        "CM-Settings", "s-1", "main", [_reviewer_policy("g-2")], CM, Policies()
    )
    assert [r.result for r in rows] == ["absent"]


def test_a_reviewer_policy_on_another_branch_does_not_count() -> None:
    rows = policies.settings_repository_rows(
        "CM-Settings", "s-1", "main", [_reviewer_policy("g-1", "refs/heads/other")], CM, Policies()
    )
    assert [r.result for r in rows] == ["absent"]


def test_the_absent_cm_reviewer_of_the_settings_repository_is_added_with_write() -> None:
    class CmWriter(Writer):
        def group_id(self, project: str, group: str) -> str | None:
            return "g-1" if group == "Configuration Management" else None

    writer = CmWriter()
    rows = policies.settings_repository_rows("CM-Settings", "s-1", "main", [], CM, Policies())
    done = policies.add(
        "CM-System", [policies.settings_reviewer(Policies())], rows, "s-1", "main", writer
    )
    assert [r.result for r in done] == ["added"]
    assert writer.made[0]["settings"]["scope"][0]["repositoryId"] == "s-1"


def test_a_pipeline_that_extends_the_compliance_stage_runs_the_gate() -> None:
    text = "extends:\n  template: compliance/pipeline.yml@settings\n"
    assert policies.gate_step(text) == ("present", "the compliance stage runs it")


def _check(ref: str = "refs/tags/settings-4") -> dict[str, Any]:
    return {
        "id": 9,
        "type": {"name": "ExtendsCheck"},
        "settings": {
            "extendsChecks": [
                {
                    "repositoryName": "CM-System/CM-Settings",
                    "repositoryRef": ref,
                    "templatePath": "compliance/pipeline.yml",
                }
            ]
        },
    }


MAIN = "refs/heads/main"


def test_the_required_template_reads_present_where_the_check_names_the_settings_branch() -> None:
    row = policies.template_row("CM-Settings", "CM-System", [_check(MAIN)], MAIN)
    assert row == policies.Result(
        "CM-Settings",
        "Required template",
        "present",
        "compliance/pipeline.yml at refs/heads/main",
    )


def test_the_required_template_reads_absent_with_no_check() -> None:
    assert policies.template_row("CM-Settings", "CM-System", [], MAIN).result == "absent"


def test_the_required_template_reads_different_where_it_names_tags_alone() -> None:
    row = policies.template_row("CM-Settings", "CM-System", [_check()], MAIN)
    assert row.result == "different"
    assert "refs/tags/settings-4" in row.detail and MAIN in row.detail


def test_the_settings_branch_is_added_beside_the_tags_the_check_names() -> None:
    body = policies.with_ref(_check(), "CM-System", "CM-Settings", MAIN)
    refs = [c["repositoryRef"] for c in body["settings"]["extendsChecks"]]
    assert refs == ["refs/tags/settings-4", MAIN]


def test_the_required_template_body_names_the_stage_on_the_settings_branch() -> None:
    body = policies.template_check("CM-System", "CM-Settings", "p-1.r-1", MAIN)
    assert body["type"]["name"] == "ExtendsCheck"
    assert body["resource"] == {"type": "repository", "id": "p-1.r-1"}
    assert body["settings"]["extendsChecks"] == [
        {
            "repositoryType": "git",
            "repositoryName": "CM-System/CM-Settings",
            "repositoryRef": MAIN,
            "templatePath": "compliance/pipeline.yml",
        }
    ]


def test_the_settings_repository_is_checked_in_its_own_projects_run_alone() -> None:
    import dataclasses
    from pathlib import Path

    from cmkit import settings as settings_module

    joined = dataclasses.replace(
        settings_module.unstarted(Path("."), {}), layout="joined", settings_project="CM-System"
    )
    assert policies.reads_settings_repository(joined, "CM-System") is True
    assert policies.reads_settings_repository(joined, "Proto") is False
    single = dataclasses.replace(joined, layout="single")
    assert policies.reads_settings_repository(single, "CM-System") is False
