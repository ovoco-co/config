import json
import shutil
from pathlib import Path

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from cmkit.atc import atc
from cmkit.pipeline import audit
from cmkit.release import shipping
from cmkit.store import store
from tests.unit.status_store import FR, WORKSPACE, loaded
from tests.unit.toml_text import toml_string

STORE = Path(__file__).parent.parent / "fixtures" / "atc" / "store"


def ready(tmp_path: Path, tags: bool = False) -> settings_module.Settings:
    shutil.copytree(STORE, tmp_path / "evidence-store")
    workspace = WORKSPACE + f"[atc]\nevidence_store = {toml_string(tmp_path / 'evidence-store')}\n"
    return loaded(tmp_path, tags=tags, workspace=workspace)


def test_the_atc_section_is_read_from_the_settings_file(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '[atc]\nevidence_store = "E"\nrequirements = "reqs"\n'
    )
    s = settings_module.load(tmp_path)
    assert s.atc_evidence_store == "E" and s.atc_requirements == "reqs"


def test_collect_writes_each_run_record_once(tmp_path: Path) -> None:
    s = ready(tmp_path)
    first = atc.collect(s, tmp_path, "T1", dry_run=True)
    assert (first.read, first.new) == (3, 3) and atc.rows(s, tmp_path, False) == []
    assert atc.collect(s, tmp_path, "T1", dry_run=False).new == 3
    again = atc.collect(s, tmp_path, "T2", dry_run=False)
    assert (again.new, again.already, again.skipped) == (0, 3, [])


def test_collect_skips_and_names_a_file_that_is_no_run_record(tmp_path: Path) -> None:
    s = ready(tmp_path)
    bad = tmp_path / "evidence-store" / "X" / "run.json"
    bad.parent.mkdir()
    bad.write_text('{"run": "no"}')
    report = atc.collect(s, tmp_path, "T", dry_run=False)
    assert report.new == 3 and report.skipped == ["X/run.json"] and report.flagged()


def test_collect_needs_the_evidence_store_line_and_its_folder(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    with pytest.raises(settings_module.SettingMissing, match="atc.evidence_store"):
        atc.collect(s, tmp_path, "T", dry_run=False)
    (tmp_path / "settings.toml").write_text(WORKSPACE + '[atc]\nevidence_store = "nowhere"\n')
    with pytest.raises(atc.Refused, match="No folder"):
        atc.collect(settings_module.load(tmp_path), tmp_path, "T", dry_run=False)


def test_runs_lists_newest_first_with_the_result_of_each(tmp_path: Path) -> None:
    s = ready(tmp_path)
    atc.collect(s, tmp_path, "T", dry_run=False)
    rows = atc.rows(s, tmp_path, False)
    assert list(rows[0]) == atc.COLUMNS
    assert [(r["Build"], r["Result"]) for r in rows] == [
        ("503", "passed"),
        ("502", "failed"),
        ("501", "passed"),
    ]
    assert rows[0]["Branch"] == "DevMaster" and rows[2]["Branch"] == "pull request 36"


def test_verify_reads_intact_altered_and_missing(tmp_path: Path) -> None:
    s = ready(tmp_path)
    atc.collect(s, tmp_path, "T", dry_run=False)
    run = tmp_path / "evidence-store" / "Example-Project" / "Example-Project" / "22"
    assert {r["Evidence"] for r in atc.rows(s, tmp_path, True)} == {"intact"}
    (run / "501" / "reports" / "summary.md").write_text("changed")
    (run / "502" / "exports" / "trace_metrics.json").unlink()
    by = {r["Build"]: r["Evidence"] for r in atc.rows(s, tmp_path, True)}
    assert by == {"501": "altered", "502": "missing", "503": "intact"}
    assert atc.flagged(atc.rows(s, tmp_path, True)) and not atc.flagged(
        atc.rows(s, tmp_path, False)
    )


def test_verify_reads_a_run_a_windows_agent_stored_with_backslash_paths(tmp_path: Path) -> None:
    s = ready(tmp_path)
    atc.collect(s, tmp_path, "T", dry_run=False)
    record = (
        tmp_path
        / "evidence-store"
        / "Example-Project"
        / "Example-Project"
        / "22"
        / "503"
        / "run.json"
    )
    body = json.loads(record.read_text())
    for entry in body["evidence"]["files"]:
        entry["path"] = entry["path"].replace("/", "\\")
    assert any("\\" in e["path"] for e in body["evidence"]["files"])
    record.write_text(json.dumps(body))
    by = {r["Build"]: r["Evidence"] for r in atc.rows(s, tmp_path, True)}
    assert by["503"] == "intact"


def test_the_job_status_reads_as_a_result() -> None:
    assert atc.result("Succeeded") == "passed" and atc.result("Failed") == "failed"
    assert atc.result("SucceededWithIssues") == "passed with issues"
    assert atc.result("Canceled") == "failed"


def test_the_unit_test_audit_shows_each_pull_requests_atc_run(tmp_path: Path) -> None:
    s = ready(tmp_path)
    atc.collect(s, tmp_path, "T", dry_run=False)
    by = {r["Pull request"]: r for r in audit.rows(s, tmp_path).rows}
    assert "ATC" in audit.columns(s) and by[36]["ATC"] == "passed" and by[44]["ATC"] == "failed"
    assert by[34]["ATC"] == "none" and by[34]["Finding"] == "no approval; no ATC run"
    assert by[44]["Finding"] == "no change linked; no approval; ATC gates failed"


def test_the_unit_test_audit_has_no_atc_column_without_the_section(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    assert "ATC" not in audit.columns(s) and "ATC" not in audit.rows(s, tmp_path).rows[0]


def test_an_atc_finding_comes_after_the_review_findings() -> None:
    assert audit.findings(False, [217], "reviewed", "failed") == ["ATC gates failed"]
    assert audit.findings(False, [217], "reviewed", "none") == ["no ATC run"]
    assert audit.findings(False, [217], "reviewed", "passed") == []
    assert audit.findings(False, [217], "no approval", "failed") == [
        "no approval",
        "ATC gates failed",
    ]
    assert audit.findings(False, [217], "reviewed", None) == []


def test_the_release_status_has_the_atc_run_of_the_tagged_commit(tmp_path: Path) -> None:
    s = ready(tmp_path, tags=True)
    by = {r["Check"]: r for r in shipping.status(s, tmp_path, FR)}
    assert by["ATC"]["State"] == "not run"
    atc.collect(s, tmp_path, "T", dry_run=False)
    by = {r["Check"]: r for r in shipping.status(s, tmp_path, FR)}
    assert by["ATC"]["State"] == "passed" and "503" in by["ATC"]["Detail"]
    with store.connect(tmp_path) as db:
        db.execute("UPDATE atc_run SET job_status = 'Failed' WHERE build_id = '503'")
    rows = shipping.status(s, tmp_path, FR)
    assert {r["Check"]: r["State"] for r in rows}["ATC"] == "failed" and shipping.blocked(rows)


def test_the_release_status_reads_the_atc_run_on_the_branch_of_the_tags_repository(
    tmp_path: Path,
) -> None:
    from dataclasses import replace

    s = replace(ready(tmp_path, tags=True), more_repositories={"History": "line-a"})
    atc.collect(s, tmp_path, "T", dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE tag SET repository = 'history' WHERE name = ?", (FR,))
        db.execute("UPDATE atc_run SET branch = 'refs/heads/line-a' WHERE build_id = '503'")
    by = {r["Check"]: r for r in shipping.status(s, tmp_path, FR)}
    assert by["ATC"]["State"] == "passed" and "503" in by["ATC"]["Detail"]


def test_the_release_status_has_no_atc_row_without_the_section(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    assert "ATC" not in {r["Check"] for r in shipping.status(s, tmp_path, FR)}


INTAKE = (
    '[intake]\nexport_type = "CR"\nnumber_field = "Number"\nreference_field = "Req"\n'
    '[intake.fields]\n"Number" = "Custom.Number"\n'
)
DOCUMENT = (
    "# [#K-1] Title\n\n| Field | Value |\n|---|---|\n"
    "| Type | CR |\n| Number | T-1 |\n| Req | R-1 |\n"
)


def test_with_atc_requirements_the_list_says_whether_atcs_file_is_there(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    reqs = tmp_path / "reqs"
    reqs.mkdir()
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "D"\nnetwork = "n"\n'
        + INTAKE
        + f"[atc]\nrequirements = {toml_string(reqs)}\n"
    )
    base = ["--workspace", str(tmp_path)]
    cli.main([*base, "record", "create"])
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "a.md").write_text(DOCUMENT)
    assert cli.main([*base, "intake", "convert", str(tmp_path / "x")]) == 0
    assert not (tmp_path / "requirements").exists()
    capsys.readouterr()
    cli.main([*base, "--json", "intake", "list"])
    assert json.loads(capsys.readouterr().out)[0]["Requirement file"] == "missing"
    (reqs / "K-1.req.md").write_text("# ATC Converted Requirement\n")
    cli.main([*base, "--json", "intake", "list"])
    assert json.loads(capsys.readouterr().out)[0]["Requirement file"] == "found"


def test_without_atc_the_convert_writes_no_file_and_the_list_has_no_file_column(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "D"\nnetwork = "n"\n' + INTAKE)
    base = ["--workspace", str(tmp_path)]
    cli.main([*base, "record", "create"])
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "a.md").write_text(DOCUMENT)
    assert cli.main([*base, "intake", "convert", str(tmp_path / "x")]) == 0
    assert not (tmp_path / "requirements").exists()
    assert "files" not in capsys.readouterr().out
    cli.main([*base, "--json", "intake", "list"])
    assert "Requirement file" not in json.loads(capsys.readouterr().out)[0]
    cli.main([*base, "intake", "list"])
    assert "Requirement file" not in capsys.readouterr().out


def test_the_version_of_a_run_is_one_line_however_the_record_wrote_it() -> None:
    banner = "   ___  .____.\n  /   \\ |    |\n\n\n***ATC Version: 6.13.0"
    assert atc.version(banner) == "6.13.0"
    assert atc.version("6.13.0+local.1") == "6.13.0+local.1"
    assert atc.version("  nightly build\nof today ") == "nightly build of today"
    assert atc.version("x" * 80) == "x" * 40
    assert atc.version("") == ""


def test_a_table_cell_with_line_ends_prints_on_one_line() -> None:
    from cmkit import table

    assert table.render([{"A": "one\r\ntwo\tthree", "B": 1}]).splitlines() == [
        "A              B",
        "one two three  1",
    ]


@pytest.mark.parametrize(
    ("lines", "named"),
    [
        ('[work_tracking]\napprovers = ["<name>"]\n', "work_tracking.approvers"),
        ('[atc]\nsources_folders = ["<x>"]\n', "atc.sources_folders"),
        ('[intake.fields]\n"<number-field>" = "<server-number-field>"\n', "intake.fields"),
        ('[intake.fields]\n"Change Number" = "<server-number-field>"\n', "intake.fields"),
        ('[release.types]\n"<a>" = "<b>"\n', "release.types"),
    ],
)
def test_a_placeholder_left_in_a_list_or_a_table_of_the_settings_file_is_refused(
    tmp_path: Path, lines: str, named: str
) -> None:
    from cmkit import settings as settings_module

    (tmp_path / "settings.toml").write_text('[workspace]\nname = "D"\nnetwork = "n"\n' + lines)
    with pytest.raises(settings_module.BadSettingsFile, match=f"{named}.* still has its angle"):
        settings_module.load(tmp_path)
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "<workspace-name>"\nnetwork = "n"\n'
    )
    with pytest.raises(settings_module.BadSettingsFile, match="workspace.name still has its angle"):
        settings_module.load(tmp_path)


def test_a_placeholder_left_on_the_output_folder_line_is_refused(tmp_path: Path) -> None:
    from cmkit import settings as settings_module

    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "D"\nnetwork = "n"\n[output]\nfolder = "<output-folder>"\n'
    )
    with pytest.raises(settings_module.BadSettingsFile, match="output.folder still has its angle"):
        settings_module.load(tmp_path)


def test_a_windows_path_with_single_backslashes_gets_advice_on_how_to_write_it(
    tmp_path: Path,
) -> None:
    from cmkit import settings as settings_module

    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "D"\nnetwork = "n"\n[atc]\nevidence_store = "C:\\ado-agent\\store"\n'
    )
    with pytest.raises(settings_module.BadSettingsFile, match="forward slashes"):
        settings_module.load(tmp_path)


def test_a_path_whose_backslashes_became_a_tab_or_a_line_end_is_refused(tmp_path: Path) -> None:
    from cmkit import settings as settings_module

    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "D"\nnetwork = "n"\n[atc]\nevidence_store = "C:\\tools\\new"\n'
    )
    with pytest.raises(
        settings_module.BadSettingsFile, match="atc.evidence_store.*forward slashes"
    ):
        settings_module.load(tmp_path)


def test_collect_writes_the_settings_projects_runs_and_counts_another_projects(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path)
    source = tmp_path / "evidence-store" / "Example-Project" / "Example-Project" / "22" / "501"
    other = tmp_path / "evidence-store" / "Other-Project" / "Other" / "9" / "901"
    shutil.copytree(source, other)
    record = json.loads((other / "run.json").read_text())
    record["run"]["team_project"] = "Other-Project"
    (other / "run.json").write_text(json.dumps(record))
    report = atc.collect(s, tmp_path, "T", dry_run=False)
    assert (report.read, report.new, report.another) == (3, 3, 1)
    assert "Another project's: 1" in atc.text(report)


def test_collect_writes_and_keeps_the_runs_of_a_listed_repository_in_another_project(
    tmp_path: Path,
) -> None:
    from dataclasses import replace

    s = ready(tmp_path)
    source = tmp_path / "evidence-store" / "Example-Project" / "Example-Project" / "22" / "501"
    other = tmp_path / "evidence-store" / "Other-Project" / "Other" / "9" / "901"
    shutil.copytree(source, other)
    record = json.loads((other / "run.json").read_text())
    record["run"]["team_project"] = "Other-Project"
    (other / "run.json").write_text(json.dumps(record))
    listed = replace(
        s, repository_projects={s.require_repository(): s.project or "", "Other": "Other-Project"}
    )
    report = atc.collect(listed, tmp_path, "T1", dry_run=False)
    assert (report.read, report.new, report.another) == (4, 4, 0)
    again = atc.collect(listed, tmp_path, "T2", dry_run=False)
    assert (again.removed, again.already) == (0, 4)


def test_a_run_under_a_new_folder_of_the_store_reads_as_already_loaded_and_takes_it(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path)
    atc.collect(s, tmp_path, "T1", dry_run=False)
    inner = tmp_path / "evidence-store" / "Example-Project"
    workspace = WORKSPACE + f"[atc]\nevidence_store = {toml_string(inner)}\n"
    (tmp_path / "settings.toml").write_text(workspace)
    moved = settings_module.load(tmp_path)
    again = atc.collect(moved, tmp_path, "T2", dry_run=False)
    assert (again.new, again.already) == (0, 3)
    rows = atc.rows(moved, tmp_path, verify=True)
    assert len(rows) == 3 and {r["Evidence"] for r in rows} == {"intact"}


def test_the_release_status_reads_a_run_built_from_the_tag(tmp_path: Path) -> None:
    s = ready(tmp_path, tags=True)
    atc.collect(s, tmp_path, "T", dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE atc_run SET branch = ? WHERE build_id = '503'", (f"refs/tags/{FR}",))
    by = {r["Check"]: r for r in shipping.status(s, tmp_path, FR)}
    assert by["ATC"]["State"] == "passed" and "503" in by["ATC"]["Detail"]
    assert atc.branch(f"refs/tags/{FR}") == f"tag {FR}"


def test_collect_removes_another_projects_runs_an_earlier_collect_stored(tmp_path: Path) -> None:
    s = ready(tmp_path)
    atc.collect(s, tmp_path, "T1", dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE atc_run SET project = 'Other-Project' WHERE build_id = '501'")
    record_file = (
        tmp_path
        / "evidence-store"
        / "Example-Project"
        / "Example-Project"
        / "22"
        / "501"
        / "run.json"
    )
    record = json.loads(record_file.read_text())
    record["run"]["team_project"] = "Other-Project"
    record_file.write_text(json.dumps(record))
    report = atc.collect(s, tmp_path, "T2", dry_run=False)
    assert report.removed == 1 and "Another project's removed: 1" in atc.text(report)
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM atc_run WHERE build_id = '501'").fetchone()[0] == 0


def no_atc(tmp_path: Path, tags: bool = False) -> settings_module.Settings:
    shutil.copytree(STORE, tmp_path / "evidence-store")
    code = '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
    tables = (
        '[code.repositories."Example-Project"]\nintegration_branch = "DevMaster"\natc = false\n'
    )
    workspace = WORKSPACE.replace(code, tables)
    workspace += f"[atc]\nevidence_store = {toml_string(tmp_path / 'evidence-store')}\n"
    return loaded(tmp_path, tags=tags, workspace=workspace)


def test_a_repository_whose_table_says_atc_false_runs_no_atc(tmp_path: Path) -> None:
    s = no_atc(tmp_path)
    assert not s.runs_atc("example-project") and not s.runs_atc()
    assert ready(tmp_path / "other").runs_atc()


def test_an_atc_line_that_is_not_true_or_false_is_refused(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "north"\n'
        '[code.repositories.Tools]\nintegration_branch = "trunk"\natc = "no"\n'
    )
    with pytest.raises(
        settings_module.BadSettingsFile,
        match="^Settings file code.repositories.Tools.atc has to be true or false$",
    ):
        settings_module.load(tmp_path)


def test_the_audit_of_a_repository_that_runs_no_atc_has_none_and_no_finding(
    tmp_path: Path,
) -> None:
    s = no_atc(tmp_path)
    by = {r["Pull request"]: r for r in audit.rows(s, tmp_path).rows}
    assert by[34]["ATC"] == "none" and by[34]["Finding"] == "no approval"


def test_the_release_status_of_a_repository_that_runs_no_atc_reads_not_used(
    tmp_path: Path,
) -> None:
    s = no_atc(tmp_path, tags=True)
    by = {r["Check"]: r for r in shipping.status(s, tmp_path, FR)}
    assert (by["ATC"]["State"], by["ATC"]["Detail"]) == ("not used", "")
