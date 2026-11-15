import json
import re
import sqlite3
import tomllib
from pathlib import Path
from typing import Any

import pytest

import cmkit
from cmkit import cli
from cmkit import settings as settings_module
from cmkit.record import store, types
from tests.fakes import FakeClient, FakeReader
from tests.unit.status_store import SECOND

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = '[workspace]\nname = "Demo"\nnetwork = "north"\n'


def run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = cli.main(argv)
    out, err = capsys.readouterr()
    return code, out, err


def test_no_arguments_and_help_list_the_commands_and_version_prints(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, out, _ = run([], capsys)
    assert code == 2
    assert "record" in out and "create" in out and "status" in out
    with pytest.raises(SystemExit) as stop:
        cli.main(["--help"])
    assert stop.value.code == 0
    assert "record" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        cli.main(["--version"])
    assert capsys.readouterr().out == f"cm {cmkit.__version__}\n"


def test_the_package_states_the_version_once_and_the_build_reads_it() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert "version" not in project["project"]
    assert project["project"]["dynamic"] == ["version"]
    assert project["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "cmkit.__version__"}
    assert cmkit.__version__ == "0.8.0"


def test_record_create_makes_the_store_and_exits_0(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    code, out, _ = run(["--workspace", str(tmp_path), "record", "create"], capsys)
    assert code == 0
    assert out.strip() == f"Created record.db with {len(types.RECORD_TYPES)} record types"
    assert (tmp_path / "record.db").is_file()


def test_record_create_again_says_it_exists_and_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    run(["--workspace", str(tmp_path), "record", "create"], capsys)
    before = (tmp_path / "record.db").read_bytes()
    code, out, _ = run(["--workspace", str(tmp_path), "record", "create"], capsys)
    assert code == 0
    assert out.strip() == "record.db exists; nothing changed"
    assert (tmp_path / "record.db").read_bytes() == before


def test_record_status_prints_a_row_per_type_and_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    run(["--workspace", str(tmp_path), "record", "create"], capsys)
    code, out, _ = run(["--workspace", str(tmp_path), "record", "status"], capsys)
    assert code == 0
    assert out.splitlines()[0].split() == ["Record", "type", "Rows"]
    assert "work_item" in out and "load_run" in out
    code, out, _ = run(["--workspace", str(tmp_path), "--json", "record", "status"], capsys)
    assert json.loads(out) == {t.name: 0 for t in types.RECORD_TYPES}


def test_no_settings_file_names_the_path_on_stderr_and_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = run(["--workspace", str(tmp_path), "record", "status"], capsys)
    assert code == 2
    assert out == ""
    assert err.strip() == f"No settings file: {tmp_path / 'settings.toml'}"


def test_no_store_names_the_path_and_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    code, _, err = run(["--workspace", str(tmp_path), "record", "status"], capsys)
    assert code == 2
    assert err.strip() == f"No record store: {tmp_path / 'record.db'}; run cm record create"


def test_record_types_prints_each_type_and_json_matches_the_definitions(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, out, _ = run(["record", "types"], capsys)
    assert code == 0
    assert "work_item" in out and "parent_id" in out
    code, out, _ = run(["--json", "record", "types"], capsys)
    assert [t["name"] for t in json.loads(out)] == [t.name for t in types.RECORD_TYPES]
    code, out, _ = run(["record", "types", "--markdown"], capsys)
    assert out.startswith("# Records")


TRACKING = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
    'token_variable = "DEMO_TOKEN"\n'
)


@pytest.fixture
def loaded_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    from cmkit.record import load_work_items

    (tmp_path / "settings.toml").write_text(TRACKING)
    monkeypatch.setattr(load_work_items, "Client", FakeClient)
    monkeypatch.setenv("DEMO_TOKEN", "secret-token")
    FakeClient.reset()
    cli.main(["--workspace", str(tmp_path), "record", "create"])
    return tmp_path


def test_the_work_item_load_adds_the_iteration_path_to_an_earlier_store(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import sqlite3

    with sqlite3.connect(loaded_folder / "record.db") as db:
        db.execute("ALTER TABLE work_item DROP COLUMN iteration_path")
    code, _, err = run(["--workspace", str(loaded_folder), "record", "load", "work-items"], capsys)
    assert code == 0, err
    with sqlite3.connect(loaded_folder / "record.db") as db:
        named = {r[1] for r in db.execute("PRAGMA table_info(work_item)")}
    assert "iteration_path" in named


def test_load_writes_items_states_and_a_run_prints_the_report_and_exits_0(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = run(
        ["--workspace", str(loaded_folder), "record", "load", "work-items"], capsys
    )
    assert code == 0, err
    assert "Read: Feature 5, User Story 1, Bug 2" in out
    assert "New: work_item 21, work_item_state" in out
    reports = list((loaded_folder / "output" / "reports").glob("work-items-*.json"))
    assert len(reports) == 1
    assert FakeClient.made[0].token == "secret-token"


def test_a_second_load_reports_zero_new_rows(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(loaded_folder), "record", "load", "work-items"], capsys)
    code, out, _ = run(
        ["--workspace", str(loaded_folder), "--json", "record", "load", "work-items"], capsys
    )
    assert code == 0
    assert json.loads(out)["new"] == {"work_item": 0, "work_item_state": 0, "iteration": 0}


def test_reload_reads_the_work_items_again_and_counts_the_revisions_filled(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(loaded_folder), "record", "load", "work-items"], capsys)
    code, out, _ = run(
        ["--workspace", str(loaded_folder), "--json", "record", "load", "work-items", "--reload"],
        capsys,
    )
    assert code == 0
    assert json.loads(out)["new"]["filled"] == 0


def test_reload_is_refused_for_a_loader_other_than_the_work_items(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(
        ["--workspace", str(loaded_folder), "record", "load", "code", "--reload"], capsys
    )
    assert code == 2
    assert "--reload is for the work-items loader" in err


def test_dry_run_prints_the_report_and_changes_nothing(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(
        ["--workspace", str(loaded_folder), "record", "load", "work-items", "--dry-run"], capsys
    )
    assert code == 0
    assert "Dry run: nothing written" in out
    code, out, _ = run(["--workspace", str(loaded_folder), "--json", "record", "status"], capsys)
    assert json.loads(out) == {t.name: 0 for t in types.RECORD_TYPES}
    assert not (loaded_folder / "output" / "reports").exists()


def test_parents_absent_exits_1_with_the_item_listed(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = lambda reader: reader.remove(217)
    code, out, _ = run(["--workspace", str(loaded_folder), "record", "load", "work-items"], capsys)
    assert code == 1
    assert "Parents absent from the store: 220, 221" in out


def test_a_busy_store_exits_2_with_the_message(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmkit.record import store

    original = store.connect
    monkeypatch.setattr(store, "connect", lambda folder, timeout=5.0: original(folder, 0.2))
    other = sqlite3.connect(loaded_folder / "record.db")
    other.execute("begin immediate")
    try:
        code, out, err = run(
            ["--workspace", str(loaded_folder), "record", "load", "work-items"], capsys
        )
    finally:
        other.rollback()
        other.close()
    assert code == 2
    assert err.strip() == "record.db is in use by another run"
    assert out == ""


def test_missing_credential_names_the_variable_and_exits_2(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DEMO_TOKEN")
    code, out, err = run(
        ["--workspace", str(loaded_folder), "record", "load", "work-items"], capsys
    )
    assert code == 2
    assert err.strip() == "Environment variable DEMO_TOKEN is not set"
    assert out == ""


def test_refused_credential_and_unreachable_server_exit_2_with_the_reason(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import ado

    FakeClient.failure = ado.CredentialRefused(
        "http://server/DefaultCollection refused the credential (401)"
    )
    code, _, err = run(["--workspace", str(loaded_folder), "record", "load", "work-items"], capsys)
    assert code == 2 and "refused the credential (401)" in err
    FakeClient.failure = ado.Unreachable(
        "Could not reach http://server/DefaultCollection: timed out"
    )
    code, _, err = run(["--workspace", str(loaded_folder), "record", "load", "work-items"], capsys)
    assert code == 2 and "Could not reach http://server/DefaultCollection: timed out" in err
    assert "secret-token" not in err


def test_the_credential_appears_in_no_output(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, out, err = run(
        ["--workspace", str(loaded_folder), "--json", "record", "load", "work-items"], capsys
    )
    assert "secret-token" not in out + err
    for path in (loaded_folder / "output" / "reports").glob("*.json"):
        assert "secret-token" not in path.read_text()


def test_missing_work_tracking_setting_exits_2_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    cli.main(["--workspace", str(tmp_path), "record", "create"])
    code, _, err = run(["--workspace", str(tmp_path), "record", "load", "work-items"], capsys)
    assert code == 2
    assert err.strip() == "Settings file names no work_tracking.collection"


EXPORT = Path(__file__).parent.parent / "fixtures" / "export"
INTAKE_WORKSPACE = TRACKING + (
    '[intake]\nexport_type = "Change Request (CR)"\nnumber_field = "Change Number"\n'
    'reference_field = "Requirement Reference"\n'
    '[intake.fields]\n"Change Number" = "Custom.Number"\n"Change Type" = "Custom.Kind"\n'
    '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
)


@pytest.fixture
def intake_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    from cmkit.intake import create as create_module

    (tmp_path / "settings.toml").write_text(INTAKE_WORKSPACE)
    monkeypatch.setattr(create_module, "Client", FakeClient)
    monkeypatch.setenv("DEMO_TOKEN", "secret-token")
    FakeClient.reset()
    cli.main(["--workspace", str(tmp_path), "record", "create"])
    return tmp_path


def test_intake_convert_records_rows_writes_no_file_and_reports(
    intake_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(
        ["--workspace", str(intake_folder), "intake", "convert", str(EXPORT)], capsys
    )
    assert code == 1
    assert "Converted: TST-0001, TST-0002" in out
    assert "Other types: PR-9.md (Problem Report)" in out and "Skipped: none" in out
    assert "Unresolved references: TST-0002" in out
    assert out.splitlines()[-1] == "Unresolved references: TST-0002"
    assert not (intake_folder / "requirements").exists()
    with sqlite3.connect(intake_folder / "record.db") as db:
        assert db.execute("select count(*) from change_request").fetchone() == (2,)
    code, out, _ = run(
        ["--workspace", str(intake_folder), "intake", "convert", str(EXPORT), "--dry-run"], capsys
    )
    assert "Dry run" in out


def test_intake_convert_with_a_missing_folder_exits_2(
    intake_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(
        ["--workspace", str(intake_folder), "intake", "convert", str(intake_folder / "nope")],
        capsys,
    )
    assert code == 2 and "No export documents in" in err


def test_intake_create_prints_created_then_found(
    intake_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(intake_folder), "intake", "convert", str(EXPORT)], capsys)
    code, out, _ = run(["--workspace", str(intake_folder), "intake", "create", "--dry-run"], capsys)
    assert code == 0 and "to create" in out
    code, out, _ = run(["--workspace", str(intake_folder), "intake", "create"], capsys)
    assert code == 0
    assert "TST-0001" in out and "created" in out and "branch created" in out
    code, out, _ = run(["--workspace", str(intake_folder), "--json", "intake", "create"], capsys)
    assert code == 0
    assert all(r["outcome"] == "found" for r in json.loads(out)["rows"])


def test_intake_create_refused_exits_2_and_names_the_reason(
    intake_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(intake_folder), "intake", "convert", str(EXPORT)], capsys)
    FakeClient.prepare = lambda reader: setattr(
        reader, "refuse_numbers", {"TST-0002": "TF401320: rule"}
    )
    code, out, _ = run(["--workspace", str(intake_folder), "intake", "create"], capsys)
    assert code == 2 and "refused" in out and "TF401320" in out


@pytest.mark.parametrize("words", [["intake", "create", "--dry-run"], ["intake", "create"]])
def test_intake_create_with_a_wrong_server_field_exits_2_and_prints_no_report(
    intake_folder: Path, capsys: pytest.CaptureFixture[str], words: list[str]
) -> None:
    settings_file = intake_folder / "settings.toml"
    settings_file.write_text(settings_file.read_text().replace("Custom.Kind", "Kind"))
    run(["--workspace", str(intake_folder), "intake", "convert", str(EXPORT)], capsys)
    code, out, err = run(["--workspace", str(intake_folder), *words], capsys)
    assert code == 2 and out == ""
    assert err.strip() == (
        'Settings file intake.fields "Change Type" = "Kind": '
        "Kind is the name the Feature form shows; type the reference name Custom.Kind"
    )
    assert FakeClient.made[-1].reader.created == []
    with sqlite3.connect(intake_folder / "record.db") as db:
        assert db.execute("select count(feature_id) from change_request").fetchone() == (0,)


def test_intake_create_with_a_feature_type_the_project_lacks_exits_2_and_names_it(
    intake_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings_file = intake_folder / "settings.toml"
    settings_file.write_text(
        settings_file.read_text().replace("[intake]\n", '[intake]\nfeature_type = "Featur"\n')
    )
    run(["--workspace", str(intake_folder), "intake", "convert", str(EXPORT)], capsys)
    code, out, err = run(
        ["--workspace", str(intake_folder), "intake", "create", "--dry-run"], capsys
    )
    assert code == 2 and out == ""
    assert err.strip() == "Project Example-Project has no work item type Featur"


def test_intake_list_prints_a_row_per_change_request(
    intake_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(intake_folder), "intake", "convert", str(EXPORT)], capsys)
    code, out, _ = run(["--workspace", str(intake_folder), "intake", "list"], capsys)
    assert code == 0
    assert out.splitlines()[0].split("  ")[0] == "Number"
    assert "TST-0001" in out and "TST-0002" in out
    code, out, _ = run(["--workspace", str(intake_folder), "--json", "intake", "list"], capsys)
    assert [r["Number"] for r in json.loads(out)] == ["TST-0001", "TST-0002"]


CODE_WORKSPACE = (
    TRACKING + '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
)


@pytest.fixture
def code_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    from cmkit.record import load_code, load_work_items

    (tmp_path / "settings.toml").write_text(CODE_WORKSPACE)
    monkeypatch.setattr(load_work_items, "Client", FakeClient)
    monkeypatch.setattr(load_code, "Client", FakeClient)
    monkeypatch.setenv("DEMO_TOKEN", "secret-token")
    FakeClient.reset()
    cli.main(["--workspace", str(tmp_path), "record", "create"])
    return tmp_path


def test_the_code_load_adds_the_audit_fields_to_an_earlier_store(
    code_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import sqlite3

    with sqlite3.connect(code_folder / "record.db") as db:
        db.execute("ALTER TABLE pull_request DROP COLUMN last_push_at")
        db.execute("ALTER TABLE pull_request_vote DROP COLUMN voted_at")
    code, _, err = run(["--workspace", str(code_folder), "record", "load", "code"], capsys)
    assert code == 0, err
    with sqlite3.connect(code_folder / "record.db") as db:
        pulls = {r[1] for r in db.execute("PRAGMA table_info(pull_request)")}
        votes = {r[1] for r in db.execute("PRAGMA table_info(pull_request_vote)")}
    assert "last_push_at" in pulls and "voted_at" in votes


def test_record_load_code_writes_the_rows_prints_the_report_and_dry_run_changes_nothing(
    code_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(
        ["--workspace", str(code_folder), "record", "load", "code", "--dry-run"], capsys
    )
    assert code == 0 and "Dry run" in out
    code, out, _ = run(["--workspace", str(code_folder), "record", "load", "code"], capsys)
    assert code == 0
    assert "Read: commit 14, pull_request 6" in out
    code, out, _ = run(["--workspace", str(code_folder), "--json", "record", "status"], capsys)
    assert json.loads(out)["commit"] == 14


FURTHER = '\n[code.repositories]\n"History" = "line-a"\n"Tools" = "main"\n'


def further(reader: FakeReader) -> None:
    """Give the reader two other code repositories with no commits and no pull requests."""
    reader.repositories.update({"History": {}, "Tools": {}})


def test_further_repositories_are_read_after_the_code_sections_in_the_files_order(
    code_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace = code_folder / "settings.toml"
    workspace.write_text(workspace.read_text() + FURTHER)
    FakeClient.prepare = further
    argv = ["--workspace", str(code_folder), "--json", "record", "load", "code", "--dry-run"]
    code, out, err = run(argv, capsys)
    assert code == 0, err
    assert list(json.loads(out)["read"]) == [
        "commit in Example-Project",
        "pull_request in Example-Project",
        "commit in History",
        "pull_request in History",
        "commit in Tools",
        "pull_request in Tools",
    ]


def second(tag: str) -> Any:
    """Give the reader the repository History, two commits on line-a, and a tag on the first."""

    def prepare(reader: FakeReader) -> None:
        tags = {"refs": [{"name": f"refs/tags/{tag}", "objectId": SECOND[1]["commitId"]}]}
        tags["commits"] = {tag: [SECOND[1]["commitId"]]}  # type: ignore[assignment]
        reader.repositories["History"] = {"commits": SECOND, "pull_requests": [], "tags": tags}

    return prepare


@pytest.fixture
def two_folder(
    code_folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Path:
    from cmkit.record import load_tags

    monkeypatch.setattr(load_tags, "Client", FakeClient)
    workspace = code_folder / "settings.toml"
    workspace.write_text(workspace.read_text() + '\n[code.repositories]\n"History" = "line-a"\n')
    FakeClient.prepare = second("1.0")
    run(["--workspace", str(code_folder), "record", "load", "work-items"], capsys)
    return code_folder


def test_a_further_repository_on_the_code_sections_branch_stops_the_load_before_the_server(
    code_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace = code_folder / "settings.toml"
    workspace.write_text(workspace.read_text() + '\n[code.repositories]\n"History" = "DevMaster"\n')
    code, _, err = run(["--workspace", str(code_folder), "record", "load", "code"], capsys)
    assert (code, err.strip()) == (
        2,
        "Settings file names the integration branch DevMaster twice;"
        " give each repository a branch of its own",
    )
    assert FakeClient.made == []


def test_the_code_load_reads_each_repository_and_names_the_counts_of_each(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = run(["--workspace", str(two_folder), "record", "load", "code"], capsys)
    assert code == 0, err
    assert (
        "Read: commit in Example-Project 14, pull_request in Example-Project 6,"
        " commit in History 2, pull_request in History 0"
    ) in out


def test_the_tag_load_reads_each_repository_and_keeps_each_tag_with_its_repository(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(two_folder), "record", "load", "code"], capsys)
    code, out, err = run(["--workspace", str(two_folder), "record", "load", "tags"], capsys)
    assert code == 0, err
    assert "Read: tag in Example-Project 3, tag in History 1" in out
    with store.connect(two_folder) as db:
        held = db.execute("SELECT repository FROM tag WHERE name = '1.0'").fetchall()
    assert held == [("History",)]


def test_a_tag_name_two_repositories_have_is_refused_and_the_store_kept(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = second("scratch")
    run(["--workspace", str(two_folder), "record", "load", "code"], capsys)
    code, _, err = run(["--workspace", str(two_folder), "record", "load", "tags"], capsys)
    assert (code, err.strip()) == (
        2,
        "The tag scratch is in Example-Project and in History;"
        " give the tag a name no other repository has",
    )
    with store.connect(two_folder) as db:
        assert db.execute("SELECT COUNT(*) FROM tag").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM load_run WHERE loader = 'tags'").fetchone()[0] == 0


def test_a_second_run_of_each_load_over_two_repositories_writes_nothing(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = ["--workspace", str(two_folder), "--json", "record", "load", "code"]
    code, out, err = run(first, capsys)
    assert (code, json.loads(out)["new"]["commit"]) == (0, 14 + len(SECOND)), err
    assert run(["--workspace", str(two_folder), "record", "load", "tags"], capsys)[0] == 0
    for loader in ("code", "tags"):
        argv = ["--workspace", str(two_folder), "--json", "record", "load", loader]
        code, out, err = run(argv, capsys)
        assert code == 0, err
        assert set(json.loads(out)["new"].values()) == {0}


def test_the_branch_list_of_a_further_repository_lists_its_commits_alone(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(two_folder), "record", "load", "code"], capsys)
    argv = ["--workspace", str(two_folder), "--json", "change", "list", "--repository", "History"]
    code, out, err = run(argv, capsys)
    assert (code, [(r["Commit"], r["Status"]) for r in json.loads(out or "[]")]) == (
        1,
        [("2" * 8, "unauthorized"), ("1" * 8, "unauthorized")],
    ), err


def test_the_branch_list_with_no_repository_lists_each_repositorys_branch(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(two_folder), "record", "load", "code"], capsys)
    code, out, err = run(["--workspace", str(two_folder), "--json", "change", "list"], capsys)
    listed = [r["Commit"] for r in json.loads(out)]
    assert (code, len(listed)) == (1, 16), err
    assert "1" * 8 in listed and "2" * 8 in listed


def test_the_branch_list_of_a_repository_the_settings_file_lacks_exits_2_naming_it(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(two_folder), "record", "load", "code"], capsys)
    argv = ["--workspace", str(two_folder), "change", "list", "--repository", "Other"]
    code, _, err = run(argv, capsys)
    assert (code, err.strip()) == (
        2,
        "Settings file names no repository Other; list it under code.repositories",
    )


def test_the_audit_of_a_further_repositorys_release_judges_the_commits_on_its_branch(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for loader in ("code", "tags"):
        run(["--workspace", str(two_folder), "record", "load", loader], capsys)
    argv = ["--workspace", str(two_folder), "--json", "release", "audit", "1.0"]
    code, out, err = run(argv, capsys)
    assert (
        code,
        [(r["Commit"], r["Status"]) for r in json.loads(out or "{}").get("rows", [])],
    ) == (
        1,
        [("1" * 8, "unauthorized")],
    ), err


def test_the_audit_of_a_tag_in_a_repository_the_settings_file_does_not_name_exits_2(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for loader in ("code", "tags"):
        run(["--workspace", str(two_folder), "record", "load", loader], capsys)
    workspace = two_folder / "settings.toml"
    workspace.write_text(workspace.read_text().replace('"History" = "line-a"\n', ""))
    code, _, err = run(["--workspace", str(two_folder), "release", "audit", "1.0"], capsys)
    assert (code, err.strip()) == (
        2,
        "The tag 1.0 is in History, which the settings file does not name;"
        " name it under code.repositories",
    )
    with store.connect(two_folder) as db:
        assert db.execute("SELECT COUNT(*) FROM release_audit").fetchone()[0] == 0
    assert list((two_folder / "output" / "evidence").glob("release-audit-*")) == []


def test_the_findings_of_a_tag_in_a_repository_the_settings_file_does_not_name_exit_2(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for loader in ("code", "tags"):
        run(["--workspace", str(two_folder), "record", "load", loader], capsys)
    workspace = two_folder / "settings.toml"
    workspace.write_text(workspace.read_text().replace('"History" = "line-a"\n', ""))
    code, _, err = run(["--workspace", str(two_folder), "governance", "findings", "1.0"], capsys)
    assert (code, err.strip().splitlines()[-1:]) == (
        2,
        [
            "The tag 1.0 is in History, which the settings file does not name;"
            " name it under code.repositories"
        ],
    )


def test_the_audit_on_a_store_whose_release_audit_table_lacks_repository_adds_it_and_records(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for loader in ("code", "tags"):
        run(["--workspace", str(two_folder), "record", "load", loader], capsys)
    with store.connect(two_folder) as db:
        db.execute("ALTER TABLE release_audit DROP COLUMN repository")
    code, _, err = run(["--workspace", str(two_folder), "release", "audit", "1.0"], capsys)
    assert code == 1, err
    with store.connect(two_folder) as db:
        assert db.execute("SELECT repository FROM release_audit").fetchall() == [("History",)]


def test_the_audit_with_two_repositories_names_the_tags_repository_in_its_report_and_evidence(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for loader in ("code", "tags"):
        run(["--workspace", str(two_folder), "record", "load", loader], capsys)
    _, out, _ = run(["--workspace", str(two_folder), "release", "audit", "1.0"], capsys)
    assert out.splitlines()[0].startswith("Release 1.0 in History since the start, as of ")
    _, out, err = run(["--workspace", str(two_folder), "--json", "release", "audit", "1.0"], capsys)
    body = json.loads(out or "{}")
    assert body.get("repository") == "History", err
    assert json.loads(Path(body["evidence"]).read_text())["repository"] == "History"


def test_a_commit_on_two_repositories_branches_is_listed_on_each(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def shared(reader: FakeReader) -> None:
        second("1.0")(reader)
        reader.repositories["History"]["commits"] = [*SECOND, reader.code_commits[0]]

    FakeClient.prepare = shared
    run(["--workspace", str(two_folder), "record", "load", "code"], capsys)
    commit = FakeReader().code_commits[0]["commitId"][:8]
    argv = ["--workspace", str(two_folder), "--json", "change", "list"]
    _, out, err = run(argv, capsys)
    assert commit in [r["Commit"] for r in json.loads(out or "[]")], err
    _, out, err = run([*argv, "--repository", "History"], capsys)
    listed = [r["Commit"] for r in json.loads(out or "[]")]
    assert listed == [commit, "2" * 8, "1" * 8], err


def test_the_tag_load_after_the_repository_is_retyped_in_other_capitals_names_no_tag_moved(
    code_folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.record import load_tags

    monkeypatch.setattr(load_tags, "Client", FakeClient)
    for loader in ("code", "tags"):
        run(["--workspace", str(code_folder), "record", "load", loader], capsys)
    workspace = code_folder / "settings.toml"
    retyped = workspace.read_text().replace(
        'repository = "Example-Project"', 'repository = "example-project"'
    )
    workspace.write_text(retyped)
    assert settings_module.load(code_folder).repository == "example-project"
    code, out, err = run(["--workspace", str(code_folder), "record", "load", "tags"], capsys)
    assert code == 0, out + err
    assert "Moved tags: none" in out
    assert "Absent from the server: none" in out


def test_a_repository_named_on_the_branch_name_of_one_taken_out_lists_its_own_commits(
    two_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(two_folder), "record", "load", "code"], capsys)
    newcomer = {**SECOND[0], "commitId": "a" * 40, "comment": "n1"}

    def replaced(reader: FakeReader) -> None:
        reader.repositories["NewSvc"] = {"commits": [newcomer], "pull_requests": []}

    FakeClient.prepare = replaced
    workspace = two_folder / "settings.toml"
    workspace.write_text(
        workspace.read_text().replace('"History" = "line-a"', '"NewSvc" = "line-a"')
    )
    run(["--workspace", str(two_folder), "record", "load", "code"], capsys)
    argv = ["--workspace", str(two_folder), "--json", "change", "list", "--repository", "NewSvc"]
    _, out, err = run(argv, capsys)
    assert [r["Commit"] for r in json.loads(out or "[]")] == ["a" * 8], err
    with store.connect(two_folder) as db:
        kept = db.execute("SELECT count(*) FROM \"commit\" WHERE repository = 'History'")
        assert kept.fetchone()[0] == len(SECOND)


def test_the_tag_load_after_the_one_repository_is_renamed_names_no_tag_moved(
    code_folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.record import load_tags

    monkeypatch.setattr(load_tags, "Client", FakeClient)
    for loader in ("code", "tags"):
        run(["--workspace", str(code_folder), "record", "load", loader], capsys)
    workspace = code_folder / "settings.toml"
    workspace.write_text(
        workspace.read_text().replace('repository = "Example-Project"', 'repository = "Renamed"')
    )
    code, out, err = run(["--workspace", str(code_folder), "record", "load", "tags"], capsys)
    assert code == 0, out + err
    assert "Moved tags: none" in out


def test_record_load_code_without_a_repository_exits_2(
    loaded_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(["--workspace", str(loaded_folder), "record", "load", "code"], capsys)
    assert (
        code == 2
        and err.strip()
        == "Settings file lists no repository; add a table for each under code.repositories"
    )


def test_change_list_exits_1_and_prints_json(
    code_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(["--workspace", str(code_folder), "change", "list"], capsys)
    assert code == 2 and "run cm record load code" in err
    run(["--workspace", str(code_folder), "record", "load", "work-items"], capsys)
    run(["--workspace", str(code_folder), "record", "load", "code"], capsys)
    code, out, _ = run(["--workspace", str(code_folder), "change", "list"], capsys)
    assert code == 1
    assert out.splitlines()[0].startswith("Commit")
    assert "unauthorized" in out and "authorized" in out
    code, out, _ = run(["--workspace", str(code_folder), "--json", "change", "list"], capsys)
    assert code == 1 and len(json.loads(out)) == 14


def test_change_show_prints_the_change_and_exits_1_for_a_non_change(
    code_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(code_folder), "record", "load", "work-items"], capsys)
    run(["--workspace", str(code_folder), "record", "load", "code"], capsys)
    code, out, _ = run(["--workspace", str(code_folder), "change", "show", "217"], capsys)
    assert code == 0 and out.startswith("217 Feature Approved") and "Pull request 34" in out
    code, out, _ = run(["--workspace", str(code_folder), "change", "show", "221"], capsys)
    assert code == 1 and out.strip() == "221 is a Bug; its change is 217"
    code, _, err = run(["--workspace", str(code_folder), "change", "show", "9999"], capsys)
    assert code == 2 and "Work item 9999 is not in the store" in err


def test_change_show_as_json_gives_the_files_and_the_unread_commits(
    code_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(["--workspace", str(code_folder), "record", "load", "work-items"], capsys)
    run(["--workspace", str(code_folder), "record", "load", "code"], capsys)
    code, out, _ = run(["--workspace", str(code_folder), "--json", "change", "show", "217"], capsys)
    data = json.loads(out)
    assert code == 0 and data["files"] == [] and data["unread"]


@pytest.fixture
def pipeline_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    from cmkit.pipeline import gate, link

    (tmp_path / "settings.toml").write_text(CODE_WORKSPACE)
    monkeypatch.setattr(gate, "Client", FakeClient)
    monkeypatch.setattr(link, "Client", FakeClient)
    monkeypatch.setenv("DEMO_TOKEN", "secret-token")
    monkeypatch.delenv("BUILD_SOURCEVERSION", raising=False)
    FakeClient.reset()
    return tmp_path


def test_pipeline_gate_exits_0_then_1_and_takes_the_commit_from_the_variable(
    pipeline_folder: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.fakes import FakeReader, accept_beneath

    accept_beneath(pipeline_folder)
    reader = FakeReader()
    authorized = next(
        c["commitId"] for c in reader.code_commits if c["commitId"].startswith("5efa8722")
    )
    direct = next(
        c["commitId"] for c in reader.code_commits if c["commitId"].startswith("6bc31dc5")
    )
    code, out, _ = run(
        ["--workspace", str(pipeline_folder), "pipeline", "gate", "--commit", authorized], capsys
    )
    assert code == 0 and "authorized" in out
    code, out, _ = run(
        ["--workspace", str(pipeline_folder), "--json", "pipeline", "gate", "--commit", direct],
        capsys,
    )
    assert code == 1 and json.loads(out)["Status"] == "unauthorized"
    code, _, err = run(["--workspace", str(pipeline_folder), "pipeline", "gate"], capsys)
    assert code == 2 and "No commit" in err
    monkeypatch.setenv("BUILD_SOURCEVERSION", authorized)
    code, _, _ = run(["--workspace", str(pipeline_folder), "pipeline", "gate", "--no-load"], capsys)
    assert code == 0
    code, _, err = run(
        [
            "--workspace",
            str(pipeline_folder),
            "pipeline",
            "gate",
            "--commit",
            "0" * 40,
            "--no-load",
        ],
        capsys,
    )
    assert code == 2 and "is not on DevMaster" in err
    assert len(list((pipeline_folder / "output" / "evidence").glob("gate-*.json"))) == 3


def test_pipeline_gate_takes_a_repository_and_refuses_one_the_settings_file_lacks(
    pipeline_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(
        [
            "--workspace",
            str(pipeline_folder),
            "pipeline",
            "gate",
            "--commit",
            "a" * 40,
            "--repository",
            "Tools",
        ],
        capsys,
    )
    assert code == 2 and "Settings file names no repository Tools" in err


def test_pipeline_gate_with_a_failed_load_exits_2_and_writes_no_verdict(
    pipeline_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import ado

    FakeClient.failure = ado.Unreachable("Could not reach http://server/DefaultCollection: down")
    code, _, err = run(
        ["--workspace", str(pipeline_folder), "pipeline", "gate", "--commit", "a" * 40], capsys
    )
    assert code == 2 and "Could not reach" in err
    assert not (pipeline_folder / "output" / "evidence").exists()


def test_pipeline_link_prints_the_outcome_and_exit_codes(
    pipeline_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = lambda reader: (
        reader.add_pull_request(50, "219", "DevMaster"),
        reader.add_pull_request(51, "x", "DevMaster"),
    )
    code, out, _ = run(
        [
            "--workspace",
            str(pipeline_folder),
            "pipeline",
            "link",
            "--pull-request",
            "50",
            "--dry-run",
        ],
        capsys,
    )
    assert code == 0 and out.strip() == "Would link pull request 50 to 219"
    code, out, _ = run(
        ["--workspace", str(pipeline_folder), "pipeline", "link", "--pull-request", "50"], capsys
    )
    assert code == 0 and out.strip() == "Pull request 50 linked to 219 (Feature)"
    FakeClient.prepare = lambda reader: (
        reader.add_pull_request(50, "219", "DevMaster"),
        reader.add_relation(
            219, "ArtifactLink", "vstfs:///Git/PullRequestId/proj-id%2frepo-id%2f50", "Pull Request"
        ),
    )
    code, out, _ = run(
        ["--workspace", str(pipeline_folder), "pipeline", "link", "--pull-request", "50"], capsys
    )
    assert code == 0 and out.strip() == "Pull request 50 is linked to 219 already"
    FakeClient.prepare = lambda reader: reader.add_pull_request(51, "x", "DevMaster")
    code, out, _ = run(
        ["--workspace", str(pipeline_folder), "pipeline", "link", "--pull-request", "51"], capsys
    )
    assert code == 1
    assert out.strip() == "Branch x names no work item\nComments posted: 1"


def test_pipeline_template_prints_the_yaml(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(["pipeline", "template"], capsys)
    assert code == 0 and out.startswith("trigger:\n  - <integration-branch>\n")


def test_a_settings_file_that_is_not_valid_toml_exits_2_with_the_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text('[workspace\nname = "Demo"\n')
    code, out, err = run(["--workspace", str(tmp_path), "record", "status"], capsys)
    assert code == 2 and out == ""
    assert err.startswith(f"Settings file {tmp_path / 'settings.toml'} is not valid TOML:")


def test_intake_convert_without_the_export_lines_exits_2_naming_the_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    run(["--workspace", str(tmp_path), "record", "create"], capsys)
    code, _, err = run(["--workspace", str(tmp_path), "intake", "convert", str(EXPORT)], capsys)
    assert code == 2
    assert "Settings file names no intake.export_type" in err


@pytest.fixture
def status_folder(code_folder: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    run(["--workspace", str(code_folder), "record", "load", "work-items"], capsys)
    run(["--workspace", str(code_folder), "record", "load", "code"], capsys)
    return code_folder


def test_status_changes_prints_the_moment_the_rows_and_the_file_and_exits_0(
    status_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(["--workspace", str(status_folder), "status", "changes"], capsys)
    lines = out.strip().splitlines()
    assert code == 0
    assert lines[0].startswith("As of ") and lines[0].endswith("(work-items load)")
    assert lines[1].split()[:2] == ["Change", "Type"]
    assert lines[-1].startswith("File: ")
    path = Path(lines[-1].removeprefix("File: "))
    assert path.parent == status_folder / "output" / "reports"
    assert path.name.startswith("status-changes-") and path.suffix == ".csv"
    header = path.read_text().splitlines()[0]
    assert header.startswith("Change,Type,Title") and header.endswith(",As of")
    assert len(path.read_text().splitlines()) == 7


def test_status_changes_takes_type_and_state_and_prints_no_rows_for_no_match(
    status_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(
        ["--workspace", str(status_folder), "--json", "status", "changes", "--type", "Bug"], capsys
    )
    data = json.loads(out)
    assert code == 0 and [r["Change"] for r in data["rows"]] == [222]
    assert data["load"] == "work-items" and data["as_of"] and Path(data["file"]).is_file()
    code, out, _ = run(
        ["--workspace", str(status_folder), "status", "changes", "--state", "Closed"], capsys
    )
    assert code == 0 and "(no rows)" in out and "File: " in out


def test_status_approved_lists_the_approved_changes_and_exits_0(
    status_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(["--workspace", str(status_folder), "--json", "status", "approved"], capsys)
    data = json.loads(out)
    assert code == 0
    assert sorted(r["Change"] for r in data["rows"]) == [216, 217, 222, 223]
    assert Path(data["file"]).name.startswith("status-approved-")


def test_status_reviews_exits_1_when_a_pull_request_lacks_an_approval_from_another(
    status_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(["--workspace", str(status_folder), "status", "reviews"], capsys)
    assert code == 1
    assert out.splitlines()[0].endswith("(code load)")
    assert "no approval" in out and "File: " in out


def test_status_reviews_exits_0_when_each_pull_request_is_reviewed(
    status_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.record import store

    with store.connect(status_folder) as db:
        for (pr,) in db.execute("SELECT id FROM pull_request").fetchall():
            db.execute(
                "INSERT INTO pull_request_vote (pull_request_id, reviewer, vote, required)"
                " VALUES (?, 'Riley', 10, 0)",
                (pr,),
            )
    code, out, _ = run(["--workspace", str(status_folder), "status", "reviews"], capsys)
    assert code == 0 and "no approval" not in out


def test_status_without_its_load_exits_2_naming_the_load(
    code_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(["--workspace", str(code_folder), "status", "changes"], capsys)
    assert code == 2 and "No work-items load has run; run cm record load work-items" in err
    code, _, err = run(["--workspace", str(code_folder), "status", "reviews"], capsys)
    assert code == 2 and "No code load has run; run cm record load code" in err


def test_status_with_no_store_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "settings.toml").write_text(CODE_WORKSPACE)
    code, _, err = run(["--workspace", str(tmp_path), "status", "approved"], capsys)
    assert code == 2 and "No record store" in err


def test_a_status_file_has_the_moment_in_its_last_column_and_a_time_in_its_name(
    status_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import csv
    import re

    _, out, _ = run(["--workspace", str(status_folder), "--json", "status", "changes"], capsys)
    data = json.loads(out)
    path = Path(data["file"])
    assert re.fullmatch(r"status-changes-\d{8}-\d{6}\.csv", path.name)
    with path.open(newline="") as handle:
        lines = list(csv.reader(handle))
    assert {line[-1] for line in lines[1:]} == {data["as_of"]}
    assert lines[1][2] == data["rows"][0]["Title"]


FORMS = (
    '[release.types]\n"Engineering" = "Release-.*-ER-B[0-9]+"\n"Post" = "Release-.*-FR-B[0-9]+"\n'
)


@pytest.fixture
def release_folder(
    code_folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Path:
    from cmkit.record import load_tags

    monkeypatch.setattr(load_tags, "Client", FakeClient)
    (code_folder / "settings.toml").write_text(CODE_WORKSPACE + FORMS)
    for loader in ("work-items", "code", "tags"):
        run(["--workspace", str(code_folder), "record", "load", loader], capsys)
    return code_folder


def test_record_load_tags_prints_the_report_keeps_a_copy_and_a_second_load_adds_none(
    code_folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.record import load_tags

    monkeypatch.setattr(load_tags, "Client", FakeClient)
    code, out, _ = run(
        ["--workspace", str(code_folder), "record", "load", "tags", "--dry-run"], capsys
    )
    assert code == 0 and "Dry run" in out and "New: tag 3, tag_commit 21" in out
    code, out, _ = run(["--workspace", str(code_folder), "record", "load", "tags"], capsys)
    assert code == 0 and "Moved tags: none" in out
    assert list((code_folder / "output" / "reports").glob("tags-*.json"))
    code, out, _ = run(
        ["--workspace", str(code_folder), "--json", "record", "load", "tags"], capsys
    )
    assert code == 0 and json.loads(out)["new"] == {"tag": 0, "tag_commit": 0}


def test_record_load_tags_exits_1_when_a_tag_is_gone_from_the_server(
    code_folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.record import load_tags

    monkeypatch.setattr(load_tags, "Client", FakeClient)
    run(["--workspace", str(code_folder), "record", "load", "tags"], capsys)
    FakeClient.prepare = lambda reader: reader.code_tags.update(refs=reader.code_tags["refs"][:2])
    code, out, _ = run(["--workspace", str(code_folder), "record", "load", "tags"], capsys)
    assert code == 1 and "Absent from the server: scratch" in out


def test_release_list_prints_the_moment_and_the_rows_and_exits_1_for_a_tag_in_no_form(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(["--workspace", str(release_folder), "release", "list"], capsys)
    lines = out.splitlines()
    assert code == 1
    assert lines[0].startswith("As of ") and lines[0].endswith("(tags load)")
    assert lines[1].split()[:2] == ["Tag", "Type"]
    assert lines[2].split()[:2] == ["Release-1.0.0-FR-B2", "Post"]
    (release_folder / "settings.toml").write_text(CODE_WORKSPACE)
    code, out, _ = run(["--workspace", str(release_folder), "--json", "release", "list"], capsys)
    assert code == 0 and len(json.loads(out)["rows"]) == 3


def test_release_contents_prints_the_span_the_rows_and_the_file(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(
        ["--workspace", str(release_folder), "release", "contents", "Release-1.0.0-FR-B2"], capsys
    )
    lines = out.splitlines()
    assert code == 0
    assert lines[0].startswith("Release Release-1.0.0-FR-B2 since Release-1.0.0-ER-B1, as of ")
    assert lines[2].split()[0] == "217" and lines[3].split()[0] == "218"
    path = Path(lines[-1].removeprefix("File: "))
    assert path.name.startswith("release-contents-Release-1.0.0-FR-B2-") and path.is_file()
    assert path.read_text().splitlines()[0].endswith("Pull requests,Commits,As of")
    code, out, _ = run(
        [
            "--workspace",
            str(release_folder),
            "--json",
            "release",
            "contents",
            "Release-1.0.0-FR-B2",
            "--since",
            "scratch",
        ],
        capsys,
    )
    data = json.loads(out)
    assert data["since"] == "scratch" and len(data["rows"]) == 4 and data["tag"]
    code, out, _ = run(
        ["--workspace", str(release_folder), "release", "contents", "scratch"], capsys
    )
    assert code == 0 and out.splitlines()[0].startswith("Release scratch since the start, as of ")
    assert "(no rows)" in out


def test_release_audit_exits_1_on_a_flagged_commit_and_leaves_its_evidence(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(
        ["--workspace", str(release_folder), "release", "audit", "Release-1.0.0-FR-B2"], capsys
    )
    lines = out.splitlines()
    assert code == 1
    assert lines[0].startswith("Release Release-1.0.0-FR-B2 since Release-1.0.0-ER-B1, as of ")
    assert "Result: fail; commits 10, flagged 5, off branch 1" in lines
    evidence = Path(lines[-1].removeprefix("Evidence: "))
    assert evidence.parent == release_folder / "output" / "evidence" and evidence.is_file()
    code, out, _ = run(
        ["--workspace", str(release_folder), "--json", "release", "audit", "Release-1.0.0-ER-B1"],
        capsys,
    )
    data = json.loads(out)
    assert code == 0 and data["result"] == "pass" and Path(data["evidence"]).is_file()
    code, out, _ = run(["--workspace", str(release_folder), "--json", "record", "status"], capsys)
    assert json.loads(out)["release_audit"] == 2


def test_release_commands_exit_2_for_an_unknown_tag_a_missing_load_and_a_bad_form(
    release_folder: Path, code_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(["--workspace", str(release_folder), "release", "audit", "v9"], capsys)
    assert code == 2 and "Tag v9 is not in the store; run cm record load tags" in err
    code, _, err = run(["--workspace", str(release_folder), "release", "contents", "v9"], capsys)
    assert code == 2 and "Tag v9 is not in the store" in err
    (release_folder / "settings.toml").write_text(CODE_WORKSPACE + '[release.types]\n"Bad" = "("\n')
    code, _, err = run(["--workspace", str(release_folder), "release", "list"], capsys)
    assert code == 2 and "Settings file release.types.Bad is not a valid pattern" in err


def test_release_list_without_the_tag_load_exits_2_naming_it(
    status_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(["--workspace", str(status_folder), "release", "list"], capsys)
    assert code == 2 and "No tags load has run; run cm record load tags" in err


def test_record_load_tags_adds_its_tables_to_a_store_made_before_the_kit_had_tags(
    code_folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.record import load_tags, store

    monkeypatch.setattr(load_tags, "Client", FakeClient)
    with store.connect(code_folder) as db:
        for name in ("tag", "tag_commit", "release_audit"):
            db.execute(f"DROP TABLE {name}")
    code, out, _ = run(["--workspace", str(code_folder), "record", "load", "tags"], capsys)
    assert code == 0 and "New: tag 3" in out


def test_release_audit_and_contents_take_since_and_print_their_json_keys(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tag = "Release-1.0.0-FR-B2"
    code, out, _ = run(
        [
            "--workspace",
            str(release_folder),
            "--json",
            "release",
            "audit",
            tag,
            "--since",
            "scratch",
        ],
        capsys,
    )
    data = json.loads(out)
    assert code == 1 and (data["tag"], data["since"]) == (tag, "scratch")
    assert (data["commits"], data["flagged"], data["off_branch"]) == (14, 5, 1)
    assert data["as_of"] and len(data["rows"]) == 14
    code, out, _ = run(
        ["--workspace", str(release_folder), "--json", "release", "contents", tag], capsys
    )
    data = json.loads(out)
    assert code == 0 and (data["tag"], data["since"]) == (tag, "Release-1.0.0-ER-B1")
    assert data["as_of"] and Path(data["file"]).is_file() and len(data["rows"]) == 2
    code, out, _ = run(["--workspace", str(release_folder), "release", "audit", tag], capsys)
    assert out.splitlines()[0].split(", as of ")[1].startswith("20")
    assert "Show the route summary on the plannin..." in out


SHEET_TEXT = "Site,System,Release,Updates\nNorth,Planner 1,R-1.0,U1\nSouth,Planner 1,R-2.0,\n"
TABLE_TEXT = (
    "Date,Site,System,Release,Updates,Media,Installed By\n"
    "2026-10-01,North,Planner 1,R-1.0,U1,M-2,Riley\n"
)


@pytest.fixture
def install_folder(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    (tmp_path / "sheet.csv").write_text(SHEET_TEXT)
    (tmp_path / "table.csv").write_text(TABLE_TEXT)
    run(["--workspace", str(tmp_path), "record", "create"], capsys)
    return tmp_path


def test_install_expect_and_report_print_their_reports_and_take_dry_run(
    install_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(install_folder), "install"]
    sheet, table_file = str(install_folder / "sheet.csv"), str(install_folder / "table.csv")
    code, out, _ = run([*base, "expect", sheet, "--dry-run"], capsys)
    assert code == 0 and "Dry run: nothing written" in out
    code, out, _ = run([*base, "expect", sheet], capsys)
    assert code == 0 and out.splitlines()[0].startswith("Load expected, ")
    assert "Read: 2" in out and "Added: North / Planner 1, South / Planner 1" in out
    assert "Skipped: none" in out
    code, out, _ = run([*base, "report", table_file, "--dry-run"], capsys)
    assert code == 0 and "New: 1" in out and "Dry run" in out
    code, out, _ = run([*base, "report", table_file], capsys)
    assert code == 0 and "New: 1" in out and "Already loaded: 0" in out
    code, out, _ = run(
        ["--workspace", str(install_folder), "--json", "install", "report", table_file], capsys
    )
    assert code == 0 and json.loads(out)["already"] == 1


def test_install_loads_exit_1_for_a_skipped_row_and_2_for_a_missing_file_or_column(
    install_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(install_folder), "install"]
    (install_folder / "bad.csv").write_text("Site,System,Release,Updates\nNorth,,R-1,\n")
    code, out, _ = run([*base, "expect", str(install_folder / "bad.csv")], capsys)
    assert code == 1 and "Skipped: line 2 (no System)" in out
    code, _, err = run([*base, "expect", str(install_folder / "none.csv")], capsys)
    assert code == 2 and "No file: " in err
    code, _, err = run([*base, "report", str(install_folder / "sheet.csv")], capsys)
    assert code == 2 and "has no Media column" in err


def test_install_compare_prints_the_differences_writes_the_file_and_exits_1(
    install_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(install_folder), "install"]
    code, _, err = run([*base, "compare"], capsys)
    assert code == 2 and "No expected load has run; run cm install expect <file>" in err
    run([*base, "expect", str(install_folder / "sheet.csv")], capsys)
    run([*base, "report", str(install_folder / "table.csv")], capsys)
    code, out, _ = run([*base, "compare"], capsys)
    lines = out.splitlines()
    assert code == 1 and lines[0].startswith("As of ")
    assert "not installed" in out and "matches" not in out
    path = Path(lines[-1].removeprefix("File: "))
    assert path.name.startswith("install-compare-") and path.is_file()
    code, out, _ = run(
        ["--workspace", str(install_folder), "--json", "install", "compare", "--all"], capsys
    )
    data = json.loads(out)
    assert code == 1 and {r["Difference"] for r in data["rows"]} == {"matches", "not installed"}
    (install_folder / "sheet.csv").write_text(
        "Site,System,Release,Updates\nNorth,Planner 1,R-1.0,U1\n"
    )
    run([*base, "expect", str(install_folder / "sheet.csv")], capsys)
    code, out, _ = run([*base, "compare"], capsys)
    assert code == 0 and "(no rows)" in out


def test_install_list_prints_the_installs_and_takes_a_site(
    install_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(install_folder), "install"]
    run([*base, "report", str(install_folder / "table.csv")], capsys)
    code, out, _ = run([*base, "list"], capsys)
    assert code == 0 and out.splitlines()[0].split()[:2] == ["Date", "Site"] and "Riley" in out
    code, out, _ = run([*base, "list", "--site", "South"], capsys)
    assert code == 0 and out.strip() == "(no rows)"


@pytest.fixture
def document_folder(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    (tmp_path / "srs-a.txt").write_text("contents\n")
    (tmp_path / "revisions.csv").write_text(
        "Document,Title,Revision,Approved On,Approved By,File\n"
        "SRS-1,Requirements,A,2026-09-01,Fen,srs-a.txt\n"
    )
    (tmp_path / "reviews.csv").write_text(
        "Document,Revision,Reviewer,Reviewed On,Comments,Open\nSRS-1,A,Riley,2026-08-20,4,0\n"
    )
    (tmp_path / "submissions.csv").write_text(
        "Deliverable,Document,Revision,Due,Submitted,Letter,Tracking\n"
        "A001,SRS-1,A,2026-09-05,2026-09-04,L-1,T-1\n"
    )
    run(["--workspace", str(tmp_path), "record", "create"], capsys)
    return tmp_path


def test_document_loads_print_their_reports_and_take_dry_run(
    document_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(document_folder), "document"]
    for verb, name, line in (
        ("register", "revisions", "New: 1"),
        ("reviews", "reviews", "New: 1"),
        ("submissions", "submissions", "Kept: 1"),
    ):
        file = str(document_folder / f"{name}.csv")
        code, out, _ = run([*base, verb, file, "--dry-run"], capsys)
        assert code == 0 and "Dry run: nothing written" in out and line in out
        code, out, _ = run([*base, verb, file], capsys)
        assert code == 0 and out.splitlines()[0].startswith(f"Load {name}, ") and line in out
        assert "Skipped: none" in out
    code, out, _ = run([*base, "register", str(document_folder / "revisions.csv")], capsys)
    assert "Already registered: 1" in out and "Changed: none" in out
    code, out, _ = run([*base, "reviews", str(document_folder / "reviews.csv")], capsys)
    assert "Already loaded: 1" in out
    code, out, _ = run(
        [
            "--workspace",
            str(document_folder),
            "--json",
            "document",
            "register",
            str(document_folder / "revisions.csv"),
        ],
        capsys,
    )
    assert json.loads(out)["already"] == 1


def test_document_register_exits_1_for_a_changed_file_and_2_for_a_missing_sheet(
    document_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(document_folder), "document"]
    sheet = str(document_folder / "revisions.csv")
    run([*base, "register", sheet], capsys)
    code, out, _ = run([*base, "verify"], capsys)
    assert code == 0 and "intact" in out
    (document_folder / "srs-a.txt").write_text("edited\n")
    code, out, _ = run([*base, "register", sheet], capsys)
    assert code == 1 and "Changed: SRS-1 A (file)" in out
    code, out, _ = run([*base, "verify"], capsys)
    assert code == 1 and "altered" in out
    code, _, err = run([*base, "register", str(document_folder / "none.csv")], capsys)
    assert code == 2 and "No file: " in err
    code, _, err = run([*base, "reviews", sheet], capsys)
    assert code == 2 and "has no Reviewer column" in err


def test_document_list_and_deliveries_print_their_rows_and_exit_codes(
    document_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(document_folder), "document"]
    code, _, err = run([*base, "deliveries"], capsys)
    assert code == 2 and "No submissions load has run" in err
    run([*base, "register", str(document_folder / "revisions.csv")], capsys)
    code, out, _ = run([*base, "list"], capsys)
    assert code == 1 and "no review" in out
    run([*base, "reviews", str(document_folder / "reviews.csv")], capsys)
    code, out, _ = run([*base, "list", "--latest"], capsys)
    assert code == 0 and "reviewed" in out and out.splitlines()[0].split()[0] == "Document"
    run([*base, "submissions", str(document_folder / "submissions.csv")], capsys)
    code, out, _ = run([*base, "deliveries"], capsys)
    lines = out.splitlines()
    assert code == 0 and lines[0].startswith("As of ") and "submitted" in out
    path = Path(lines[-1].removeprefix("File: "))
    assert path.name.startswith("document-deliveries-") and path.is_file()
    (document_folder / "submissions.csv").write_text(
        "Deliverable,Document,Revision,Due,Submitted,Letter,Tracking\nA002,SRS-1,B,2020-01-01,,,\n"
    )
    run([*base, "submissions", str(document_folder / "submissions.csv")], capsys)
    code, out, _ = run(
        ["--workspace", str(document_folder), "--json", "document", "deliveries"], capsys
    )
    data = json.loads(out)
    assert code == 1 and data["rows"][0]["Status"] == "overdue" and data["as_of"]


def test_transfer_request_approve_receive_list_and_show(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sender, receiver, out = tmp_path / "sender", tmp_path / "receiver", tmp_path / "out"
    for folder, network in ((sender, "north"), (receiver, "south")):
        folder.mkdir()
        (folder / "settings.toml").write_text(
            f'[workspace]\nname = "Demo"\nnetwork = "{network}"\n'
        )
        run(["--workspace", str(folder), "record", "create"], capsys)
    out.mkdir()
    (out / "a.txt").write_text("alpha\n")
    ask = [
        "--workspace", str(sender), "transfer", "request", str(out), "--direction", "n to s",
        "--requester", "Riley", "--reviewer", "Rue", "--media", "Disc-7",
        "--classification", "Internal",
    ]  # fmt: skip
    code, text, _ = run([*ask, "--dry-run"], capsys)
    assert code == 0 and "Dry run: nothing written" in text and "a.txt" in text
    assert text.splitlines()[0] == "Transfer north-1 to request"
    code, text, _ = run(ask, capsys)
    lines = text.splitlines()
    assert code == 0 and lines[0] == "Transfer north-1 requested"
    manifest_file = Path(lines[-1].removeprefix("Manifest: "))
    assert manifest_file.is_file() and "a.txt" in text
    code, _, err = run([*ask[:-6], "--reviewer", "Riley", *ask[-4:]], capsys)
    assert code == 2 and "The reviewer cannot be the requester" in err
    approve = ["--workspace", str(sender), "transfer", "approve", "north-1", "--agent", "Fen"]
    code, text, _ = run([*approve, "--dry-run"], capsys)
    assert code == 0 and text.splitlines()[0] == "Transfer north-1 to approve by Fen"
    code, text, _ = run(approve, capsys)
    assert code == 0 and text.splitlines()[0] == "Transfer north-1 approved by Fen"
    code, _, err = run(approve, capsys)
    assert code == 2 and "is approved, not requested" in err
    receive = [
        "--workspace",
        str(receiver),
        "transfer",
        "receive",
        str(manifest_file),
        str(out),
        "--received-by",
        "Kel",
    ]
    code, text, _ = run([*receive, "--dry-run"], capsys)
    assert code == 0 and "Dry run" in text and "Result: intact" in text
    assert text.splitlines()[0] == "Transfer north-1 checked"
    code, text, _ = run(receive, capsys)
    assert code == 0 and text.splitlines()[0] == "Transfer north-1 received"
    assert "Result: intact" in text
    (out / "a.txt").write_text("changed\n")
    code, text, _ = run(receive, capsys)
    assert code == 1 and "altered" in text and "Result: differs" in text
    code, text, _ = run(["--workspace", str(receiver), "transfer", "list"], capsys)
    assert code == 0 and "north-1" in text and "received" in text
    code, text, _ = run(["--workspace", str(receiver), "transfer", "show", "north-1"], capsys)
    assert "Received by: Kel" in text.splitlines()
    code, text, _ = run(
        ["--workspace", str(receiver), "--json", "transfer", "show", "north-1"], capsys
    )
    shown = json.loads(text)
    assert (
        code == 0 and shown["facts"]["Agent"] == "Fen" and shown["items"][0]["Result"] == "altered"
    )
    code, text, _ = run(["--workspace", str(receiver), "transfer", "show", "north-1"], capsys)
    assert "Requester: Riley" in text and "a.txt" in text
    code, _, err = run(["--workspace", str(receiver), "transfer", "show", "x-9"], capsys)
    assert code == 2 and "Transfer x-9 is not in the store" in err
    code, _, err = run([*ask[:4], str(tmp_path / "none"), *ask[5:]], capsys)
    assert code == 2 and "No folder: " in err


@pytest.fixture
def excerpt_folder(
    release_folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Path:
    from cmkit.record import load_files

    monkeypatch.setattr(load_files, "Client", FakeClient)
    (release_folder / "map.csv").write_text(
        "Pattern,Component\nroute-summary.txt,Summary View\nlast-*.txt,Route Engine\n"
    )
    (release_folder / "if.csv").write_text(
        "Interface,Side A,Side B\nRoute data,Route Engine,Summary View\n"
    )
    return release_folder


def test_record_load_files_and_the_excerpt_sheets_print_their_reports(
    excerpt_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(excerpt_folder)]
    code, out, _ = run([*base, "record", "load", "files", "--dry-run"], capsys)
    assert code == 0 and "Dry run" in out and "New: commit_scan 14, commit_file 14" in out
    code, out, _ = run([*base, "record", "load", "files"], capsys)
    assert code == 0 and out.splitlines()[0].startswith("Load files, ")
    code, out, _ = run([*base, "--json", "record", "load", "files"], capsys)
    assert json.loads(out)["new"] == {"commit_scan": 0, "commit_file": 0}
    code, out, _ = run(
        [*base, "excerpt", "map", str(excerpt_folder / "map.csv"), "--dry-run"], capsys
    )
    assert code == 0 and "Dry run" in out and "Kept: 2" in out
    code, out, _ = run([*base, "excerpt", "map", str(excerpt_folder / "map.csv")], capsys)
    assert code == 0 and out.splitlines()[0].startswith("Load map, ") and "Skipped: none" in out
    code, out, _ = run([*base, "excerpt", "interfaces", str(excerpt_folder / "if.csv")], capsys)
    assert code == 0 and "Kept: 1" in out
    code, _, err = run([*base, "excerpt", "map", str(excerpt_folder / "if.csv")], capsys)
    assert code == 2 and "has no Pattern column" in err


def test_excerpt_components_mark_and_check(
    excerpt_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(excerpt_folder)]
    code, _, err = run([*base, "excerpt", "components", "217"], capsys)
    assert code == 2 and "No files load has run; run cm record load files" in err
    run([*base, "record", "load", "files"], capsys)
    run([*base, "excerpt", "map", str(excerpt_folder / "map.csv")], capsys)
    run([*base, "excerpt", "interfaces", str(excerpt_folder / "if.csv")], capsys)
    code, out, _ = run([*base, "excerpt", "components", "217"], capsys)
    lines = out.splitlines()
    assert code == 0 and lines[0] == "Change 217"
    assert "Route Engine" in out and "Route data" in out and "Unmapped files: none" in lines
    path = Path(lines[-1].removeprefix("File: "))
    assert path.name.startswith("excerpt-217-") and "last-leg" not in path.read_text()
    code, out, _ = run([*base, "excerpt", "components", "218"], capsys)
    assert code == 1 and "Unmapped files: planning-window-182648.txt" in out
    code, _, err = run([*base, "excerpt", "components", "221"], capsys)
    assert code == 2 and "221 is a Bug; its change is 217" in err
    mark = [*base, "excerpt", "mark", "217", "Summary View"]
    code, out, _ = run([*mark, "--reason", "Text only", "--by", "Fen"], capsys)
    assert code == 0 and out.strip() == "Summary View marked as not affected by change 217"
    code, out, _ = run(
        [*mark[:-1], "summary view", "--reason", "Plain text", "--by", "Jem"], capsys
    )
    assert code == 0 and out.strip() == (
        "Summary View marked as not affected by change 217, in place of the mark by Fen: Text only"
    )
    code, out, _ = run([*base, "--json", "excerpt", "components", "217"], capsys)
    data = json.loads(out)
    assert data["names"] == [["component", "Route Engine"], ["interface", "Route data"]]
    assert data["unmapped"] == [] and Path(data["file"]).is_file()
    code, out, _ = run([*mark, "--clear"], capsys)
    assert code == 0 and out.strip() == "Mark cleared for Summary View on change 217"
    code, _, err = run(mark, capsys)
    assert code == 2 and "Give --reason and --by, or --clear" in err
    code, out, _ = run([*base, "excerpt", "check", "Release-1.0.0-FR-B2"], capsys)
    assert code == 1 and "unmapped files" in out and "produced" in out
    code, out, _ = run(
        [*base, "--json", "excerpt", "check", "Release-1.0.0-FR-B2", "--since", "scratch"], capsys
    )
    assert code == 1 and {r["Excerpt"] for r in json.loads(out)} >= {"not produced"}
    code, _, err = run([*base, "excerpt", "check", "v9"], capsys)
    assert code == 2 and "Tag v9 is not in the store" in err


SERVICE_LINES = (
    "[service]\n"
    'request_type = "User Story"\n'
    'change_type = "Feature"\n'
    'service_field = "Custom.Service"\n'
    'board = ["Fen"]\n'
)
SERVICES_SHEET = (
    "Service,Owner,Host,Version,Support End,Depends On,Criticality\n"
    "Work Tracking,Jem,host-1,2022.1,2020-01-10,Database,High\n"
    "Database,Jem,host-4,2019,,,High\n"
)


def test_service_register_list_support_and_impact(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    (tmp_path / "services.csv").write_text(SERVICES_SHEET)
    base = ["--workspace", str(tmp_path), "service"]
    run(["--workspace", str(tmp_path), "record", "create"], capsys)
    code, _, err = run([*base, "support"], capsys)
    assert code == 2 and "No services load has run; run cm service register <file>" in err
    code, out, _ = run([*base, "register", str(tmp_path / "services.csv"), "--dry-run"], capsys)
    assert code == 0 and "Dry run" in out and "Added: Database, Work Tracking" in out
    code, out, _ = run([*base, "register", str(tmp_path / "services.csv")], capsys)
    assert code == 0 and out.splitlines()[0].startswith("Load services, ")
    assert "Unknown dependencies: none" in out
    code, out, _ = run([*base, "list"], capsys)
    assert code == 0 and out.splitlines()[0].split()[:2] == ["Service", "Owner"]
    code, out, _ = run([*base, "support"], capsys)
    assert code == 1 and out.splitlines()[0].startswith("As of ") and "ended" in out
    code, out, _ = run(
        ["--workspace", str(tmp_path), "--json", "service", "support", "--days", "5"], capsys
    )
    assert code == 1 and json.loads(out)["rows"][0]["Service"] == "Work Tracking"
    code, out, _ = run([*base, "impact", "Database"], capsys)
    assert code == 0 and "Work Tracking > Database" in out
    code, out, _ = run([*base, "impact", "Work Tracking"], capsys)
    assert code == 0 and out.strip() == "(no rows)"
    code, _, err = run([*base, "impact", "Mail"], capsys)
    assert code == 2 and "Service Mail is not in the register" in err
    (tmp_path / "bad.csv").write_text(SERVICES_SHEET + "Wiki,Jem,h,1,,Mail,Low\n")
    code, out, _ = run([*base, "register", str(tmp_path / "bad.csv")], capsys)
    assert code == 1 and "Unknown dependencies: Wiki needs Mail" in out


def test_service_requests_lists_the_findings_and_exits_1(
    code_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(code_folder)]
    code, _, err = run([*base, "service", "requests"], capsys)
    assert code == 2 and "Settings file names no service.request_type" in err
    (code_folder / "settings.toml").write_text(CODE_WORKSPACE + SERVICE_LINES)
    (code_folder / "services.csv").write_text(SERVICES_SHEET)
    FakeClient.prepare = lambda reader: [
        item["fields"].update({"Custom.Service": "Database"})
        for item in reader.items
        if item["id"] in (217, 220)
    ]
    run([*base, "record", "load", "work-items"], capsys)
    run([*base, "service", "register", str(code_folder / "services.csv")], capsys)
    code, out, _ = run([*base, "service", "requests"], capsys)
    assert code == 1 and out.splitlines()[1].split()[:2] == ["Id", "Kind"]
    assert "approved outside the board" in out and out.splitlines()[-1].startswith("File: ")
    code, out, _ = run([*base, "--json", "service", "requests"], capsys)
    found = {r["Id"]: r for r in json.loads(out)["rows"]}
    assert found[220]["Finding"] == "" and found[217]["Service"] == "Database"


def test_governance_assign_accept_findings_and_approvals(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tag = "Release-1.0.0-FR-B2"
    base = ["--workspace", str(release_folder), "governance"]
    code, out, _ = run([*base, "findings", tag], capsys)
    lines = out.splitlines()
    assert code == 1 and lines[0].startswith(f"Release {tag} since Release-1.0.0-ER-B1, as of ")
    assert lines[-1] == "The release may not ship: 5 open or overdue"
    assign = [*base, "assign", tag, "6bc31dc5", "--owner", "Riley", "--due", "2026-10-20"]
    code, out, _ = run([*assign, "--dry-run"], capsys)
    assert code == 0 and "Dry run: nothing written" in out
    code, out, _ = run(assign, capsys)
    assert (
        code == 0 and out.strip() == f"Finding 6bc31dc5 of {tag} assigned to Riley, due 2026-10-20"
    )
    code, _, err = run(
        [*base, "assign", tag, "5efa8722", "--owner", "R", "--due", "2026-10-20"], capsys
    )
    assert code == 2 and "is not a finding of the audit" in err
    code, _, err = run([*base, "accept", tag, "6bc31dc5"], capsys)
    assert code == 2 and "Give --by and --reason, or --withdraw" in err
    code, out, _ = run(
        ["--workspace", str(release_folder), "--json", "governance", "findings", tag], capsys
    )
    data = json.loads(out)
    commits = [r["Commit"] for r in data["rows"]]
    assert code == 1 and data["may_ship"] is False and len(commits) == 5
    for commit in commits:
        code, out, _ = run(
            [*base, "accept", tag, commit, "--by", "Jem", "--reason", "Seen and accepted"], capsys
        )
        assert code == 0 and out.strip() == f"Finding {commit} of {tag} accepted by Jem"
    code, out, _ = run([*base, "findings", tag], capsys)
    assert code == 0 and out.splitlines()[-1] == "The release may ship"
    assert "accepted" in out and "Riley" in out
    code, out, _ = run([*base, "accept", tag, "6bc31dc5", "--withdraw"], capsys)
    assert code == 0 and out.strip() == f"Acceptance withdrawn for finding 6bc31dc5 of {tag}"
    code, out, _ = run([*base, "findings", tag], capsys)
    assert code == 1 and out.splitlines()[-1] == "The release may not ship: 1 open or overdue"
    code, out, _ = run([*base, "approvals"], capsys)
    assert code == 0 and out.splitlines()[0].split()[:2] == ["Kind", "Item"]
    assert "finding accepted" in out and "change" in out
    code, out, _ = run([*base, "approvals", "--kind", "finding accepted"], capsys)
    assert code == 0 and "Jem" in out and "217" not in out
    code, _, err = run([*base, "findings", "v9"], capsys)
    assert code == 2 and "Tag v9 is not in the store" in err


def test_transfer_receipt_records_and_receipts_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    run(["--workspace", str(tmp_path), "record", "create"], capsys)
    arrived = tmp_path / "in"
    arrived.mkdir()
    (arrived / "tool.bin").write_text("bytes\n")
    base = ["--workspace", str(tmp_path), "transfer"]
    take = [
        *base, "receipt", str(arrived), "--sender", "Partner Co", "--received-by", "Riley",
        "--accepted-against", "Agreement 7", "--check", "virus scan: pass",
        "--check", "licence file: present",
    ]  # fmt: skip
    code, out, _ = run([*take, "--dry-run"], capsys)
    assert code == 0 and "Dry run: nothing written" in out and "tool.bin" in out
    code, out, _ = run(take, capsys)
    assert code == 0 and out.splitlines()[0] == "Receipt north-R1 recorded"
    code, _, err = run([*take, "--exception", "No scan"], capsys)
    assert code == 2 and "An exception needs --authorized-by" in err
    code, out, _ = run([*base, "receipts"], capsys)
    assert code == 0 and "Partner Co" in out and "virus scan: pass; licence file: present" in out
    code, out, _ = run([*base, "receipts", "--reference", "north-R1"], capsys)
    assert code == 0 and out.splitlines()[0].split() == ["Item", "Size", "Hash"]
    code, _, err = run([*base, "receipts", "--reference", "x-R9"], capsys)
    assert code == 2 and "Receipt x-R9 is not in the store" in err


def test_release_media_verify_scans_exception_promote_and_status(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tag = "Release-1.0.0-FR-B2"
    base = ["--workspace", str(release_folder), "release"]
    disc = release_folder / "disc"
    disc.mkdir()
    (disc / "image.iso").write_text("image\n")
    (release_folder / "scans.csv").write_text(
        "Tool,Category,Findings,Scanned On\nStatic scan,I,1,2026-10-10\n"
    )
    code, out, _ = run([*base, "media", tag, str(disc), "--dry-run"], capsys)
    assert code == 0 and "Dry run: nothing written" in out and "image.iso" in out
    code, out, _ = run([*base, "media", tag, str(disc)], capsys)
    assert code == 0 and out.splitlines()[0] == f"Media of {tag} recorded"
    code, out, _ = run([*base, "verify", tag, str(disc)], capsys)
    assert code == 0 and out.splitlines()[-1] == "Result: intact"
    (disc / "image.iso").write_text("damaged\n")
    code, out, _ = run([*base, "verify", tag, str(disc)], capsys)
    assert code == 1 and "altered" in out and out.splitlines()[-1] == "Result: differs"
    code, _, err = run([*base, "verify", "Release-1.0.0-ER-B1", str(disc)], capsys)
    assert code == 2 and "No media is recorded for Release-1.0.0-ER-B1" in err
    code, out, _ = run(
        [*base, "scans", tag, str(release_folder / "scans.csv"), "--dry-run"], capsys
    )
    assert code == 0 and "Dry run" in out and "Kept: 1" in out
    code, out, _ = run([*base, "scans", tag, str(release_folder / "scans.csv")], capsys)
    assert code == 0 and out.splitlines()[0] == f"Scans of {tag} loaded" and "Skipped: none" in out
    code, out, _ = run([*base, "status", tag], capsys)
    assert (
        code == 1
        and "blocked" in out
        and out.splitlines()[0].split() == ["Check", "State", "Detail"]
    )
    exception = [*base, "exception", tag, "--by", "Jem", "--reference", "Report 14"]
    code, out, _ = run([*exception, "--dry-run"], capsys)
    assert code == 0 and "Dry run" in out
    code, out, _ = run(exception, capsys)
    assert code == 0 and out.strip() == f"Scan exception for {tag} recorded, by Jem"
    code, out, _ = run([*base, "promote", tag, "--by", "Fen", "--decision", "Promote"], capsys)
    assert code == 1 and out.strip() == (
        f"The baseline of {tag} is not confirmed; confirm it with cm release confirm first"
    )
    code, out, _ = run(
        ["--workspace", str(release_folder), "--json", "release", "status", tag], capsys
    )
    rows = {r["Check"]: r["State"] for r in json.loads(out)}
    assert code == 1 and rows == {
        "Branch": "DevMaster",
        "Scans": "exception",
        "Media": "recorded",
        "Bill of materials": "not recorded",
        "Baseline": "not confirmed",
        "Problems": "not declared",
        "Promotion": "not decided",
        "Gate": "not read",
    }
    code, _, err = run([*base, "status", "v9"], capsys)
    assert code == 2 and "Tag v9 is not in the store" in err
    code, _, err = run([*base, "scans", tag, str(release_folder / "none.csv")], capsys)
    assert code == 2 and "No file: " in err


@pytest.mark.parametrize("verb", ["judge", "judgments"])
def test_intake_has_no_judgment_command(verb: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["intake", verb])
    assert stop.value.code == 2 and "invalid choice" in capsys.readouterr().err
    assert not [name for name, _ in cli.COMMANDS if "judg" in name]


def test_governance_control_records_shows_and_changes_the_branch_list(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(release_folder), "governance", "control"]
    code, out, _ = run(base, capsys)
    assert code == 0 and "Control: none" in out
    code, _, err = run([*base, "2026-10-07"], capsys)
    assert code == 2 and "Give --by and --reason with the day" in err
    record = [*base, "2026-10-07", "--by", "Jem", "--reason", "Policy turned on"]
    code, out, _ = run([*record, "--dry-run"], capsys)
    assert code == 0 and "Dry run: nothing written" in out
    code, out, _ = run(record, capsys)
    assert code == 0 and out.strip() == "DevMaster is controlled from 2026-10-07, decided by Jem"
    code, out, _ = run(base, capsys)
    assert code == 0 and "Control: from 2026-10-07, decided by Jem; plan not stated" in out
    code, out, _ = run(["--workspace", str(release_folder), "change", "list"], capsys)
    assert code == 1 and "before control" in out
    code, out, _ = run(
        [
            "--workspace",
            str(release_folder),
            "pipeline",
            "gate",
            "--commit",
            "0ad769a7",
            "--no-load",
        ],
        capsys,
    )
    assert code == 0 and "before control" in out
    code, _, err = run([*base, "7 Oct", "--by", "Jem", "--reason", "x"], capsys)
    assert code == 2 and "date 7 Oct is not year-month-day" in err


def test_governance_with_a_repository_reads_and_writes_that_repositorys_branch(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings_file = release_folder / "settings.toml"
    settings_file.write_text(
        settings_file.read_text() + '\n[code.repositories]\n"History" = "line-a"\n'
    )
    base = ["--workspace", str(release_folder), "governance"]
    record = ["2026-10-07", "--by", "Jem", "--reason", "Policy turned on"]
    code, out, _ = run([*base, "control", "--repository", "history", *record], capsys)
    assert code == 0 and out.strip() == "line-a is controlled from 2026-10-07, decided by Jem"
    code, out, _ = run([*base, "control"], capsys)
    assert "Control: none" in out
    code, out, _ = run([*base, "settled", "--repository", "History"], capsys)
    assert (code, out.strip()) == (0, "No acceptance on line-a")
    code, out, _ = run([*base, "decisions", "--repository", "History"], capsys)
    written = release_folder / "output" / "decisions" / "History" / "decisions.json"
    assert code == 0 and f"Decisions file: {written}" in out
    assert json.loads(written.read_text())["branch"] == "line-a"
    assert not (release_folder / "output" / "decisions" / "decisions.json").exists()
    for verb in (
        ["governance", "settle", "d4208c47", "--by", "Jem", "--reason", "x"],
        ["pipeline", "audit"],
        ["status", "parents"],
    ):
        code, _, err = run(
            ["--workspace", str(release_folder), *verb, "--repository", "Tools"], capsys
        )
        assert code == 2 and "Settings file names no repository Tools" in err, verb


def test_record_model_writes_the_elements_and_the_model(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    base = ["--workspace", str(tmp_path), "record"]
    run([*base, "create"], capsys)
    code, out, _ = run([*base, "model"], capsys)
    lines = out.splitlines()
    assert (
        code == 0
        and len(lines) == 3
        and lines[2].endswith("model.xmi")
        and lines[0].endswith("elements.csv")
    )
    assert Path(lines[1]).is_file() and Path(lines[1]).parent == tmp_path / "output" / "cameo"


def test_pipeline_audit_prints_the_moment_the_rows_the_file_and_exits_1(
    excerpt_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(excerpt_folder)]
    code, out, _ = run([*base, "pipeline", "audit"], capsys)
    lines = out.splitlines()
    assert code == 1 and lines[0].startswith("As of ") and lines[0].endswith("(code load)")
    assert "Files" not in lines[1]
    assert "no approval" in out and "no change linked" in out
    path = Path(lines[-1].removeprefix("File: "))
    assert path.name.startswith("pipeline-audit-") and path.is_file()
    code, out, _ = run([*base, "--json", "pipeline", "audit"], capsys)
    data = json.loads(out)
    assert code == 1 and data["load"] == "code" and len(data["rows"]) == 6


def test_document_bundle_builds_and_bundles_lists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import subprocess

    clone = tmp_path / "clone"
    clone.mkdir()
    for args in (
        ["init", "-q", "-b", "main"],
        ["-c", "user.name=T", "-c", "user.email=t@example.test", "commit", "-q", "--allow-empty",
         "-m", "first"],
        ["tag", "Release-1.0"],
    ):  # fmt: skip
        subprocess.run(["git", "-C", str(clone), *args], check=True, capture_output=True)
    prog = tmp_path / "prog"
    prog.mkdir()
    (prog / "settings.toml").write_text(WORKSPACE)
    base = ["--workspace", str(prog), "document"]
    run(["--workspace", str(prog), "record", "create"], capsys)
    build = [*base, "bundle", "Release-1.0", "--repository", str(clone)]
    code, out, _ = run([*build, "--dry-run"], capsys)
    assert code == 0 and "Dry run: nothing written" in out and "Release-1.0.bundle" in out
    code, out, _ = run(build, capsys)
    lines = out.splitlines()
    assert code == 0 and lines[0] == "Bundle of Release-1.0 built"
    assert lines[1].startswith("File: ") and lines[2].startswith("SHA-256: ")
    code, out, _ = run([*base, "bundles"], capsys)
    assert code == 0 and "intact" in out and out.splitlines()[0].split()[:2] == ["Tag", "Commit"]
    Path(lines[1].removeprefix("File: ")).write_bytes(b"x")
    code, out, _ = run([*base, "bundles"], capsys)
    assert code == 1 and "altered" in out
    code, _, err = run([*base, "bundle", "Release-9", "--repository", str(clone)], capsys)
    assert code == 2 and "Tag Release-9 is not in the repository" in err


def test_status_evidence_prints_the_rows_writes_the_file_and_exits_1_on_a_gap(
    document_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(document_folder)]
    for verb, name in (("register", "revisions"), ("submissions", "submissions")):
        run([*base, "document", verb, str(document_folder / f"{name}.csv")], capsys)
    code, out, _ = run([*base, "status", "evidence", "A001"], capsys)
    lines = out.splitlines()
    assert code == 1 and lines[0].startswith("Deliverable A001, as of ")
    assert "no review" in out and lines[-1].startswith("Evidence: ")
    run([*base, "document", "reviews", str(document_folder / "reviews.csv")], capsys)
    code, out, _ = run([*base, "--json", "status", "evidence", "A001"], capsys)
    data = json.loads(out)
    assert code == 0 and data["complete"] is True and Path(data["evidence"]).is_file()
    code, _, err = run([*base, "status", "evidence", "A999"], capsys)
    assert code == 2 and "Deliverable A999 is not in the submissions" in err


def test_the_trace_reports_print_the_moment_the_statement_and_a_file_for_each_table(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit.pipeline import atc
    from tests.unit import test_matrix
    from tests.unit.atc_store import store_run
    from tests.unit.status_store import ER, FR

    s = test_matrix.ready(tmp_path)
    base = ["--workspace", str(tmp_path)]
    code, _, err = run([*base, "status", "unimplemented", FR], capsys)
    assert code == 2 and err.strip() == "No collect load has run; run cm pipeline collect"
    store_run(tmp_path / "evidence-store")
    atc.collect(s, tmp_path, "2026-10-11T13:00:00Z", dry_run=False)
    code, out, _ = run([*base, "status", "unimplemented", FR], capsys)
    lines = out.splitlines()
    assert code == 1 and lines[0] == "As of 2026-10-11T13:00:00Z (tags and collect loads)"
    assert lines[1].startswith(f"{FR}, builds read: 503. 2 requirements")
    assert lines[2:5] == ["", "Requirements With No Implementation", "Requirement  Builds  Reason"]
    path = Path(lines[-1].removeprefix("File: "))
    assert path.parent == tmp_path / "output" / "reports" and path.is_file()
    assert path.name.startswith(f"status-unimplemented-requirements-{FR}-")
    assert path.read_text().splitlines()[:2] == [
        "Requirement,Builds,Reason,As of",
        "view-hlr-1,503,,2026-10-11T13:00:00Z",
    ]
    code, out, _ = run([*base, "status", "unimplemented", ER], capsys)
    assert code == 1 and out.splitlines()[1].startswith(f"No build of {ER} has been loaded")
    assert len(out.splitlines()) == 2
    code, out, _ = run([*base, "--json", "status", "test-trace", FR], capsys)
    data = json.loads(out)
    assert code == 1 and data["load"] == "tags and collect loads" and "statement" in data
    assert [t["name"] for t in data["tables"]] == [
        "requirements",
        "tests",
        "no-requirement",
        "totals",
    ]
    assert all(Path(t["file"]).is_file() for t in data["tables"])
    assert data["tables"][3]["rows"][0]["Tests"] == 4
    code, out, _ = run([*base, "status", "requirements-trace", FR], capsys)
    assert code == 0 and "view-des-1" in out and "Requirements Trace" in out
    code, out, _ = run([*base, "status", "requirements-trace", "scratch"], capsys)
    assert code == 1 and "scratch installs no change" in out
    code, out, _ = run([*base, "status", "matrix", FR], capsys)
    files = [line for line in out.splitlines() if line.startswith("File: ")]
    assert code == 1 and len(files) == 4 and f"status-matrix-untraced-{FR}-" in files[2]
    assert "CR-7" in out and "(no rows)" in out
    code, out, _ = run([*base, "status", "parents"], capsys)
    files = [line for line in out.splitlines() if line.startswith("File: ")]
    assert code == 1 and len(files) == 4 and "status-parents-SPEC-110-2" in files[0]
    assert out.splitlines()[0] == "As of 2026-10-11T13:00:00Z (collect load)"
    assert "Parents That Name No Listed Specification" in out
    code, out, _ = run([*base, "status", "parents", FR], capsys)
    files = [line for line in out.splitlines() if line.startswith("File: ")]
    assert code == 1 and f"status-parents-SPEC-110-{FR}-" in files[0]
    assert f"status-parents-no-specification-{FR}-" in files[3]
    assert out.splitlines()[1].startswith(f"{FR}, run of build 503 of ")
    code, _, err = run([*base, "status", "parents", "v9"], capsys)
    assert code == 2 and "Tag v9 is not in the store" in err
    code, _, err = run([*base, "status", "matrix", "v9"], capsys)
    assert code == 2 and "Tag v9 is not in the store" in err


def test_a_trace_report_adds_the_tables_a_store_made_earlier_lacks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.unit import test_matrix
    from tests.unit.status_store import FR

    test_matrix.ready(tmp_path)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("DROP TABLE atc_evidence")
    code, _, err = run(["--workspace", str(tmp_path), "status", "test-trace", FR], capsys)
    assert code == 2 and "No collect load has run" in err
    with sqlite3.connect(tmp_path / "record.db") as db:
        assert db.execute("SELECT COUNT(*) FROM atc_evidence").fetchone() == (0,)


def test_the_collect_reads_each_stored_run_again_when_asked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.unit import test_evidence
    from tests.unit.atc_store import store_run

    test_evidence.ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    base = ["--workspace", str(tmp_path)]
    code, out, _ = run([*base, "pipeline", "collect"], capsys)
    assert code == 0 and "Read again" not in out
    code, out, _ = run([*base, "pipeline", "collect", "--reload", "--dry-run"], capsys)
    assert code == 0 and out.splitlines()[1] == "Dry run: nothing written"
    assert "Read again: 1" in out.splitlines()
    code, out, _ = run([*base, "--json", "pipeline", "collect", "--reload"], capsys)
    data = json.loads(out)
    assert code == 0 and (data["again"], data["evidence"][0]["no_parent"]) == (1, 2)


def test_the_collect_keeps_a_copy_of_its_report_and_a_dry_run_keeps_none(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.unit import test_evidence
    from tests.unit.atc_store import store_run

    test_evidence.ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    base = ["--workspace", str(tmp_path)]
    reports = tmp_path / "output" / "reports"
    code, _, _ = run([*base, "pipeline", "collect", "--dry-run"], capsys)
    assert code == 0 and list(reports.glob("collect-*.json")) == []
    code, out, _ = run([*base, "pipeline", "collect"], capsys)
    kept = list(reports.glob("collect-*.json"))
    assert code == 0 and len(kept) == 1 and "report file" not in out
    data = json.loads(kept[0].read_text())
    assert (data["read"], data["new"], len(data["evidence"])) == (1, 1, 1)


def test_the_collect_says_so_where_its_report_file_could_not_be_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import os

    from tests.unit import test_evidence
    from tests.unit.atc_store import store_run

    test_evidence.ready(tmp_path)
    store_run(tmp_path / "evidence-store")
    reports = tmp_path / "output" / "reports"
    reports.mkdir(parents=True)
    os.chmod(reports, 0o555)
    try:
        code, out, _ = run(["--workspace", str(tmp_path), "pipeline", "collect"], capsys)
    finally:
        os.chmod(reports, 0o755)
    assert code == 0 and "New: 1" in out.splitlines()
    assert out.splitlines()[-1].startswith("The load is done, but its report file could not be")


def exported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], *words: str, store: bool = True
) -> tuple[int, str, str]:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    if store:
        run(["--workspace", str(tmp_path), "record", "create"], capsys)
    first = [w for w in words[:1] if w]
    return run(["--workspace", str(tmp_path), *first, "record", "export", *words[1:]], capsys)


RECORDS = Path("output") / "records"


def test_record_export_writes_under_the_output_folder_and_prints_each_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, printed, _ = exported(tmp_path, capsys, "", "--type", "install")
    assert code == 0
    assert "install" in printed and "install.csv" in printed
    assert (tmp_path / RECORDS / "install.csv").is_file()
    assert printed.strip().endswith(f"Wrote {tmp_path / RECORDS / 'manifest.json'}")


def test_record_export_as_json_prints_the_manifest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, printed, _ = exported(tmp_path, capsys, "--json", "--type", "install")
    assert code == 0
    assert [f["type"] for f in json.loads(printed)["files"]] == ["install"]


def test_record_export_of_an_unknown_type_exits_2_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = exported(tmp_path, capsys, "", "--type", "nothing")
    assert code == 2
    assert err.strip() == "Not a record type: nothing"


def test_record_export_into_a_folder_with_another_file_exits_2_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / RECORDS).mkdir(parents=True)
    (tmp_path / RECORDS / "notes.txt").write_text("mine")
    code, _, err = exported(tmp_path, capsys, "")
    assert code == 2
    assert err.strip() == (
        f"{tmp_path / RECORDS} has notes.txt, which no export wrote; move it out of the folder"
    )


def test_record_export_with_no_store_exits_2_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = exported(tmp_path, capsys, "", store=False)
    assert code == 2
    assert err.strip() == f"No record store: {tmp_path / 'record.db'}; run cm record create"


def test_document_cdrls_loads_the_cdrl_list_and_the_submissions_load_checks_it(
    document_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(document_folder), "document"]
    listed = document_folder / "cdrls.csv"
    listed.write_text("CDRL,Title\nB001,Another deliverable\n")
    code, out, _ = run([*base, "cdrls", str(listed), "--dry-run"], capsys)
    assert code == 0 and "Dry run: nothing written" in out and "Kept: 1" in out
    code, out, _ = run([*base, "submissions", str(document_folder / "submissions.csv")], capsys)
    assert code == 0 and "CDRL list: not loaded; deliverables not checked" in out
    code, out, _ = run([*base, "cdrls", str(listed)], capsys)
    assert code == 0 and out.splitlines()[0].startswith("Load cdrls, ")
    code, out, _ = run([*base, "submissions", str(document_folder / "submissions.csv")], capsys)
    assert code == 1 and "is not on the CDRL list" in out and "Nothing written" in out
    code, _, err = run([*base, "cdrls", str(document_folder / "none.csv")], capsys)
    assert code == 2 and "none.csv" in err


TWO_CONTRACTS = (
    "CDRL,Title,DID,Contract,Delivery Order,Direction,CLIN,Charge Code,DID Revision\n"
    "A001,Meeting Minutes,DI-ADMN-81505,FAKE-1,0001,Owed,0002,FAKE.1.CM,\n"
    "A001,Meeting Minutes,DI-ADMN-81505,FAKE-2,0007,Owed,0002,FAKE.2.CM,\n"
    "A002,Development Plan,DI-IPSC-81427Z,FAKE-2,0007,Owed,0002,FAKE.2.CM,Z\n"
)
SUBMITTED = "Deliverable,Document,Revision,Due,Submitted,Letter,Tracking"


def test_cdrls_of_two_contracts_load_and_a_submission_and_the_reports_name_the_contract(
    document_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(document_folder)]
    listed = document_folder / "cdrls.csv"
    listed.write_text(TWO_CONTRACTS)
    code, out, _ = run([*base, "document", "cdrls", str(listed)], capsys)
    assert code == 0 and "Kept: 3" in out and "Skipped: none" in out
    sheet = document_folder / "submissions.csv"
    sheet.write_text(f"{SUBMITTED}\nA001,SRS-1,A,2026-09-05,2026-09-04,L-1,T-1\n")
    code, out, _ = run([*base, "document", "submissions", str(sheet)], capsys)
    assert code == 1 and "Nothing written" in out
    assert (
        "line 2 (A001 is on the CDRL list under FAKE-1 0001 and FAKE-2 0007;"
        " give its Contract and Delivery Order)" in out
    )
    sheet.write_text(
        f"{SUBMITTED},Contract\n"
        "A001,SRS-1,A,2026-09-05,2026-09-04,L-1,T-1,fake-2\n"
        "A001,SRS-1,A,2026-09-05,2026-09-04,L-2,T-2,FAKE-1\n"
    )
    code, out, _ = run([*base, "document", "submissions", str(sheet)], capsys)
    assert code == 0 and "Kept: 2" in out
    code, out, _ = run([*base, "document", "deliveries", "--contract", "FAKE-2"], capsys)
    assert out.splitlines()[1] == "Contract: FAKE-2"
    assert "FAKE-2" in out and "FAKE-1" not in out and "L-2" not in out
    code, out, _ = run([*base, "document", "deliveries", "--contract", "all"], capsys)
    assert out.splitlines()[1] == "Contract: all" and "L-1" in out and "L-2" in out
    code, _, err = run([*base, "status", "evidence", "A001"], capsys)
    assert code == 2
    assert err.strip() == "Deliverable A001 is on FAKE-1 0001 and FAKE-2 0007; give --contract"
    code, out, _ = run([*base, "status", "evidence", "A001", "--contract", "FAKE-2"], capsys)
    assert re.search(
        r"CDRL +listed +FAKE-2 0007 A001 Meeting Minutes, DID DI-ADMN-81505, CLIN 0002,"
        r" charge code FAKE\.2\.CM, Owed",
        out,
    )


def test_deliveries_and_evidence_take_contract_and_default_to_the_settings_files(
    document_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (document_folder / "settings.toml").write_text(WORKSPACE + '[document]\ncontract = "FAKE-2"\n')
    base = ["--workspace", str(document_folder)]
    (document_folder / "cdrls.csv").write_text(TWO_CONTRACTS)
    run([*base, "document", "cdrls", str(document_folder / "cdrls.csv")], capsys)
    sheet = document_folder / "submissions.csv"
    sheet.write_text(
        f"{SUBMITTED},Contract\n"
        "A001,SRS-1,A,2026-09-05,2026-09-04,L-1,T-1,FAKE-2\n"
        "A001,SRS-1,A,2026-09-05,2026-09-04,L-2,T-2,FAKE-1\n"
    )
    run([*base, "document", "submissions", str(sheet)], capsys)
    code, out, _ = run([*base, "document", "deliveries"], capsys)
    assert out.splitlines()[1] == "Contract: FAKE-2" and "L-1" in out and "L-2" not in out
    code, out, _ = run([*base, "--json", "document", "deliveries", "--contract", "all"], capsys)
    data = json.loads(out)
    assert data["contract"] is None and len(data["rows"]) == 2
    code, out, _ = run([*base, "--json", "document", "deliveries"], capsys)
    assert json.loads(out)["contract"] == "FAKE-2"
    code, out, _ = run([*base, "status", "evidence", "A001"], capsys)
    assert out.splitlines()[0].startswith("Deliverable A001 of FAKE-2 0007, as of ")
    code, out, _ = run([*base, "--json", "status", "evidence", "A001"], capsys)
    assert (json.loads(out)["contract"], json.loads(out)["delivery_order"]) == ("FAKE-2", "0007")
    code, _, err = run([*base, "status", "evidence", "A001", "--contract", "all"], capsys)
    assert code == 2 and "give --contract" in err


@pytest.mark.parametrize("action", ["plan", "script", "check", "apply"])
def test_warehouse_tables_takes_its_actions_and_runs_each(
    action: str, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmkit.warehouse import command

    given: list[tuple[object, ...]] = []

    def tables(_: object, *taken: object) -> tuple[int, str]:
        given.append(taken[:3] + taken[4:])
        return 0, f"ran {taken[0]}"

    monkeypatch.setattr(command, "tables", tables)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    found = run(["--workspace", str(tmp_path), "warehouse", "tables", action], capsys)
    assert (found, given) == ((0, f"ran {action}\n", ""), [(action, False, False, False, None)])


@pytest.mark.parametrize(
    ("argv", "taken"),
    [
        (["warehouse", "tables", "script", "--empty"], ("script", True, False, False, None)),
        (
            ["--json", "warehouse", "tables", "apply", "--dry-run"],
            ("apply", False, True, True, None),
        ),
        (
            ["warehouse", "tables", "drop", "--confirm", "CM", "--dry-run"],
            ("drop", False, True, False, "CM"),
        ),
    ],
)
def test_warehouse_tables_passes_on_empty_dry_run_and_json(
    argv: list[str],
    taken: tuple[object, ...],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import os

    from cmkit.warehouse import command

    given: list[tuple[object, ...]] = []

    def tables(_: object, *passed: object) -> tuple[int, str]:
        given.append(passed)
        return 0, ""

    monkeypatch.setattr(command, "tables", tables)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    run(["--workspace", str(tmp_path), *argv], capsys)
    (passed,) = given
    # a bool, so a failure names no variable of the environment it was given
    given_the_environment = passed[3] is os.environ
    assert given_the_environment, "the command was not given the process environment"
    assert (*passed[:3], *passed[4:]) == taken


def test_warehouse_tables_refuses_another_action(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["warehouse", "tables", "empty"])
    assert stop.value.code == 2
    assert capsys.readouterr().err.splitlines()[-1] == (
        "cm warehouse tables: error: argument <action>: invalid choice: 'empty' "
        "(choose from 'plan', 'script', 'check', 'apply', 'drop')"
    )


def test_a_warehouse_command_without_the_server_exits_2_naming_the_line_before_connecting(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    code, _, err = run(["--workspace", str(tmp_path), "warehouse", "tables", "plan"], capsys)
    assert code == 2
    assert "warehouse.server" in err


def test_a_warehouse_command_that_cannot_run_exits_2_with_the_reason_on_standard_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CM_WAREHOUSE_PASSWORD", raising=False)
    warehouse = '[warehouse]\nserver = "db-host"\nuser = "loader"\ncm_database = "CM"\n'
    (tmp_path / "settings.toml").write_text(WORKSPACE + warehouse)
    code, out, err = run(["--workspace", str(tmp_path), "warehouse", "tables", "check"], capsys)
    assert (code, out) == (2, "")
    assert "CM_WAREHOUSE_PASSWORD is not set" in err


def test_the_list_of_commands_names_the_warehouse_commands(
    capsys: pytest.CaptureFixture[str],
) -> None:
    _, out, _ = run([], capsys)
    assert re.findall(r"^  (cm warehouse .+?)  ", out, re.MULTILINE) == [
        "cm warehouse tables plan",
        "cm warehouse tables script",
        "cm warehouse tables check",
        "cm warehouse tables apply",
        "cm warehouse dimensions",
        "cm warehouse facts --from <folder>",
        "cm warehouse control",
        "cm warehouse settings --server <server> --cm-database <database>",
    ]


CONVERTED = [
    "d4208c471c65e9f9650dfc8754956c3e2f71a606",
    "a7f3467fb5293d85f718a3c0e8855df7eea75c85",
    "7bf1a441445209052b99380e2dc2cb9a7f3a11e0",
    "0ad769a79eb5c9c96491807973b19d8e28e11e86",
]


def test_a_control_commit_makes_the_commits_it_reaches_converted_and_the_rest_judged(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = lambda reader: reader.code_history.update({CONVERTED[0]: CONVERTED})
    workspace = ["--workspace", str(release_folder)]
    record = [*workspace, "governance", "control", "--commit", "d4208c47"]
    code, out, _ = run([*record, "--by", "Jem", "--reason", "The port's control commit"], capsys)
    assert (code, out.strip()) == (
        0,
        f"DevMaster is controlled from commit {CONVERTED[0]}, decided by Jem",
    )
    assert run([*workspace, "record", "load", "code"], capsys)[0] == 0
    code, out, _ = run([*workspace, "--json", "change", "list"], capsys)
    statuses = {row["Commit"]: row["Status"] for row in json.loads(out)}
    assert [statuses[commit[:8]] for commit in CONVERTED] == ["converted"] * 4
    assert (statuses["5efa8722"], statuses["6bc31dc5"]) == ("authorized", "unauthorized")


def test_governance_control_records_a_commit_on_a_dry_run_or_not_and_prints_it(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--workspace", str(release_folder), "governance", "control"]
    record = [*base, "--commit", "d4208c47", "--by", "Jem", "--reason", "The port"]
    code, out, _ = run([*record, "--dry-run"], capsys)
    assert (code, out.splitlines()[-1]) == (0, "Dry run: nothing written")
    assert "Control: none" in run(base, capsys)[1]
    assert run(record, capsys)[0] == 0
    code, out, _ = run(base, capsys)
    assert code == 0 and (
        f"Control: from commit {CONVERTED[0][:8]}, converted, decided by Jem; plan not stated"
        in out
    )
    code, _, err = run([*base, "--commit", "d4208c47"], capsys)
    assert (code, err.strip()) == (2, "Give --by and --reason with the commit")


@pytest.mark.parametrize(
    ("lines", "confirm", "message"),
    [
        ("", "CM", "does not mark CM rebuildable; the drop needs warehouse.rebuildable = true"),
        ("rebuildable = true\n", "Other", "--confirm names Other, and the settings file names CM"),
    ],
)
def test_the_drop_s_refusals_exit_2_through_the_command_line(
    lines: str,
    confirm: str,
    message: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cmkit.warehouse import command

    def unread(*_: object) -> None:
        raise AssertionError("a database was read")

    monkeypatch.setattr(command, "cm_listing", unread)
    monkeypatch.setattr(command, "warehouse_listing", unread)
    warehouse = '[warehouse]\nserver = "db-host"\nuser = "loader"\ncm_database = "CM"\n'
    (tmp_path / "settings.toml").write_text(WORKSPACE + warehouse + lines)
    code, out, err = run(
        ["--workspace", str(tmp_path), "warehouse", "tables", "drop", "--confirm", confirm], capsys
    )
    assert (code, out) == (2, "")
    assert message in err


def test_status_metrics_passes_its_options_and_the_environment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    from cmkit.status import metrics

    given: list[tuple[object, ...]] = []

    def command(_: object, *passed: object) -> tuple[int, str]:
        given.append(passed)
        return 1, "counted"

    monkeypatch.setattr(metrics, "command", command)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    argv = ["--workspace", str(tmp_path), "--json", "status", "metrics"]
    found = run([*argv, "--iteration", "P\\Sprint 1", "--area", "P\\Team A"], capsys)
    assert found == (1, "counted\n", "")
    (passed,) = given
    given_the_environment = passed[4] is os.environ
    assert given_the_environment, "the command was not given the process environment"
    assert passed[:4] == ("P\\Sprint 1", None, "P\\Team A", True)


def test_status_metrics_without_the_warehouse_exits_2_naming_the_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    argv = ["--workspace", str(tmp_path), "status", "metrics", "--iteration", "P\\Sprint 1"]
    code, _, err = run(argv, capsys)
    assert code == 2
    assert "warehouse.server" in err


def test_the_list_of_commands_names_the_work_metrics(capsys: pytest.CaptureFixture[str]) -> None:
    _, out, _ = run([], capsys)
    assert (
        "  cm status metrics --iteration <iteration-path> | --period <from>:<to> [--area"
        " <area-path>]"
    ) in out


def test_status_commitment_passes_its_options_and_the_environment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    from cmkit.status import commitment

    given: list[tuple[object, ...]] = []

    def command(_: object, *passed: object) -> tuple[int, str]:
        given.append(passed)
        return 1, "counted"

    monkeypatch.setattr(commitment, "command", command)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    argv = ["--workspace", str(tmp_path), "--json", "status", "commitment", "--pi", "PI-1"]
    assert run([*argv, "--area", "P\\Team A"], capsys) == (1, "counted\n", "")
    (passed,) = given
    assert passed[:3] == ("PI-1", "P\\Team A", True) and passed[3] is os.environ


def test_status_commitment_without_the_warehouse_exits_2_naming_the_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    code, _, err = run(
        ["--workspace", str(tmp_path), "status", "commitment", "--pi", "PI-1"], capsys
    )
    assert code == 2 and "warehouse.server" in err
    _, out, _ = run([], capsys)
    assert "  cm status commitment --pi <increment> [--area <area-path>]" in out


def test_status_problems_and_pareto_pass_their_options_and_the_environment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    from cmkit.status import problems

    given: list[tuple[object, ...]] = []

    def command(_: object, *passed: object) -> tuple[int, str]:
        given.append(passed)
        return 1, "counted"

    monkeypatch.setattr(problems, "problems_command", command)
    monkeypatch.setattr(problems, "pareto_command", command)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    base = ["--workspace", str(tmp_path), "--json", "status"]
    assert run([*base, "problems", "--area", "P\\Team A"], capsys) == (1, "counted\n", "")
    assert run([*base, "pareto", "--release", "R-1"], capsys) == (1, "counted\n", "")
    assert given[0][:2] == ("P\\Team A", True) and given[0][2] is os.environ
    assert given[1][:3] == ("R-1", None, True) and given[1][3] is os.environ
    _, out, _ = run([], capsys)
    assert "  cm status problems [--area <area-path>]" in out
    assert "  cm status pareto [--release <release>] [--area <area-path>]" in out


def test_status_screening_passes_its_options_and_the_environment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    from cmkit.status import screening

    given: list[tuple[object, ...]] = []

    def command(_: object, *passed: object) -> tuple[int, str]:
        given.append(passed)
        return 1, "screened"

    monkeypatch.setattr(screening, "command", command)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    argv = ["--workspace", str(tmp_path), "--json", "status", "screening", "--since", "2026-10-01"]
    assert run(argv, capsys) == (1, "screened\n", "")
    assert given[0][:3] == ("2026-10-01", None, True) and given[0][3] is os.environ
    _, out, _ = run([], capsys)
    assert "  cm status screening [--since <day>] [--area <area-path>]" in out


def test_record_load_objectives_takes_the_sheet_and_the_others_refuse_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    run(["--workspace", str(tmp_path), "record", "create"], capsys)
    sheet = tmp_path / "objectives.csv"
    sheet.write_text(
        "Increment,Area path,Objective,Committed,Planned value\nPI-1,P,Plan by day,yes,8\n"
    )
    base = ["--workspace", str(tmp_path), "record", "load"]
    code, out, _ = run([*base, "objectives", str(sheet)], capsys)
    assert code == 0 and "PI-1 1" in out
    code, _, err = run([*base, "objectives"], capsys)
    assert code == 2 and "Give the objectives sheet" in err
    code, _, err = run([*base, "code", str(sheet)], capsys)
    assert code == 2 and "A sheet is for the objectives loader" in err


def test_status_predictability_passes_its_options_and_the_environment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    from cmkit.status import predictability

    given: list[tuple[object, ...]] = []

    def command(_: object, *passed: object) -> tuple[int, str]:
        given.append(passed)
        return 0, "counted"

    monkeypatch.setattr(predictability, "command", command)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    argv = ["--workspace", str(tmp_path), "--json", "status", "predictability", "--pi", "PI-1"]
    assert run(argv, capsys) == (0, "counted\n", "")
    assert given[0][:3] == ("PI-1", None, True) and given[0][3] is os.environ
    _, out, _ = run([], capsys)
    assert "  cm status predictability --pi <increment> [--area <area-path>]" in out


def test_status_engineering_passes_its_options_and_the_environment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    from cmkit.status import engineering

    given: list[tuple[object, ...]] = []

    def command(_: object, *passed: object) -> tuple[int, str]:
        given.append(passed)
        return 1, "counted"

    monkeypatch.setattr(engineering, "command", command)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    argv = ["--workspace", str(tmp_path), "--json", "status", "engineering"]
    assert run([*argv, "--period", "2026-10-01:2026-10-30", "--repository", "Repo"], capsys) == (
        1,
        "counted\n",
        "",
    )
    assert given[0][:4] == (None, "2026-10-01:2026-10-30", "Repo", True)
    assert given[0][4] is os.environ
    _, out, _ = run([], capsys)
    assert (
        "  cm status engineering --iteration <iteration-path> | --period <from>:<to>"
        " [--repository <name>]"
    ) in out


def test_status_delivery_passes_its_options_and_the_environment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    from cmkit.status import delivery

    given: list[tuple[object, ...]] = []

    def command(_: object, *passed: object) -> tuple[int, str]:
        given.append(passed)
        return 0, "counted"

    monkeypatch.setattr(delivery, "command", command)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    argv = ["--workspace", str(tmp_path), "--json", "status", "delivery"]
    assert run([*argv, "--period", "2026-10-01:2026-10-30"], capsys) == (0, "counted\n", "")
    assert given[0][:3] == (None, "2026-10-01:2026-10-30", True)
    assert given[0][3] is os.environ
    _, out, _ = run([], capsys)
    assert "  cm status delivery --iteration <iteration-path> | --period <from>:<to>" in out


def test_status_release_quality_passes_its_options_and_the_environment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    from cmkit.status import quality

    given: list[tuple[object, ...]] = []

    def command(_: object, *passed: object) -> tuple[int, str]:
        given.append(passed)
        return 0, "counted"

    monkeypatch.setattr(quality, "command", command)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    argv = ["--workspace", str(tmp_path), "--json", "status", "release-quality"]
    assert run([*argv, "--period", "2026-10-01:2026-10-30"], capsys) == (0, "counted\n", "")
    assert given[0][:3] == (None, "2026-10-01:2026-10-30", True)
    assert given[0][3] is os.environ
    _, out, _ = run([], capsys)
    assert "  cm status release-quality --iteration <iteration-path> | --period <from>:<to>" in out


def test_a_control_day_recorded_after_a_control_commit_says_the_commit_stays_the_control_point(
    release_folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    FakeClient.prepare = lambda reader: reader.code_history.update({CONVERTED[0]: CONVERTED})
    workspace = ["--workspace", str(release_folder)]
    said = ["--by", "Jem", "--reason", "The port's control point"]
    run([*workspace, "governance", "control", "--commit", "d4208c47", *said], capsys)
    code, out, _ = run([*workspace, "governance", "control", "2026-10-07", *said], capsys)
    assert (code, out.strip().splitlines()) == (
        0,
        [
            "DevMaster is controlled from 2026-10-07, decided by Jem",
            f"DevMaster stays controlled from commit {CONVERTED[0][:8]}, which takes the place"
            " of a day; the day is recorded and does not change how the branch reads",
        ],
    )
