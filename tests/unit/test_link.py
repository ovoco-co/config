from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.pipeline import link
from tests.fakes import FakeReader

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
    '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
)


def workspace(folder: Path) -> settings_module.Settings:
    (folder / "settings.toml").write_text(WORKSPACE)
    return settings_module.load(folder)


def test_link_decides_from_the_branch_name_the_type_and_the_links(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reader.add_pull_request(50, "219", "DevMaster")
    result = link.run(s, reader, 50, dry_run=False)
    assert result.outcome == "linked" and result.work_item == 219 and result.kind == "Feature"
    assert reader.relations[219][-1] == (
        "ArtifactLink",
        "vstfs:///Git/PullRequestId/proj-id%2Frepo-id%2F50",
        "Pull Request",
    )
    result = link.run(s, reader, 50, dry_run=False)
    assert result.outcome == "already linked"
    assert len(reader.relations[219]) == 1
    reader.add_pull_request(51, "cm-lead/last-leg", "DevMaster")
    assert link.run(s, reader, 51, dry_run=False).outcome == "no work item named"
    reader.add_pull_request(52, "220", "DevMaster")
    result = link.run(s, reader, 52, dry_run=False)
    assert result.outcome == "not a change" and result.change == 217
    reader.add_pull_request(53, "222", "DevMaster")
    assert link.run(s, reader, 53, dry_run=True).outcome == "would link"
    assert 222 not in reader.relations


def test_link_passes_a_pull_request_linked_by_hand_to_work_under_a_change(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reader.add_pull_request(60, "cm-lead/last-leg", "DevMaster")
    reader.code_links["60"] = ["220"]
    result = link.run(s, reader, 60, dry_run=False)
    assert result.outcome == "linked by hand"
    assert result.work_item == 220 and result.change == 217
    assert link.text(result) == "Pull request 60 is linked to 220 by hand; its change is 217"
    assert 220 not in reader.relations


def test_link_passes_a_story_branch_once_its_pull_request_is_linked_by_hand(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reader.add_pull_request(61, "220", "DevMaster")
    assert link.run(s, reader, 61, dry_run=False).outcome == "not a change"
    reader.code_links["61"] = ["220"]
    assert link.run(s, reader, 61, dry_run=False).outcome == "linked by hand"


def test_link_still_fails_a_hand_link_that_reaches_no_change(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reader.add_pull_request(62, "cm-lead/last-leg", "DevMaster")
    reader.code_links["62"] = ["99999"]
    assert link.run(s, reader, 62, dry_run=False).outcome == "no work item named"


def test_link_reads_the_pull_request_in_a_further_repository_and_links_it_there(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '\n[code.repositories]\n"History" = "line-a"\n'
    )
    s = settings_module.load(tmp_path).as_code("History")
    reader = FakeReader()
    reader.repositories["History"] = {}
    reader.add_pull_request(50, "219", "line-a")
    assert link.run(s, reader, 50, dry_run=False).outcome == "linked"
    assert reader.relations[219][-1][1] == "vstfs:///Git/PullRequestId/proj-id%2Fid-History%2F50"


def test_the_link_command_reads_the_builds_repository_and_refuses_one_unnamed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmkit.errors import Failure

    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '\n[code.repositories]\n"History" = "line-a"\n'
    )
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    reader.repositories["History"] = {}
    reader.add_pull_request(50, "219", "line-a")
    monkeypatch.setattr(link, "Client", lambda collection, token: reader)
    monkeypatch.setenv(s.token_variable, "secret-token")
    monkeypatch.setenv("TF_BUILD", "True")
    monkeypatch.setenv("BUILD_REPOSITORY_NAME", "History")
    assert link.command(s, 50, dry_run=False, as_json=False)[0] == 0
    assert "id-History" in reader.relations[219][-1][1]
    with pytest.raises(Failure, match="^Settings file names no repository Tools;"):
        link.command(s, 50, dry_run=False, as_json=False, repository="Tools")


def test_link_reads_the_work_item_from_inside_a_branch_name_where_the_scheme_has_a_pattern(
    tmp_path: Path,
) -> None:
    pattern = '[branching]\nwork_item_in_branch = "-(?:fix|change)-([0-9]+)-"\n'
    (tmp_path / "settings.toml").write_text(WORKSPACE + pattern)
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    reader.add_pull_request(70, "2.4-change-219-jdoe", "DevMaster")
    result = link.run(s, reader, 70, dry_run=False)
    assert (result.outcome, result.work_item) == ("linked", 219)
    assert result.branch == "2.4-change-219-jdoe"
    reader.add_pull_request(71, "2.4-jdoe", "DevMaster")
    assert link.run(s, reader, 71, dry_run=False).outcome == "no work item named"
    plain = workspace(tmp_path)
    reader.add_pull_request(72, "2.4-change-219-other", "DevMaster")
    assert link.run(plain, reader, 72, dry_run=False).outcome == "no work item named"


def test_a_branch_that_names_no_work_item_is_a_finding_with_its_fix() -> None:
    from cmkit.pipeline import link as link_module

    result = link_module.Result(7, "topic", "no work item named")
    [found] = link_module.findings(result)
    assert found.step == "link"
    assert found.key == "no work item named"
    assert "names no work item" in found.message
    assert "Feature's id" in found.fix


def test_a_linked_pull_request_has_no_finding() -> None:
    from cmkit.pipeline import link as link_module

    assert link_module.findings(link_module.Result(7, "12", "linked", 12, "Feature", 12)) == []


def test_comments_post_with_the_builds_identity_where_the_build_gives_it() -> None:
    from cmkit.pipeline import link as link_module

    client = link_module.comment_client("http://s/c", "pat", {"SYSTEM_ACCESSTOKEN": "job"})
    assert client._auth == "Bearer job"
    assert link_module.comment_client("http://s/c", "pat", {})._auth.startswith("Basic ")


def test_a_refused_comment_leaves_the_link_steps_result_and_says_why() -> None:
    from cmkit.ado import CredentialRefused
    from cmkit.pipeline import link as link_module

    class Refusing:
        def finding_threads(self, project: str, repository_id: str, pr: int) -> list[object]:
            raise CredentialRefused("refused the credential (401)")

    result = link_module.Result(7, "topic", "no work item named")
    line = link_module.post_findings(Refusing(), "P", "r", result, 20)  # type: ignore[arg-type]
    assert line == "Comments not posted: refused the credential (401)"
