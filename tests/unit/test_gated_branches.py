"""The gate on a release branch and on a protected branch, its template, and its policy rows."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from cmkit import branching, cli
from cmkit import settings as settings_module
from cmkit.pipeline import gate, policies, template
from cmkit.record import load_code
from cmkit.store import store
from tests.fakes import FakeClient, FakeReader
from tests.unit.status_store import WORKSPACE

FIX = "f" * 40
PUSHED = "e" * 40
ONE = 'release_branch = "main"\n'
SEVERAL = '[branching]\nrelease_branches = ["release/*"]\nprotected_branches = ["main"]\n'


def pull(
    reader: FakeReader, number: int, source: str, target: str, merge: str
) -> dict[str, object]:
    """Return a completed pull request from one branch into another, with its merge commit."""
    return {
        **reader.code_pull_requests[0],
        "pullRequestId": number,
        "status": "completed",
        "sourceRefName": f"refs/heads/{source}",
        "targetRefName": f"refs/heads/{target}",
        "lastMergeCommit": {"commitId": merge},
    }


def server(branch: str) -> FakeReader:
    """Return a server whose branch has a fix by pull request 801 and a commit pushed to it."""
    reader = FakeReader()
    fix = {**reader.code_commits[0], "commitId": FIX, "comment": "Fix the route"}
    pushed = {**reader.code_commits[0], "commitId": PUSHED, "comment": "Pushed"}
    reader.branch_commits[branch] = [pushed, fix]
    reader.branch_pull_requests[branch] = [pull(reader, 801, "hotfix-1", branch, FIX)]
    reader.code_pr_commits["801"] = [FIX]
    reader.code_links["801"] = ["216"]
    return reader


def workspace(folder: Path, lines: str) -> settings_module.Settings:
    """Write the settings file with the branching lines given, and return its settings."""
    (folder / "settings.toml").write_text(WORKSPACE + lines)
    return settings_module.load(folder)


def test_the_scheme_reads_a_release_branch_and_a_protected_branch_as_gated(
    tmp_path: Path,
) -> None:
    scheme = branching.of(workspace(tmp_path, SEVERAL), "Example-Project")
    known = ["DevMaster", "main", "release/1.0", "release/2.0", "topic"]
    assert scheme.gated_branches(known) == ["main", "release/1.0", "release/2.0"]
    assert scheme.is_gated("release/3.0") and scheme.is_gated("main")
    assert not scheme.is_gated("topic") and not scheme.is_gated("DevMaster")


def test_a_scheme_with_no_branching_lines_gates_no_branch(tmp_path: Path) -> None:
    scheme = branching.of(workspace(tmp_path, ""), "Example-Project")
    assert scheme.gated_branches(["DevMaster", "main"]) == [] and not scheme.is_gated("main")


def test_the_gate_passes_a_fix_on_a_release_branch_that_an_approved_change_is_behind(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path, ONE)
    result = gate.run(s, server("main"), tmp_path, FIX, load=True)
    assert (result.exit, result.row["Status"], result.row["Pull request"]) == (0, "authorized", 801)
    assert (result.branch, result.kind) == ("main", "release branch")
    data = json.loads(result.evidence.read_text())
    assert (data["branch"], data["branch_kind"], data["exit"]) == ("main", "release branch", 0)


def test_the_gate_stops_a_commit_pushed_to_a_release_branch(tmp_path: Path) -> None:
    s = workspace(tmp_path, ONE)
    result = gate.run(s, server("main"), tmp_path, PUSHED, load=True)
    assert (result.exit, result.row["Status"]) == (1, "unauthorized")


def test_the_gate_passes_a_promotion_into_a_release_branch_as_the_audit_reads_it(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path, ONE)
    reader = server("main")
    reader.branch_pull_requests["main"].append(pull(reader, 802, "DevMaster", "main", PUSHED))
    result = gate.run(s, reader, tmp_path, PUSHED, load=True)
    assert (result.exit, result.row["Status"]) == (0, "promotion")


def test_the_gate_stops_a_release_branch_commit_that_reaches_a_flagged_commit_of_that_branch(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path, ONE)
    reader = server("main")
    reader.reach[FIX] = [FIX, PUSHED]
    result = gate.run(s, reader, tmp_path, FIX, load=True)
    assert result.exit == 1 and result.row["Status"] == "authorized"
    assert [r["Commit"] for r in result.flagged] == [PUSHED[:8]]


def test_the_gate_reads_and_judges_a_protected_branch_that_is_no_release_branch(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path, SEVERAL)
    reader = server("main")
    result = gate.run(s, reader, tmp_path, FIX, load=True)
    assert (result.exit, result.row["Status"]) == (0, "authorized")
    assert (result.branch, result.kind) == ("main", "protected branch")
    assert "commits main" in reader.calls
    assert gate.run(s, reader, tmp_path, PUSHED, load=True).exit == 1


def test_the_code_load_leaves_a_protected_branch_that_is_no_release_branch_unread(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path, SEVERAL)
    store.create(tmp_path)
    reader = server("main")
    load_code.load(s, reader, tmp_path, dry_run=False)
    assert "commits main" not in reader.calls


def test_a_commit_on_a_branch_the_scheme_does_not_gate_is_refused(tmp_path: Path) -> None:
    s = workspace(tmp_path, '[branching]\nrelease_branches = ["release/*"]\n')
    with pytest.raises(gate.NotOnBranch) as refused:
        gate.run(s, server("main"), tmp_path, FIX, load=True)
    assert str(refused.value) == (
        f"Commit {FIX} is not on DevMaster, or on a release branch or a protected branch of"
        " Example-Project, in the store"
    )


def test_a_repository_with_no_branching_lines_is_gated_on_its_integration_branch_alone(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path, "")
    reader = server("main")
    with pytest.raises(gate.NotOnBranch) as refused:
        gate.run(s, reader, tmp_path, FIX, load=True)
    assert str(refused.value) == f"Commit {FIX} is not on DevMaster in the store"
    assert "commits main" not in reader.calls and "branch_names" not in reader.calls
    on_branch = str(reader.code_commits[0]["commitId"])
    assert gate.run(s, reader, tmp_path, on_branch, load=True).branch == "DevMaster"


def test_the_gate_command_names_the_branch_of_a_commit_off_the_integration_branch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace(tmp_path, ONE)
    monkeypatch.setattr(gate, "Client", lambda collection, token: server("main"))
    monkeypatch.setenv("CM_TOKEN", "t")
    code = cli.main(["--workspace", str(tmp_path), "pipeline", "gate", "--commit", FIX])
    out = capsys.readouterr().out
    assert code == 0 and "Branch: main, release branch" in out.splitlines()
    code = cli.main(["--workspace", str(tmp_path), "--json", "pipeline", "gate", "--commit", FIX])
    assert json.loads(capsys.readouterr().out)["Branch"] == "main"


def test_the_template_with_no_branches_triggers_on_the_integration_branch_alone() -> None:
    assert template.render().startswith("trigger:\n  - <integration-branch>\n\npool:")
    assert template.render(branches=()) == template.render()


def test_the_template_triggers_on_each_release_and_protected_branch_item() -> None:
    text = template.render(branches=("main", "release/*"))
    assert text.startswith(
        "trigger:\n  branches:\n    include:\n      - <integration-branch>\n      - main\n"
        "      - release/*\n\npool:"
    )
    assert text.split("pool:")[1] == template.render().split("pool:")[1]
    assert template.render(media=True, branches=("main",)) == template.render(media=True)


def test_pipeline_template_reads_the_branches_of_the_repositorys_scheme(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace(tmp_path, SEVERAL)
    assert cli.main(["--workspace", str(tmp_path), "pipeline", "template"]) == 0
    out = capsys.readouterr().out
    assert "      - <integration-branch>\n      - main\n      - release/*\n" in out


def test_pipeline_template_with_no_settings_file_or_no_branching_lines_prints_as_before(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["--workspace", str(tmp_path), "pipeline", "template"]) == 0
    assert capsys.readouterr().out.rstrip("\n") == template.render().rstrip("\n")
    workspace(tmp_path, "")
    assert cli.main(["--workspace", str(tmp_path), "pipeline", "template"]) == 0
    assert capsys.readouterr().out.rstrip("\n") == template.render().rstrip("\n")


@pytest.fixture
def fake_server(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(policies, "Client", FakeClient)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    FakeClient.reset()
    yield
    FakeClient.reset()


POLICIES = '[policies]\nbuild = "example-project-atc-wheels"\n'


def checked(folder: Path, lines: str, capsys: pytest.CaptureFixture[str]) -> dict[str, str]:
    """Run the policy check and return each gate step row's result and detail, by its name."""
    workspace(folder, lines + POLICIES)
    capsys.readouterr()
    cli.main(["--workspace", str(folder), "--json", "pipeline", "policies"])
    rows = json.loads(capsys.readouterr().out)["rows"]
    return {
        r["Policy"]: f"{r['Result']}: {r['Detail']}" for r in rows if "Gate step" in r["Policy"]
    }


def test_the_policy_check_reads_the_gate_step_on_each_release_and_protected_branch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], fake_server: None
) -> None:
    def prepare(reader: FakeReader) -> None:
        reader.branch_commits.update(
            {"main": [], "release/1.0": [], "release/2.0": [], "topic": []}
        )
        reader.branch_files["release/2.0"] = None
        reader.branch_files["main"] = "steps:\n  - script: echo no gate\n"

    FakeClient.prepare = prepare
    found = checked(tmp_path, SEVERAL, capsys)
    assert found == {
        "Gate step": "present: example-project-atc-wheels, cm-pipeline.yml",
        "Gate step on main": "absent: no step runs cm pipeline gate",
        "Gate step on release/1.0": "present: example-project-atc-wheels, cm-pipeline.yml",
        "Gate step on release/2.0": "absent: no cm-pipeline.yml on release/2.0",
    }


def test_the_policy_check_reads_no_gate_step_for_a_branch_the_server_lacks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], fake_server: None
) -> None:
    assert list(checked(tmp_path, SEVERAL, capsys)) == ["Gate step"]


def test_the_policy_check_of_a_repository_with_no_branching_lines_reads_one_gate_step(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], fake_server: None
) -> None:
    def prepare(reader: FakeReader) -> None:
        reader.branch_commits.update({"main": []})

    FakeClient.prepare = prepare
    assert list(checked(tmp_path, "", capsys)) == ["Gate step"]
    assert "branch_names" not in FakeClient.made[-1].reader.calls


def test_a_commit_pushed_to_a_release_branch_is_accepted_and_then_passes(tmp_path: Path) -> None:
    from cmkit.governance import acceptance

    s = workspace(tmp_path, ONE)
    reader = server("main")
    assert gate.run(s, reader, tmp_path, PUSHED, load=True).exit == 1
    fields = acceptance.Fields(
        "minor",
        "Pushed before the branch had a policy",
        "No policy",
        "A policy",
        "Lead",
        "2026-12-01",
    )
    proposal = acceptance.propose(s, tmp_path, [PUSHED[:8]], fields, "Dana Lead", "T1", False)
    assert [r["Commit"] for r in proposal.rows] == [PUSHED[:8]]
    acceptance.decide(s, tmp_path, proposal.id, "approved", "Chief", "", "T2", False)
    result = gate.run(s, reader, tmp_path, PUSHED, load=True)
    assert (result.exit, result.row["Status"], result.branch) == (0, "accepted", "main")
