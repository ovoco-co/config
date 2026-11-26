"""Faults in commands, each with the outcome the kit gives."""

import json
from pathlib import Path

import pytest

from cmkit import cli, output
from cmkit.store import store
from tests.unit.status_store import ER, loaded

INCREMENT = "Example-Project\\Increment 2"


def by_hand(folder: Path, *planned: int) -> None:
    """Put the work items named in the increment, with no change request in the store."""
    with store.connect(folder) as db:
        db.execute("DELETE FROM change_request")
        db.execute("UPDATE work_item SET iteration_path = 'Other'")
        for item in planned:
            db.execute("UPDATE work_item SET iteration_path = ? WHERE id = ?", (INCREMENT, item))
        db.commit()


def test_a_clean_release_of_features_made_by_hand_passes_the_audit_against_its_iteration(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    by_hand(tmp_path, 222, 223)
    capsys.readouterr()
    argv = ["--workspace", str(tmp_path), "--json", "release", "audit", ER]
    code = cli.main([*argv, "--iteration", INCREMENT])
    data = json.loads(capsys.readouterr().out)
    assert (data["result"], data["plan"], code) == ("pass", [], 0)


def test_a_feature_made_by_hand_that_no_release_delivers_reads_planned_not_delivered(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    by_hand(tmp_path, 216, 222, 223)
    capsys.readouterr()
    argv = ["--workspace", str(tmp_path), "--json", "release", "audit", ER]
    code = cli.main([*argv, "--iteration", INCREMENT])
    data = json.loads(capsys.readouterr().out)
    assert data["plan"] == ["planned, not delivered: 216"] and code == 1


def test_status_planned_lists_a_feature_made_by_hand_with_no_change_request_number(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True)
    by_hand(tmp_path, 223)
    capsys.readouterr()
    argv = ["--workspace", str(tmp_path), "--json", "status", "planned", "--iteration", INCREMENT]
    code = cli.main(argv)
    rows = {r["Change"]: r for r in json.loads(capsys.readouterr().out)["rows"]}
    assert code == 0 and rows[223]["Type"] == "Feature" and rows[223]["Change request"] == ""


def test_cm_with_no_command_shows_the_help_and_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli.main([])
    out, err = capsys.readouterr()
    assert code == 2
    assert "cm record manual" in out
    assert err == "cm needs a command, such as cm record status\n"


def test_install_expect_writes_nothing_to_the_store_when_its_report_file_cannot_be_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "office"\n')
    store.create(tmp_path)
    (tmp_path / "s.csv").write_text("Site,System,Release,Updates\nNorth,P1,R1,\n")
    reports = tmp_path / "output" / "reports"
    reports.mkdir(parents=True)
    # A folder that is not there stops the write on every system. Windows ignores chmod.
    monkeypatch.setattr(output, "report_path", lambda *_: reports / "gone" / "report.json")
    code = cli.main(["--workspace", str(tmp_path), "install", "expect", str(tmp_path / "s.csv")])
    out, err = capsys.readouterr()
    with store.connect(tmp_path) as db:
        expected = db.execute("SELECT COUNT(*) FROM site_expected").fetchone()[0]
        runs = db.execute("SELECT COUNT(*) FROM load_run WHERE loader = 'expected'").fetchone()[0]
    assert (code, out, expected, runs) == (2, "", 0, 0)
    assert err.startswith("The report file could not be written, so the load wrote nothing: ")
    assert str(reports) in err and list(reports.iterdir()) == []


def test_install_expect_writes_its_report_file_and_the_store_together(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "office"\n')
    store.create(tmp_path)
    (tmp_path / "s.csv").write_text("Site,System,Release,Updates\nNorth,P1,R1,\n")
    code = cli.main(["--workspace", str(tmp_path), "install", "expect", str(tmp_path / "s.csv")])
    (kept,) = (tmp_path / "output" / "reports").glob("expected-*.json")
    data = json.loads(kept.read_text())
    with store.connect(tmp_path) as db:
        expected = db.execute("SELECT COUNT(*) FROM site_expected").fetchone()[0]
    assert (code, expected, data["written"], data["added"]) == (0, 1, True, ["North / P1"])
    assert "report file" not in capsys.readouterr().out


def test_install_expect_keeps_no_report_file_of_a_load_the_store_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import sqlite3

    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "office"\n')
    store.create(tmp_path)
    (tmp_path / "s.csv").write_text("Site,System,Release,Updates\nNorth,P1,R1,\n")

    reports = tmp_path / "output" / "reports"
    commit = sqlite3.Connection.commit

    def full(self: sqlite3.Connection) -> None:
        if reports.is_dir() and list(reports.iterdir()):
            raise sqlite3.OperationalError("database or disk is full")
        commit(self)

    monkeypatch.setattr(store._Connection, "commit", full)
    code = cli.main(["--workspace", str(tmp_path), "install", "expect", str(tmp_path / "s.csv")])
    monkeypatch.undo()
    _, err = capsys.readouterr()
    with store.connect(tmp_path) as db:
        expected = db.execute("SELECT COUNT(*) FROM site_expected").fetchone()[0]
    assert (code, expected) == (2, 0) and err.startswith("Could not finish: database or disk")
    assert list(reports.iterdir()) == []


INTAKE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[intake]\nexport_type = "Change Request (CR)"\nnumber_field = "Change Number"\n'
    'reference_field = "Requirement Reference"\n'
)
EXPORT = Path(__file__).parent.parent / "fixtures" / "export"


def files(folder: Path) -> list[str]:
    """Return each file under the folder by its path, the workspace lock left out."""
    return sorted(
        p.relative_to(folder).as_posix()
        for p in folder.rglob("*")
        if p.is_file() and p.name != "cm.lock"
    )


def test_intake_convert_stopped_part_way_through_its_write_leaves_no_row_and_no_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import shutil

    (tmp_path / "settings.toml").write_text(INTAKE)
    store.create(tmp_path)
    shutil.copytree(EXPORT, tmp_path / "export")
    with store.connect(tmp_path) as db:
        db.execute(
            "CREATE TRIGGER full BEFORE INSERT ON change_request WHEN NEW.number = 'TST-0002'"
            " BEGIN SELECT RAISE(ABORT, 'database or disk is full'); END"
        )
        db.commit()
    before = files(tmp_path)
    code = cli.main(["--workspace", str(tmp_path), "intake", "convert", str(tmp_path / "export")])
    out, err = capsys.readouterr()
    with store.connect(tmp_path) as db:
        rows = db.execute("SELECT COUNT(*) FROM change_request").fetchone()[0]
        runs = db.execute("SELECT COUNT(*) FROM load_run WHERE loader = 'intake'").fetchone()[0]
    assert (code, out, err) == (2, "", "Could not finish: database or disk is full\n")
    assert (rows, runs) == (0, 0) and files(tmp_path) == before


def test_intake_convert_that_cannot_read_a_document_leaves_no_row_and_no_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import shutil

    (tmp_path / "settings.toml").write_text(INTAKE)
    store.create(tmp_path)
    shutil.copytree(EXPORT, tmp_path / "export")
    before = files(tmp_path)
    read_bytes = Path.read_bytes

    def locked(self: Path) -> bytes:
        if self.name == "TST-0002.md":
            raise PermissionError(13, "Permission denied", str(self))
        return read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", locked)
    code = cli.main(["--workspace", str(tmp_path), "intake", "convert", str(tmp_path / "export")])
    monkeypatch.undo()
    _, err = capsys.readouterr()
    with store.connect(tmp_path) as db:
        rows = db.execute("SELECT COUNT(*) FROM change_request").fetchone()[0]
    assert code == 2 and err.startswith("Could not finish: Permission denied: ")
    assert "TST-0002.md" in err and rows == 0 and files(tmp_path) == before


FIELDS = [
    "--reason", "seen", "--classification", "minor", "--cause", "not linked",
    "--action", "link them", "--owner", "Jem", "--due", "2026-12-01",
]  # fmt: skip


def whole(short: str) -> str:
    """Return the whole id of a commit of the fixtures."""
    from tests.fakes import FakeReader

    return next(str(c["commitId"]) for c in FakeReader().code_commits if c["commitId"][:8] == short)


def settle_run(
    folder: Path, start: str, through: str, monkeypatch: pytest.MonkeyPatch
) -> tuple[int, list[str]]:
    """Run cm governance settle for a run of commits, with the fixtures in the server's place."""
    from cmkit.governance import command
    from tests.fakes import FakeReader

    settings = loaded(folder)
    monkeypatch.setattr(command, "Client", lambda collection, token: FakeReader())
    monkeypatch.setenv(settings.token_variable, "token")
    base = ["--workspace", str(folder), "governance", "settle", "--by", "Jem", *FIELDS]
    return cli.main([*base, "--from", start, "--through", through]), base


def test_governance_settle_of_a_run_proposes_one_acceptance_of_its_flagged_commits(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    code, _ = settle_run(tmp_path, "d4208c47", "16861101", monkeypatch)
    out = capsys.readouterr().out
    with store.connect(tmp_path) as db:
        kept = db.execute("SELECT acceptance_id, disposition FROM acceptance").fetchall()
        commits = [c[:8] for (c,) in db.execute("SELECT commit_id FROM commit_acceptance")]
    assert code == 0 and kept == [("A-1", "proposed")]
    assert sorted(commits) == ["16861101", "d4208c47"]
    assert out.splitlines()[0] == "Acceptance A-1 proposed for 2 commits on DevMaster by Jem"
    assert "5efa8722" not in out and "cm governance settle A-1 --approve --by <name>" in out


def test_governance_settle_of_a_run_given_newest_first_is_refused_and_records_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    code, _ = settle_run(tmp_path, "6bc31dc5", "d4208c47", monkeypatch)
    err = capsys.readouterr().err
    with store.connect(tmp_path) as db:
        kept = db.execute("SELECT COUNT(*) FROM acceptance").fetchone()[0]
    assert (code, kept) == (2, 0)
    assert err == "Commit d4208c47 does not reach commit 6bc31dc5; give the older first\n"


def test_governance_settle_with_from_and_no_through_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path)
    argv = ["--workspace", str(tmp_path), "governance", "settle", "--by", "Jem", *FIELDS]
    code = cli.main([*argv, "--from", "d4208c47"])
    assert code == 2
    assert capsys.readouterr().err == "Give --from and --through together, with no commit\n"
