"""The report period: an acceptance of a period in which the gate reports and does not stop."""

import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.governance import acceptance, settle
from cmkit.governance.acceptance import Fields
from cmkit.pipeline import gate
from tests.fakes import FakeReader
from tests.unit.status_store import loaded

DIRECT = "6bc31dc5"
AUTHORIZED = "5efa8722"
FIELDS = Fields(
    classification="major",
    justification="The team is new to the rule",
    cause="The team has not linked pull requests before",
    action="Link each pull request before the period ends",
    owner="Dana Lead",
    due="2026-11-30",
)
TODAY = "2026-11-01"


def period(folder: Path, until: str, approve: bool = True) -> settings_module.Settings:
    s = settings_module.load(folder)
    proposal = acceptance.propose(s, folder, [], FIELDS, "Dana Lead", "T1", False, until, TODAY)
    if approve:
        acceptance.decide(s, folder, proposal.id, "approved", "Chief", "", "T2", False)
    return s


def judged(folder: Path, today: str, stop: bool = False) -> gate.Result:
    return gate.run(
        settings_module.load(folder), FakeReader(), folder, DIRECT, False, stop=stop, today=today
    )


def test_inside_an_approved_period_the_gate_reports_and_exits_0(tmp_path: Path) -> None:
    loaded(tmp_path)
    period(tmp_path, "2026-11-20")
    result = judged(tmp_path, "2026-11-20")
    assert result.exit == 0 and result.reported == "A-1 until 2026-11-20"
    evidence = json.loads(result.evidence.read_text())
    assert evidence["mode"] == "report" and evidence["report_period"] == {
        "acceptance": "A-1",
        "until": "2026-11-20",
    }
    assert evidence["exit"] == 0


def test_the_day_after_the_end_the_gate_stops_and_says_the_period_ended(tmp_path: Path) -> None:
    loaded(tmp_path)
    period(tmp_path, "2026-11-20")
    result = judged(tmp_path, "2026-11-21")
    assert result.exit == 1 and result.reported == ""
    assert result.ended == "A-1 ended 2026-11-20"
    assert json.loads(result.evidence.read_text())["mode"] == "stop"


def test_stop_stops_inside_the_period(tmp_path: Path) -> None:
    loaded(tmp_path)
    period(tmp_path, "2026-11-20")
    assert judged(tmp_path, "2026-11-10", stop=True).exit == 1


def test_a_period_not_approved_does_not_keep_the_gate_from_stopping(tmp_path: Path) -> None:
    loaded(tmp_path)
    period(tmp_path, "2026-11-20", approve=False)
    assert judged(tmp_path, "2026-11-10").exit == 1


def test_a_commit_that_passes_exits_0_in_the_stop_mode(tmp_path: Path) -> None:
    loaded(tmp_path)
    period(tmp_path, "2026-11-20")
    result = gate.run(
        settings_module.load(tmp_path),
        FakeReader(),
        tmp_path,
        AUTHORIZED,
        False,
        today="2026-11-10",
    )
    assert result.exit == 0 and result.reported == ""
    assert json.loads(result.evidence.read_text())["mode"] == "stop"


def test_an_end_day_past_the_limit_or_before_today_is_refused(tmp_path: Path) -> None:
    loaded(tmp_path)
    s = settings_module.load(tmp_path)
    with pytest.raises(settle.Refused, match="more than 90 days after 2026-11-01"):
        acceptance.propose(s, tmp_path, [], FIELDS, "Dana Lead", "T1", False, "2027-02-01", TODAY)
    with pytest.raises(settle.Refused, match="is before 2026-11-01"):
        acceptance.propose(s, tmp_path, [], FIELDS, "Dana Lead", "T1", False, "2026-10-31", TODAY)


def test_the_settings_line_sets_the_limit(tmp_path: Path) -> None:
    loaded(tmp_path)
    text = (tmp_path / "settings.toml").read_text()
    (tmp_path / "settings.toml").write_text(
        text.replace("[code]\n", "[code]\nreport_period_days = 14\n", 1)
    )
    s = settings_module.load(tmp_path)
    assert s.report_period_days == 14
    with pytest.raises(settle.Refused, match="more than 14 days"):
        acceptance.propose(s, tmp_path, [], FIELDS, "Dana Lead", "T1", False, "2026-11-16", TODAY)


def test_a_report_period_days_line_that_is_no_whole_number_from_1_is_refused(
    tmp_path: Path,
) -> None:
    loaded(tmp_path)
    text = (tmp_path / "settings.toml").read_text()
    (tmp_path / "settings.toml").write_text(
        text.replace("[code]\n", "[code]\nreport_period_days = 0\n", 1)
    )
    with pytest.raises(settings_module.BadSettingsFile, match="code.report_period_days"):
        settings_module.load(tmp_path)


def test_a_build_reads_the_period_from_the_decisions_file(tmp_path: Path) -> None:
    lead, build = tmp_path / "lead", tmp_path / "build"
    lead.mkdir()
    build.mkdir()
    loaded(lead)
    s = period(lead, "2026-11-20")
    body = json.loads(settle.export(s, lead, "T3").read_text())
    assert body["report_until"] == {"acceptance": "A-1", "until": "2026-11-20"}
    (build / "settings.toml").write_text((lead / "settings.toml").read_text())
    (build / "cm-decisions.json").write_text(json.dumps(body))
    loaded(build)
    assert judged(build, "2026-11-10").exit == 0


def test_a_report_until_that_names_no_approved_period_stops_the_build(tmp_path: Path) -> None:
    loaded(tmp_path)
    s = period(tmp_path, "2026-11-20")
    body = json.loads(settle.export(s, tmp_path, "T3").read_text())
    body["acceptances"][0]["disposition"] = "proposed"
    (tmp_path / "cm-decisions.json").write_text(json.dumps(body))
    with pytest.raises(settle.Refused, match="report period A-1, which is proposed"):
        judged(tmp_path, "2026-11-10")


def test_the_command_proposes_a_period_and_the_gate_takes_stop(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    loaded(tmp_path)
    base = ["--workspace", str(tmp_path), "governance", "settle", "--report"]
    fields = [
        "--by", "Dana Lead", "--reason", "new team", "--classification", "major", "--cause", "c",
        "--action", "a", "--owner", "Dana Lead", "--due", "2026-11-30",
    ]  # fmt: skip
    code = cli.main([*base, *fields])
    assert code == 2 and "Give --until" in capsys.readouterr().err
    code = cli.main([*base, "--until", "2999-01-01", *fields])
    assert code == 2 and "more than 90 days" in capsys.readouterr().err
    gate_args = ["--workspace", str(tmp_path), "pipeline", "gate", "--commit", DIRECT, "--no-load"]
    assert cli.main([*gate_args, "--stop"]) == 1
