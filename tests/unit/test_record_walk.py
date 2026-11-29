import hashlib
import json
import os
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from cmkit import __version__, cli
from cmkit.record import walk
from cmkit.store import store
from tests.fakes import FakeClient
from tests.unit import status_store

TOKEN = {"CM_TOKEN": "secret-token"}
ATC = '[atc]\nevidence_store = "evidence"\n'
INTAKE = (
    '[intake]\nexport_type = "Change Request (CR)"\nnumber_field = "Change Number"\n'
    'reference_field = "Requirement Reference"\n'
)
TRACKING = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
)


def hashes(folder: Path) -> dict[str, str]:
    return {
        str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.rglob("*"))
        if path.is_file() and path.name != "cm.lock"
    }


def resume(
    folder: Path, capsys: pytest.CaptureFixture[str], *extra: str, json_out: bool = False
) -> tuple[int, str, str]:
    before = ["--json"] if json_out else []
    code = cli.main(["--workspace", str(folder), *before, "record", "resume", *extra])
    out, err = capsys.readouterr()
    return code, out, err


def started(folder: Path, workspace: str = TRACKING, fill: bool = True) -> None:
    (folder / "settings.toml").write_text(workspace)
    store.create(folder)
    if fill:
        filled(folder)


def filled(folder: Path) -> None:
    (folder / "output" / "manual").mkdir(parents=True, exist_ok=True)
    (folder / "output" / "manual" / "Manual.md").write_text("# Manual\n")


def loaded(folder: Path, **options: Any) -> None:
    """Load the status store's rows, with the manual filled, as a walk past the fill reads."""
    status_store.loaded(folder, **options)
    filled(folder)


def sql(folder: Path, statement: str, values: tuple[object, ...] = ()) -> None:
    with sqlite3.connect(folder / "record.db") as db:
        db.execute(statement, values)


def state(result: walk.Walk, key: str) -> walk.State:
    return next(found for step, found in result.steps if step.key == key)


def keys(result: walk.Walk) -> list[str]:
    return [step.key for step, _ in result.steps]


def control(folder: Path) -> None:
    sql(
        folder,
        "INSERT INTO control_change (repository, branch, controlled_from, decided_by, reason,"
        " recorded_at)"
        " VALUES ('Example-Project', 'DevMaster', '2026-10-01', 'Lead', 'r', 't')",
    )


def atc_run(folder: Path, branch: str = "refs/pull/43/merge", build: str = "77") -> None:
    sql(
        folder,
        "INSERT INTO atc_run (folder, build_id, branch, job_status, stored_at)"
        " VALUES (?, ?, ?, 'Succeeded', '2026-10-12T00:00:00Z')",
        (f"runs/{build}", build, branch),
    )


# Acceptance: User Story 2


def test_a_started_folder_with_no_load_names_load_the_work_items_next(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    started(tmp_path)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    code, out, _ = resume(tmp_path, capsys)
    assert code == 1
    for page in (
        "Kits",
        "cm-kit Workspace",
        "Tokens",
    ):
        assert page in out.split("Next:")[0]
    assert "Next: Work Item Load" in out
    assert "Page: Records, under Work Item Load" in out
    assert "Run: cm record load work-items" in out
    assert "secret-token" not in out


def test_resume_run_runs_the_work_item_load_and_exits_with_its_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmkit.record import load_work_items

    started(tmp_path)
    monkeypatch.setattr(load_work_items, "Client", FakeClient)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    FakeClient.reset()
    code, out, err = resume(tmp_path, capsys, "--run")
    assert code == 0, err
    assert out.startswith(f"Running: cm --workspace {tmp_path} record load work-items")
    assert "Read: Feature 5, User Story 1, Bug 2" in out
    assert len(FakeClient.made) == 1


def test_resume_run_on_a_step_done_elsewhere_names_the_page_and_runs_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    loaded(tmp_path)
    control(tmp_path)
    sql(tmp_path, "DELETE FROM pull_request")
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    before = hashes(tmp_path)
    code, out, _ = resume(tmp_path, capsys, "--run")
    assert code == 1
    assert "Next: Branch And Pull Request" in out
    assert "Page: Development, under Branch And Pull Request" in out
    assert "Running:" not in out
    assert hashes(tmp_path) == before


def test_an_unauthorized_branch_row_reads_done_with_findings_and_the_walk_goes_on(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path)
    result = walk.walk(tmp_path, TOKEN)
    found = state(result, "S5")
    assert found.state == walk.FINDINGS
    assert "unauthorized 2" in found.findings
    assert keys(result).index("S6") > keys(result).index("S5")
    code, out, _ = resume(tmp_path, capsys)
    assert code == 1
    assert "see Branch List" in out
    assert "Next: Control Change" in out


def test_with_a_tag_loaded_and_audited_the_next_release_step_has_the_tag(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    loaded(tmp_path, tags=True)
    control(tmp_path)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    tag = "Release-1.0.0-FR-B2"
    for argv in (
        ["status", "changes"],
        ["status", "approved"],
        ["status", "reviews"],
        ["release", "contents", tag],
        ["release", "audit", tag],
        ["release", "problems", tag],
    ):
        cli.main(["--workspace", str(tmp_path), *argv])
    capsys.readouterr()
    code, out, _ = resume(tmp_path, capsys)
    assert code == 1
    assert tag in out.split("Next:")[0]
    assert "Next: Scans And Promotion" in out
    assert f"Run: cm release scans {tag} <sheet>" in out


def test_resume_without_run_changes_no_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    before = hashes(tmp_path)
    resume(tmp_path, capsys)
    resume(tmp_path, capsys, json_out=True)
    assert hashes(tmp_path) == before


def test_a_folder_with_no_settings_file_names_workspace_start(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = resume(tmp_path, capsys)
    assert code == 1
    assert "Next: cm-kit Workspace" in out
    assert "Run: cm record start --clone <clone-folder>" in out


# The step list


def test_each_step_has_a_page_file_and_kind() -> None:
    # A key names its step; the order of the steps follows its part's page, which test_docs holds.
    # S12 was the second ATC page, which the one ATC page of Configuration now covers.
    keys = [step.key for step in walk.all_steps()]
    assert len(keys) == len(set(keys))
    assert sorted(keys) == sorted(
        [
            "S3b",
            *(f"S{n}" for n in range(1, 10)),
            "S9b",
            "S10",
            "S11",
            *(f"S{n}" for n in range(13, 24)),
            "S23b",
            *(f"S{n}" for n in range(24, 28)),
            "S27b",
            "S28",
        ]
    )
    for step in walk.all_steps():
        name = step.page.replace(" ", "-") + ".md"
        if step.section == walk.USER_GUIDE:
            name = f"{walk.CHAPTERS}/{name}"
        assert step.file == name
        if step.section == walk.USER_GUIDE:
            assert (Path(__file__).parents[2] / "docs" / step.section / step.file).is_file()
        assert step.kind in (walk.KIT, walk.VALUES, walk.ELSEWHERE)
        assert step.section in (walk.INSTALLATION, walk.CONFIGURATION, walk.USER_GUIDE)
    names = [step.name for step in walk.all_steps()]
    assert len(names) == len(set(names))


def test_a_step_is_named_by_its_section_of_the_page_and_placed_by_both() -> None:
    by_key = {step.key: step for step in walk.all_steps()}
    tag = by_key["S21"]
    assert (tag.page, tag.heading, tag.name) == ("Releases", "Release Tag", "Release Tag")
    assert (tag.place, tag.file, tag.section) == (
        "Releases, under Release Tag",
        "cm-kit/Releases.md",
        "User-Guide",
    )
    tokens = by_key["S3"]
    assert (tokens.name, tokens.place, tokens.section) == ("Tokens", "Tokens", "Installation")
    assert by_key["S9"].section == "Configuration"


def test_a_step_keeps_the_title_its_page_had_as_a_second_name() -> None:
    by_key = {step.key: step for step in walk.all_steps()}
    assert by_key["S27"].names == ("Media", "Record And Verify Media")
    assert by_key["S3"].names == ("Tokens",)


# S1 to S3


def test_s1_is_done_shown_by_the_kits_version(tmp_path: Path) -> None:
    started(tmp_path)
    assert state(walk.walk(tmp_path, {}), "S1").shown_by == f"cm {__version__}"


def test_s2_with_no_settings_file_gives_start_with_placeholders(tmp_path: Path) -> None:
    result = walk.walk(tmp_path, {})
    found = state(result, "S2")
    assert (found.state, found.kind) == (walk.NOT_DONE, walk.VALUES)
    assert found.command == "cm record start --clone <clone-folder>"
    assert found.argv == []


def test_the_fill_comes_before_the_token_until_the_workspace_has_a_filled_copy(
    tmp_path: Path,
) -> None:
    started(tmp_path, TRACKING + '[manual]\ndocs-folder = "/kit/docs"\n', fill=False)
    found = state(walk.walk(tmp_path, TOKEN), "S3b")
    assert (found.state, found.command) == (walk.NOT_DONE, "cm record manual /kit/docs")
    assert (
        keys(walk.walk(tmp_path, TOKEN)).index("S3")
        == keys(walk.walk(tmp_path, TOKEN)).index("S3b") + 1
    )
    filled = tmp_path / "output" / "manual"
    filled.mkdir(parents=True)
    (filled / "Manual.md").write_text("# Manual\n")
    assert state(walk.walk(tmp_path, TOKEN), "S3b").state == walk.DONE


def test_a_manual_filled_before_the_settings_file_was_written_is_filled_again(
    tmp_path: Path,
) -> None:
    started(tmp_path, TRACKING + '[manual]\ndocs-folder = "/kit/docs"\n')
    os.utime(tmp_path / "output" / "manual" / "Manual.md", (1, 1))
    found = state(walk.walk(tmp_path, TOKEN), "S3b")
    assert (found.state, found.command, found.findings) == (
        walk.NOT_DONE,
        "cm record manual /kit/docs",
        "output/manual/Manual.md is older than settings.toml; fill it again",
    )


def test_a_manual_filled_in_the_same_instant_as_the_settings_file_is_done(
    tmp_path: Path,
) -> None:
    started(tmp_path, TRACKING + '[manual]\ndocs-folder = "/kit/docs"\n')
    for path in (tmp_path / "settings.toml", tmp_path / "output" / "manual" / "Manual.md"):
        os.utime(path, (1_000_000, 1_000_000))
    found = state(walk.walk(tmp_path, TOKEN), "S3b")
    assert (found.state, found.findings) == (walk.DONE, "")


def test_s2_with_the_file_and_no_store_gives_record_create(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(TRACKING)
    found = state(walk.walk(tmp_path, {}), "S2")
    assert (found.state, found.kind, found.command) == (
        walk.NOT_DONE,
        walk.KIT,
        "cm record create",
    )
    assert found.argv == ["record", "create"]


def test_s2_with_a_store_that_lacks_a_table_gives_record_create(tmp_path: Path) -> None:
    started(tmp_path)
    sql(tmp_path, "DROP TABLE tag")
    found = state(walk.walk(tmp_path, {}), "S2")
    assert (found.state, found.command) == (walk.NOT_DONE, "cm record create")
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'tag'").fetchone()


def test_s2_is_done_shown_by_the_name_network_and_count(tmp_path: Path) -> None:
    started(tmp_path)
    found = state(walk.walk(tmp_path, {}), "S2")
    assert found.state == walk.DONE
    assert found.shown_by.startswith("Demo, north, ")


def test_s3_is_done_with_the_variable_set_shown_by_its_name_alone(tmp_path: Path) -> None:
    started(tmp_path)
    found = state(walk.walk(tmp_path, TOKEN), "S3")
    assert found.state == walk.DONE
    assert "CM_TOKEN" in found.shown_by and "secret-token" not in found.shown_by


def test_s3_is_done_with_a_server_load_and_the_variable_unset(tmp_path: Path) -> None:
    loaded(tmp_path, code=False)
    assert state(walk.walk(tmp_path, {}), "S3").state == walk.DONE


def test_s3_is_not_done_with_neither(tmp_path: Path) -> None:
    started(tmp_path)
    found = state(walk.walk(tmp_path, {}), "S3")
    assert (found.state, found.kind) == (walk.NOT_DONE, walk.ELSEWHERE)


def test_s3_is_not_walked_without_work_tracking(tmp_path: Path) -> None:
    started(tmp_path, '[workspace]\nname = "Demo"\nnetwork = "east"\n')
    assert "S3" not in keys(walk.walk(tmp_path, {}))


# S4 to S7


def test_s4_is_done_with_a_work_item_load_and_not_with_a_dry_run(tmp_path: Path) -> None:
    started(tmp_path)
    sql(tmp_path, "INSERT INTO load_run VALUES (1, 'work-items', 's', 'f1', '{}', 1)")
    assert state(walk.walk(tmp_path, TOKEN), "S4").state == walk.NOT_DONE
    sql(tmp_path, "INSERT INTO load_run VALUES (2, 'work-items', 's', 'f2', '{}', 0)")
    found = state(walk.walk(tmp_path, TOKEN), "S4")
    assert (found.state, found.shown_by) == (walk.DONE, "work-items load finished f2")


def test_s5_is_not_done_with_no_code_load(tmp_path: Path) -> None:
    loaded(tmp_path, code=False)
    found = state(walk.walk(tmp_path, TOKEN), "S5")
    assert (found.state, found.command, found.argv) == (
        walk.NOT_DONE,
        "cm record load code",
        ["record", "load", "code"],
    )


def test_s5_is_done_when_each_row_passes(tmp_path: Path) -> None:
    loaded(tmp_path)
    sql(
        tmp_path,
        "INSERT INTO control_change (repository, branch, controlled_from, decided_by, reason,"
        " recorded_at)"
        " VALUES ('Example-Project', 'DevMaster', '2030-01-01', 'L', 'r', 't')",
    )
    found = state(walk.walk(tmp_path, TOKEN), "S5")
    assert found.state == walk.DONE
    assert "14 commits" in found.shown_by


def test_s5_counts_its_findings_by_status(tmp_path: Path) -> None:
    loaded(tmp_path)
    found = state(walk.walk(tmp_path, TOKEN), "S5")
    assert found.findings == "6 commits: unapproved 2, unauthorized 2, unlinked 2"


def test_s6_is_done_with_a_control_day_or_a_control_commit(tmp_path: Path) -> None:
    loaded(tmp_path)
    found = state(walk.walk(tmp_path, TOKEN), "S6")
    assert (found.state, found.kind) == (walk.NOT_DONE, walk.VALUES)
    assert found.command == 'cm governance control <day> --by "<name>" --reason "<reason>"'
    sql(
        tmp_path,
        "INSERT INTO control_commit (repository, branch, commit_id, decided_by, reason,"
        " recorded_at)"
        " VALUES ('Example-Project', 'DevMaster', 'abcdef12345', 'L', 'r', 't')",
    )
    found = state(walk.walk(tmp_path, TOKEN), "S6")
    assert (found.state, found.shown_by) == (walk.DONE, "controlled from commit abcdef12, by L")
    control(tmp_path)
    sql(tmp_path, "DELETE FROM control_commit")
    found = state(walk.walk(tmp_path, TOKEN), "S6")
    assert (found.state, found.shown_by) == (walk.DONE, "controlled from 2026-10-01, by Lead")


def test_s7_is_walked_with_atc_and_done_with_runs(tmp_path: Path) -> None:
    loaded(tmp_path)
    assert "S7" not in keys(walk.walk(tmp_path, TOKEN))
    (tmp_path / "settings.toml").write_text(status_store.WORKSPACE + ATC)
    found = state(walk.walk(tmp_path, TOKEN), "S7")
    assert (found.state, found.command) == (walk.NOT_DONE, "cm pipeline collect")
    atc_run(tmp_path, "refs/heads/DevMaster", "70")
    found = state(walk.walk(tmp_path, TOKEN), "S7")
    assert (found.state, found.shown_by) == (walk.DONE, "1 ATC runs, newest build 70")


# The steps done elsewhere


def test_the_pull_request_build_steps_are_done_with_a_run_of_a_pull_request_build(
    tmp_path: Path,
) -> None:
    loaded(tmp_path, workspace=status_store.WORKSPACE + ATC)
    result = walk.walk(tmp_path, TOKEN)
    for key in ("S8", "S9", "S11"):
        assert state(result, key).state == walk.NOT_SEEN
    atc_run(tmp_path)
    result = walk.walk(tmp_path, TOKEN)
    for key in ("S8", "S9", "S11"):
        assert (state(result, key).state, state(result, key).shown_by) == (
            walk.DONE,
            "build 77, read from the evidence store",
        )


def test_the_steps_no_folder_shows_are_never_seen(tmp_path: Path) -> None:
    loaded(tmp_path, workspace=status_store.WORKSPACE + ATC)
    atc_run(tmp_path)
    result = walk.walk(tmp_path, TOKEN)
    for key in ("S10", "S15", "S17", "S20"):
        assert state(result, key).state == walk.NOT_SEEN
    assert {step.key for step in result.unseen} >= {"S10", "S15", "S17", "S20"}


# S13, S14, S16


def test_s13_is_walked_with_intake_and_names_convert_then_create(tmp_path: Path) -> None:
    loaded(tmp_path)
    assert "S13" not in keys(walk.walk(tmp_path, TOKEN))
    (tmp_path / "settings.toml").write_text(status_store.WORKSPACE + INTAKE)
    found = state(walk.walk(tmp_path, TOKEN), "S13")
    assert (found.state, found.kind, found.command) == (
        walk.NOT_DONE,
        walk.VALUES,
        "cm intake convert <export>",
    )
    sql(tmp_path, "INSERT INTO change_request (number, title) VALUES ('CR-1', 'One')")
    found = state(walk.walk(tmp_path, TOKEN), "S13")
    assert (found.state, found.kind, found.argv) == (
        walk.NOT_DONE,
        walk.KIT,
        ["intake", "create"],
    )


def test_s13_is_done_when_each_change_request_has_a_feature(tmp_path: Path) -> None:
    loaded(tmp_path, workspace=status_store.WORKSPACE + INTAKE)
    sql(
        tmp_path, "INSERT INTO change_request (number, title, feature_id) VALUES ('CR-1', 'T', 216)"
    )
    found = state(walk.walk(tmp_path, TOKEN), "S13")
    assert (found.state, found.shown_by) == (walk.DONE, "1 change requests, Features 216")


def test_s14_is_walked_with_requirements_and_done_when_each_file_is_found(
    tmp_path: Path,
) -> None:
    workspace = status_store.WORKSPACE + INTAKE + '[atc]\nrequirements = "reqs"\n'
    loaded(tmp_path, workspace=workspace)
    sql(
        tmp_path, "INSERT INTO change_request (number, title, feature_id) VALUES ('CR-1', 'T', 216)"
    )
    found = state(walk.walk(tmp_path, TOKEN), "S14")
    assert (found.state, found.kind) == (walk.NOT_DONE, walk.ELSEWHERE)
    (tmp_path / "reqs").mkdir()
    (tmp_path / "reqs" / "CR-1.req.md").write_text("x")
    found = state(walk.walk(tmp_path, TOKEN), "S14")
    assert (found.state, found.shown_by) == (walk.DONE, "1 found")


def test_s16_is_done_with_a_completed_pull_request_that_links_a_change(tmp_path: Path) -> None:
    loaded(tmp_path, code=False)
    assert "S16" not in keys(walk.walk(tmp_path, TOKEN))
    loaded(tmp_path)
    found = state(walk.walk(tmp_path, TOKEN), "S16")
    assert found.state == walk.DONE
    assert found.shown_by.startswith("pull request ")
    sql(tmp_path, "DELETE FROM pull_request_work_item")
    assert state(walk.walk(tmp_path, TOKEN), "S16").state == walk.NOT_DONE


# S18, S19


def test_s18_has_findings_with_an_audit_finding_and_is_done_without(tmp_path: Path) -> None:
    loaded(tmp_path)
    found = state(walk.walk(tmp_path, TOKEN), "S18")
    assert found.state == walk.FINDINGS
    assert found.findings == "6 pull requests: no approval 6, no change linked 1"
    sql(tmp_path, "DELETE FROM pull_request")
    found = state(walk.walk(tmp_path, TOKEN), "S18")
    assert (found.state, found.shown_by) == (walk.DONE, "0 pull requests")


def test_s19_names_the_first_missing_status_report(tmp_path: Path) -> None:
    loaded(tmp_path)
    found = state(walk.walk(tmp_path, TOKEN), "S19")
    assert (found.state, found.command) == (walk.NOT_DONE, "cm status changes")
    reports = tmp_path / "output" / "reports"
    reports.mkdir(parents=True)
    (reports / "status-changes-20261010-000000.csv").write_text("x")
    (reports / "status-approved-20261010-000000.csv").write_text("x")
    assert state(walk.walk(tmp_path, TOKEN), "S19").argv == ["status", "reviews"]
    (reports / "status-reviews-20261010-000000.csv").write_text("x")
    assert state(walk.walk(tmp_path, TOKEN), "S19").state == walk.DONE


# The release steps


def test_s21_names_the_tags_load_then_its_page_then_is_done(tmp_path: Path) -> None:
    loaded(tmp_path)
    found = state(walk.walk(tmp_path, TOKEN), "S21")
    assert (found.state, found.command) == (walk.NOT_DONE, "cm record load tags")
    sql(tmp_path, "INSERT INTO load_run VALUES (99, 'tags', 's', 'f', '{}', 0)")
    found = state(walk.walk(tmp_path, TOKEN), "S21")
    assert (found.state, found.kind, found.command) == (walk.NOT_DONE, walk.ELSEWHERE, "")
    loaded(tmp_path, tags=True)
    found = state(walk.walk(tmp_path, TOKEN), "S21")
    assert (found.state, found.shown_by) == (walk.DONE, "Release-1.0.0-FR-B2")


def test_the_newest_tag_is_by_its_commits_time_and_else_by_name(tmp_path: Path) -> None:
    loaded(tmp_path, tags=True)
    assert walk.walk(tmp_path, TOKEN).tag == "Release-1.0.0-FR-B2"
    sql(tmp_path, 'DELETE FROM "commit"')
    assert walk.walk(tmp_path, TOKEN).tag == "scratch"


def test_the_release_steps_are_not_walked_with_no_tag(tmp_path: Path) -> None:
    loaded(tmp_path)
    result = walk.walk(tmp_path, TOKEN)
    assert not {f"S{n}" for n in range(22, 29)} & set(keys(result))


def test_s22_names_contents_then_audit_with_the_tag_and_reads_a_failed_audit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    tag = "Release-1.0.0-FR-B2"
    found = state(walk.walk(tmp_path, TOKEN), "S22")
    assert (found.command, found.argv) == (
        f"cm release contents {tag}",
        ["release", "contents", tag],
    )
    cli.main(["--workspace", str(tmp_path), "release", "contents", tag])
    assert state(walk.walk(tmp_path, TOKEN), "S22").command == f"cm release audit {tag}"
    cli.main(["--workspace", str(tmp_path), "release", "audit", tag])
    capsys.readouterr()
    found = state(walk.walk(tmp_path, TOKEN), "S22")
    assert found.state == walk.FINDINGS
    assert found.findings.startswith("audit fail")
    sql(tmp_path, "UPDATE release_audit SET result = 'pass'")
    assert state(walk.walk(tmp_path, TOKEN), "S22").state == walk.DONE


def test_s23_reads_findings_while_a_finding_is_open_and_done_when_it_may_ship(
    tmp_path: Path,
) -> None:
    loaded(tmp_path, tags=True)
    found = state(walk.walk(tmp_path, TOKEN), "S23")
    assert found.state == walk.FINDINGS
    assert "open" in found.findings
    sql(
        tmp_path,
        "INSERT INTO control_change (repository, branch, controlled_from, decided_by, reason,"
        " recorded_at)"
        " VALUES ('Example-Project', 'DevMaster', '2030-01-01', 'L', 'r', 't')",
    )
    found = state(walk.walk(tmp_path, TOKEN), "S23")
    tag = status_store.FR
    assert (found.state, found.command) == (
        walk.NOT_DONE,
        f"cm release confirm {tag} --by <name> --reason <reason>",
    )
    cli.main(
        ["--workspace", str(tmp_path), "release", "confirm", tag, "--by", "L", "--reason", "r"]
    )
    found = state(walk.walk(tmp_path, TOKEN), "S23")
    assert (found.state, found.shown_by.startswith("baseline confirmed by L at ")) == (
        walk.DONE,
        True,
    )
    found = state(walk.walk(tmp_path, TOKEN), "S23b")
    assert (found.state, found.command) == (walk.NOT_DONE, f"cm release problems {tag}")
    cli.main(["--workspace", str(tmp_path), "release", "problems", tag])
    found = state(walk.walk(tmp_path, TOKEN), "S23b")
    assert found.state == walk.DONE and found.shown_by.startswith("problems declared on ")


def test_s24_is_walked_with_atc_and_names_the_first_missing_trace_report(tmp_path: Path) -> None:
    loaded(tmp_path, tags=True)
    assert "S24" not in keys(walk.walk(tmp_path, TOKEN))
    (tmp_path / "settings.toml").write_text(status_store.WORKSPACE + ATC)
    tag = "Release-1.0.0-FR-B2"
    release_run(tmp_path, tag)
    found = state(walk.walk(tmp_path, TOKEN), "S24")
    assert found.command == f"cm status unimplemented {tag}"
    reports = tmp_path / "output" / "reports"
    reports.mkdir(parents=True)
    for name in ("unimplemented", "test-trace", "requirements-trace", "matrix"):
        (reports / f"status-{name}-{tag}-20261010-000000.csv").write_text("x")
    assert state(walk.walk(tmp_path, TOKEN), "S24").argv == ["status", "parents", tag]
    (reports / f"status-parents-{tag}-20261010-000000.csv").write_text("x")
    assert state(walk.walk(tmp_path, TOKEN), "S24").state == walk.DONE


def release_run(folder: Path, tag: str) -> None:
    with sqlite3.connect(folder / "record.db") as db:
        commit = db.execute("SELECT commit_id FROM tag WHERE name = ?", (tag,)).fetchone()[0]
        db.execute(
            "INSERT INTO atc_run (folder, build_id, branch, commit_hash, job_status, stored_at)"
            " VALUES ('runs/90', '90', 'refs/heads/DevMaster', ?, 'Succeeded', 't')",
            (commit,),
        )
        db.execute("INSERT INTO atc_evidence VALUES ('runs/90', 't')")


def test_s24_with_no_atc_run_of_the_tags_commit_names_its_page_and_no_command(
    tmp_path: Path,
) -> None:
    loaded(tmp_path, tags=True, workspace=status_store.WORKSPACE + ATC)
    found = state(walk.walk(tmp_path, TOKEN), "S24")
    assert (found.state, found.kind, found.argv) == (walk.NOT_DONE, walk.ELSEWHERE, [])
    assert found.findings.startswith("No ATC run of Release-1.0.0-FR-B2's commit is loaded")


def test_s25_is_walked_with_a_map_and_names_the_files_load_then_the_check(
    tmp_path: Path,
) -> None:
    loaded(tmp_path, tags=True)
    assert "S25" not in keys(walk.walk(tmp_path, TOKEN))
    sql(tmp_path, "INSERT INTO component_map (position, pattern, component) VALUES (1, '*', 'All')")
    found = state(walk.walk(tmp_path, TOKEN), "S25")
    assert (found.state, found.command) == (walk.NOT_DONE, "cm record load files")
    sql(tmp_path, "INSERT INTO load_run VALUES (98, 'files', 's', 'f', '{}', 0)")
    found = state(walk.walk(tmp_path, TOKEN), "S25")
    assert found.state == walk.FINDINGS
    assert found.command == "cm excerpt check Release-1.0.0-FR-B2"
    assert "not produced" in found.findings


def test_s26_to_s28_are_done_with_their_rows_and_name_their_commands(tmp_path: Path) -> None:
    loaded(tmp_path, tags=True)
    tag = "Release-1.0.0-FR-B2"
    result = walk.walk(tmp_path, TOKEN)
    assert state(result, "S26").command == f"cm release scans {tag} <sheet>"
    assert state(result, "S27").command == f"cm release media {tag} <folder>"
    assert state(result, "S28").command == f"cm document bundle {tag} --repository <clone-folder>"
    for key in ("S26", "S27", "S28"):
        assert state(result, key).kind == walk.VALUES
    sql(tmp_path, "INSERT INTO release_scan VALUES (?, 'tool', 'c', 0, 'd', 'sheet')", (tag,))
    sql(
        tmp_path,
        "INSERT INTO release_decision (tag, kind, decided_by, text, decided_at)"
        " VALUES (?, 'promotion', 'L', 'go', 't')",
        (tag,),
    )
    sql(tmp_path, "INSERT INTO release_media VALUES (?, 'a.iso', 1, 'h', 't')", (tag,))
    sql(tmp_path, "INSERT INTO delivery_bundle VALUES (?, 'c', 'b.bundle', 'h', 't')", (tag,))
    result = walk.walk(tmp_path, TOKEN)
    assert state(result, "S26").shown_by == "promotion: go"
    assert state(result, "S27").shown_by == "1 files"
    assert state(result, "S28").shown_by == "b.bundle"


def test_s27b_is_walked_with_the_svd_section_and_done_once_the_svd_is_written(
    tmp_path: Path,
) -> None:
    loaded(tmp_path, tags=True)
    tag = "Release-1.0.0-FR-B2"
    assert "S27b" not in keys(walk.walk(tmp_path, TOKEN))
    (tmp_path / "settings.toml").write_text(
        status_store.WORKSPACE + '[svd]\nsections_folder = "svd"\n'
    )
    found = state(walk.walk(tmp_path, TOKEN), "S27b")
    assert (found.state, found.kind, found.command) == (
        walk.NOT_DONE,
        walk.VALUES,
        f"cm release svd {tag}",
    )
    reports = tmp_path / "output" / "reports"
    reports.mkdir(parents=True)
    (reports / f"svd-{tag}-20261028-000000.md").write_text("x")
    found = state(walk.walk(tmp_path, TOKEN), "S27b")
    assert (found.state, found.shown_by) == (walk.DONE, f"svd-{tag}-20261028-000000.md")


# The walk


def test_the_next_step_is_the_first_not_done_and_later_done_steps_are_listed(
    tmp_path: Path,
) -> None:
    loaded(tmp_path, tags=True)
    result = walk.walk(tmp_path, TOKEN)
    assert result.next is not None and result.next[0].key == "S6"
    assert state(result, "S21").state == walk.DONE
    assert state(result, "S5").state == walk.FINDINGS


def test_the_walk_exits_0_with_each_step_done(tmp_path: Path) -> None:
    started(tmp_path, '[workspace]\nname = "Demo"\nnetwork = "east"\n')
    result = walk.walk(tmp_path, {})
    assert (result.next, result.exit) == (None, 0)


def test_the_walk_exits_1_with_findings_alone(tmp_path: Path) -> None:
    loaded(tmp_path, tags=True)
    control(tmp_path)
    result = walk.walk(tmp_path, TOKEN)
    assert result.exit == 1


def test_the_walk_refuses_a_file_it_cannot_read_and_a_store_that_is_not_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text("[workspace\n")
    with pytest.raises(walk.Unreadable, match="not valid TOML"):
        walk.walk(tmp_path, {})
    assert resume(tmp_path, capsys)[0] == 2
    (tmp_path / "settings.toml").write_text(TRACKING)
    (tmp_path / "record.db").write_text("not a store")
    with pytest.raises(walk.Unreadable, match="is not a record store"):
        walk.walk(tmp_path, {})
    assert resume(tmp_path, capsys)[0] == 2


def test_no_settings_file_gives_set_up_the_settings_file_as_next(tmp_path: Path) -> None:
    result = walk.walk(tmp_path, {})
    assert result.next is not None and result.next[0].key == "S2"
    assert result.exit == 1


def test_the_other_work_is_named_by_section_and_never_as_next(tmp_path: Path) -> None:
    workspace = TRACKING + '[warehouse]\nserver = "s"\ncm_database = "CM"\nuser = "u"\n'
    started(tmp_path, workspace)
    sql(tmp_path, "INSERT INTO service (service_key, name) VALUES ('a', 'A')")
    sql(tmp_path, "INSERT INTO transfer (reference) VALUES ('r-1')")
    sql(tmp_path, "INSERT INTO receipt (reference) VALUES ('r-2')")
    result = walk.walk(tmp_path, TOKEN)
    assert result.other_work == [
        "Transfers 1",
        "Receipts 1",
        "Warehouse",
        "Shared Services 1",
    ]
    assert result.next is not None and result.next[0].key == "S4"


def test_a_next_step_that_reads_the_server_with_no_token_adds_the_note(tmp_path: Path) -> None:
    loaded(tmp_path, code=False)
    result = walk.walk(tmp_path, {})
    assert result.next is not None and result.next[0].key == "S5"
    assert result.token_note == "CM_TOKEN"
    assert walk.walk(tmp_path, TOKEN).token_note == ""


def test_a_resume_leaves_the_store_and_the_folder_as_they_were(tmp_path: Path) -> None:
    loaded(tmp_path, tags=True, workspace=status_store.WORKSPACE + ATC + INTAKE)
    before = hashes(tmp_path)
    listed = sorted(p.name for p in tmp_path.iterdir())
    walk.walk(tmp_path, TOKEN)
    assert hashes(tmp_path) == before
    assert sorted(p.name for p in tmp_path.iterdir()) == listed


def test_the_next_steps_argument_list_has_the_workspace_folder_where_given(tmp_path: Path) -> None:
    started(tmp_path)
    result = walk.walk(tmp_path, TOKEN)
    assert walk.argv(result, None) == ["record", "load", "work-items"]
    assert walk.argv(result, "folder") == ["--workspace", "folder", "record", "load", "work-items"]


def test_run_on_a_step_that_needs_values_prints_the_page_and_runs_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path)
    code, out, _ = resume(tmp_path, capsys, "--run")
    assert code == 1
    assert "Next: Control Change" in out
    assert "Running:" not in out


def test_the_text_has_the_columns_and_the_json_has_the_keys(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path)
    _, out, _ = resume(tmp_path, capsys)
    assert out.splitlines()[0].split() == ["Step", "State", "Shown", "by"]
    _, out, _ = resume(tmp_path, capsys, json_out=True)
    body = json.loads(out)
    assert set(body) == {"steps", "next", "unseen", "other_work", "token_note"}
    assert set(body["steps"][0]) == {
        "step",
        "page",
        "section",
        "repository",
        "state",
        "shown_by",
        "findings",
    }
    assert set(body["next"]) == {"step", "page", "section", "file", "kind", "command"}


def test_the_record_resume_row_is_in_the_commands_list() -> None:
    from cmkit.record import commands

    assert any(name.startswith("record resume") for name, _ in commands.COMMANDS)


def test_s23_names_the_audits_refusal_where_the_tags_repository_is_not_named(
    tmp_path: Path,
) -> None:
    loaded(tmp_path, tags=True)
    sql(tmp_path, "UPDATE tag SET repository = 'Gone'")
    found = state(walk.walk(tmp_path, TOKEN), "S23")
    assert (
        found.state,
        found.findings.endswith(
            "name it under code.repositories, or under repositories in the split layout"
        ),
    ) == (
        walk.NOT_DONE,
        True,
    )


def test_s18_reads_the_pull_requests_of_the_code_sections_repository_alone(
    tmp_path: Path,
) -> None:
    loaded(tmp_path)
    status_store.copy_pull_request(tmp_path, 34, 9999, repository="Gone")
    found = state(walk.walk(tmp_path, TOKEN), "S18")
    assert found.findings == "6 pull requests: no approval 6, no change linked 1"


def test_s16_names_a_pull_request_of_the_code_sections_repository_alone(tmp_path: Path) -> None:
    loaded(tmp_path)
    before = state(walk.walk(tmp_path, TOKEN), "S16").shown_by
    status_store.copy_pull_request(
        tmp_path, 34, 9999, repository="Gone", closed_at="2099-01-01T00:00:00Z"
    )
    assert state(walk.walk(tmp_path, TOKEN), "S16").shown_by == before
    assert before == "pull request 43, change 218"


# The walks' code findings


@pytest.mark.parametrize(
    "named", ["Scans And Promotion", "Record Scan Results And The Promotion Decision"]
)
def test_a_step_the_newest_tags_kind_leaves_out_is_passed_with_its_reason(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, named: str
) -> None:
    # The second name is the title the step's page had before the manual had parts.
    leave = f'[release.leave_out]\n"Post" = ["{named}"]\n'
    loaded(tmp_path, tags=True, workspace=status_store.WORKSPACE + status_store.TYPES + leave)
    control(tmp_path)
    monkeypatch.setenv("CM_TOKEN", "secret-token")
    tag = status_store.FR
    for argv in (
        ["status", "changes"],
        ["status", "approved"],
        ["status", "reviews"],
        ["release", "contents", tag],
        ["release", "audit", tag],
        ["release", "problems", tag],
    ):
        cli.main(["--workspace", str(tmp_path), *argv])
    capsys.readouterr()
    result = walk.walk(tmp_path, TOKEN)
    assert state(result, "S26").state == walk.LEFT_OUT
    assert state(result, "S26").shown_by == "not taken by Post releases"
    assert result.next is not None and result.next[0].key == "S27"
    _, out, _ = resume(tmp_path, capsys)
    assert "not taken by Post releases" in out


def test_the_policy_check_is_walked_and_done_from_its_evidence_file(tmp_path: Path) -> None:
    policies = '[policies]\nbuild = "CI"\n'
    loaded(tmp_path, workspace=status_store.WORKSPACE + policies)
    result = walk.walk(tmp_path, TOKEN)
    assert state(result, "S9b").state == walk.NOT_DONE
    assert state(result, "S9b").command == "cm pipeline policies"
    evidence = tmp_path / "output" / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "policies-20261025-120000.json").write_text(
        json.dumps({"as_of": "2026-10-25T12:00:00Z", "rows": [], "exit": 0})
    )
    assert state(walk.walk(tmp_path, TOKEN), "S9b").state == walk.DONE
    (evidence / "policies-20261025-130000.json").write_text(
        json.dumps({"as_of": "2026-10-25T13:00:00Z", "rows": [{"Policy": "x"}], "exit": 1})
    )
    assert state(walk.walk(tmp_path, TOKEN), "S9b").state == walk.FINDINGS


def test_the_page_line_names_the_page_and_its_filled_copy_where_there_is_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CM_TOKEN", raising=False)
    started(tmp_path)
    _, out, _ = resume(tmp_path, capsys)
    assert "Page: Tokens\n" in out
    filled = tmp_path / "output" / "manual" / "Installation"
    filled.mkdir(parents=True)
    (filled / "Tokens.md").write_text("# Tokens\n")
    _, out, _ = resume(tmp_path, capsys)
    assert f"Page: Tokens, {filled / 'Tokens.md'}" in out
    assert "docs/Installation" not in out


def test_a_folder_with_no_server_says_the_walk_is_for_a_folder_with_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    started(tmp_path, '[workspace]\nname = "South"\nnetwork = "south"\n')
    sql(tmp_path, "INSERT INTO transfer (reference) VALUES ('r-1')")
    sql(tmp_path, "INSERT INTO receipt (reference) VALUES ('r-2')")
    code, out, _ = resume(tmp_path, capsys)
    assert "This folder has no server; the walk is for a folder with one" in out
    assert "Each step of the walk is done" not in out
    assert "Other work in the store: Transfers 1, Receipts 1" in out
    assert code == 0


def test_the_other_work_counts_each_kind_of_row_apart(tmp_path: Path) -> None:
    started(tmp_path)
    sql(tmp_path, "INSERT INTO site_expected (site, system) VALUES ('s', 'a')")
    sql(
        tmp_path,
        "INSERT INTO install (site, system) VALUES ('s', 'a')",
    )
    sql(
        tmp_path,
        "INSERT INTO install (site, system) VALUES ('s', 'b')",
    )
    sql(tmp_path, "INSERT INTO excerpt (change_id, produced_at) VALUES (7, 't')")
    sql(tmp_path, "INSERT INTO excerpt_mark (change_id, component) VALUES (7, 'C')")
    result = walk.walk(tmp_path, TOKEN)
    assert result.other_work == ["Site expectations 1", "Installs 2", "Component lists 1, marks 1"]


def test_the_last_line_says_findings_are_open_where_a_step_reads_findings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    started(tmp_path, '[workspace]\nname = "Demo"\nnetwork = "north"\n[code]\nrepository = "R"\n')
    result = walk.Walk()
    result.steps = [
        (walk.all_steps()[0], walk.State(walk.DONE, "cm")),
        (walk.all_steps()[4], walk.State(walk.FINDINGS, "code", "1 commits")),
    ]
    assert walk.text(result).endswith("Each step of the walk is done, with findings open")


def test_a_pull_request_build_found_in_the_evidence_store_says_so(tmp_path: Path) -> None:
    loaded(tmp_path, workspace=status_store.WORKSPACE + ATC)
    atc_run(tmp_path, build="636")
    result = walk.walk(tmp_path, TOKEN)
    assert state(result, "S9").shown_by == "build 636, read from the evidence store"


def test_a_store_that_lacks_a_column_gives_record_create(tmp_path: Path) -> None:
    started(tmp_path)
    sql(tmp_path, "ALTER TABLE change_request DROP COLUMN requirement_id")
    result = walk.walk(tmp_path, TOKEN)
    assert result.next is not None and result.next[0].key == "S2"
    assert result.next[1].command == "cm record create"


def test_a_findings_row_says_its_count_once() -> None:
    step = walk.all_steps()[0]
    same = walk.State(walk.FINDINGS, "audit fail at T", "audit fail at T")
    assert walk._shown(step, same) == f"audit fail at T; see {step.page}"
    counted = walk.State(walk.FINDINGS, "13 findings", "13 findings: open 11, resolved 2")
    assert walk._shown(step, counted) == f"13 findings: open 11, resolved 2; see {step.page}"
    other = walk.State(walk.FINDINGS, "code load finished T, 9 commits", "9 commits: unlinked 2")
    assert walk._shown(step, other) == (
        f"code load finished T, 9 commits; 9 commits: unlinked 2; see {step.page}"
    )


def test_resume_reads_an_app_workspace_through_the_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import api
    from tests.unit.test_cli_settings_load import FakeClient as SettingsServer
    from tests.unit.test_settings_join import APP

    (tmp_path / "settings.toml").write_text(APP)
    store.create(tmp_path)
    monkeypatch.setenv("CM_TOKEN", "t")
    monkeypatch.setattr(api, "SettingsClient", SettingsServer)
    code, out, err = resume(tmp_path, capsys)
    assert "is the app's settings file" not in out + err
    assert "cm-kit Workspace  done   CM System, office" in out
    assert "Run: cm record manual <docs-folder>" in out
    assert code == 1
