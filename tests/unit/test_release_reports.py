import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.api import moment
from cmkit.change import listing as change_listing
from cmkit.release import audit, contents, history, listing
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import (
    ER,
    FR,
    SECOND,
    TYPES,
    WORKSPACE,
    loaded,
    set_moment,
    stray_commit,
)


def by(rows: list[dict[str, object]], column: str) -> dict[object, dict[str, object]]:
    return {r[column]: r for r in rows}


def test_list_has_a_row_per_tag_newest_first_with_type_and_previous(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True, workspace=WORKSPACE + TYPES)
    report = listing.rows(s, tmp_path)
    assert (
        list(report.rows[0])
        == listing.COLUMNS
        == [
            "Tag",
            "Type",
            "Commit",
            "Tagged by",
            "Tagged at",
            "Commits",
            "Previous",
        ]
    )
    assert [r["Tag"] for r in report.rows] == [FR, ER, "scratch"]
    rows = by(report.rows, "Tag")
    assert (rows[FR]["Type"], rows[ER]["Type"], rows["scratch"]["Type"]) == (
        "Post",
        "Engineering",
        "",
    )
    assert rows[FR]["Previous"] == ER and rows[ER]["Previous"] == "scratch"
    assert rows["scratch"]["Previous"] == ""
    assert rows[FR]["Commits"] == 15 and rows[FR]["Commit"] == "6bc31dc5"
    assert rows[FR]["Tagged by"] == "Fen" and rows[ER]["Tagged by"] == "cm-lead"
    assert listing.flagged(report.rows, s.release_types)


def test_list_flags_no_tag_when_each_has_a_type_or_no_form_is_stated(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True, workspace=WORKSPACE + TYPES + '"Other" = "scratch"\n')
    assert not listing.flagged(listing.rows(s, tmp_path).rows, s.release_types)
    (tmp_path / "plain").mkdir()
    plain = loaded(tmp_path / "plain", tags=True)
    report = listing.rows(plain, tmp_path / "plain")
    assert {r["Type"] for r in report.rows} == {""}
    assert not listing.flagged(report.rows, plain.release_types)


def test_the_moment_is_the_earliest_of_the_three_loads(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    set_moment(tmp_path, "work-items", "2026-10-03T08:00:00Z")
    set_moment(tmp_path, "code", "2026-10-02T08:00:00Z")
    set_moment(tmp_path, "tags", "2026-10-04T08:00:00Z")
    assert contents.rows(s, tmp_path, FR, None).as_of == "2026-10-02T08:00:00Z"
    assert listing.rows(s, tmp_path).as_of == "2026-10-04T08:00:00Z"


def test_a_report_without_the_tag_load_raises_naming_it(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    with pytest.raises(moment.NoLoad, match="No tags load has run; run cm record load tags"):
        listing.rows(s, tmp_path)
    with pytest.raises(moment.NoLoad, match="No tags load has run"):
        contents.rows(s, tmp_path, FR, None)


def test_contents_lists_the_changes_of_the_commits_the_release_adds(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    report = contents.rows(s, tmp_path, FR, None)
    assert report.since == ER
    assert (
        list(report.rows[0])
        == contents.COLUMNS
        == [
            "Change",
            "Type",
            "Title",
            "Change request",
            "State",
            "Approved by",
            "Approved at",
            "Pull requests",
            "Commits",
        ]
    )
    assert [r["Change"] for r in report.rows] == [217, 218]
    rows = by(report.rows, "Change")
    assert (rows[217]["Pull requests"], rows[217]["Commits"]) == (2, 4)
    assert (rows[218]["Pull requests"], rows[218]["Commits"]) == (1, 2)
    assert rows[217]["Approved by"] == "cm-lead" and rows[218]["Approved by"] == ""
    assert rows[217]["State"] == "Approved" and rows[217]["Type"] == "Feature"
    assert rows[217]["Title"] == "Show the route summary on the planning screen"


def test_contents_since_a_named_tag_and_from_the_start(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    first = contents.rows(s, tmp_path, ER, None)
    assert first.since == "scratch" and [r["Change"] for r in first.rows] == [222, 223]
    whole = contents.rows(s, tmp_path, FR, "scratch")
    assert whole.since == "scratch"
    assert [r["Change"] for r in whole.rows] == [217, 218, 222, 223]
    start = contents.rows(s, tmp_path, "scratch", None)
    assert start.since is None and start.rows == []


def test_contents_has_the_change_request_number(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO change_request (number, title, type, reference, source_key, feature_id,"
            " converted, fields) VALUES ('TST-9', 't', 'CR', 'R', 'K', 218, 'c', '')"
        )
    assert by(contents.rows(s, tmp_path, FR, None).rows, "Change")[218]["Change request"] == "TST-9"


def test_an_unknown_tag_raises(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    with pytest.raises(history.NoTag, match="Tag v9 is not in the store"):
        contents.rows(s, tmp_path, "v9", None)
    with pytest.raises(history.NoTag, match="Tag v0 is not in the store"):
        audit.rows(s, tmp_path, FR, "v0")


def test_audit_gives_each_added_commit_its_status_newest_first(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    report = audit.rows(s, tmp_path, FR, None)
    assert (
        list(report.rows[0])
        == audit.COLUMNS
        == [
            "Commit",
            "Author",
            "Date",
            "Pull request",
            "Change",
            "Type",
            "Title",
            "State",
            "Approved by",
            "Status",
        ]
    )
    rows = by(report.rows, "Commit")
    assert len(report.rows) == 10
    assert rows["6bc31dc5"]["Status"] == "unauthorized"
    assert rows["abfdd37c"]["Status"] == "unlinked" and rows["d4208c47"]["Status"] == "unlinked"
    assert rows["16861101"]["Status"] == "unapproved" and rows["16861101"]["Change"] == 218
    assert rows["5efa8722"]["Status"] == "authorized" and rows["5efa8722"]["Change"] == 217
    assert rows["1e86c051"]["Status"] == "authorized"
    assert rows["f00df00d"]["Status"] == "off branch" and rows["f00df00d"]["Author"] == ""
    dated = [r["Date"] for r in report.rows if r["Date"]]
    assert dated == sorted(dated, reverse=True)
    assert "3d27766f" not in rows


def test_audit_fails_on_a_flagged_commit_and_counts_off_branch_apart(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    report = audit.rows(s, tmp_path, FR, None)
    assert (report.commits, report.flagged, report.off_branch) == (10, 5, 1)
    assert report.result == "fail" and report.exit == 1


def test_audit_passes_a_release_whose_added_commits_are_authorized(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    report = audit.rows(s, tmp_path, ER, None)
    assert {r["Status"] for r in report.rows} == {"authorized"}
    assert (report.commits, report.flagged, report.off_branch) == (4, 0, 0)
    assert report.result == "pass" and report.exit == 0


def test_audit_passes_a_release_whose_one_added_commit_is_off_branch(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        db.execute("DELETE FROM tag_commit WHERE tag = ? AND commit_id NOT LIKE 'f00d%'", (FR,))
        db.execute(
            "INSERT INTO tag_commit SELECT ?, commit_id FROM tag_commit WHERE tag = ?", (FR, ER)
        )
    report = audit.rows(s, tmp_path, FR, ER)
    assert (report.commits, report.flagged, report.off_branch, report.exit) == (1, 0, 1, 0)


def test_audit_of_a_release_against_itself_is_refused(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    with pytest.raises(history.NoTag, match="is not an earlier release of"):
        audit.rows(s, tmp_path, ER, ER)


def test_record_writes_the_evidence_file_and_the_audit_row(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    report = audit.rows(s, tmp_path, FR, None)
    path = audit.record(s, tmp_path, report, "2026-10-11T10:00:00Z")
    assert path.parent == tmp_path / "output" / "evidence"
    assert path.name == f"release-audit-{FR}-20261011-100000-1.json"
    data = json.loads(path.read_text())
    assert (data["workspace"], data["network"]) == ("Demo", "north")
    assert data["project"] == "Example-Project"
    assert (data["tag"], data["since"], data["as_of"]) == (FR, ER, report.as_of)
    assert (data["result"], data["exit"], data["off_branch"]) == ("fail", 1, 1)
    assert data["rows"] == report.rows
    with store.connect(tmp_path) as db:
        row = db.execute(
            "SELECT tag, since_tag, ran_at, commits, flagged, off_branch, result, evidence"
            " FROM release_audit"
        ).fetchone()
    assert row == (
        FR,
        ER,
        "2026-10-11T10:00:00Z",
        10,
        5,
        1,
        "fail",
        path.relative_to(tmp_path).as_posix(),
    )


def test_a_tag_with_a_slash_gets_a_dash_in_its_file_name(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE tag SET name = 'rel/1' WHERE name = ?", (ER,))
        db.execute("UPDATE tag_commit SET tag = 'rel/1' WHERE tag = ?", (ER,))
    report = audit.rows(s, tmp_path, "rel/1", None)
    path = audit.record(s, tmp_path, report, "2026-10-11T10:00:00Z")
    assert path.name == "release-audit-rel-1-20261011-100000-1.json"


def test_the_reports_state_the_times_the_store_has(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    releases = by(listing.rows(s, tmp_path).rows, "Tag")
    assert releases[FR]["Tagged at"] == "2026-10-11T09:00:00 local"
    assert releases[ER]["Tagged at"] == "2026-10-10T23:26:52Z"
    change = by(contents.rows(s, tmp_path, FR, None).rows, "Change")[217]
    assert str(change["Approved at"]).startswith("2026-10-06T22:58:26")
    checked = audit.rows(s, tmp_path, FR, None)
    assert checked.as_of == contents.rows(s, tmp_path, FR, None).as_of != ""


def test_contents_since_an_unknown_tag_raises(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    with pytest.raises(history.NoTag, match="Tag v0 is not in the store"):
        contents.rows(s, tmp_path, FR, "v0")


def test_the_evidence_file_has_the_counts_and_the_time_of_the_run(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    report = audit.rows(s, tmp_path, FR, None)
    data = json.loads(audit.record(s, tmp_path, report, "2026-10-11T10:00:00Z").read_text())
    assert (data["commits"], data["flagged"], data["ran_at"]) == (10, 5, "2026-10-11T10:00:00Z")


STRAY = "f" * 40


def further(folder: Path) -> settings_module.Settings:
    """Load a store whose repository History has two commits on line-a and the release 1.0.

    The tag reaches both commits and one more that is on no branch the code load reads.
    """
    reached = [c["commitId"] for c in SECOND] + [STRAY]
    history = {
        "commits": SECOND,
        "pull_requests": [],
        "tags": {
            "refs": [{"name": "refs/tags/1.0", "objectId": SECOND[0]["commitId"]}],
            "commits": {"1.0": reached},
        },
    }
    return loaded(
        folder,
        tags=True,
        workspace=WORKSPACE + '\n[code.repositories]\n"History" = "line-a"\n',
        repositories={"History": history},
    )


def test_audit_of_a_further_repositorys_release_judges_the_commits_on_its_branch(
    tmp_path: Path,
) -> None:
    report = audit.rows(further(tmp_path), tmp_path, "1.0", None)
    assert [(r["Commit"], r["Status"]) for r in report.rows] == [
        ("2" * 8, "unauthorized"),
        ("1" * 8, "unauthorized"),
        ("f" * 8, "off branch"),
    ]
    assert (report.flagged, report.off_branch, report.exit) == (2, 1, 1)


def test_audit_of_a_further_repositorys_release_reads_that_branchs_control_and_acceptances(
    tmp_path: Path,
) -> None:
    s = further(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO control_change (repository, branch, controlled_from, decided_by,"
            " reason, recorded_at)"
            "VALUES"
            " ('History', 'line-a', '2019-05-02', 'Fen', 'port', '2026-10-22')"
        )
        db.execute(
            "INSERT INTO commit_acceptance (repository, branch, commit_id, accepted_by, reason,"
            " accepted_at)"
            " VALUES ('History', 'line-a', ?, 'Fen', 'ported', '2026-10-22')",
            ("2" * 40,),
        )
        db.execute(
            "INSERT INTO control_change (repository, branch, controlled_from, decided_by,"
            " reason, recorded_at)"
            "VALUES"
            " ('Example-Project', 'DevMaster', '2000-01-01', 'Fen', 'x', '2026-10-22')"
        )
        db.commit()
    report = audit.rows(s, tmp_path, "1.0", None)
    assert [(r["Commit"], r["Status"]) for r in report.rows][:2] == [
        ("2" * 8, "accepted"),
        ("1" * 8, "before control"),
    ]


def test_audit_of_a_tag_whose_repository_the_settings_file_lacks_is_refused_naming_both(
    tmp_path: Path,
) -> None:
    further(tmp_path)
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    with pytest.raises(audit.UnknownRepository) as refused:
        audit.rows(settings_module.load(tmp_path), tmp_path, "1.0", None)
    assert str(refused.value) == (
        "The tag 1.0 is in History, which the settings file does not name;"
        " name it under code.repositories, or under repositories in the split layout"
    )


def test_the_audit_names_the_tags_repository_in_its_report_its_record_and_its_evidence(
    tmp_path: Path,
) -> None:
    s = further(tmp_path)
    report = audit.rows(s, tmp_path, "1.0", None)
    path = audit.record(s, tmp_path, report, "2026-10-22T10:00:00Z")
    with store.connect(tmp_path) as db:
        (held,) = db.execute("SELECT repository FROM release_audit").fetchone()
    assert (report.repository, held, json.loads(path.read_text()).get("repository")) == (
        "History",
        "History",
        "History",
    )


def test_audit_of_a_further_repositorys_release_reads_that_branchs_converted_commits(
    tmp_path: Path,
) -> None:
    s = further(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO converted_commit (repository, branch, commit_id) VALUES ('History',"
            " 'line-a', ?)",
            ("1" * 40,),
        )
        db.execute(
            "INSERT INTO converted_commit (repository, branch, commit_id) VALUES"
            " ('Example-Project', 'DevMaster', ?)",
            ("2" * 40,),
        )
        db.commit()
    report = audit.rows(s, tmp_path, "1.0", None)
    assert [(r["Commit"], r["Status"]) for r in report.rows][:2] == [
        ("2" * 8, "unauthorized"),
        ("1" * 8, "converted"),
    ]


def test_audit_of_a_tag_whose_branch_has_no_commit_loaded_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    s = further(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute("DELETE FROM \"commit\" WHERE repository = 'History'")
        db.commit()
    with pytest.raises(change_listing.NoCommits) as refused:
        audit.rows(s, tmp_path, "1.0", None)
    assert str(refused.value) == (
        "No commits of History on line-a in the store; run cm record load code"
    )


def test_audit_of_a_tag_stored_with_no_repository_judges_it_on_the_code_sections_branch(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE tag SET repository = NULL")
        db.commit()
    report = audit.rows(s, tmp_path, ER, None)
    assert (report.repository, {r["Status"] for r in report.rows}) == (
        "Example-Project",
        {"authorized"},
    )


def test_audit_of_a_further_repositorys_release_judges_a_shared_commit_by_its_own_pulls(
    tmp_path: Path,
) -> None:
    shared = next(c for c in FakeReader().code_commits if c["commitId"].startswith("5efa8722"))
    history = {
        "commits": [*SECOND, shared],
        "pull_requests": [],
        "tags": {
            "refs": [{"name": "refs/tags/1.0", "objectId": SECOND[0]["commitId"]}],
            "commits": {"1.0": [shared["commitId"]]},
        },
    }
    s = loaded(
        tmp_path,
        tags=True,
        workspace=WORKSPACE + '\n[code.repositories]\n"History" = "line-a"\n',
        repositories={"History": history},
    )
    report = audit.rows(s, tmp_path, "1.0", None)
    assert [(r["Commit"], r["Status"]) for r in report.rows] == [("5efa8722", "unauthorized")]


def test_audit_of_a_further_repositorys_release_leaves_out_another_repositorys_row(
    tmp_path: Path,
) -> None:
    s = further(tmp_path)
    stray_commit(tmp_path, STRAY, "line-a")
    report = audit.rows(s, tmp_path, "1.0", None)
    assert [(r["Commit"], r["Status"]) for r in report.rows] == [
        ("2" * 8, "unauthorized"),
        ("1" * 8, "unauthorized"),
        ("f" * 8, "off branch"),
    ]
    assert (report.flagged, report.off_branch) == (2, 1)


def full_ids(folder: Path, *prefixes: str) -> list[str]:
    with store.connect(folder) as db:
        return [
            str(db.execute('SELECT id FROM "commit" WHERE id LIKE ?', (p + "%",)).fetchone()[0])
            for p in prefixes
        ]


def release_files(folder: Path) -> tuple[str, str, str, str]:
    """Read release FR's commits but one, and give three of them a file each."""
    first, second, other, unread = full_ids(folder, "2e3a528b", "5efa8722", "16861101", "8657b71b")
    with store.connect(folder) as db:
        added = [str(r[0]) for r in db.execute('SELECT id FROM "commit"')]
        db.executemany(
            "INSERT INTO commit_scan (commit_id) VALUES (?)",
            [(c,) for c in added if c != unread],
        )
        db.executemany(
            "INSERT INTO commit_file (commit_id, path, change) VALUES (?,?,?)",
            [(first, "a.py", "add"), (second, "c.py", "edit"), (other, "b.py", "add")],
        )
        db.commit()
    return first, second, other, unread


def test_contents_with_files_gives_a_row_per_change_and_file_and_names_the_unread(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    first, second, other, unread = release_files(tmp_path)
    report = contents.file_rows(s, tmp_path, FR, None)
    assert contents.FILE_COLUMNS == ["Change", "Path", "Change kind", "Commit"]
    assert [tuple(r.values()) for r in report.rows] == [
        (217, "a.py", "add", first[:8]),
        (217, "c.py", "edit", second[:8]),
        (218, "b.py", "add", other[:8]),
    ]
    assert report.unread == [unread]


def test_the_contents_command_writes_the_files_csv_with_files_and_the_changes_without(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    loaded(tmp_path, tags=True)
    _, _, _, unread = release_files(tmp_path)
    base = ["--workspace", str(tmp_path), "release", "contents", FR]
    assert cli.main([*base, "--files"]) == 0
    out = capsys.readouterr().out
    written = Path(out.splitlines()[-1].removeprefix("File: "))
    assert written.read_text().splitlines()[0].startswith("Change,Path,Change kind,Commit,")
    assert f"Files not read for commit {unread[:8]}; run cm record load files" in out
    assert cli.main(base) == 0
    written = Path(capsys.readouterr().out.splitlines()[-1].removeprefix("File: "))
    assert written.read_text().splitlines()[0].startswith("Change,Type,Title,")


INCREMENT = "Example-Project\\Increment 2"


def planned_release(folder: Path) -> None:
    """Plan 216, 217, 222, and 223 for the increment; 218 is in another."""
    paths = {216: INCREMENT, 217: INCREMENT, 222: INCREMENT, 223: INCREMENT, 218: "Other"}
    with store.connect(folder) as db:
        for item, path in paths.items():
            db.execute(
                "UPDATE work_item SET iteration_path = ? WHERE id = ?"
                " AND rev = (SELECT MAX(rev) FROM work_item WHERE id = ?)",
                (path, item, item),
            )
        for number, feature in (("CR-1", 216), ("CR-2", 217), ("CR-3", 223)):
            db.execute(
                "INSERT INTO change_request (number, title, type, reference, source_key,"
                " feature_id, converted, fields) VALUES (?, 't', 'CR', 'R', 'K', ?, 'c', '')",
                (number, feature),
            )
        db.commit()


def test_a_planned_change_no_release_up_to_the_tag_delivers_reads_planned_not_delivered(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    planned_release(tmp_path)
    report = audit.rows(s, tmp_path, FR, None, INCREMENT)
    assert "planned, not delivered: 216" in report.plan
    assert report.exit == 1


def test_a_change_the_tag_delivers_that_the_iteration_did_not_plan_reads_delivered_not_planned(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    planned_release(tmp_path)
    assert "delivered, not planned: 218" in audit.rows(s, tmp_path, FR, None, INCREMENT).plan


def test_a_change_an_earlier_release_delivered_counts_for_neither(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    planned_release(tmp_path)
    plan = audit.rows(s, tmp_path, FR, None, INCREMENT).plan
    assert plan == ["planned, not delivered: 216", "delivered, not planned: 218"]
    assert audit.rows(s, tmp_path, FR, None).plan == []


def test_the_audit_command_with_an_iteration_prints_the_plans_findings_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    loaded(tmp_path, tags=True)
    planned_release(tmp_path)
    base = ["--workspace", str(tmp_path), "release", "audit", FR]
    assert cli.main([*base, "--iteration", INCREMENT]) == 1
    out = capsys.readouterr().out
    assert "Plan: planned, not delivered: 216" in out
    assert "Plan: delivered, not planned: 218" in out
    capsys.readouterr()
    code = cli.main(["--workspace", str(tmp_path), "--json", "release", "audit", FR])
    assert json.loads(capsys.readouterr().out)["plan"] == [] and code in (0, 1)


def test_a_plan_finding_leaves_the_commits_result_and_exits_1(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    planned_release(tmp_path)
    report = audit.rows(s, tmp_path, ER, None, INCREMENT)
    assert report.plan and report.flagged == 0
    assert (report.result, report.exit) == ("pass", 1)


def test_an_earlier_tag_on_the_same_commit_is_refused_as_an_empty_range(tmp_path: Path) -> None:
    from cmkit.release import history

    s = loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        commit = db.execute("SELECT commit_id FROM tag WHERE name = ?", (FR,)).fetchone()[0]
        db.execute("INSERT INTO tag (name, commit_id) VALUES ('Same', ?)", (commit,))
        db.execute(
            "INSERT INTO tag_commit SELECT 'Same', commit_id FROM tag_commit WHERE tag = ?", (FR,)
        )
    with pytest.raises(history.NoTag, match="Same marks the commit Release-1.0.0-FR-B2 marks"):
        audit.rows(s, tmp_path, FR, "Same")
