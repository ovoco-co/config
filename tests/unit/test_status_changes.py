import json
from pathlib import Path

import pytest

from cmkit.record import store
from cmkit.status import changes
from tests.unit.status_store import loaded, set_moment


def by_change(rows: list[dict[str, object]]) -> dict[object, dict[str, object]]:
    return {r["Change"]: r for r in rows}


def test_one_row_per_feature_and_parentless_bug_with_the_columns_in_id_order(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    report = changes.rows(s, tmp_path)
    assert [r["Change"] for r in report.rows] == [216, 217, 218, 219, 222, 223]
    assert list(report.rows[0]) == changes.COLUMNS
    assert changes.COLUMNS == [
        "Change",
        "Type",
        "Title",
        "Change request",
        "State",
        "Since",
        "Days",
        "Approved by",
        "Approved at",
        "Pull requests",
        "Commits",
    ]


def test_work_under_a_feature_has_no_row_and_its_pull_request_counts_for_the_feature(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    rows = by_change(changes.rows(s, tmp_path).rows)
    assert 220 not in rows and 221 not in rows
    assert rows[217]["Pull requests"] == 2
    assert rows[217]["Commits"] == 4
    assert rows[219]["Pull requests"] == 0 and rows[219]["Commits"] == 0


def test_an_approved_change_has_its_approver_and_an_unapproved_one_has_blanks(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    rows = by_change(changes.rows(s, tmp_path).rows)
    assert rows[217]["State"] == "Approved"
    assert rows[217]["Approved by"] == "Artist"
    assert rows[217]["Approved at"] == rows[217]["Since"] != ""
    assert rows[218]["Approved by"] == "" and rows[218]["Approved at"] == ""


def test_days_run_from_the_latest_state_change_to_the_moment_of_the_load(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    set_moment(tmp_path, "work-items", "2026-10-16T22:58:27Z")
    report = changes.rows(s, tmp_path)
    assert report.as_of == "2026-10-16T22:58:27Z"
    assert by_change(report.rows)[217]["Days"] == 10


def test_a_feature_made_from_a_change_request_has_its_number(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO change_request (number, title, type, reference, source_key, feature_id,"
            " converted, fields) VALUES ('TST-0001', 't', 'CR', 'R', 'K', 219, 'c', '')"
        )
    rows = by_change(changes.rows(s, tmp_path).rows)
    assert rows[219]["Change request"] == "TST-0001"
    assert rows[217]["Change request"] == ""


def test_type_and_state_limit_the_rows(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    assert [r["Change"] for r in changes.rows(s, tmp_path, kind="Bug").rows] == [222]
    assert [r["Change"] for r in changes.rows(s, tmp_path, state="New").rows] == [218, 219]
    assert changes.rows(s, tmp_path, kind="Bug", state="New").rows == []


def test_the_store_with_no_commits_gives_zero_counts(tmp_path: Path) -> None:
    s = loaded(tmp_path, code=False)
    assert {r["Commits"] for r in changes.rows(s, tmp_path).rows} == {0}


def test_approved_lists_the_approved_changes_oldest_approval_first(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    report = changes.approved(s, tmp_path)
    assert list(report.rows[0]) == changes.APPROVED_COLUMNS
    assert changes.APPROVED_COLUMNS == [
        "Change",
        "Type",
        "Title",
        "Change request",
        "Approved by",
        "Approved at",
        "Days",
    ]
    assert sorted(r["Change"] for r in report.rows) == [216, 217, 222, 223]
    times = [r["Approved at"] for r in report.rows]
    assert times == sorted(times)


def test_approved_follows_the_state_the_settings_file_names(tmp_path: Path) -> None:
    loaded(tmp_path)
    text = (tmp_path / "settings.toml").read_text()
    (tmp_path / "settings.toml").write_text(
        text.replace("[code]", 'approved_state = "New"\n[code]')
    )
    from cmkit import settings as settings_module

    s = settings_module.load(tmp_path)
    assert sorted(r["Change"] for r in changes.approved(s, tmp_path).rows) == [218, 219]


def test_approved_orders_by_the_time_of_approval_and_not_by_id(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "UPDATE work_item_state SET changed_at = '2026-01-01T00:00:00Z'"
            " WHERE work_item_id = 223 AND state = 'Approved'"
        )
    report = changes.approved(s, tmp_path)
    assert [r["Change"] for r in report.rows][0] == 223
    assert report.load == "work-items" and report.as_of == changes.rows(s, tmp_path).as_of


def test_a_commit_and_a_pull_request_linked_to_two_changes_count_for_each(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    before = by_change(changes.rows(s, tmp_path).rows)
    with store.connect(tmp_path) as db:
        db.execute("INSERT INTO pull_request_work_item VALUES (38, 219)")
    after = by_change(changes.rows(s, tmp_path).rows)
    assert after[219]["Pull requests"] == 1
    assert after[219]["Commits"] == before[223]["Commits"] == 2
    assert after[223] == before[223]


def test_a_commit_on_another_branch_is_not_counted(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE \"commit\" SET branch = 'other'")
    assert {r["Commits"] for r in changes.rows(s, tmp_path).rows} == {0}


def test_a_change_with_no_state_row_has_its_title_and_blanks(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute("DELETE FROM work_item_state WHERE work_item_id = 219")
    row = by_change(changes.rows(s, tmp_path).rows)[219]
    assert row["Title"] == "Add a column for the planning window"
    assert (row["Since"], row["Days"], row["Approved by"], row["Approved at"]) == ("", "", "", "")


def test_the_commits_counted_are_the_code_sections_repositorys_alone(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    before = by_change(changes.rows(s, tmp_path).rows)[217]["Commits"]
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO \"commit\" (id, repository, branch) SELECT id, 'Gone', branch"
            " FROM \"commit\" WHERE repository = 'Example-Project'"
        )
        db.commit()
    assert by_change(changes.rows(s, tmp_path).rows)[217]["Commits"] == before == 4


def test_the_commits_counted_are_tied_through_the_code_sections_pull_requests(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE pull_request SET repository = 'Gone'")
        db.commit()
    assert by_change(changes.rows(s, tmp_path).rows)[217]["Commits"] == 0


INCREMENT = "Example-Project\\Increment 2"


def planned_store(folder: Path) -> None:
    """Give the changes iteration paths and change request numbers for the planned tests."""
    paths = {
        217: INCREMENT,
        218: INCREMENT,
        223: INCREMENT + "\\Sprint 1",
        222: INCREMENT,
        216: "Example-Project\\Increment 20",
        219: None,
    }
    with store.connect(folder) as db:
        for item, path in paths.items():
            db.execute(
                "UPDATE work_item SET iteration_path = ? WHERE id = ?"
                " AND rev = (SELECT MAX(rev) FROM work_item WHERE id = ?)",
                (path, item, item),
            )
        for number, feature in (("CR-1", 217), ("CR-2", 223), ("CR-3", 216), ("CR-4", 219)):
            db.execute(
                "INSERT INTO change_request (number, title, type, reference, source_key,"
                " feature_id, converted, fields) VALUES (?, 't', 'CR', 'R', 'K', ?, 'c', '')",
                (number, feature),
            )
        db.commit()


def test_a_path_is_under_itself_and_under_its_parent_ignoring_capitals() -> None:
    assert changes.under(INCREMENT, INCREMENT)
    assert changes.under(INCREMENT + "\\Sprint 1", INCREMENT)
    assert changes.under("example-project\\increment 2", INCREMENT)
    assert not changes.under("Example-Project", INCREMENT)


def test_a_path_is_not_under_a_sibling_that_starts_with_the_same_letters() -> None:
    assert not changes.under("Example-Project\\Increment 20", INCREMENT)
    assert not changes.under(None, INCREMENT)


def test_the_planned_changes_are_the_features_with_a_change_request_and_the_bugs_under_it(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    planned_store(tmp_path)
    report = changes.planned(s, tmp_path, INCREMENT)
    assert [r["Change"] for r in report.rows] == [217, 222, 223]
    assert (
        list(report.rows[0])
        == changes.PLANNED_COLUMNS
        == [
            "Change",
            "Type",
            "Title",
            "Change request",
            "State",
            "Iteration",
        ]
    )
    assert report.rows[0]["Change request"] == "CR-1"


def test_a_work_item_with_no_iteration_path_is_planned_for_no_iteration(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    planned_store(tmp_path)
    assert 219 not in [r["Change"] for r in changes.planned(s, tmp_path, "Example-Project").rows]


def test_status_planned_lists_the_iterations_planned_changes_and_writes_its_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    loaded(tmp_path)
    planned_store(tmp_path)
    argv = ["--workspace", str(tmp_path), "--json", "status", "planned", "--iteration", INCREMENT]
    assert cli.main(argv) == 0
    data = json.loads(capsys.readouterr().out)
    assert [r["Change"] for r in data["rows"]] == [217, 222, 223]
    assert Path(data["file"]).name.startswith("status-planned-")


def test_status_planned_for_an_iteration_with_no_planned_change_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    loaded(tmp_path)
    planned_store(tmp_path)
    argv = ["--workspace", str(tmp_path), "status", "planned", "--iteration", "Example-Project"]
    with store.connect(tmp_path) as db:
        db.execute("DELETE FROM change_request")
        db.execute("UPDATE work_item SET iteration_path = 'Example-Project' WHERE id = 218")
        db.execute("UPDATE work_item SET iteration_path = NULL WHERE id = 222")
        db.commit()
    assert cli.main(argv) == 1


def test_approved_with_an_iteration_lists_only_the_approved_changes_under_it(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    planned_store(tmp_path)
    everything = [r["Change"] for r in changes.approved(s, tmp_path).rows]
    narrowed = [r["Change"] for r in changes.approved(s, tmp_path, INCREMENT).rows]
    assert set(narrowed) == {217, 222, 223} and set(everything) > set(narrowed)


def test_the_iteration_reports_add_the_iteration_path_to_an_earlier_store(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import sqlite3

    from cmkit import cli

    loaded(tmp_path)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("ALTER TABLE work_item DROP COLUMN iteration_path")
    base = ["--workspace", str(tmp_path), "status"]
    for verb in ("planned", "approved"):
        capsys.readouterr()
        assert cli.main([*base, verb, "--iteration", INCREMENT]) == 2
        assert f"No work item is in the iteration {INCREMENT}" in capsys.readouterr().err


def test_an_iteration_no_work_item_is_in_is_refused_by_each_iteration_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli
    from tests.unit.status_store import FR

    loaded(tmp_path, tags=True)
    planned_store(tmp_path)
    base = ["--workspace", str(tmp_path)]
    for argv in (
        ["status", "planned", "--iteration", "Nowhere"],
        ["status", "approved", "--iteration", "Nowhere"],
        ["release", "audit", FR, "--iteration", "Nowhere"],
    ):
        capsys.readouterr()
        assert cli.main([*base, *argv]) == 2, argv
        assert "No work item is in the iteration Nowhere" in capsys.readouterr().err
