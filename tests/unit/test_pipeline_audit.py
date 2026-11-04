from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.pipeline import audit
from cmkit.record import store
from cmkit.status import moment
from tests.unit.status_store import WORKSPACE, loaded

VOTES: dict[str, list[dict[str, object]]] = {
    "34": [{"displayName": "Riley", "vote": 10, "isRequired": True}],
    "36": [{"displayName": "Artist", "vote": 10, "isRequired": False}],
    "37": [{"displayName": "Riley", "vote": 10, "isRequired": False}],
    "43": [{"displayName": "Riley", "vote": 10, "isRequired": False}],
    "44": [{"displayName": "Riley", "vote": 10, "isRequired": False}],
}


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    return loaded(tmp_path, VOTES)


def by(rows: list[dict[str, object]]) -> dict[object, dict[str, object]]:
    return {r["Pull request"]: r for r in rows}


def test_the_findings_of_a_pull_request() -> None:
    assert audit.findings(True, [217], "reviewed") == ["policies bypassed"]
    assert audit.findings(False, [], "reviewed") == ["no change linked"]
    assert audit.findings(False, [217], "self-approved") == ["self-approved"]
    assert audit.findings(False, [217], "no approval") == ["no approval"]
    assert audit.findings(False, [217], "reviewed") == []


def test_the_findings_that_hold_together_are_all_listed_the_bypass_first() -> None:
    assert audit.findings(True, [], "no approval") == [
        "policies bypassed",
        "no change linked",
        "no approval",
    ]


def test_audit_gives_each_completed_pull_request_its_review_and_its_finding(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    report = audit.rows(ready, tmp_path)
    assert (
        list(report.rows[0])
        == audit.COLUMNS
        == [
            "Pull request",
            "Title",
            "Change",
            "Completed by",
            "Approvals",
            "Approvers",
            "Finding",
        ]
    )
    rows = by(report.rows)
    assert set(rows) == {34, 36, 37, 38, 43, 44}
    assert (rows[34]["Finding"], rows[34]["Approvals"]) == ("", 1)
    assert rows[36]["Finding"] == "self-approved"
    assert rows[37]["Finding"] == ""
    assert rows[38]["Finding"] == "no approval"
    assert rows[44]["Finding"] == "no change linked" and rows[44]["Change"] == ""
    assert rows[43]["Finding"] == "" and rows[43]["Approvals"] == 1
    assert audit.flagged(report.rows) and not audit.flagged([rows[34], rows[37]])
    assert report.as_of and report.load == "code"


def test_a_bypassed_pull_request_reads_bypassed(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with store.connect(tmp_path) as db:
        db.execute("UPDATE pull_request SET bypass_policy = 1 WHERE id = 34")
    assert by(audit.rows(ready, tmp_path).rows)[34]["Finding"] == "policies bypassed"


def test_the_audit_counts_no_file_and_reads_no_file_load(tmp_path: Path) -> None:
    s = loaded(tmp_path, VOTES)
    report = audit.rows(s, tmp_path)
    assert not {"Files", "Test files"} & set(report.rows[0]) and len(report.rows) == 6
    assert not hasattr(audit, "is_test") and not hasattr(s, "test_patterns")


def test_the_settings_file_has_no_pipeline_section(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + '[pipeline]\ntest_patterns = ["tests/*"]\n')
    with pytest.raises(settings_module.BadSettingsFile, match="has no section pipeline"):
        settings_module.load(tmp_path)


def test_the_audit_needs_the_code_load(tmp_path: Path) -> None:
    s = loaded(tmp_path, VOTES, code=False)
    with pytest.raises(moment.NoLoad, match="No code load has run; run cm record load code"):
        audit.rows(s, tmp_path)


TEAM = "[Example-Project]\\Team Leads"
PROJECT = "[Example-Project]\\Project Leads"


def audited(tmp_path: Path, *changes: str) -> dict[str, object]:
    """Return pull request 34's audit row, loaded with both roles, then the changes made."""
    s = loaded(tmp_path, VOTES)
    with store.connect(tmp_path) as db:
        db.execute(
            "UPDATE pull_request SET last_push_at = '2026-10-08T10:10:00Z', dod_checked = 2,"
            " dod_open = 0, dod_unit_test = 1 WHERE id = 34"
        )
        db.execute(
            "UPDATE pull_request_vote SET voted_at = '2026-10-08T10:30:00Z', voted_for = ?"
            " WHERE pull_request_id = 34 AND reviewer = 'Riley'",
            (TEAM,),
        )
        db.execute(
            "INSERT INTO pull_request_vote (pull_request_id, reviewer, vote, required, voted_at,"
            " voted_for) VALUES (34, 'Morgan', 10, 0, '2026-10-08T10:20:00Z', ?)",
            (PROJECT,),
        )
        for change in changes:
            db.execute(change)
        db.commit()
    return by(audit.rows(s, tmp_path).rows)[34]


def test_an_approval_counted_for_a_lead_group_names_the_role_matched_on_its_last_part(
    tmp_path: Path,
) -> None:
    row = audited(
        tmp_path,
        "UPDATE pull_request_vote SET voted_for = 'team leads' WHERE reviewer = 'Riley'",
    )
    assert row["Approvers"] == "Morgan (project lead); Riley (team lead)"
    assert (row["Approvals"], row["Finding"]) == (2, "")


def test_an_approval_counted_for_no_lead_group_is_named_with_no_role(tmp_path: Path) -> None:
    row = audited(
        tmp_path, "UPDATE pull_request_vote SET voted_for = 'Reviewers' WHERE reviewer = 'Morgan'"
    )
    assert row["Approvers"] == "Morgan; Riley (team lead)"


def test_a_merge_lacking_a_team_lead_approval_reads_team_lead_approval_missing(
    tmp_path: Path,
) -> None:
    row = audited(
        tmp_path, "UPDATE pull_request_vote SET voted_for = NULL WHERE reviewer = 'Riley'"
    )
    assert row["Finding"] == "team lead approval missing"


def test_the_authors_own_approval_counts_for_no_role(tmp_path: Path) -> None:
    row = audited(
        tmp_path,
        "UPDATE pull_request_vote SET voted_for = NULL WHERE reviewer = 'Riley'",
        "INSERT INTO pull_request_vote (pull_request_id, reviewer, vote, required, voted_at,"
        " voted_for) VALUES (34, 'Artist', 10, 0, '2026-10-08T10:25:00Z',"
        " '[Example-Project]\\Team Leads')",
    )
    assert row["Finding"] == "team lead approval missing"


def test_a_merge_lacking_a_project_lead_approval_reads_project_lead_approval_missing(
    tmp_path: Path,
) -> None:
    row = audited(tmp_path, "DELETE FROM pull_request_vote WHERE reviewer = 'Morgan'")
    assert row["Finding"] == "project lead approval missing"


def test_a_lead_approval_before_the_last_push_reads_approval_before_the_last_push(
    tmp_path: Path,
) -> None:
    row = audited(
        tmp_path,
        "UPDATE pull_request_vote SET voted_at = '2026-10-08T10:05:00Z' WHERE reviewer = 'Riley'",
    )
    assert row["Finding"] == "approval before the last push"


def test_an_approval_with_no_stated_time_raises_no_late_approval(tmp_path: Path) -> None:
    row = audited(tmp_path, "UPDATE pull_request_vote SET voted_at = NULL WHERE reviewer = 'Riley'")
    assert row["Finding"] == ""


def test_a_pull_request_whose_links_walk_to_two_changes_names_both(tmp_path: Path) -> None:
    row = audited(tmp_path, "INSERT INTO pull_request_work_item VALUES (34, 222)")
    assert row["Finding"] == "more than one change: 217, 222"


def test_open_definition_of_done_items_read_definition_of_done_items_open(
    tmp_path: Path,
) -> None:
    row = audited(tmp_path, "UPDATE pull_request SET dod_open = 1 WHERE id = 34")
    assert row["Finding"] == "definition of done items open"


def test_no_unit_test_evidence_reads_unit_test_evidence_missing_and_findings_join_in_order(
    tmp_path: Path,
) -> None:
    row = audited(tmp_path, "UPDATE pull_request SET dod_unit_test = 0 WHERE id = 34")
    assert row["Finding"] == "unit test evidence missing"
    again = tmp_path / "again"
    again.mkdir()
    row = audited(
        again,
        "UPDATE pull_request SET dod_open = 1, dod_unit_test = NULL WHERE id = 34",
        "UPDATE pull_request_vote SET voted_for = NULL WHERE reviewer = 'Riley'",
    )
    assert row["Finding"] == (
        "team lead approval missing; definition of done items open; unit test evidence missing"
    )


def test_a_pull_request_stored_before_these_fields_gets_none_of_the_new_findings(
    tmp_path: Path,
) -> None:
    row = audited(
        tmp_path,
        "UPDATE pull_request SET last_push_at = NULL, dod_checked = NULL, dod_open = NULL,"
        " dod_unit_test = NULL WHERE id = 34",
        "UPDATE pull_request_vote SET voted_at = NULL, voted_for = NULL",
    )
    assert row["Finding"] == ""


def test_a_completed_pull_request_that_brought_no_commit_reads_no_commit_brought(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with store.connect(tmp_path) as db:
        db.execute("UPDATE pull_request SET merge_commit = NULL WHERE id = 44")
        db.execute("DELETE FROM pull_request_commit WHERE pull_request_id = 44")
    rows = by(audit.rows(ready, tmp_path).rows)
    assert rows[44]["Finding"] == "no commit brought"


def test_the_audit_counts_the_pull_requests_into_the_branch_not_completed(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO pull_request (id, repository, status, target_branch) VALUES"
            " (90, 'Example-Project', 'active', 'DevMaster'),"
            " (91, 'Example-Project', 'abandoned', 'DevMaster'),"
            " (92, 'Example-Project', 'abandoned', 'DevMaster')"
        )
    report = audit.rows(ready, tmp_path)
    assert report.notes == ["Not completed: 1 active, 2 abandoned"]
