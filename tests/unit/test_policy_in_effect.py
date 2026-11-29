"""The branch's policy in effect: the control, the period, the close, and the acceptances."""

import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.governance import acceptance, close, control, policy, settle
from cmkit.governance.acceptance import Fields
from cmkit.pipeline import gate
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import ER, loaded

LINE = listing.Line("Example-Project", "DevMaster")

FIELDS = Fields("minor", "seen", "not linked", "link them", "Dana Lead", "2026-11-30")
DIRECT = "6bc31dc5"


def test_with_no_decision_each_line_reads_none(tmp_path: Path) -> None:
    loaded(tmp_path)
    assert policy.lines(tmp_path, LINE, "2026-11-01") == [
        ("Control", "none"),
        ("Report period", "none"),
        ("Closed release", "none"),
        ("Acceptances", "none"),
    ]


def test_each_line_names_the_decision_in_effect(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    control.record(s, tmp_path, "2026-10-07", "Chief", "Start", "T0", False, "CMP 4.2")
    acceptance.propose(s, tmp_path, [DIRECT], FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief", "", "T2", False)
    acceptance.propose(
        s, tmp_path, [], FIELDS, "Dana Lead", "T3", False, "2026-11-20", "2026-11-01"
    )
    acceptance.decide(s, tmp_path, "A-2", "approved", "Chief", "", "T4", False)
    close.close(s, tmp_path, ER, "Chief", "Audited", "", "T5", False)
    assert policy.lines(tmp_path, LINE, "2026-11-01") == [
        ("Control", "from 2026-10-07, decided by Chief; plan CMP 4.2"),
        ("Report period", "A-2 until 2026-11-20"),
        ("Closed release", f"{ER} at commit 3d27766f"),
        ("Acceptances", "A-1"),
    ]
    assert policy.lines(tmp_path, LINE, "2026-11-21")[1] == (
        "Report period",
        "A-2 ended 2026-11-20",
    )


def test_the_acceptances_line_counts_the_commits_cm_kit_0_1_0_accepted(tmp_path: Path) -> None:
    loaded(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO commit_acceptance (repository, branch, commit_id, accepted_by, reason,"
            " accepted_at) VALUES ('Example-Project', 'DevMaster', ?, 'Jem', 'seen', 'T0')",
            (DIRECT,),
        )
    assert policy.lines(tmp_path, LINE, "2026-11-01")[3] == (
        "Acceptances",
        "1 commits cm-kit 0.1.0 accepted",
    )


def test_an_audited_release_control_names_its_tag_audit_and_plan(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    control.record_tag(s, tmp_path, ER, "Chief", "Audited", "AUD-12", "", "T1", False)
    assert policy.lines(tmp_path, LINE, "2026-11-01")[0] == (
        "Control",
        f"from release {ER}, commit 3d27766f, audit AUD-12, decided by Chief; plan not stated",
    )


def test_the_control_command_with_no_day_prints_the_policy(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    loaded(tmp_path)
    assert cli.main(["--workspace", str(tmp_path), "governance", "control"]) == 0
    out = capsys.readouterr().out
    assert out.splitlines() == [
        "Policy in effect on DevMaster",
        "Control: none",
        "Report period: none",
        "Closed release: none",
        "Acceptances: none",
    ]
    cli.main(["--workspace", str(tmp_path), "--json", "governance", "control"])
    assert json.loads(capsys.readouterr().out)["Control"] == "none"


def test_the_gate_prints_the_policy_under_decisions(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    control.record(s, tmp_path, "2026-10-07", "Jem", "start", "T0", False)
    (tmp_path / "cm-decisions.json").write_text(settle.export(s, tmp_path, "T2").read_text())
    result = gate.run(settings_module.load(tmp_path), FakeReader(), tmp_path, "5efa8722", False)
    assert result.decisions.splitlines() == [
        "cm-decisions.json",
        "  Control: from 2026-10-07, decided by Jem; plan not stated",
        "  Report period: none",
        "  Closed release: none",
        "  Acceptances: none",
    ]
