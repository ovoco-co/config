from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.governance import approvals, findings
from cmkit.record import store
from cmkit.release import history
from tests.unit.status_store import ER, FR, loaded, set_moment, stray_commit

LINE = listing.Line("Example-Project", "DevMaster")

DIRECT = "6bc31dc5"
UNAPPROVED = "16861101"


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    s = loaded(tmp_path, tags=True)
    for loader in ("work-items", "code", "tags"):
        set_moment(tmp_path, loader, "2026-10-11T08:00:00Z")
    return s


def by(rows: list[dict[str, object]]) -> dict[object, dict[str, object]]:
    return {r["Commit"]: r for r in rows}


def test_the_disposition_of_a_finding() -> None:
    assert findings.disposition(True, "", "2026-10-20", "2026-10-11") == "open"
    assert findings.disposition(True, "", "", "2026-10-11") == "open"
    assert findings.disposition(True, "", "2026-10-11", "2026-10-11") == "open"
    assert findings.disposition(True, "", "2026-10-10", "2026-10-11") == "overdue"
    assert findings.disposition(True, "Jem", "2026-10-10", "2026-10-11") == "accepted"
    assert findings.disposition(False, "", "2026-10-10", "2026-10-11") == "resolved"
    assert findings.disposition(False, "Jem", "", "2026-10-11") == "resolved"


def test_findings_lists_each_flagged_commit_as_open_and_the_release_may_not_ship(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    report = findings.rows(ready, tmp_path, FR, None)
    assert (
        list(report.rows[0])
        == findings.COLUMNS
        == [
            "Commit",
            "Status",
            "Change",
            "Owner",
            "Due",
            "Disposition",
            "Accepted by",
            "Reason",
        ]
    )
    assert len(report.rows) == 5 and {r["Disposition"] for r in report.rows} == {"open"}
    assert (report.tag, report.since) == (FR, ER) and not report.may_ship
    assert by(report.rows)[DIRECT]["Status"] == "unauthorized"
    assert by(report.rows)[UNAPPROVED]["Change"] == 218
    clean = findings.rows(ready, tmp_path, ER, None)
    assert clean.rows == [] and clean.may_ship


def test_assign_records_an_owner_and_a_due_date_and_a_second_replaces_the_first(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    findings.assign(ready, tmp_path, FR, None, DIRECT, "Riley", "2026-10-20", "T1", dry_run=True)
    assert by(findings.rows(ready, tmp_path, FR, None).rows)[DIRECT]["Owner"] == ""
    findings.assign(ready, tmp_path, FR, None, DIRECT, "Riley", "2026-10-20", "T1", dry_run=False)
    row = by(findings.rows(ready, tmp_path, FR, None).rows)[DIRECT]
    assert (row["Owner"], row["Due"], row["Disposition"]) == ("Riley", "2026-10-20", "open")
    full = "6bc31dc5" + "0" * 4
    with pytest.raises(findings.Refused):
        findings.assign(ready, tmp_path, FR, None, full, "Rue", "2026-10-09", "T2", False)
    findings.assign(ready, tmp_path, FR, None, DIRECT, "Rue", "2026-10-09", "T2", dry_run=False)
    row = by(findings.rows(ready, tmp_path, FR, None).rows)[DIRECT]
    assert (row["Owner"], row["Due"], row["Disposition"]) == ("Rue", "2026-10-09", "overdue")


def test_assign_refuses_a_commit_the_audit_does_not_flag_a_bad_day_and_an_unknown_tag(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with pytest.raises(findings.Refused) as error:
        findings.assign(ready, tmp_path, FR, None, "5efa8722", "Riley", "2026-10-20", "T", False)
    assert str(error.value) == f"Commit 5efa8722 is not a finding of the audit of {FR}"
    with pytest.raises(findings.Refused) as bad:
        findings.assign(ready, tmp_path, FR, None, DIRECT, "Riley", "next week", "T", False)
    assert str(bad.value) == "date next week is not year-month-day"
    with pytest.raises(history.NoTag):
        findings.assign(ready, tmp_path, "v9", None, DIRECT, "Riley", "2026-10-20", "T", False)


def test_accept_records_who_accepted_and_why_and_keeps_the_owner(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    findings.assign(ready, tmp_path, FR, None, DIRECT, "Riley", "2026-10-09", "T1", dry_run=False)
    findings.accept(ready, tmp_path, FR, None, DIRECT, "Jem", "First commit", "T2", dry_run=True)
    assert by(findings.rows(ready, tmp_path, FR, None).rows)[DIRECT]["Disposition"] == "overdue"
    findings.accept(ready, tmp_path, FR, None, DIRECT, "Jem", "First commit", "T2", dry_run=False)
    row = by(findings.rows(ready, tmp_path, FR, None).rows)[DIRECT]
    assert (row["Disposition"], row["Accepted by"], row["Reason"]) == (
        "accepted",
        "Jem",
        "First commit",
    )
    assert (row["Owner"], row["Due"]) == ("Riley", "2026-10-09")
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT accepted_at FROM finding").fetchone() == ("T2",)
    findings.withdraw(ready, tmp_path, FR, None, DIRECT, "T3", dry_run=False)
    row = by(findings.rows(ready, tmp_path, FR, None).rows)[DIRECT]
    assert (row["Disposition"], row["Accepted by"], row["Owner"]) == ("overdue", "", "Riley")


def test_a_release_may_ship_when_each_finding_is_accepted(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    report = findings.rows(ready, tmp_path, FR, None)
    for row in report.rows:
        findings.accept(ready, tmp_path, FR, None, str(row["Commit"]), "Jem", "Seen", "T", False)
    done = findings.rows(ready, tmp_path, FR, None)
    assert {r["Disposition"] for r in done.rows} == {"accepted"} and done.may_ship


def test_a_recorded_finding_the_audit_no_longer_flags_reads_resolved(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    findings.assign(ready, tmp_path, FR, None, UNAPPROVED, "Riley", "2026-10-01", "T", False)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO work_item_state VALUES (218, 99, 'Approved', 'Jem', '2026-10-10T00:00Z')"
        )
        db.execute("UPDATE work_item SET state = 'Approved' WHERE id = 218")
    report = findings.rows(ready, tmp_path, FR, None)
    row = by(report.rows)[UNAPPROVED]
    assert (row["Disposition"], row["Status"], row["Owner"]) == ("resolved", "authorized", "Riley")
    assert len([r for r in report.rows if r["Disposition"] == "open"]) == 3


def test_a_finding_belongs_to_its_release_and_since_is_honored(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    findings.accept(ready, tmp_path, FR, None, DIRECT, "Jem", "Seen", "T", False)
    whole = findings.rows(ready, tmp_path, FR, "scratch")
    assert whole.since == "scratch" and by(whole.rows)[DIRECT]["Disposition"] == "accepted"
    assert len(whole.rows) == 5


def test_approvals_lists_what_the_store_has_newest_first(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    findings.accept(ready, tmp_path, FR, None, DIRECT, "Jem", "Seen", "2026-10-11T09:00:00Z", False)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO transfer VALUES ('north-1','north','up','Riley','Rue',"
            "'Disc','U','2026-10-01T00:00:00Z','Fen','2026-10-02T00:00:00Z',NULL,'approved',NULL,'m',NULL"
            ")"
        )
        db.execute(
            "INSERT INTO transfer VALUES ('north-2','north','up','Riley','Rue',"
            "'Disc','U','2026-10-01T00:00:00Z',NULL,NULL,NULL,'requested',NULL,'m',NULL)"
        )
        db.execute(
            "INSERT INTO document_revision VALUES ('srs-1','SRS-1','Requirements','B',"
            "'2026-10-03','Corvin','f','h','t')"
        )
    rows = approvals.rows(ready, tmp_path, None)
    assert list(rows[0]) == approvals.COLUMNS == ["Kind", "Item", "Approved by", "Approved at"]
    kinds = [r["Kind"] for r in rows]
    assert set(kinds) == {"change", "transfer", "document revision", "finding accepted"}
    times = [str(r["Approved at"]) for r in rows]
    assert times == sorted(times, reverse=True)
    assert {"Kind": "transfer", "Item": "north-1", "Approved by": "Fen",
            "Approved at": "2026-10-02T00:00:00Z"} in rows  # fmt: skip
    assert {"Kind": "document revision", "Item": "SRS-1 B", "Approved by": "Corvin",
            "Approved at": "2026-10-03"} in rows  # fmt: skip
    assert [r["Item"] for r in rows if r["Kind"] == "finding accepted"] == [f"{FR} {DIRECT}"]
    changes = [r for r in rows if r["Kind"] == "change"]
    assert sorted(r["Item"] for r in changes) == [
        "216 Approval rule check",
        "217 Show the route summary on the planning screen",
        "222 Planning screen flickers on refresh",
        "223 Wrong board check",
    ]
    approvers = {r["Item"][:3]: r["Approved by"] for r in changes}
    assert approvers["217"] == "Artist" and approvers["216"] == "Artist"
    assert [r["Kind"] for r in approvals.rows(ready, tmp_path, "transfer")] == ["transfer"]


def test_approvals_names_a_service_change_apart_when_the_settings_file_names_the_type(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    text = (tmp_path / "settings.toml").read_text()
    (tmp_path / "settings.toml").write_text(
        text + '[service]\nrequest_type = "User Story"\nchange_type = "Bug"\nservice_field = "X"\n'
    )
    s = settings_module.load(tmp_path)
    rows = approvals.rows(s, tmp_path, None)
    assert [r["Item"] for r in rows if r["Kind"] == "service change"] == [
        "222 Planning screen flickers on refresh"
    ]
    assert "222 Planning screen flickers on refresh" not in [
        r["Item"] for r in rows if r["Kind"] == "change"
    ]


def test_control_records_the_day_and_a_second_record_replaces_the_first(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    from cmkit.governance import control

    assert control.current(tmp_path, LINE) is None
    control.record(ready, tmp_path, "2026-10-07", "Jem", "Policy turned on", "T1", dry_run=True)
    assert control.current(tmp_path, LINE) is None
    control.record(ready, tmp_path, "2026-10-07", "Jem", "Policy turned on", "T1", dry_run=False)
    assert control.current(tmp_path, LINE) == {
        "Branch": "DevMaster",
        "Controlled from": "2026-10-07",
        "Decided by": "Jem",
        "Reason": "Policy turned on",
        "Recorded at": "T1",
        "Plan": "not stated",
    }
    control.record(ready, tmp_path, "2026-10-08", "Fen", "Corrected", "T2", dry_run=False)
    found = control.current(tmp_path, LINE)
    assert found is not None and (found["Controlled from"], found["Decided by"]) == (
        "2026-10-08",
        "Fen",
    )
    with pytest.raises(findings.Refused, match="date 7 Oct is not year-month-day"):
        control.record(ready, tmp_path, "7 Oct", "Jem", "x", "T", False)


def test_a_commit_authored_before_the_control_day_reads_before_control_and_passes(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    from cmkit.change import listing
    from cmkit.governance import control
    from cmkit.release import audit

    before = {r["Commit"]: r["Status"] for r in listing.rows(ready, tmp_path)}
    assert before["0ad769a7"] == "unauthorized"
    control.record(ready, tmp_path, "2026-10-07", "Jem", "Policy turned on", "T1", dry_run=False)
    rows = listing.rows(ready, tmp_path)
    after = {r["Commit"]: r["Status"] for r in rows}
    assert after["0ad769a7"] == "before control" and after["2e3a528b"] == "before control"
    assert after["6bc31dc5"] == "unauthorized" and after["5efa8722"] == "authorized"
    assert sum(1 for s in after.values() if s == "before control") == 5
    assert not listing.flagged([r for r in rows if r["Status"] == "before control"])
    audited = audit.rows(ready, tmp_path, "scratch", None)
    assert [r["Status"] for r in audited.rows] == ["before control"] and audited.exit == 0
    assert findings.rows(ready, tmp_path, "scratch", None).may_ship


def test_a_commit_on_the_control_day_is_judged_by_the_rule(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    from cmkit.change import listing
    from cmkit.governance import control

    control.record(ready, tmp_path, "2026-10-06", "Jem", "x", "T1", dry_run=False)
    after = {r["Commit"]: r["Status"] for r in listing.rows(ready, tmp_path)}
    assert after["0ad769a7"] == "unauthorized" and "before control" not in after.values()


def test_a_fixed_finding_with_its_acceptance_withdrawn_and_no_owner_is_off_the_list(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    findings.accept(ready, tmp_path, FR, None, UNAPPROVED, "Jem", "ok", "T1", dry_run=False)
    findings.withdraw(ready, tmp_path, FR, None, UNAPPROVED, "T2", dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO work_item_state VALUES (218, 99, 'Approved', 'Jem', '2026-10-10T00:00Z')"
        )
        db.execute("UPDATE work_item SET state = 'Approved' WHERE id = 218")
    assert UNAPPROVED not in by(findings.rows(ready, tmp_path, FR, None).rows)


def test_the_store_keeps_a_control_commit_and_the_converted_commits_of_a_branch() -> None:
    from cmkit.record import types

    found = {t.name: t for t in types.RECORD_TYPES}
    commit, converted = found["control_commit"], found["converted_commit"]
    assert (commit.key, [f.name for f in commit.fields], commit.module) == (
        ("repository", "branch", "recorded_at"),
        [
            "repository",
            "branch",
            "commit_id",
            "decided_by",
            "reason",
            "recorded_at",
            "kind",
            "tag",
            "audit",
            "plan",
            "withdrawn_by",
            "withdrawn_at",
            "withdrawn_reason",
        ],
        "Governance",
    )
    assert (converted.key, [f.name for f in converted.fields], converted.module) == (
        ("repository", "branch", "commit_id"),
        ["repository", "branch", "commit_id"],
        "Record",
    )


def test_a_control_commit_is_one_the_branch_lists_named_whole_or_by_a_prefix_of_seven(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    from cmkit.governance import control

    whole = "d4208c471c65e9f9650dfc8754956c3e2f71a606"
    control.record_commit(ready, tmp_path, "d4208c4", "Jem", "The port", "T1", dry_run=True)
    assert control.current_commit(tmp_path, LINE) is None
    found = control.record_commit(ready, tmp_path, "d4208c4", "Jem", "The port", "T1", False)
    assert (
        found,
        control.current_commit(tmp_path, LINE),
    ) == (
        whole,
        {
            "Branch": "DevMaster",
            "Commit": whole,
            "Decided by": "Jem",
            "Reason": "The port",
            "Recorded at": "T1",
            "Kind": "converted",
            "Tag": "",
            "Audit": "",
            "Plan": "not stated",
        },
    )
    for given, message in (
        ("d4208c", "d4208c is shorter than seven characters"),
        ("ffffffff", "ffffffff is no commit the store lists on DevMaster"),
    ):
        with pytest.raises(findings.Refused, match=f"^{message}"):
            control.record_commit(ready, tmp_path, given, "Jem", "x", "T", False)
    kept = control.current_commit(tmp_path, LINE)
    assert kept is not None and kept["Commit"] == whole
    with store.connect(tmp_path) as db:
        db.execute(
            'INSERT INTO "commit" (id, repository, branch) VALUES (?, ?, ?)',
            ("d4208c4" + "f" * 33, "Example-Project", "DevMaster"),
        )
    with pytest.raises(findings.Refused, match="^d4208c4 names more than one commit on DevMaster"):
        control.record_commit(ready, tmp_path, "d4208c4", "Jem", "x", "T", False)


def test_the_branch_list_and_the_release_audit_read_the_converted_commits_converted(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    from cmkit.change import listing
    from cmkit.governance import control
    from cmkit.release import audit

    whole = "0ad769a79eb5c9c96491807973b19d8e28e11e86"
    control.record_commit(ready, tmp_path, whole, "Jem", "The port", "T1", dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO converted_commit (repository, branch, commit_id) VALUES"
            " ('Example-Project', 'DevMaster', ?)",
            (whole,),
        )
    statuses = {r["Commit"]: r["Status"] for r in listing.rows(ready, tmp_path)}
    assert (statuses["0ad769a7"], statuses["6bc31dc5"]) == ("converted", "unauthorized")
    audited = audit.rows(ready, tmp_path, "scratch", None)
    assert [r["Status"] for r in audited.rows] == ["converted"]


def test_the_decisions_file_carries_the_control_commit_and_a_build_takes_it(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    import json

    from cmkit.governance import control, settle

    whole = "0ad769a79eb5c9c96491807973b19d8e28e11e86"
    written = settle.export(ready, tmp_path, "T0")
    assert json.loads(written.read_text())["controlled_from_commit"] is None
    control.record_commit(ready, tmp_path, whole, "Jem", "The port", "T1", dry_run=False)
    body = json.loads(settle.export(ready, tmp_path, "T2").read_text())
    assert body["controlled_from_commit"] == {
        "commit": whole,
        "by": "Jem",
        "reason": "The port",
        "at": "T1",
        "kind": "converted",
        "tag": None,
        "audit": None,
        "plan": None,
    }
    with store.connect(tmp_path) as db:
        db.execute("DELETE FROM control_commit")
    (tmp_path / settle.IN_A_BUILD).write_text(json.dumps(body))
    assert settle.apply(ready, tmp_path)
    taken = control.current_commit(tmp_path, LINE)
    assert taken is not None and taken["Commit"] == whole
    (tmp_path / settle.IN_A_BUILD).write_text(json.dumps({**body, "controlled_from_commit": whole}))
    with pytest.raises(settle.Refused, match="is not a decisions file for DevMaster"):
        settle.apply(ready, tmp_path)


def test_a_control_commit_stored_on_the_branch_under_another_repository_is_refused(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    from cmkit.governance import control

    stray_commit(tmp_path, "9" * 40, "DevMaster")
    with pytest.raises(findings.Refused, match="is no commit the store lists on DevMaster"):
        control.record_commit(ready, tmp_path, "9" * 8, "Jem", "x", "T", False)


# Design findings

REGION_ID = "Planner/audit/added/column/Orders.Region"


def designed(tmp_path: Path) -> None:
    from cmkit.release import design

    design.keep_findings(
        tmp_path,
        FR,
        "Planner",
        "audit",
        [
            design.Finding(REGION_ID, "not requested", ""),
            design.Finding("Planner/audit/not-shown/add/table/Log", "not shown", "217"),
        ],
        "T0",
    )


def test_findings_list_each_design_finding_as_open_with_its_detail_and_change(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    designed(tmp_path)
    report = findings.rows(ready, tmp_path, FR, None)
    rows = by(report.rows)
    assert (rows[REGION_ID]["Status"], rows[REGION_ID]["Change"]) == ("not requested, found T0", "")
    shown = rows["Planner/audit/not-shown/add/table/Log"]
    assert (shown["Status"], shown["Change"], shown["Disposition"]) == (
        "not shown, found T0",
        "217",
        "open",
    )
    assert not report.may_ship


def test_a_design_finding_is_accepted_and_assigned_by_its_id(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    designed(tmp_path)
    assert (
        findings.assign(ready, tmp_path, FR, None, REGION_ID, "Riley", "2026-10-09", "T1", False)
        == REGION_ID
    )
    assert by(findings.rows(ready, tmp_path, FR, None).rows)[REGION_ID]["Disposition"] == "overdue"
    findings.accept(ready, tmp_path, FR, None, REGION_ID, "Jem", "Added by hand", "T2", False)
    row = by(findings.rows(ready, tmp_path, FR, None).rows)[REGION_ID]
    assert (row["Disposition"], row["Accepted by"], row["Owner"]) == ("accepted", "Jem", "Riley")


def test_a_release_may_ship_once_each_design_finding_and_commit_finding_is_accepted(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    designed(tmp_path)
    for row in findings.rows(ready, tmp_path, FR, None).rows:
        findings.accept(ready, tmp_path, FR, None, str(row["Commit"]), "Jem", "Seen", "T", False)
    assert findings.rows(ready, tmp_path, FR, None).may_ship


def test_a_design_finding_the_latest_run_no_longer_finds_reads_resolved(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    from cmkit.release import design

    designed(tmp_path)
    findings.assign(ready, tmp_path, FR, None, REGION_ID, "Riley", "2026-12-01", "T1", False)
    design.keep_findings(tmp_path, FR, "Planner", "audit", [], "T2")
    assert by(findings.rows(ready, tmp_path, FR, None).rows)[REGION_ID]["Disposition"] == (
        "resolved"
    )


def test_an_id_that_is_no_design_finding_of_the_tag_is_refused(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    designed(tmp_path)
    with pytest.raises(
        findings.Refused, match=f"^{REGION_ID} is not a finding of the audit of {ER}$"
    ):
        findings.accept(ready, tmp_path, ER, None, REGION_ID, "Jem", "x", "T", False)


def test_approvals_list_an_accepted_design_finding_by_its_whole_id(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    designed(tmp_path)
    findings.accept(ready, tmp_path, FR, None, REGION_ID, "Jem", "Seen", "2026-10-11T09:00Z", False)
    listed = approvals.rows(ready, tmp_path, "finding accepted")
    assert [r["Item"] for r in listed] == [f"{FR} {REGION_ID}"]
