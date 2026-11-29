"""Control from an audited release: the tag of a release audited before the kit as control."""

import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.governance import control, findings, settle
from cmkit.pipeline import gate
from cmkit.record import load_code
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import ER, loaded

LINE = listing.Line("Example-Project", "DevMaster")

ER_COMMIT = "3d27766f"


def reader_with_history() -> FakeReader:
    reader = FakeReader()
    ids = [str(c["commitId"]) for c in reader.code_commits]
    for at, commit in enumerate(ids):
        reader.code_history[commit] = ids[at:]
    return reader


def statuses(folder: Path, s: settings_module.Settings) -> dict[str, str]:
    return {str(r["Commit"]): str(r["Status"]) for r in listing.rows(s, folder)}


def test_the_commits_an_audited_release_reaches_read_before_control(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    whole = control.record_tag(
        s, tmp_path, ER, "Chief", "Audited in 2025", "AUD-12", "CMP 4.2", "T1", False
    )
    assert whole[:8] == ER_COMMIT
    load_code.load(s, reader_with_history(), tmp_path, dry_run=False)
    after = statuses(tmp_path, s)
    assert (after["252eb124"], after["0ad769a7"]) == ("before control", "before control")
    assert after["d4208c47"] == "unlinked"
    held = control.current_commit(tmp_path, LINE)
    assert held is not None
    assert (held["Kind"], held["Audit"], held["Plan"]) == ("audited release", "AUD-12", "CMP 4.2")


def test_a_converted_control_commit_keeps_the_kind_converted(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    control.record_commit(s, tmp_path, ER_COMMIT, "Chief", "Converted", "T1", False, "CMP 4.2")
    load_code.load(s, reader_with_history(), tmp_path, dry_run=False)
    assert statuses(tmp_path, s)["252eb124"] == "converted"
    held = control.current_commit(tmp_path, LINE)
    assert held is not None and (held["Kind"], held["Plan"]) == ("converted", "CMP 4.2")


def test_the_tag_form_needs_an_audit_reference_and_a_tag_the_store_has(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    made_before = "Give --audit, where the record of the release's audit made before the kit"
    with pytest.raises(findings.Refused, match=made_before):
        control.record_tag(s, tmp_path, ER, "Chief", "x", "", "", "T1", False)
    with pytest.raises(findings.Refused, match="No tag Release-9 in the store"):
        control.record_tag(s, tmp_path, "Release-9", "Chief", "x", "AUD", "", "T1", False)


def test_the_control_day_takes_a_plan_reference(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    control.record(s, tmp_path, "2026-10-07", "Chief", "Start", "T1", False, "CMP 4.2")
    found = control.current(tmp_path, LINE)
    assert found is not None and found["Plan"] == "CMP 4.2"


def test_the_decisions_file_carries_the_kind_audit_and_plan_and_a_build_takes_them(
    tmp_path: Path,
) -> None:
    lead, build = tmp_path / "lead", tmp_path / "build"
    lead.mkdir()
    build.mkdir()
    s = loaded(lead, tags=True)
    control.record_tag(s, lead, ER, "Chief", "Audited", "AUD-12", "CMP 4.2", "T1", False)
    body = json.loads(settle.export(s, lead, "T2").read_text())
    held = body["controlled_from_commit"]
    assert (held["kind"], held["audit"], held["plan"]) == ("audited release", "AUD-12", "CMP 4.2")
    (build / "settings.toml").write_text((lead / "settings.toml").read_text())
    (build / "cm-decisions.json").write_text(json.dumps(body))
    reader = reader_with_history()
    tip = next(str(c["commitId"]) for c in reader.code_commits if c["commitId"][:8] == ER_COMMIT)
    result = gate.run(settings_module.load(build), reader, build, tip, True)
    assert result.exit == 0 and result.flagged == []


def test_a_decisions_file_without_the_new_entries_reads_as_before(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    control.record_commit(s, tmp_path, ER_COMMIT, "Chief", "Converted", "T1", False)
    body = json.loads(settle.export(s, tmp_path, "T2").read_text())
    for key in ("kind", "audit", "plan"):
        body["controlled_from_commit"].pop(key)
    (tmp_path / "cm-decisions.json").write_text(json.dumps(body))
    settle.apply(settings_module.load(tmp_path), tmp_path)
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT kind FROM control_commit").fetchone()[0] in (None, "converted")
    assert control.current_commit(tmp_path, LINE)["Kind"] == "converted"  # type: ignore[index]


def test_the_command_records_the_tag_form(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    loaded(tmp_path, tags=True)
    base = ["--workspace", str(tmp_path), "governance", "control", "--tag", ER]
    assert cli.main([*base, "--by", "Chief", "--reason", "Audited"]) == 2
    assert "Give --audit" in capsys.readouterr().err
    code = cli.main([*base, "--by", "Chief", "--reason", "Audited", "--audit", "AUD-12"])
    assert code == 0
    assert (
        f"DevMaster is controlled from release {ER}, commit {ER_COMMIT}" in capsys.readouterr().out
    )
