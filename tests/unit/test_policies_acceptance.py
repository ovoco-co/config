"""The acceptance scenarios of checking the integration branch's policies."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit.pipeline import policies
from tests.fakes import FakeClient, FakeReader

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\n'
    'project = "Example-Project"\n'
    '[code]\nrepository = "Example"\nintegration_branch = "DevMaster"\n'
)
POLICIES = '[policies]\nbuild = "example-project-atc-wheels"\n'
RELIED_ON = {"creatorVoteCounts": False, "resetOnSourcePush": True, "blockLastPusherVote": True}


@pytest.fixture(autouse=True)
def fake_server(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(policies, "Client", FakeClient)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    FakeClient.reset()
    yield
    FakeClient.reset()


def reviewers_as_stated(reader: FakeReader) -> None:
    """Give the recorded Minimum number of reviewers policy the settings the kit relies on."""
    for policy in reader.policies:
        if policy["type"]["displayName"] == "Minimum number of reviewers":
            policy["settings"] |= RELIED_ON


def run(
    folder: Path, lines: str, capsys: pytest.CaptureFixture[str], *more: str
) -> tuple[int, str]:
    (folder / "settings.toml").write_text(WORKSPACE + lines)
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), *more, "pipeline", "policies"])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def row(out: str, policy: str) -> str:
    return next(line for line in out.splitlines() if f"  {policy}  " in f"  {line}  ")


def test_the_reviewer_policy_as_stated_reads_present_and_the_check_exits_0(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = reviewers_as_stated
    code, out = run(tmp_path, POLICIES, capsys)
    assert code == 0
    assert "present" in row(out, "Minimum number of reviewers")
    assert "present" in row(out, "Build example-project-atc-wheels")


def test_the_creators_vote_counting_reads_different_with_both_values_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, POLICIES, capsys)
    assert code == 1
    line = row(out, "Minimum number of reviewers")
    assert "different" in line
    assert "creatorVoteCounts true on the server, false in the settings file" in line


def test_squash_stated_with_no_merge_strategy_policy_reads_absent_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = reviewers_as_stated
    code, out = run(tmp_path, POLICIES + "allow_squash = true\n", capsys)
    assert code == 1
    assert "absent" in row(out, "Require a merge strategy")


def test_no_policies_section_is_refused_with_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, "", capsys)
    assert code == 2
    assert "Settings file names no policies section" in out


def test_a_required_reviewer_group_the_branchs_policy_names_is_found_and_its_author_vote_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = POLICIES + '[[policies.required_reviewers]]\ngroup = "Project Administrators"\n'
    _, out = run(tmp_path, lines, capsys)
    line = row(out, "Required reviewers Project Administrators")
    assert "different" in line
    assert "creatorVoteCounts true on the server, false in the settings file" in line


def test_each_repository_the_settings_file_names_is_checked_on_its_own_branch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '[code.repositories]\n"History" = "main"\n' + POLICIES
    )
    capsys.readouterr()
    assert cli.main(["--workspace", str(tmp_path), "--json", "pipeline", "policies"]) == 1
    rows: list[dict[str, Any]] = json.loads(capsys.readouterr().out)["rows"]
    by_repository = {(r["Repository"], r["Policy"]): r["Result"] for r in rows}
    assert by_repository[("Example", "Work item linking")] == "present"
    assert by_repository[("History", "Work item linking")] == "absent"
    assert by_repository[("History", "Build example-project-atc-wheels")] == "present"


def test_a_further_repository_named_under_builds_is_checked_with_its_own_pipeline(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(
        WORKSPACE
        + '[code.repositories]\n"History" = "main"\n'
        + POLICIES
        + '[policies.builds]\n"history" = "History ATC build"\n'
    )
    capsys.readouterr()
    assert cli.main(["--workspace", str(tmp_path), "--json", "pipeline", "policies"]) == 1
    rows: list[dict[str, Any]] = json.loads(capsys.readouterr().out)["rows"]
    by_repository = {(r["Repository"], r["Policy"]): r["Result"] for r in rows}
    assert by_repository[("Example", "Build example-project-atc-wheels")] == "present"
    assert by_repository[("History", "Build History ATC build")] == "absent"
    assert by_repository[("History", "Build example-project-atc-wheels")] == "not stated"


def test_the_json_gives_the_time_the_rows_and_the_exit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, POLICIES, capsys, "--json")
    body = json.loads(out)
    assert code == body["exit"] == 1
    assert body["as_of"].endswith("Z")
    assert list(body["rows"][0]) == ["Repository", "Policy", "Result", "Detail"]


def test_a_policies_section_with_no_build_is_refused_with_exit_2_naming_the_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, "[policies]\nallow_squash = true\n", capsys)
    assert code == 2
    assert "Settings file names no policies.build" in out


def test_a_server_that_cannot_be_read_exits_2_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.ado import Unreachable

    FakeClient.failure = Unreachable("Could not reach http://server/DefaultCollection: refused")
    code, out = run(tmp_path, POLICIES, capsys)
    assert code == 2
    assert "Could not reach http://server/DefaultCollection" in out


def test_a_run_writes_its_evidence_with_the_time_the_rows_and_the_exit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run(tmp_path, POLICIES, capsys)
    written = Path(out.splitlines()[-1].removeprefix("Evidence: "))
    assert written.parent == tmp_path / "output" / "evidence"
    assert written.name.startswith("policies-") and written.suffix == ".json"
    body = json.loads(written.read_text())
    assert (body["workspace"], body["network"], body["exit"]) == ("Demo", "north", code)
    assert body["project"] == "Example-Project"
    assert body["as_of"].endswith("Z")
    assert {
        "Repository": "Example",
        "Policy": "Work item linking",
        "Result": "present",
        "Detail": "",
    } in body["rows"]


def test_a_second_run_in_the_same_second_writes_a_file_of_its_own(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(policies, "_now", lambda: "2026-10-24T19:00:00Z")
    run(tmp_path, POLICIES, capsys)
    run(tmp_path, POLICIES, capsys)
    names = sorted(p.name for p in (tmp_path / "output" / "evidence").iterdir())
    assert names == ["policies-20261024-190000-2.json", "policies-20261024-190000.json"]


def test_a_run_that_exits_2_writes_no_evidence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.ado import CredentialRefused

    FakeClient.failure = CredentialRefused("http://server/DefaultCollection refused the credential")
    assert run(tmp_path, POLICIES, capsys)[0] == 2
    assert not (tmp_path / "output" / "evidence").exists()


def test_an_integration_branch_the_repository_does_not_have_is_refused_with_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def no_branch(reader: FakeReader) -> None:
        reader.ref_commit = None

    FakeClient.prepare = no_branch
    code, out = run(tmp_path, POLICIES, capsys)
    assert code == 2
    assert "Repository Example has no branch DevMaster; check its integration_branch line" in out


def test_an_unset_token_is_refused_with_exit_2_naming_the_variable(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CM_TOKEN")
    code, out = run(tmp_path, POLICIES, capsys)
    assert (code, out.strip()) == (2, "Environment variable CM_TOKEN is not set")


def write(folder: Path, lines: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    (folder / "settings.toml").write_text(WORKSPACE + lines)
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), "pipeline", "policies", "--write"])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def created() -> list[dict[str, Any]]:
    return FakeClient.made[-1].reader.created_policies


def test_the_write_adds_an_absent_merge_strategy_and_exits_0(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = reviewers_as_stated
    code, out = write(tmp_path, POLICIES + "allow_squash = true\n", capsys)
    assert code == 0
    assert "added" in row(out, "Require a merge strategy")
    assert [p["type"]["id"] for p in created()] == ["merge-type"]
    assert created()[0]["settings"]["allowSquash"] is True
    assert created()[0]["settings"]["scope"] == [
        {"repositoryId": "repo-id", "refName": "refs/heads/DevMaster", "matchKind": "Exact"}
    ]


def test_the_write_leaves_a_different_policy_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = write(tmp_path, POLICIES, capsys)
    assert code == 1
    assert "different" in row(out, "Minimum number of reviewers")
    assert created() == []


def test_the_write_names_a_group_the_server_lacks_and_adds_nothing_for_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = reviewers_as_stated
    lines = POLICIES + '[[policies.required_reviewers]]\ngroup = "DBA"\n'
    code, out = write(tmp_path, lines, capsys)
    assert code == 1
    assert "make the group [Example-Project]\\DBA first" in row(out, "Required reviewers DBA")
    assert created() == []


def test_the_check_without_write_adds_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = reviewers_as_stated
    code, out = run(tmp_path, POLICIES + "allow_squash = true\n", capsys)
    assert code == 1
    assert "absent" in row(out, "Require a merge strategy")
    assert created() == []


def test_the_evidence_lists_the_policy_added(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = reviewers_as_stated
    write(tmp_path, POLICIES + "allow_squash = true\n", capsys)
    evidence = next((tmp_path / "output" / "evidence").glob("policies-*.json"))
    kept = json.loads(evidence.read_text())["rows"]
    assert {
        "Repository": "Example",
        "Policy": "Require a merge strategy",
        "Result": "added",
        "Detail": "",
    } in kept


def test_the_gate_step_reads_present_and_the_store_keeps_the_reading(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.record import store

    FakeClient.prepare = reviewers_as_stated
    code, out = run(tmp_path, POLICIES, capsys)
    assert code == 0 and "present" in row(out, "Gate step")
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT repository, reading FROM gate_step").fetchall() == [
            ("Example", "present")
        ]


def test_a_gate_step_that_continues_on_error_fails_the_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def prepare(reader: FakeReader) -> None:
        reviewers_as_stated(reader)
        reader.pipeline_file += "    continueOnError: true\n"

    FakeClient.prepare = prepare
    code, out = run(tmp_path, POLICIES, capsys)
    assert code == 1 and "continues on error" in row(out, "Gate step")


TABLES = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\n'
    'project = "Example-Project"\n'
    '[code]\ndefault = "Example"\n'
    '[code.repositories."Example"]\nintegration_branch = "DevMaster"\n'
    'build = "example-project-atc-wheels"\n'
    '[code.repositories."History"]\nintegration_branch = "main"\n'
    "[policies]\n"
)


def test_a_table_with_no_build_line_reads_absent_and_takes_no_other_repositorys_pipeline(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(TABLES)
    capsys.readouterr()
    assert cli.main(["--workspace", str(tmp_path), "--json", "pipeline", "policies"]) == 1
    rows: list[dict[str, Any]] = json.loads(capsys.readouterr().out)["rows"]
    of_history = {
        r["Policy"]: (r["Result"], r["Detail"]) for r in rows if r["Repository"] == "History"
    }
    assert of_history["Build"] == ("absent", "no build line in the repository's table")
    assert of_history["Gate step"] == ("absent", "no build line in the repository's table")
    assert "Build example-project-atc-wheels" not in of_history or of_history[
        "Build example-project-atc-wheels"
    ] == ("not stated", of_history["Build example-project-atc-wheels"][1])


def test_the_write_adds_no_build_policy_for_a_table_with_no_build_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(TABLES)
    capsys.readouterr()
    cli.main(["--workspace", str(tmp_path), "--json", "pipeline", "policies", "--write"])
    rows: list[dict[str, Any]] = json.loads(capsys.readouterr().out)["rows"]
    of_history = {r["Policy"]: r["Result"] for r in rows if r["Repository"] == "History"}
    assert of_history["Build"] == "absent"
    made = FakeClient.made[-1].reader.created_policies
    assert not any("buildDefinitionId" in body.get("settings", {}) for body in made)


PROTECTED = POLICIES + '[branching]\nprotected_branches = ["main", "release/*"]\n'


def on(reader: FakeReader, kind: str, ref: str, match: str) -> None:
    """Give the server a policy of the kind as stated, scoped to the ref."""
    like = next(p for p in reader.policies if p["type"]["displayName"] == kind)
    scope = [{"repositoryId": "repo-id", "refName": ref, "matchKind": match}]
    settings = {**like["settings"], **RELIED_ON, "scope": scope}
    reader.policies.append({**like, "id": 900 + len(reader.policies), "settings": settings})


def test_a_protected_branch_with_no_policy_reads_absent_for_each_policy_that_protects_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = reviewers_as_stated
    code, out = run(tmp_path, PROTECTED, capsys)
    assert code == 1
    for branch in ("main", "release/*"):
        assert "absent" in row(out, f"Minimum number of reviewers on {branch}")
        assert "absent" in row(out, f"Work item linking on {branch}")
    assert "present" in row(out, "Minimum number of reviewers")


def test_a_protected_branch_reads_present_under_a_policy_that_names_it_or_its_start(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def prepare(reader: FakeReader) -> None:
        reviewers_as_stated(reader)
        for kind in ("Minimum number of reviewers", "Work item linking"):
            on(reader, kind, "refs/heads/main", "Exact")
            on(reader, kind, "refs/heads/release/", "Prefix")

    FakeClient.prepare = prepare
    code, out = run(tmp_path, PROTECTED, capsys)
    assert code == 0
    for branch in ("main", "release/*"):
        assert "present" in row(out, f"Minimum number of reviewers on {branch}")
        assert "present" in row(out, f"Work item linking on {branch}")


def test_a_policy_on_one_release_branch_alone_does_not_cover_the_branches_made_later(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def prepare(reader: FakeReader) -> None:
        reviewers_as_stated(reader)
        on(reader, "Minimum number of reviewers", "refs/heads/release/2.4", "Exact")

    FakeClient.prepare = prepare
    code, out = run(tmp_path, PROTECTED, capsys)
    assert code == 1 and "absent" in row(out, "Minimum number of reviewers on release/*")


def test_the_write_adds_each_protected_branchs_policies_exactly_or_by_the_start_of_the_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = reviewers_as_stated
    code, out = write(tmp_path, PROTECTED, capsys)
    assert code == 0 and "added" in row(out, "Work item linking on release/*")
    scopes = sorted(
        (b["settings"]["scope"][0]["refName"], b["settings"]["scope"][0]["matchKind"])
        for b in created()
    )
    assert scopes == [
        ("refs/heads/main", "Exact"),
        ("refs/heads/main", "Exact"),
        ("refs/heads/release/", "Prefix"),
        ("refs/heads/release/", "Prefix"),
    ]


def test_a_required_reviewer_with_a_branches_line_is_checked_on_those_branches_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = reviewers_as_stated
    lines = PROTECTED + (
        '\n[[policies.required_reviewers]]\ngroup = "Build Engineers"\nbranches = ["main"]\n'
    )
    code, out = run(tmp_path, lines, capsys)
    assert code == 1
    assert "absent" in row(out, "Required reviewers Build Engineers on main")
    assert "Required reviewers Build Engineers on release/*" not in out
    assert not [
        line
        for line in out.splitlines()
        if "Required reviewers Build Engineers" in line and " on main" not in line
    ]


def test_a_reviewers_branch_that_is_not_protected_is_refused_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = PROTECTED + (
        '\n[[policies.required_reviewers]]\ngroup = "Build Engineers"\nbranches = ["test"]\n'
    )
    code, out = run(tmp_path, lines, capsys)
    assert code == 2
    assert (
        "Settings file policies.required_reviewers names the branch test for Build Engineers,"
        " which no repository's branching scheme protects" in out
    )


def test_a_reviewer_whose_branches_line_names_the_integration_branch_is_checked_on_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def prepare(reader: FakeReader) -> None:
        reviewers_as_stated(reader)
        for policy in reader.policies:
            if policy["type"]["displayName"] == "Required reviewers":
                policy["settings"]["scope"][0]["refName"] = "refs/heads/other"

    FakeClient.prepare = prepare
    reviewer = '[[policies.required_reviewers]]\ngroup = "Example-Project Team"\n'
    lines = (
        POLICIES
        + '[branching]\nprotected_branches = ["DevMaster"]\n\n'
        + reviewer
        + 'branches = ["DevMaster"]\n'
    )
    code, out = run(tmp_path, lines, capsys)
    assert code == 1
    assert "absent" in row(out, "Required reviewers Example-Project Team")
    code, out = write(tmp_path, lines, capsys)
    assert "added" in row(out, "Required reviewers Example-Project Team")
    [made] = created()
    assert made["settings"]["scope"][0]["refName"] == "refs/heads/DevMaster"
