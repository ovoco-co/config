from pathlib import Path
from typing import Any

import pytest

from cmkit import settings as settings_module
from cmkit.release import load_tags
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.toml_text import toml_string

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
    '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
)
FR = "Release-1.0.0-FR-B2"
ER = "Release-1.0.0-ER-B1"


def workspace(folder: Path) -> settings_module.Settings:
    (folder / "settings.toml").write_text(WORKSPACE)
    store.create(folder)
    return settings_module.load(folder)


def tags(folder: Path) -> dict[str, tuple[object, ...]]:
    with store.connect(folder) as db:
        return {
            row[0]: row[1:]
            for row in db.execute(
                "SELECT name, repository, commit_id, annotated, tagged_by, tagged_at, message"
                " FROM tag"
            )
        }


def reached(folder: Path, tag: str) -> int:
    with store.connect(folder) as db:
        return int(
            db.execute("SELECT COUNT(*) FROM tag_commit WHERE tag = ?", (tag,)).fetchone()[0]
        )


def test_load_writes_a_row_per_tag_and_a_row_per_commit_it_reaches(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    report = load_tags.load(s, FakeReader(), tmp_path, dry_run=False)
    assert report.read == {"tag": 3}
    assert report.new == {"tag": 3, "tag_commit": 15 + 5 + 1}
    assert set(tags(tmp_path)) == {FR, ER, "scratch"}
    assert (reached(tmp_path, FR), reached(tmp_path, ER), reached(tmp_path, "scratch")) == (
        15,
        5,
        1,
    )
    assert not report.flagged()


def test_an_annotated_tag_has_its_tagger_time_and_message_and_marks_the_peeled_commit(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    load_tags.load(s, FakeReader(), tmp_path, dry_run=False)
    repository, commit, annotated, by, at, message = tags(tmp_path)[FR]
    assert repository == "Example-Project" and str(commit).startswith("6bc31dc5")
    assert (annotated, by, at, message) == (1, "Fen", "2026-10-11T09:00:00", "Post release")


def test_a_lightweight_tag_has_its_creator_and_the_tagged_commits_time(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    load_tags.load(s, FakeReader(), tmp_path, dry_run=False)
    _, commit, annotated, by, at, message = tags(tmp_path)[ER]
    assert str(commit).startswith("3d27766f") and annotated == 0
    assert by == "cm-lead" and at == "2026-10-10T23:26:52Z" and message is None


def test_a_second_load_writes_no_row_and_reads_no_commit_list(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_tags.load(s, reader, tmp_path, dry_run=False)
    reader.calls.clear()
    report = load_tags.load(s, reader, tmp_path, dry_run=False)
    assert report.new == {"tag": 0, "tag_commit": 0}
    assert reader.calls == ["tags"]


def test_a_moved_tag_is_named_and_its_row_and_commits_are_replaced(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_tags.load(s, reader, tmp_path, dry_run=False)
    start = reader.code_tags["commits"]["scratch"][0]
    reader.code_tags["refs"][1]["objectId"] = start
    reader.code_tags["commits"][ER] = [start]
    report = load_tags.load(s, reader, tmp_path, dry_run=False)
    assert report.moved == [ER] and report.flagged()
    assert tags(tmp_path)[ER][1] == start and reached(tmp_path, ER) == 1


def test_a_tag_absent_from_the_server_is_named_once_and_leaves_the_store(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    load_tags.load(s, reader, tmp_path, dry_run=False)
    reader.code_tags["refs"] = reader.code_tags["refs"][:2]
    report = load_tags.load(s, reader, tmp_path, dry_run=False)
    assert report.absent == ["scratch"] and report.flagged()
    with store.connect(tmp_path) as db:
        assert db.execute("select count(*) from tag where name = 'scratch'").fetchone() == (0,)
        assert db.execute("select count(*) from tag_commit where tag = 'scratch'").fetchone() == (
            0,
        )
    again = load_tags.load(s, reader, tmp_path, dry_run=False)
    assert again.absent == [] and not again.flagged()


def test_a_dry_run_reports_and_leaves_the_store_as_it_was(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    report = load_tags.load(s, FakeReader(), tmp_path, dry_run=True)
    assert report.new["tag"] == 3 and report.dry_run
    assert tags(tmp_path) == {}
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM load_run").fetchone()[0] == 0


def test_a_load_records_its_run_and_the_text_has_the_two_tag_lines(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    report = load_tags.load(s, FakeReader(), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT loader, dry_run FROM load_run").fetchall() == [("tags", 0)]
    lines = load_tags.text(report).splitlines()
    assert lines[0].startswith("Load tags, ")
    assert lines[1:] == [
        "Read: tag 3",
        "New: tag 3, tag_commit 21",
        "Moved tags: none",
        "Absent from the server: none",
    ]


def test_the_load_run_keeps_what_the_load_read_and_wrote(tmp_path: Path) -> None:
    import json

    s = workspace(tmp_path)
    load_tags.load(s, FakeReader(), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        counts = json.loads(db.execute("SELECT counts FROM load_run").fetchone()[0])
    assert counts == {"read": {"tag": 3}, "new": {"tag": 3, "tag_commit": 21}}


FURTHER = '\n[code.repositories]\n"History" = "line-a"\n'
FIRST = "1" * 40


def two(folder: Path, tag: str = "1.0") -> tuple[settings_module.Settings, FakeReader]:
    """A workspace with the repository History beside the code section's, a tag on its commit."""
    (folder / "settings.toml").write_text(WORKSPACE + FURTHER)
    store.create(folder)
    reader = FakeReader()
    reader.repositories["History"] = {
        "commits": [{"commitId": FIRST, "committer": {"date": "2019-05-01T10:00:00Z"}}],
        "tags": {
            "refs": [{"name": f"refs/tags/{tag}", "objectId": FIRST}],
            "commits": {tag: [FIRST]},
        },
    }
    return settings_module.load(folder), reader


def test_a_tag_another_repository_has_is_not_read_as_absent(tmp_path: Path) -> None:
    s, reader = two(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute("INSERT INTO tag VALUES ('1.0', 'History', ?, 0, NULL, NULL, NULL)", (FIRST,))
        db.commit()
    result = load_tags.load(s, reader, tmp_path, dry_run=False)
    assert (result.absent, tags(tmp_path).get("1.0", (None,))[0]) == ([], "History")


def test_each_repositorys_tags_are_kept_with_the_repository_they_came_from(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    load_tags.load(s, reader, tmp_path, dry_run=False)
    held = sorted((name, row[0]) for name, row in tags(tmp_path).items())
    assert held == sorted(
        [(name, "Example-Project") for name in (FR, ER, "scratch")] + [("1.0", "History")]
    )
    with store.connect(tmp_path) as db:
        reached = db.execute("SELECT commit_id FROM tag_commit WHERE tag = '1.0'").fetchall()
    assert reached == [(FIRST,)]


def test_with_more_than_one_repository_the_report_names_each_ones_tags_and_adds_up_the_tags_added(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    result = load_tags.load(s, reader, tmp_path, dry_run=False)
    # the code section's three tags reach 21 commits, History's one reaches its one
    assert (result.read, result.new) == (
        {"tag in Example-Project": 3, "tag in History": 1},
        {"tag": 4, "tag_commit": 21 + 1},
    )


def test_a_tag_name_two_repositories_have_is_refused_with_the_store_unchanged(
    tmp_path: Path,
) -> None:
    from cmkit.errors import Failure

    s, reader = two(tmp_path, tag="scratch")
    with store.connect(tmp_path) as db:
        before = [
            db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("tag", "tag_commit", "load_run")
        ]
    with pytest.raises(Exception) as refused:
        load_tags.load(s, reader, tmp_path, dry_run=False)
    assert (type(refused.value), str(refused.value)) == (
        Failure,
        "The tag scratch is in Example-Project and in History;"
        " give the tag a name no other repository has",
    )
    with store.connect(tmp_path) as db:
        after = [
            db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("tag", "tag_commit", "load_run")
        ]
    assert after == before


def test_a_tag_absent_from_the_code_sections_repository_is_named_absent_beside_a_further_one(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    load_tags.load(s, reader, tmp_path, dry_run=False)
    reader.code_tags["refs"] = [
        r for r in reader.code_tags["refs"] if r["name"] != "refs/tags/scratch"
    ]
    result = load_tags.load(s, reader, tmp_path, dry_run=False)
    assert (result.absent, "scratch" in tags(tmp_path), result.flagged()) == (
        ["scratch"],
        False,
        True,
    )


def test_a_tag_moved_from_a_further_repository_to_the_code_sections_is_named_moved(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    load_tags.load(s, reader, tmp_path, dry_run=False)
    commit = reader.code_commits[0]["commitId"]
    reader.repositories["History"]["tags"] = {"refs": [], "commits": {}}
    reader.code_tags["refs"].append({"name": "refs/tags/1.0", "objectId": commit})
    reader.code_tags["commits"]["1.0"] = [commit]
    try:
        result = load_tags.load(s, reader, tmp_path, dry_run=False)
        outcome: object = (result.moved, result.absent, tags(tmp_path)["1.0"][0])
    except Exception as error:
        outcome = type(error).__name__
    assert outcome == (["1.0"], [], "Example-Project")
    with store.connect(tmp_path) as db:
        reached = db.execute("SELECT commit_id FROM tag_commit WHERE tag = '1.0'").fetchall()
    assert reached == [(commit,)]


def test_a_tag_absent_from_each_repository_is_named_absent_in_order_and_taken_out(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    load_tags.load(s, reader, tmp_path, dry_run=False)
    reader.code_tags["refs"] = [
        r for r in reader.code_tags["refs"] if r["name"] != "refs/tags/scratch"
    ]
    reader.repositories["History"]["tags"] = {"refs": [], "commits": {}}
    result = load_tags.load(s, reader, tmp_path, dry_run=False)
    assert (result.absent, sorted(set(tags(tmp_path)) & {"1.0", "scratch"})) == (
        ["1.0", "scratch"],
        [],
    )


def test_a_tag_moved_between_repositories_is_counted_moved_and_not_added(tmp_path: Path) -> None:
    s, reader = two(tmp_path)
    load_tags.load(s, reader, tmp_path, dry_run=False)
    commit = reader.code_commits[0]["commitId"]
    reader.repositories["History"]["tags"] = {"refs": [], "commits": {}}
    reader.code_tags["refs"].append({"name": "refs/tags/1.0", "objectId": commit})
    reader.code_tags["commits"]["1.0"] = [commit]
    result = load_tags.load(s, reader, tmp_path, dry_run=False)
    assert (result.moved, result.new["tag"]) == (["1.0"], 0)


def test_the_repository_retyped_in_other_capitals_moves_no_tag_and_respells_the_tags(
    tmp_path: Path,
) -> None:
    load_tags.load(workspace(tmp_path), FakeReader(), tmp_path, dry_run=False)
    (tmp_path / "settings.toml").write_text(
        WORKSPACE.replace('= "Example-Project"\ni', '= "example-project"\ni')
    )
    reader = FakeReader()
    report = load_tags.load(settings_module.load(tmp_path), reader, tmp_path, dry_run=False)
    assert (report.moved, report.absent, report.new) == ([], [], {"tag": 0, "tag_commit": 0})
    assert {kept[0] for kept in tags(tmp_path).values()} == {"example-project"}
    assert reader.calls == ["tags"]


def test_a_tag_of_the_one_repository_renamed_is_relabeled_and_neither_moved_nor_added(
    tmp_path: Path,
) -> None:
    load_tags.load(workspace(tmp_path), FakeReader(), tmp_path, dry_run=False)
    (tmp_path / "settings.toml").write_text(
        WORKSPACE.replace('repository = "Example-Project"', 'repository = "Renamed"')
    )
    report = load_tags.load(settings_module.load(tmp_path), FakeReader(), tmp_path, False)
    assert (report.moved, report.new) == ([], {"tag": 0, "tag_commit": 0})
    assert {kept[0] for kept in tags(tmp_path).values()} == {"Renamed"}


def test_a_tag_of_a_repository_not_named_read_on_another_commit_is_named_moved(
    tmp_path: Path,
) -> None:
    load_tags.load(workspace(tmp_path), FakeReader(), tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute(
            "UPDATE tag SET repository = 'Gone', commit_id = ? WHERE name = ?", ("9" * 40, ER)
        )
        db.commit()
    report = load_tags.load(settings_module.load(tmp_path), FakeReader(), tmp_path, False)
    assert report.moved == [ER]


def test_a_tag_read_from_another_named_repository_on_the_same_commit_is_named_moved(
    tmp_path: Path,
) -> None:
    s, reader = two(tmp_path)
    load_tags.load(s, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE tag SET repository = 'History' WHERE name = ?", (ER,))
        db.commit()
    report = load_tags.load(s, reader, tmp_path, dry_run=False)
    assert ER in report.moved


def _clone_with_tag(folder: Path, name: str, when: str) -> Path:
    import os
    import subprocess

    clone = folder / "clone"
    clone.mkdir()
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Fen",
        "GIT_AUTHOR_EMAIL": "f@x",
        "GIT_COMMITTER_NAME": "Fen",
        "GIT_COMMITTER_EMAIL": "f@x",
        "GIT_COMMITTER_DATE": when,
        "GIT_AUTHOR_DATE": when,
    }
    for argv in (
        ["init", "-q"],
        ["commit", "-q", "--allow-empty", "-m", "c"],
        ["tag", "-a", name, "-m", "Post release"],
    ):
        subprocess.run(["git", "-C", str(clone), *argv], check=True, env=env)
    return clone


def test_an_annotated_tags_time_with_no_zone_is_made_utc_from_the_clone(tmp_path: Path) -> None:
    clone = _clone_with_tag(tmp_path, FR, "2026-10-11T09:00:00-05:00")
    (tmp_path / "settings.toml").write_text(WORKSPACE + f"clone = {toml_string(clone)}\n")
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    load_tags.load(s, FakeReader(), tmp_path, dry_run=False)
    assert tags(tmp_path)[FR][4] == "2026-10-11T14:00:00Z"


def test_without_a_clone_an_annotated_tags_time_with_no_zone_lists_as_local(
    tmp_path: Path,
) -> None:
    from cmkit.release import listing

    s = workspace(tmp_path)
    load_tags.load(s, FakeReader(), tmp_path, dry_run=False)
    by = {r["Tag"]: r for r in listing.rows(s, tmp_path).rows}
    assert by[FR]["Tagged at"] == "2026-10-11T09:00:00 local"
    assert by[ER]["Tagged at"].endswith("Z")


def test_the_tag_load_keeps_each_linked_work_items_earliest_delivering_release(
    tmp_path: Path,
) -> None:
    from tests.unit.status_store import loaded

    loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        rows = dict(db.execute("SELECT work_item_id, tag FROM work_item_release").fetchall())
        kept = db.execute(
            "SELECT repository, tagged_at FROM work_item_release WHERE work_item_id = 222"
        ).fetchone()
        tagged = db.execute(
            "SELECT repository, tagged_at FROM tag WHERE name = 'Release-1.0.0-ER-B1'"
        ).fetchone()
    assert rows == {
        217: "Release-1.0.0-FR-B2",
        218: "Release-1.0.0-FR-B2",
        221: "Release-1.0.0-FR-B2",
        222: "Release-1.0.0-ER-B1",
        223: "Release-1.0.0-ER-B1",
    }
    assert kept == tagged


def test_a_work_item_delivers_through_its_pull_requests_commits_and_merge_commit() -> None:
    from cmkit.change.rule import PullRequest

    prs = {
        1: PullRequest(1, "completed", "m1", False, [10]),
        2: PullRequest(2, "active", "m2", False, [11]),
        3: PullRequest(3, "completed", None, False, [12]),
    }
    brought = {1: ["c1"], 2: ["c2"], 3: ["c3"]}
    reach = {"R-1": {"m1"}, "R-2": {"m1", "c3", "c4"}}
    assert load_tags.deliveries(prs, brought, reach) == {10: "R-1", 12: "R-2"}


def test_each_repositorys_tags_are_read_with_that_repositorys_own_clone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "Demo"\nnetwork = "north"\n'
        '[work_tracking]\ncollection = "http://server/DefaultCollection"\n'
        'project = "Example-Project"\n'
        '[code]\ndefault = "Example-Project"\n'
        '[code.repositories."Example-Project"]\nintegration_branch = "DevMaster"\n'
        'clone = "clones/Example"\n'
        '[code.repositories.History]\nintegration_branch = "line-a"\nclone = "clones/History"\n'
    )
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    reader = FakeReader()
    reader.repositories["History"] = {
        "commits": [{"commitId": FIRST, "committer": {"date": "2019-05-01T10:00:00Z"}}],
        "tags": {
            "refs": [{"name": "refs/tags/1.0", "objectId": FIRST}],
            "commits": {"1.0": [FIRST]},
        },
    }
    seen: dict[str, str] = {}
    original = load_tags._write

    def spy(db: Any, rd: Any, project: str, repository: str, *rest: Any) -> Any:
        seen[repository] = str(rest[-1]).replace("\\", "/")
        return original(db, rd, project, repository, *rest)

    monkeypatch.setattr(load_tags, "_write", spy)
    load_tags.load(s, reader, tmp_path, dry_run=False)
    assert seen == {
        "Example-Project": f"{tmp_path.as_posix()}/clones/Example",
        "History": f"{tmp_path.as_posix()}/clones/History",
    }


def test_a_tag_name_repositories_of_two_projects_have_is_refused_naming_both_projects(
    tmp_path: Path,
) -> None:
    import dataclasses

    from cmkit.errors import Failure

    s, reader = two(tmp_path, tag="scratch")
    across = dataclasses.replace(
        s, repository_projects={"Example-Project": "Example-Project", "History": "Other"}
    )
    with pytest.raises(Failure) as refused:
        load_tags.load(across, reader, tmp_path, dry_run=False)
    assert str(refused.value) == (
        "The tag scratch is in Example-Project of Example-Project and in History of Other;"
        " give the tag a name no other repository has"
    )
