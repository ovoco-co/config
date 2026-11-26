from pathlib import Path

import pytest

from cmkit.api import moment
from cmkit.change import review
from cmkit.status import reviews
from tests.unit.status_store import copy_pull_request, loaded

VOTES: dict[str, list[dict[str, object]]] = {
    "34": [
        {"displayName": "Riley", "vote": 10, "isRequired": True},
        {"displayName": "Rue", "vote": -5, "isRequired": False},
    ],
    "36": [{"displayName": "cm-lead", "vote": 10, "isRequired": False}],
    "37": [{"displayName": "Riley", "vote": 5, "isRequired": False}],
    "38": [{"displayName": "Riley", "vote": 0, "isRequired": False}],
}


def by_pr(rows: list[dict[str, object]]) -> dict[object, dict[str, object]]:
    return {r["Pull request"]: r for r in rows}


def test_one_row_per_completed_pull_request_newest_first_with_the_columns(tmp_path: Path) -> None:
    s = loaded(tmp_path, VOTES)
    report = reviews.rows(s, tmp_path)
    assert list(report.rows[0]) == reviews.COLUMNS
    assert reviews.COLUMNS == [
        "Pull request",
        "Title",
        "Change",
        "Opened by",
        "Completed by",
        "Completed at",
        "Approvals",
        "Rejections",
        "Override",
        "Review",
    ]
    assert sorted(r["Pull request"] for r in report.rows) == [34, 36, 37, 38, 43, 44]
    times = [r["Completed at"] for r in report.rows]
    assert times == sorted(times, reverse=True)


def test_an_approval_from_another_person_reads_reviewed_and_counts_votes(tmp_path: Path) -> None:
    rows = by_pr(reviews.rows(loaded(tmp_path, VOTES), tmp_path).rows)
    assert rows[34]["Review"] == "reviewed"
    assert rows[34]["Approvals"] == 1 and rows[34]["Rejections"] == 1
    assert rows[37]["Review"] == "reviewed"
    assert rows[34]["Change"] == 217 and rows[34]["Opened by"] == "cm-lead"


def test_an_approval_by_the_one_who_raised_it_reads_self_approved(tmp_path: Path) -> None:
    rows = by_pr(reviews.rows(loaded(tmp_path, VOTES), tmp_path).rows)
    assert rows[36]["Review"] == "self-approved" and rows[36]["Approvals"] == 0


def test_no_vote_and_a_zero_vote_read_no_approval(tmp_path: Path) -> None:
    rows = by_pr(reviews.rows(loaded(tmp_path, VOTES), tmp_path).rows)
    assert rows[38]["Review"] == "no approval"
    assert rows[43]["Review"] == "no approval"
    assert rows[44]["Change"] == ""


def test_flagged_when_a_row_is_other_than_reviewed(tmp_path: Path) -> None:
    report = reviews.rows(loaded(tmp_path, VOTES), tmp_path)
    assert reviews.flagged(report.rows)
    assert not reviews.flagged([r for r in report.rows if r["Review"] == "reviewed"])


def test_an_active_pull_request_has_no_row(tmp_path: Path) -> None:
    from cmkit.store import store

    s = loaded(tmp_path, VOTES)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE pull_request SET status = 'active' WHERE id = 44")
    assert 44 not in by_pr(reviews.rows(s, tmp_path).rows)


def test_no_code_load_raises_naming_the_load(tmp_path: Path) -> None:
    s = loaded(tmp_path, code=False)
    with pytest.raises(moment.NoLoad, match="No code load has run"):
        reviews.rows(s, tmp_path)


def test_result_counts_a_five_and_a_ten_from_another_person_as_approvals() -> None:
    assert review.result("Edo", [("Ivo", 5), ("Cy", 10)]) == (2, 0, "reviewed")
    assert review.result("Edo", [("Ivo", 4)]) == (0, 0, "no approval")


def test_result_reads_self_approved_for_a_five_from_the_one_who_raised_it() -> None:
    assert review.result("Edo", [("Edo", 5)]) == (0, 0, "self-approved")
    assert review.result("Edo", [("Edo", 0), ("Ivo", 0)]) == (0, 0, "no approval")
    assert review.result("Edo", [("Edo", 10), ("Ivo", 10)]) == (1, 0, "reviewed")


def test_result_counts_only_a_negative_vote_as_a_rejection() -> None:
    assert review.result("Edo", [("Ivo", 0), ("Cy", -5), ("Di", -10)]) == (0, 2, "no approval")
    assert review.result("Edo", [("Ivo", 10), ("Cy", -10)]) == (1, 1, "reviewed")


def test_a_pull_request_into_another_branch_has_no_row(tmp_path: Path) -> None:
    from cmkit.store import store

    s = loaded(tmp_path, VOTES)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE pull_request SET target_branch = 'other' WHERE id = 43")
    assert 43 not in by_pr(reviews.rows(s, tmp_path).rows)


def test_an_override_reads_yes_and_who_completed_it_is_named(tmp_path: Path) -> None:
    from cmkit.store import store

    s = loaded(tmp_path, VOTES)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE pull_request SET bypass_policy = 1, closed_by = 'Fen' WHERE id = 37")
    rows = by_pr(reviews.rows(s, tmp_path).rows)
    assert rows[37]["Override"] == "yes" and rows[37]["Completed by"] == "Fen"
    assert rows[34]["Override"] == "" and rows[34]["Title"] == "Route summary"
    assert rows[34]["Completed at"]


def test_the_report_names_the_moment_of_the_code_load(tmp_path: Path) -> None:
    from tests.unit.status_store import set_moment

    s = loaded(tmp_path, VOTES)
    set_moment(tmp_path, "code", "2026-10-02T08:00:00Z")
    report = reviews.rows(s, tmp_path)
    assert (report.as_of, report.load) == ("2026-10-02T08:00:00Z", "code")


def test_the_pull_requests_reviewed_are_the_code_sections_repositorys_alone(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, VOTES)
    before = set(by_pr(reviews.rows(s, tmp_path).rows))
    copy_pull_request(tmp_path, 34, 9999, repository="Gone")
    assert set(by_pr(reviews.rows(s, tmp_path).rows)) == before
