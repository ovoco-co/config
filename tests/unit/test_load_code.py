import json
from pathlib import Path
from typing import Any

import pytest

from cmkit import settings as settings_module
from cmkit.record import load_code
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import SECOND

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
    '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
)


def workspace(folder: Path) -> settings_module.Settings:
    (folder / "settings.toml").write_text(WORKSPACE)
    store.create(folder)
    return settings_module.load(folder)


def counts(folder: Path) -> dict[str, int]:
    return store.status(folder)


def test_one_row_per_commit_and_pull_request_with_links_votes_and_brought_commits(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert rep.read == {"commit": 14, "pull_request": 6}
    assert rep.new == {
        "commit": 14,
        "pull_request": 6,
        "pull_request_work_item": 5,
        "pull_request_vote": 0,
        "pull_request_commit": 6,
    }
    with store.connect(tmp_path) as db:
        pr = db.execute(
            "select status, source_branch, target_branch, merge_commit, bypass_policy, closed_by"
            " from pull_request where id = 38"
        ).fetchone()
        assert pr[0] == "completed" and pr[1] == "223" and pr[2] == "DevMaster"
        assert pr[3].startswith("a7f3467f") and pr[4] == 0 and pr[5] == "cm-lead"
        assert db.execute(
            "select work_item_id from pull_request_work_item where pull_request_id = 36"
        ).fetchone() == (221,)
        assert db.execute(
            "select count(*) from pull_request_commit where pull_request_id = 44"
        ).fetchone() == (1,)
        c = db.execute(
            "select branch, author, parents from \"commit\" where id like '6bc31dc5%'"
        ).fetchone()
        assert c[0] == "DevMaster" and c[1] == "cm-lead"
        assert c[2] == ""  # the server's list call carries no parents; the rule does not need them
    assert counts(tmp_path)["load_run"] == 1


def test_commits_insert_once_and_pull_requests_update_on_status_change(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_code.load(s, reader, tmp_path, dry_run=False)
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert all(v == 0 for v in rep.new.values())
    pr = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 44)
    pr["status"] = "abandoned"
    pr["completionOptions"] = {"bypassPolicy": True}
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert rep.new["pull_request"] == 0
    with store.connect(tmp_path) as db:
        assert db.execute(
            "select status, bypass_policy from pull_request where id = 44"
        ).fetchone() == ("abandoned", 1)
        assert db.execute("select count(*) from pull_request").fetchone() == (6,)


def test_the_report_the_run_row_the_report_file_and_dry_run(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    rep = load_code.load(s, reader, tmp_path, dry_run=True)
    assert rep.dry_run and rep.new["commit"] == 14
    assert counts(tmp_path)["commit"] == 0 and counts(tmp_path)["load_run"] == 0
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        loader, c = db.execute("select loader, counts from load_run").fetchone()
    assert loader == "code" and json.loads(c)["new"] == rep.new


def test_an_empty_branch_writes_a_run_and_reports_zero(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reader.code_commits = []
    reader.code_pull_requests = []
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert rep.read == {"commit": 0, "pull_request": 0}
    assert counts(tmp_path)["load_run"] == 1


def test_a_vote_cast_after_the_first_load_replaces_the_vote_first_loaded(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reader.code_votes["36"] = [{"displayName": "Reviewer", "vote": 0, "isRequired": True}]
    load_code.load(s, reader, tmp_path, dry_run=False)
    reader.code_votes["36"] = [{"displayName": "Reviewer", "vote": 10, "isRequired": True}]
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert db.execute(
            "select reviewer, vote from pull_request_vote where pull_request_id = 36"
        ).fetchall() == [("Reviewer", 10)]


def test_a_link_removed_on_the_server_leaves_the_store_at_the_next_load(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_code.load(s, reader, tmp_path, dry_run=False)
    reader.code_links["36"] = []
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert db.execute(
            "select count(*) from pull_request_work_item where pull_request_id = 36"
        ).fetchone() == (0,)


def test_the_commits_a_rebase_put_on_the_branch_are_tied_to_their_pull_request(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    pr = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 36)
    pr["lastMergeTargetCommit"] = {"commitId": "before"}
    merge = pr["lastMergeCommit"]["commitId"]
    reader.code_added[("before", merge)] = [merge, "rebased-1", "rebased-2"]
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        tied = {
            row[0]
            for row in db.execute(
                "select commit_id from pull_request_commit where pull_request_id = 36"
            )
        }
    assert {"rebased-1", "rebased-2", merge} <= tied


def converted(folder: Path) -> list[str]:
    with store.connect(folder) as db:
        found = db.execute("SELECT commit_id FROM converted_commit WHERE branch = 'DevMaster'")
        return sorted(row[0] for row in found)


def test_the_load_keeps_the_control_commits_history_as_the_branchs_converted_commits(
    tmp_path: Path,
) -> None:
    from cmkit.governance import control

    s = workspace(tmp_path)
    reader = FakeReader()
    load_code.load(s, reader, tmp_path, dry_run=False)
    assert converted(tmp_path) == []
    ids = [str(c["commitId"]) for c in reader.code_commits]
    reader.code_history = {ids[5]: ids[5:9], ids[8]: ids[8:]}
    control.record_commit(s, tmp_path, ids[5], "Jem", "The port", "T1", dry_run=False)
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert (converted(tmp_path), rep.read["converted_commit"]) == (sorted(ids[5:9]), 4)
    control.record_commit(s, tmp_path, ids[8], "Jem", "Corrected", "T2", dry_run=False)
    load_code.load(s, reader, tmp_path, dry_run=False)
    assert converted(tmp_path) == sorted(ids[8:])


FURTHER = '\n[code.repositories]\n"History" = "line-a"\n'


def two(folder: Path) -> tuple[settings_module.Settings, FakeReader]:
    """A workspace with the repository History beside the code section's, and its reader."""
    (folder / "settings.toml").write_text(WORKSPACE + FURTHER)
    store.create(folder)
    reader = FakeReader()
    reader.repositories["History"] = {"commits": SECOND, "pull_requests": []}
    return settings_module.load(folder), reader


def test_a_dry_run_with_a_further_repository_writes_nothing(tmp_path: Path) -> None:
    s, reader = two(tmp_path)
    before = counts(tmp_path)
    load_code.load(s, reader, tmp_path, dry_run=True)
    assert counts(tmp_path) == before
    read = [call for call in reader.calls if call.startswith("commits ")]
    assert read == ["commits DevMaster", "commits line-a"]


def test_a_server_fault_on_the_further_repository_leaves_the_store_as_it_was(
    tmp_path: Path,
) -> None:
    from cmkit.ado import ServerError

    s, reader = two(tmp_path)
    reader.repositories["History"]["fault"] = ServerError("the server answered 500")
    before = counts(tmp_path)
    with pytest.raises(ServerError):
        load_code.load(s, reader, tmp_path, dry_run=False)
    assert counts(tmp_path) == before


def test_each_commit_and_pull_request_is_kept_with_the_repository_it_came_from(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    pull = {
        "pullRequestId": 9001,
        "status": "active",
        "title": "On line-a",
        "sourceRefName": "refs/heads/topic",
        "targetRefName": "refs/heads/line-a",
        "creationDate": "2019-05-03T10:00:00Z",
        "createdBy": {"displayName": "Mara Vey"},
    }
    reader.repositories["History"]["pull_requests"] = [pull]
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        kept = db.execute(
            'SELECT repository, count(*) FROM "commit" GROUP BY 1 ORDER BY 1'
        ).fetchall()
        pulled = db.execute("SELECT id, repository FROM pull_request WHERE id = 9001").fetchall()
    assert (kept, pulled) == (
        [("Example-Project", 14), ("History", len(SECOND))],
        [(9001, "History")],
    )


def test_each_repository_is_read_on_its_own_integration_branch(tmp_path: Path) -> None:
    s, reader = two(tmp_path)
    load_code.load(s, reader, tmp_path, dry_run=False)
    read = [call for call in reader.calls if call.startswith(("commits ", "pull_requests "))]
    assert read == [
        "commits DevMaster",
        "pull_requests DevMaster",
        "commits line-a",
        "pull_requests line-a",
    ]
    with store.connect(tmp_path) as db:
        branches = db.execute(
            'SELECT DISTINCT repository, branch FROM "commit" ORDER BY 1'
        ).fetchall()
    assert branches == [("Example-Project", "DevMaster"), ("History", "line-a")]


def test_with_more_than_one_repository_the_report_names_the_counts_of_each(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert rep.read == {
        "commit in Example-Project": 14,
        "pull_request in Example-Project": 6,
        "commit in History": len(SECOND),
        "pull_request in History": 0,
    }


def test_a_further_repository_with_no_commits_reads_zero_and_the_load_writes_the_others(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    reader.repositories["History"]["commits"] = []
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert (rep.read.get("commit in History"), rep.read.get("commit in Example-Project")) == (
        0,
        14,
    )


def test_a_commit_on_two_repositories_branches_is_kept_once_for_each(tmp_path: Path) -> None:
    s, reader = two(tmp_path)
    shared = reader.code_commits[0]
    reader.repositories["History"]["commits"] = [*SECOND, shared]
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        kept = db.execute(
            'SELECT repository, branch FROM "commit" WHERE id = ? ORDER BY 1',
            (shared["commitId"],),
        ).fetchall()
    assert kept == [("Example-Project", "DevMaster"), ("History", "line-a")]


def keyed_by_id(folder: Path) -> None:
    """Make the store's commit table again with its key on the id alone."""
    with store.connect(folder) as db:
        db.execute('DROP TABLE "commit"')
        db.execute(
            'CREATE TABLE "commit" (id TEXT, repository TEXT, branch TEXT, author TEXT,'
            " author_date TEXT, committer TEXT, committer_date TEXT, parents TEXT, message TEXT,"
            " PRIMARY KEY (id))"
        )
        db.execute("INSERT INTO \"commit\" (id, repository, branch) VALUES ('old', 'x', 'y')")
        db.commit()


def key_of(folder: Path) -> list[str]:
    with store.connect(folder) as db:
        placed = sorted((r[5], r[1]) for r in db.execute('PRAGMA table_info("commit")') if r[5])
    return [column for _, column in placed]


def test_a_commit_table_keyed_by_id_is_made_again_with_a_repository_and_id_key_but_not_on_a_dry_run(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    keyed_by_id(tmp_path)
    load_code.load(s, reader, tmp_path, dry_run=True)
    with store.connect(tmp_path) as db:
        rows = db.execute('SELECT id FROM "commit"').fetchall()
    assert (key_of(tmp_path), rows) == (["id"], [("old",)])
    shared = reader.code_commits[0]["commitId"]
    reader.repositories["History"]["commits"] = [*SECOND, reader.code_commits[0]]
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        kept = db.execute('SELECT repository, count(*) FROM "commit" GROUP BY 1 ORDER BY 1')
        assert kept.fetchall() == [
            ("Example-Project", 14),
            ("History", len(SECOND) + 1),
            ("x", 1),
        ]
        held = db.execute('SELECT repository FROM "commit" WHERE id = ? ORDER BY 1', (shared,))
        assert held.fetchall() == [("Example-Project",), ("History",)]
    assert key_of(tmp_path) == ["repository", "id"]


def test_the_repository_retyped_in_other_capitals_keeps_one_row_per_commit_respelled(
    tmp_path: Path,
) -> None:
    load_code.load(workspace(tmp_path), FakeReader(), tmp_path, dry_run=False)
    (tmp_path / "settings.toml").write_text(
        WORKSPACE.replace('= "Example-Project"\ni', '= "example-project"\ni')
    )
    load_code.load(settings_module.load(tmp_path), FakeReader(), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        commits = db.execute('SELECT repository, count(*) FROM "commit" GROUP BY 1').fetchall()
        pulls = db.execute("SELECT DISTINCT repository FROM pull_request").fetchall()
    assert (commits, pulls) == ([("example-project", 14)], [("example-project",)])


def test_the_rekey_keeps_the_rows_and_the_first_load_after_counts_no_stored_commit_as_added(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    keyed_by_id(tmp_path)
    first = reader.code_commits[0]["commitId"]
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO \"commit\" (id, repository, branch) VALUES (?, 'Example-Project',"
            " 'DevMaster')",
            (first,),
        )
        db.commit()
    report = load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        gone = db.execute("SELECT repository FROM \"commit\" WHERE id = 'old'").fetchall()
    assert (gone, report.new["commit"]) == ([("x",)], 14 - 1 + len(SECOND))


def test_a_pull_request_stored_under_another_repository_is_written_under_the_one_it_is_read_from(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE pull_request SET repository = 'Elsewhere'")
        db.commit()
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        held = db.execute("SELECT DISTINCT repository FROM pull_request").fetchall()
    assert held == [("Example-Project",)]


def test_the_code_sections_repository_renamed_with_its_branch_keeps_one_row_per_commit(
    tmp_path: Path,
) -> None:
    load_code.load(workspace(tmp_path), FakeReader(), tmp_path, dry_run=False)
    (tmp_path / "settings.toml").write_text(
        WORKSPACE.replace('repository = "Example-Project"', 'repository = "Renamed"')
    )
    report = load_code.load(settings_module.load(tmp_path), FakeReader(), tmp_path, False)
    with store.connect(tmp_path) as db:
        kept = db.execute('SELECT repository, count(*) FROM "commit" GROUP BY 1').fetchall()
    assert (kept, report.new["commit"]) == ([("Renamed", 14)], 0)


def test_the_integration_branch_renamed_lists_each_commit_on_the_renamed_branch(
    tmp_path: Path,
) -> None:
    load_code.load(workspace(tmp_path), FakeReader(), tmp_path, dry_run=False)
    (tmp_path / "settings.toml").write_text(
        WORKSPACE.replace('integration_branch = "DevMaster"', 'integration_branch = "trunk"')
    )
    load_code.load(settings_module.load(tmp_path), FakeReader(), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        kept = db.execute('SELECT branch, count(*) FROM "commit" GROUP BY 1').fetchall()
    assert kept == [("trunk", 14)]


def test_the_claim_of_a_branch_moves_only_the_commits_the_server_listed(tmp_path: Path) -> None:
    s, reader = two(tmp_path)
    load_code.load(s, reader, tmp_path, dry_run=False)
    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '\n[code.repositories]\n"NewSvc" = "line-a"\n'
    )
    newcomer = {**SECOND[0], "commitId": "a" * 40}
    reader.repositories["NewSvc"] = {"commits": [newcomer], "pull_requests": []}
    load_code.load(settings_module.load(tmp_path), reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        kept = db.execute(
            'SELECT repository, count(*) FROM "commit" WHERE branch = ? GROUP BY 1 ORDER BY 1',
            ("line-a",),
        ).fetchall()
    assert kept == [("History", len(SECOND)), ("NewSvc", 1)]


def test_a_control_commit_the_branch_does_not_list_keeps_no_converted_commit_and_no_history(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO control_commit (repository, branch, commit_id, decided_by, reason,"
            " recorded_at)"
            " VALUES ('Example-Project', 'DevMaster', ?, 'Jem', 'The port', 'T1')",
            ("9" * 40,),
        )
        db.commit()
    reader.calls.clear()
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    history = [c for c in reader.calls if c.startswith("history")]
    assert (converted(tmp_path), rep.read["converted_commit"], history) == ([], 0, [])


def test_the_claim_keeps_one_row_of_a_commit_stored_under_two_repositories_on_the_branch(
    tmp_path: Path,
) -> None:
    from tests.unit.status_store import stray_commit

    s = workspace(tmp_path)
    reader = FakeReader()
    load_code.load(s, reader, tmp_path, dry_run=False)
    first = str(reader.code_commits[0]["commitId"])
    stray_commit(tmp_path, first, "DevMaster")
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        kept = db.execute('SELECT repository FROM "commit" WHERE id = ?', (first,)).fetchall()
    assert kept == [("Example-Project",)]


THREADS: list[dict[str, Any]] = [
    {"kind": "ReviewersUpdate", "author": None, "at": "2026-10-08T10:00:00Z"},
    {"kind": "VoteUpdate", "author": "u-lead", "at": "2026-10-08T10:05:00Z"},
    {"kind": "VoteUpdate", "author": "u-manager", "at": "2026-10-08T10:20:00Z"},
    {"kind": "VoteUpdate", "author": "u-lead", "at": "2026-10-08T10:30:00Z"},
    {"kind": "StatusUpdate", "author": "u-lead", "at": "2026-10-08T10:40:00Z"},
]


def test_a_reviewers_vote_time_is_their_latest_vote_thread() -> None:
    assert load_code.vote_times(THREADS) == {
        "u-lead": "2026-10-08T10:30:00Z",
        "u-manager": "2026-10-08T10:20:00Z",
    }


def test_a_reviewer_no_vote_thread_names_has_no_vote_time() -> None:
    times = load_code.vote_times(THREADS)
    assert "u-other" not in times
    assert load_code.vote_times([]) == {}


def test_a_description_with_no_task_item_gives_no_definition_of_done() -> None:
    assert load_code.definition_of_done("Fixes the leg.\n- a plain list item", "unit test") == (
        None,
        None,
        None,
    )


def test_an_open_task_item_is_counted_open() -> None:
    text = "## Done\n- [x] Reviewed\n- [ ] Unit test evidence: plan p.md\n"
    assert load_code.definition_of_done(text, "unit test") == (1, 1, 0)


def test_all_items_checked_with_one_naming_the_unit_test_gives_the_evidence() -> None:
    text = "* [X] Reviewed\n  - [x] Unit Test evidence: plan p.md, run by A on 2026-10-08, pass\n"
    assert load_code.definition_of_done(text, "unit test") == (2, 0, 1)


def test_all_items_checked_with_none_naming_the_unit_test_gives_no_evidence() -> None:
    text = "- [x] Reviewed\n- [x] Documented\n"
    assert load_code.definition_of_done(text, "unit test") == (2, 0, 0)


TEAM_LEADS = "[Example-Project]\\Team Leads"
PROJECT_LEADS = "[Example-Project]\\Project Leads"


def reviewed(reader: FakeReader) -> None:
    reader.code_votes["34"] = [
        {
            "id": "u-lead",
            "displayName": "Lead",
            "vote": 10,
            "isRequired": False,
            "isContainer": False,
            "votedFor": [TEAM_LEADS],
        },
        {
            "id": "u-manager",
            "displayName": "Manager",
            "vote": 10,
            "isRequired": False,
            "isContainer": False,
            "votedFor": [PROJECT_LEADS],
        },
        {
            "id": "u-senior",
            "displayName": "Senior",
            "vote": 5,
            "isRequired": False,
            "isContainer": False,
            "votedFor": [],
        },
        {
            "id": "g-1",
            "displayName": TEAM_LEADS,
            "vote": 10,
            "isRequired": True,
            "isContainer": True,
            "votedFor": [],
        },
    ]
    pr = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 34)
    pr["description"] = "- [x] Reviewed\n- [x] Unit test evidence: plan p.md, run by Lead, pass\n"
    reader.code_threads["34"] = THREADS
    reader.code_iterations["34"] = ["2026-10-08T09:50:00Z", "2026-10-08T10:10:00Z"]


def test_the_load_keeps_the_last_push_the_definition_of_done_and_each_votes_time_and_groups(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reviewed(reader)
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert db.execute(
            "select last_push_at, dod_checked, dod_open, dod_unit_test from pull_request"
            " where id = 34"
        ).fetchone() == ("2026-10-08T10:10:00Z", 2, 0, 1)
        assert db.execute(
            "select reviewer, vote, voted_at, voted_for from pull_request_vote"
            " where pull_request_id = 34 order by reviewer"
        ).fetchall() == [
            ("Lead", 10, "2026-10-08T10:30:00Z", TEAM_LEADS),
            ("Manager", 10, "2026-10-08T10:20:00Z", PROJECT_LEADS),
            ("Senior", 5, None, None),
        ]


def test_a_group_reviewer_is_not_kept_as_a_vote(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reviewed(reader)
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert db.execute(
            "select count(*) from pull_request_vote where reviewer = ?", (TEAM_LEADS,)
        ).fetchone() == (0,)


def test_a_second_load_writes_nothing_new_and_keeps_the_audit_fields(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    reviewed(reader)
    load_code.load(s, reader, tmp_path, dry_run=False)
    query = (
        "select p.last_push_at, p.dod_checked, p.dod_open, p.dod_unit_test, v.reviewer,"
        " v.voted_at, v.voted_for from pull_request p join pull_request_vote v"
        " on v.pull_request_id = p.id order by p.id, v.reviewer"
    )
    with store.connect(tmp_path) as db:
        first = db.execute(query).fetchall()
    assert first[0][:4] == ("2026-10-08T10:10:00Z", 2, 0, 1)
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert all(v == 0 for v in rep.new.values())
    with store.connect(tmp_path) as db:
        assert db.execute(query).fetchall() == first


LONG = (
    "## Change\n\n" + "A change described at length. " * 12 + "\n\n## Definition of Done\n\n"
    "- [x] Unit test evidence: plan p.md, run by Lead on 2026-10-08, pass\n"
    "- [x] Feature linked under Work items\n- [ ] Documented\n"
)


def test_a_description_the_list_cuts_at_400_characters_is_read_whole(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    listed = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 34)
    listed["description"] = LONG[:400]
    reader.code_by_id.setdefault("34", {})["description"] = LONG
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert db.execute(
            "select dod_checked, dod_open, dod_unit_test from pull_request where id = 34"
        ).fetchone() == (2, 1, 1)


def test_a_description_shorter_than_400_characters_is_not_read_again(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    listed = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 34)
    listed["description"] = "- [x] Unit test evidence: plan p.md, run by Lead, pass\n"
    listed["closedBy"] = {"displayName": "cm-lead"}
    load_code.load(s, reader, tmp_path, dry_run=False)
    assert reader.calls.count("pull_request 34") == 0


def test_a_checked_evidence_item_left_as_the_template_wrote_it_is_no_evidence() -> None:
    text = "- [x] Unit test evidence: plan <file>, run by <person> on <YYYY-MM-DD>, <outcome>\n"
    assert load_code.definition_of_done(text, "unit test") == (1, 0, 0)


HOTFIX = "f" * 40


def test_the_release_branch_keeps_its_own_commits_and_leaves_the_integration_branchs(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + 'release_branch = "main"\n')
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    assert s.release_branch == "main"
    reader = FakeReader()
    shared = reader.code_commits[0]
    hotfix = {**shared, "commitId": HOTFIX, "comment": "Fix the route", "parents": []}
    reader.branch_commits["main"] = [hotfix, shared]
    pull = {
        **reader.code_pull_requests[0],
        "pullRequestId": 801,
        "sourceRefName": "refs/heads/hotfix-1",
        "targetRefName": "refs/heads/main",
    }
    reader.branch_pull_requests["main"] = [pull]
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert rep.read["commit on main"] == 2 and rep.read["pull_request on main"] == 1
    assert "commits main" in reader.calls and "pull_requests main" in reader.calls
    with store.connect(tmp_path) as db:
        branches = dict(db.execute('SELECT id, branch FROM "commit"').fetchall())
        target = db.execute("SELECT target_branch FROM pull_request WHERE id = 801").fetchone()
    assert branches[HOTFIX] == "main" and branches[shared["commitId"]] == "DevMaster"
    assert target == ("main",)
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        again = dict(db.execute('SELECT id, branch FROM "commit"').fetchall())
    assert again == branches


class CountingReader(FakeReader):
    """Records the pull requests each detail read was made for."""

    def __init__(self) -> None:
        super().__init__()
        self.details: list[int] = []

    def pull_request_iterations(self, project: str, repository_id: str, pr: int) -> list[str]:
        self.details.append(pr)
        return super().pull_request_iterations(project, repository_id, pr)

    def pull_request_threads(
        self, project: str, repository_id: str, pr: int
    ) -> list[dict[str, Any]]:
        self.details.append(pr)
        return super().pull_request_threads(project, repository_id, pr)


def test_completed_only_reads_no_detail_of_an_abandoned_pull_request_and_writes_it_from_the_list(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = CountingReader()
    pr = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 36)
    pr["status"] = "abandoned"
    load_code.load(s, reader, tmp_path, dry_run=False, completed_only=True)
    assert 36 not in reader.details
    assert "pull_request 36" not in reader.calls
    assert 38 in reader.details
    with store.connect(tmp_path) as db:
        assert db.execute("select status from pull_request where id = 36").fetchone() == (
            "abandoned",
        )
        assert db.execute(
            "select count(*) from pull_request_work_item where pull_request_id = 36"
        ).fetchone() == (0,)


def test_the_load_without_the_option_reads_every_pull_requests_details(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = CountingReader()
    pr = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 36)
    pr["status"] = "abandoned"
    load_code.load(s, reader, tmp_path, dry_run=False)
    assert 36 in reader.details
    with store.connect(tmp_path) as db:
        assert db.execute(
            "select work_item_id from pull_request_work_item where pull_request_id = 36"
        ).fetchone() == (221,)


def test_a_completed_only_load_keeps_the_details_a_full_load_stored(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = CountingReader()
    pr = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 36)
    pr["status"] = "abandoned"
    load_code.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        before = db.execute(
            "select closed_by, closed_at, last_push_at, dod_checked from pull_request where id = 36"
        ).fetchone()
        links = db.execute(
            "select count(*) from pull_request_work_item where pull_request_id = 36"
        ).fetchone()
    pr.pop("closedBy", None)
    load_code.load(s, reader, tmp_path, dry_run=False, completed_only=True)
    with store.connect(tmp_path) as db:
        assert (
            db.execute(
                "select closed_by, closed_at, last_push_at, dod_checked"
                " from pull_request where id = 36"
            ).fetchone()
            == before
        )
        assert (
            db.execute(
                "select count(*) from pull_request_work_item where pull_request_id = 36"
            ).fetchone()
            == links
        )


def test_each_repositorys_release_branch_is_read_with_that_repository(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "north"\n'
        '[work_tracking]\ncollection = "http://server/DefaultCollection"\n'
        'project = "Example-Project"\n'
        '[code]\ndefault = "Example-Project"\n'
        '[code.repositories."Example-Project"]\nintegration_branch = "DevMaster"\n'
        '[code.repositories.Tools]\nintegration_branch = "trunk"\nrelease_branch = "rel-tools"\n'
    )
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    hotfix = {**reader.code_commits[0], "commitId": HOTFIX, "comment": "Fix", "parents": []}
    reader.branch_commits["rel-tools"] = [hotfix]
    reader.branch_commits["trunk"] = []
    reader.branch_pull_requests["rel-tools"] = []
    reader.branch_pull_requests["trunk"] = []
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert rep.read["commit on rel-tools"] == 1
    with store.connect(tmp_path) as db:
        row = db.execute('SELECT repository, branch FROM "commit" WHERE id = ?', (HOTFIX,))
        assert row.fetchone() == ("Tools", "rel-tools")


def test_each_release_branch_an_item_fits_is_read_and_an_item_that_fits_none_is_counted(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "north"\n'
        '[work_tracking]\ncollection = "http://server/DefaultCollection"\n'
        'project = "Example-Project"\n'
        '[code.repositories."Example-Project"]\nintegration_branch = "DevMaster"\n'
        'release_branches = ["release/*", "lts", "old/*"]\n'
    )
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    first = {**reader.code_commits[0], "commitId": HOTFIX, "comment": "Fix", "parents": []}
    second = {**first, "commitId": "e" * 40}
    reader.branch_commits.update(
        {"release/2.4": [first], "release/2.5": [second], "lts": [], "releases": [first]}
    )
    for branch in ("release/2.4", "release/2.5", "lts"):
        reader.branch_pull_requests[branch] = []
    rep = load_code.load(s, reader, tmp_path, dry_run=False)
    assert rep.read["commit on release/2.4"] == rep.read["commit on release/2.5"] == 1
    assert rep.read["commit on lts"] == 0 and "commit on releases" not in rep.read
    assert rep.read["release branch fitting old/*"] == 0
    assert "release branch fitting release/*" not in rep.read
    with store.connect(tmp_path) as db:
        found = db.execute(
            'SELECT id, branch FROM "commit" WHERE branch LIKE ? ORDER BY branch', ("release/%",)
        ).fetchall()
    assert found == [(HOTFIX, "release/2.4"), ("e" * 40, "release/2.5")]


def test_a_release_branch_named_outright_is_read_without_the_servers_branch_list(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + 'release_branch = "main"\n')
    store.create(tmp_path)
    reader = FakeReader()
    reader.branch_commits["main"] = []
    reader.branch_pull_requests["main"] = []
    load_code.load(settings_module.load(tmp_path), reader, tmp_path, dry_run=False)
    assert "branch_names" not in reader.calls
