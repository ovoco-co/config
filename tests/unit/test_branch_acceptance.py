import json
from pathlib import Path

import pytest

from cmkit.change import listing, rule
from cmkit.governance import settle
from cmkit.pipeline import gate
from cmkit.record import store
from cmkit.release import audit
from tests.fakes import BENEATH, FakeReader
from tests.unit.status_store import FR, loaded, stray_commit

DIRECT = "6bc31dc5"
AUTHORIZED = "5efa8722"


def status(folder: Path, settings, short: str) -> str:  # type: ignore[no-untyped-def]
    return str(next(r["Status"] for r in listing.rows(settings, folder) if r["Commit"] == short))


def test_an_accepted_commit_reads_accepted_and_passes() -> None:
    items: rule.Items = {}
    rows = listing.judge(
        [("c1", "Edo", "2026-10-09T00:00:00Z")],
        items,
        {},
        {},
        {},
        {},
        None,
        {"c1"},
        kinds=("Feature",),
    )
    assert rows[0]["Status"] == "accepted" and not listing.flagged(rows)


def test_an_acceptance_changes_nothing_for_a_commit_that_passes(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    with pytest.raises(settle.Refused, match="reads authorized"):
        settle.record(s, tmp_path, AUTHORIZED, "Jem", "seen", "T", False)


def test_settle_records_replaces_and_withdraws(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    assert status(tmp_path, s, DIRECT) == "unauthorized"
    settle.record(s, tmp_path, DIRECT, "Jem", "seen", "T1", True)
    assert status(tmp_path, s, DIRECT) == "unauthorized"
    settle.record(s, tmp_path, DIRECT, "Jem", "seen", "T1", False)
    assert status(tmp_path, s, DIRECT) == "accepted"
    settle.record(s, tmp_path, DIRECT, "Fen", "seen again", "T2", False)
    assert [(r["Accepted by"], r["Reason"]) for r in settle.rows(s, tmp_path)] == [
        ("Fen", "seen again")
    ]
    settle.withdraw(s, tmp_path, DIRECT, False)
    assert status(tmp_path, s, DIRECT) == "unauthorized" and settle.rows(s, tmp_path) == []


def test_settle_refuses_a_commit_that_is_not_on_the_branch(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    with pytest.raises(settle.Refused, match="is not on DevMaster"):
        settle.record(s, tmp_path, "ffffffff", "Jem", "seen", "T", False)
    with pytest.raises(settle.Refused, match="has no acceptance"):
        settle.withdraw(s, tmp_path, DIRECT, False)


def test_the_release_audit_passes_an_accepted_commit(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    before = audit.rows(s, tmp_path, FR, None)
    assert before.result == "fail"
    for row in before.rows:
        if row["Status"] not in audit.PASSING:
            settle.record(s, tmp_path, str(row["Commit"]), "Jem", "seen", "T", False)
    after = audit.rows(s, tmp_path, FR, None)
    assert after.result == "pass" and "accepted" in {r["Status"] for r in after.rows}


def test_the_decisions_file_has_the_control_day_and_the_accepted_commits(tmp_path: Path) -> None:
    from cmkit.governance import control

    s = loaded(tmp_path)
    control.record(s, tmp_path, "2026-10-07", "Jem", "start", "T0", False)
    settle.record(s, tmp_path, "16861101", "Jem", "seen", "T1", False)
    path = settle.export(s, tmp_path, "T2")
    assert path == tmp_path / "output" / "decisions" / "decisions.json"
    body = json.loads(path.read_text())
    assert body["branch"] == "DevMaster" and body["controlled_from"]["day"] == "2026-10-07"
    assert [a["by"] for a in body["accepted"]] == ["Jem"] and len(
        body["accepted"][0]["commit"]
    ) == 40


def test_the_gate_takes_the_decisions_from_the_file_in_its_folder(tmp_path: Path) -> None:
    from cmkit.governance import control

    lead = tmp_path / "lead"
    lead.mkdir()
    s = loaded(lead)
    control.record(s, lead, "2026-10-07", "Jem", "start", "T0", False)
    for row in listing.rows(s, lead):
        if row["Status"] not in listing.PASSING:
            settle.record(s, lead, str(row["Commit"]), "Jem", "seen", "T1", False)
    build = tmp_path / "build"
    build.mkdir()
    (build / "settings.toml").write_text((lead / "settings.toml").read_text())
    (build / "cm-decisions.json").write_text(settle.export(s, lead, "T2").read_text())
    from cmkit import settings as settings_module

    reader = FakeReader()
    tip = str(reader.code_commits[0]["commitId"])
    result = gate.run(settings_module.load(build), reader, build, tip, load=True)
    assert result.exit == 0 and result.flagged == []


def test_the_gate_stops_on_a_flagged_commit_beneath_the_one_it_builds(tmp_path: Path) -> None:
    from cmkit import settings as settings_module
    from tests.unit.status_store import WORKSPACE

    (tmp_path / "settings.toml").write_text(WORKSPACE)
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    built = next(
        str(c["commitId"]) for c in reader.code_commits if c["commitId"].startswith(AUTHORIZED)
    )
    result = gate.run(s, reader, tmp_path, built, load=True)
    assert result.row["Status"] == "authorized" and result.exit == 1
    assert {r["Commit"] for r in result.flagged} == set(BENEATH)
    evidence = json.loads(result.evidence.read_text())
    assert evidence["exit"] == 1 and evidence["flagged"]


def test_a_decisions_file_that_the_kit_did_not_write_is_refused(tmp_path: Path) -> None:
    from cmkit import settings as settings_module

    s = loaded(tmp_path)
    (tmp_path / "cm-decisions.json").write_text('{"accepted": "all"}')
    with pytest.raises(settle.Refused, match="is not a decisions file"):
        gate.run(settings_module.load(tmp_path), FakeReader(), tmp_path, AUTHORIZED, load=False)
    assert s and store


def cm(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    from cmkit import cli

    code = cli.main(argv)
    out, err = capsys.readouterr()
    return code, out, err


def test_the_commands_accept_list_withdraw_and_write_the_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    s = loaded(tmp_path)
    base = ["--workspace", str(tmp_path), "governance"]
    code, out, _ = cm([*base, "settled"], capsys)
    assert code == 0 and "No commit on DevMaster is accepted" in out
    code, _, err = cm([*base, "settle", DIRECT], capsys)
    assert code == 2 and "Give --by and --reason" in err
    code, out, _ = cm(
        [*base, "settle", DIRECT, "--by", "Jem", "--reason", "seen", "--dry-run"], capsys
    )
    assert code == 0 and "Dry run: nothing written" in out
    assert status(tmp_path, s, DIRECT) == "unauthorized"
    code, out, _ = cm([*base, "settle", DIRECT, "--by", "Jem", "--reason", "seen"], capsys)
    assert code == 0 and f"Commit {DIRECT} on DevMaster is accepted by Jem" in out
    code, out, _ = cm([*base[:2], "--json", "governance", "settled"], capsys)
    assert code == 0 and json.loads(out)[0]["Accepted by"] == "Jem"
    code, out, _ = cm([*base, "decisions"], capsys)
    path = tmp_path / "output" / "decisions" / "decisions.json"
    assert code == 0 and str(path) in out and "cm-decisions.json" in out
    assert len(json.loads(path.read_text())["accepted"]) == 1
    code, _, err = cm([*base, "settle", AUTHORIZED, "--by", "Jem", "--reason", "seen"], capsys)
    assert code == 2 and "needs no acceptance" in err
    code, _, err = cm([*base, "settle", DIRECT, "--withdraw", "--by", "Jem"], capsys)
    assert code == 2 and "--withdraw takes the commit alone" in err
    code, out, _ = cm([*base, "settle", DIRECT, "--withdraw"], capsys)
    assert code == 0 and f"The acceptance of commit {DIRECT} on DevMaster is withdrawn" in out
    assert status(tmp_path, s, DIRECT) == "unauthorized"


def test_the_approvals_list_has_the_accepted_commits(tmp_path: Path) -> None:
    from cmkit.governance import approvals

    s = loaded(tmp_path)
    settle.record(s, tmp_path, DIRECT, "Jem", "seen", "2026-10-11T00:00:00Z", False)
    assert approvals.rows(s, tmp_path, "commit accepted") == [
        {
            "Kind": "commit accepted",
            "Item": f"DevMaster {DIRECT}",
            "Approved by": "Jem",
            "Approved at": "2026-10-11T00:00:00Z",
        }
    ]


def test_the_gate_run_record_says_when_a_commit_beneath_stopped_the_build(tmp_path: Path) -> None:
    from cmkit import settings as settings_module
    from tests.unit.status_store import WORKSPACE

    (tmp_path / "settings.toml").write_text(WORKSPACE)
    reader = FakeReader()
    built = next(
        str(c["commitId"]) for c in reader.code_commits if c["commitId"].startswith(AUTHORIZED)
    )
    gate.run(settings_module.load(tmp_path), reader, tmp_path, built, load=True)
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT status FROM gate_run").fetchone()[0] == (
            f"authorized, {len(BENEATH)} flagged beneath"
        )


def test_settle_in_a_store_with_no_commits_is_a_plain_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.unit.status_store import WORKSPACE

    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    code, _, err = cm(
        [
            "--workspace",
            str(tmp_path),
            "governance",
            "settle",
            DIRECT,
            "--by",
            "K",
            "--reason",
            "x",
        ],
        capsys,
    )
    assert code == 2 and "run cm record load" in err


def test_settle_refuses_a_commit_stored_on_the_branch_under_another_repository(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    stray_commit(tmp_path, "9" * 40, "DevMaster")
    with pytest.raises(settle.Refused, match="is not on DevMaster"):
        settle.record(s, tmp_path, "9" * 8, "Jem", "seen", "T", False)


def test_a_decisions_file_of_another_workspace_or_network_is_refused_naming_both(
    tmp_path: Path,
) -> None:
    from cmkit import settings as settings_module

    s = loaded(tmp_path)
    body = json.loads(settle.export(s, tmp_path, "T2").read_text())
    (tmp_path / "cm-decisions.json").write_text(json.dumps({**body, "workspace": "Evaluation"}))
    with pytest.raises(settle.Refused, match="workspace Evaluation, network north") as caught:
        gate.run(settings_module.load(tmp_path), FakeReader(), tmp_path, AUTHORIZED, load=False)
    assert f"workspace {s.name}, network {s.network}" in str(caught.value)
    older = {k: v for k, v in body.items() if k != "workspace"}
    (tmp_path / "cm-decisions.json").write_text(json.dumps({**older, "program": "Evaluation"}))
    with pytest.raises(settle.Refused, match="names no workspace"):
        gate.run(settings_module.load(tmp_path), FakeReader(), tmp_path, AUTHORIZED, load=False)


def test_the_gate_names_the_decisions_file_it_read_and_records_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import settings as settings_module
    from cmkit.governance import control

    s = loaded(tmp_path)
    control.record(s, tmp_path, "2026-10-07", "Jem", "start", "T0", False)
    (tmp_path / "cm-decisions.json").write_text(settle.export(s, tmp_path, "T2").read_text())
    result = gate.run(
        settings_module.load(tmp_path), FakeReader(), tmp_path, AUTHORIZED, load=False
    )
    assert result.decisions == "cm-decisions.json, control day 2026-10-07 by Jem, 0 accepted"
    evidence = json.loads(result.evidence.read_text())
    assert evidence["decisions"] == {
        "file": "cm-decisions.json",
        "controlled_from": "2026-10-07",
        "by": "Jem",
        "accepted": 0,
    }
    code, out, _ = cm(
        ["--workspace", str(tmp_path), "pipeline", "gate", "--commit", AUTHORIZED, "--no-load"],
        capsys,
    )
    assert "Decisions: cm-decisions.json, control day 2026-10-07 by Jem, 0 accepted" in out


def test_a_gate_with_no_decisions_file_says_so_in_its_evidence(tmp_path: Path) -> None:
    from cmkit import settings as settings_module

    loaded(tmp_path)
    result = gate.run(
        settings_module.load(tmp_path), FakeReader(), tmp_path, AUTHORIZED, load=False
    )
    assert result.decisions == ""
    assert json.loads(result.evidence.read_text())["decisions"] is None
