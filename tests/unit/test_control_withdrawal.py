"""A control commit or a control release withdrawn: kept on record, and out of the decisions."""

import json
import sqlite3
from pathlib import Path

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.governance import control, findings, policy, settle
from cmkit.pipeline import gate
from cmkit.record import load_code
from cmkit.release import audit
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import ER, FR, loaded

LINE = listing.Line("Example-Project", "DevMaster")

ER_COMMIT = "3d27766f"


def reader_with_history() -> FakeReader:
    """Return a server whose history of each commit is the commits listed after it."""
    reader = FakeReader()
    ids = [str(c["commitId"]) for c in reader.code_commits]
    for at, commit in enumerate(ids):
        reader.code_history[commit] = ids[at:]
    return reader


def statuses(folder: Path, s: settings_module.Settings) -> dict[str, str]:
    """Return the status of each commit of the branch list."""
    return {str(r["Commit"]): str(r["Status"]) for r in listing.rows(s, folder)}


def controlled(folder: Path, release: bool = False) -> settings_module.Settings:
    """Load a store, record a control commit or a control release, and load the code again."""
    s = loaded(folder, tags=True)
    if release:
        control.record_tag(s, folder, ER, "Chief", "Audited", "AUD-12", "CMP 4.2", "T1", False)
    else:
        control.record_commit(s, folder, ER_COMMIT, "Chief", "Converted", "T1", False)
    load_code.load(s, reader_with_history(), folder, dry_run=False)
    return s


def run(folder: Path, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    """Run cm in the folder and return its exit code and what it showed."""
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), *argv])
    out, err = capsys.readouterr()
    return code, out, err


def test_a_withdrawn_control_commit_stays_on_record_with_who_when_and_why(
    tmp_path: Path,
) -> None:
    s = controlled(tmp_path)
    gone = control.withdraw(s, tmp_path, "Chief", "Wrong commit", "2026-11-13T09:00:00Z", False)
    assert (gone["Commit"][:8], gone["Kind"]) == (ER_COMMIT, "converted")
    assert control.current_commit(tmp_path, LINE) is None
    with store.connect(tmp_path) as db:
        kept = db.execute(
            "SELECT commit_id, withdrawn_by, withdrawn_at, withdrawn_reason FROM control_commit"
        ).fetchall()
    assert [(c[:8], by, at, why) for c, by, at, why in kept] == [
        (ER_COMMIT, "Chief", "2026-11-13T09:00:00Z", "Wrong commit")
    ]


def test_the_branch_reads_as_before_the_control_commit_once_it_is_withdrawn(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    before = statuses(tmp_path, s)
    control.record_commit(s, tmp_path, ER_COMMIT, "Chief", "Converted", "T1", False)
    load_code.load(s, reader_with_history(), tmp_path, dry_run=False)
    assert statuses(tmp_path, s)["252eb124"] == "converted"
    control.withdraw(s, tmp_path, "Chief", "Wrong commit", "T2", False)
    assert statuses(tmp_path, s) == before
    load_code.load(s, reader_with_history(), tmp_path, dry_run=False)
    assert statuses(tmp_path, s) == before


def test_a_withdrawn_control_release_no_longer_reads_before_control(tmp_path: Path) -> None:
    s = controlled(tmp_path, release=True)
    assert statuses(tmp_path, s)["252eb124"] == "before control"
    gone = control.withdraw(s, tmp_path, "Chief", "The audit was of another build", "T2", False)
    assert (gone["Kind"], gone["Tag"]) == ("audited release", ER)
    assert statuses(tmp_path, s)["252eb124"] != "before control"


def test_the_control_day_governs_again_once_the_control_commit_is_withdrawn(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    control.record(s, tmp_path, "2026-10-08", "Chief", "Start", "T0", False)
    by_day = statuses(tmp_path, s)
    control.record_commit(s, tmp_path, ER_COMMIT, "Chief", "Converted", "T1", False)
    load_code.load(s, reader_with_history(), tmp_path, dry_run=False)
    assert statuses(tmp_path, s) != by_day
    control.withdraw(s, tmp_path, "Chief", "Wrong commit", "T2", False)
    assert statuses(tmp_path, s) == by_day and "before control" in by_day.values()


def test_a_dry_run_of_a_withdrawal_changes_no_record(tmp_path: Path) -> None:
    s = controlled(tmp_path)
    control.withdraw(s, tmp_path, "Chief", "Wrong commit", "T2", True)
    held = control.current_commit(tmp_path, LINE)
    assert held is not None and statuses(tmp_path, s)["252eb124"] == "converted"


def test_a_branch_with_no_control_commit_has_none_to_withdraw(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    control.record(s, tmp_path, "2026-10-08", "Chief", "Start", "T0", False)
    with pytest.raises(findings.Refused, match="DevMaster has no control commit or control"):
        control.withdraw(s, tmp_path, "Chief", "x", "T2", False)


def test_a_control_commit_withdrawn_twice_is_refused_the_second_time(tmp_path: Path) -> None:
    s = controlled(tmp_path)
    control.withdraw(s, tmp_path, "Chief", "Wrong commit", "T2", False)
    with pytest.raises(findings.Refused, match="has no control commit or control release"):
        control.withdraw(s, tmp_path, "Chief", "Wrong commit", "T3", False)


def test_a_control_commit_recorded_after_a_withdrawal_keeps_the_withdrawn_record(
    tmp_path: Path,
) -> None:
    s = controlled(tmp_path)
    control.withdraw(s, tmp_path, "Chief", "Wrong commit", "T2", False)
    control.record_commit(s, tmp_path, "252eb124", "Chief", "The right one", "T3", False)
    held = control.current_commit(tmp_path, LINE)
    assert held is not None and held["Commit"][:8] == "252eb124"
    assert [w["Commit"][:8] for w in control.withdrawn(tmp_path, LINE)] == [ER_COMMIT]


def test_a_control_commit_recorded_over_a_standing_one_takes_its_place(tmp_path: Path) -> None:
    s = controlled(tmp_path)
    control.record_commit(s, tmp_path, "252eb124", "Chief", "The right one", "T3", False)
    with store.connect(tmp_path) as db:
        kept = [str(c)[:8] for (c,) in db.execute("SELECT commit_id FROM control_commit")]
    assert kept == ["252eb124"] and control.withdrawn(tmp_path, LINE) == []


def test_the_decisions_file_no_longer_lists_a_withdrawn_control_commit(tmp_path: Path) -> None:
    s = controlled(tmp_path)
    assert json.loads(settle.export(s, tmp_path, "T2").read_text())["controlled_from_commit"]
    control.withdraw(s, tmp_path, "Chief", "Wrong commit", "T3", False)
    body = json.loads(settle.export(s, tmp_path, "T4").read_text())
    assert body["controlled_from_commit"] is None and "Wrong commit" not in json.dumps(body)


def test_the_gate_in_a_build_stops_again_once_the_file_has_no_control_commit(
    tmp_path: Path,
) -> None:
    lead, build = tmp_path / "lead", tmp_path / "build"
    lead.mkdir()
    build.mkdir()
    s = controlled(lead)
    (build / "settings.toml").write_text((lead / "settings.toml").read_text())
    reader = reader_with_history()
    tip = next(str(c["commitId"]) for c in reader.code_commits if c["commitId"][:8] == ER_COMMIT)
    (build / "cm-decisions.json").write_text(settle.export(s, lead, "T2").read_text())
    assert gate.run(settings_module.load(build), reader, build, tip, True).exit == 0
    control.withdraw(s, lead, "Chief", "Wrong commit", "T3", False)
    (build / "cm-decisions.json").write_text(settle.export(s, lead, "T4").read_text())
    stopped = gate.run(settings_module.load(build), reader, build, tip, True)
    assert stopped.exit == 1 and "Control: none" in stopped.decisions


def test_the_release_audit_judges_the_commits_by_the_rule_once_the_control_is_withdrawn(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    before = [r["Status"] for r in audit.rows(s, tmp_path, FR, None).rows]
    control.record_commit(s, tmp_path, "d4208c47", "Chief", "Converted", "T1", False)
    load_code.load(s, reader_with_history(), tmp_path, dry_run=False)
    assert [r["Status"] for r in audit.rows(s, tmp_path, FR, None).rows] != before
    control.withdraw(s, tmp_path, "Chief", "Wrong commit", "T2", False)
    assert [r["Status"] for r in audit.rows(s, tmp_path, FR, None).rows] == before


def test_the_policy_in_effect_names_the_withdrawn_control_under_a_line_of_its_own(
    tmp_path: Path,
) -> None:
    s = controlled(tmp_path)
    assert [part for part, _ in policy.lines(tmp_path, LINE, "2026-11-13")] == [
        "Control",
        "Report period",
        "Closed release",
        "Acceptances",
    ]
    control.withdraw(s, tmp_path, "Chief", "Wrong commit", "2026-11-13T09:00:00Z", False)
    found = dict(policy.lines(tmp_path, LINE, "2026-11-13"))
    assert found["Control"] == "none"
    assert found["Withdrawn control"] == (
        f"commit {ER_COMMIT}, converted, withdrawn by Chief on 2026-11-13: Wrong commit"
    )


def test_a_store_of_an_earlier_kit_keeps_its_control_commit_standing(tmp_path: Path) -> None:
    s = controlled(tmp_path)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("ALTER TABLE control_commit RENAME TO held")
        db.execute(
            "CREATE TABLE control_commit (branch TEXT, commit_id TEXT, decided_by TEXT,"
            " reason TEXT, recorded_at TEXT, kind TEXT, tag TEXT, audit TEXT, plan TEXT,"
            " PRIMARY KEY (branch))"
        )
        db.execute(
            "INSERT INTO control_commit SELECT branch, commit_id, decided_by, reason,"
            " recorded_at, kind, tag, audit, plan FROM held"
        )
        db.execute("DROP TABLE held")
        db.execute("DROP TABLE kit_migration")
        db.execute("PRAGMA user_version = 1")
    assert statuses(tmp_path, s)["252eb124"] == "converted"
    store.upgrade(tmp_path, dry_run=False)
    store.create(tmp_path, {"DevMaster": "Example-Project"})
    control.withdraw(s, tmp_path, "Chief", "Wrong commit", "T2", False)
    control.record_commit(s, tmp_path, "252eb124", "Chief", "The right one", "T3", False)
    assert len(control.withdrawn(tmp_path, LINE)) == 1


def test_governance_control_withdraw_needs_who_and_why(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    controlled(tmp_path)
    code, _, err = run(tmp_path, capsys, "governance", "control", "--withdraw", "--by", "Chief")
    assert code == 2 and err.startswith("Give --by and --reason with --withdraw")
    code, _, err = run(
        tmp_path, capsys, "governance", "control", "2026-10-08", "--withdraw", "--by", "C",
        "--reason", "r",
    )  # fmt: skip
    assert code == 2 and err.startswith("--withdraw takes no day, commit, or tag")


def test_governance_control_withdraw_says_what_was_withdrawn_and_sends_the_reader_to_the_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    controlled(tmp_path)
    withdraw = ("governance", "control", "--withdraw", "--by", "Chief", "--reason", "Wrong commit")
    code, out, _ = run(tmp_path, capsys, *withdraw, "--dry-run")
    assert code == 0 and out.splitlines()[-1] == "Dry run: nothing written"
    code, out, _ = run(tmp_path, capsys, *withdraw)
    assert code == 0 and out.splitlines() == [
        f"The control commit {ER_COMMIT} of DevMaster is withdrawn by Chief: Wrong commit",
        "DevMaster has no control point",
        "Write the decisions file and bring it to the integration branch: cm governance decisions",
    ]
    code, out, _ = run(tmp_path, capsys, "governance", "control")
    assert "Control: none" in out and "Withdrawn control: commit 3d27766f, converted" in out
    code, _, err = run(tmp_path, capsys, *withdraw)
    assert code == 2 and "DevMaster has no control commit or control release to withdraw" in err


def test_governance_control_withdraw_with_several_repositories_withdraws_the_defaults(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    controlled(tmp_path)
    with (tmp_path / "settings.toml").open("a") as file:
        file.write('[code.repositories]\n"History" = "line-a"\n')
    code, out, _ = run(
        tmp_path, capsys, "governance", "control", "--withdraw", "--by", "Chief", "--reason", "x"
    )
    assert code == 0 and out.startswith(f"The control commit {ER_COMMIT} of DevMaster is withdrawn")


def test_governance_control_withdraw_of_a_release_names_its_tag_and_the_day_that_governs_again(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    s = controlled(tmp_path, release=True)
    control.record(s, tmp_path, "2026-10-08", "Chief", "Start", "T0", False)
    code, out, _ = run(
        tmp_path, capsys, "governance", "control", "--withdraw", "--by", "Chief", "--reason", "x"
    )
    lines = out.splitlines()
    assert code == 0
    assert (
        lines[0]
        == f"The control release {ER}, commit {ER_COMMIT}, of DevMaster is withdrawn by Chief: x"
    )
    assert lines[1] == "DevMaster is controlled from 2026-10-08 again"
