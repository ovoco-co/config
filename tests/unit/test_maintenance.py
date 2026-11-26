from dataclasses import replace
from pathlib import Path

from cmkit import settings as settings_module
from cmkit.record import load_code, load_work_items
from cmkit.release import audit
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import WORKSPACE

HOTFIX = "f" * 40
FINAL = "Release-1.0.0-FR-B1"
MAINTENANCE = "Release-1.0.1-FR-B1"


def pull(reader: FakeReader, number: int, source: str, target: str) -> dict[str, object]:
    return {
        **reader.code_pull_requests[0],
        "pullRequestId": number,
        "status": "completed",
        "sourceRefName": f"refs/heads/{source}",
        "targetRefName": f"refs/heads/{target}",
        "lastMergeCommit": {"commitId": HOTFIX},
    }


ONE = 'release_branch = "main"\n'
SEVERAL = '[branching]\nrelease_branches = ["test", "release/*"]\n'


def released(
    folder: Path, reader: FakeReader, lines: str = ONE, main: str = "main"
) -> settings_module.Settings:
    """Load a store whose release branch has a hotfix that change 216's pull request brought."""
    (folder / "settings.toml").write_text(WORKSPACE + lines)
    store.create(folder)
    settings = settings_module.load(folder)
    hotfix = {**reader.code_commits[0], "commitId": HOTFIX, "comment": "Fix the route"}
    reader.branch_commits[main] = [hotfix]
    reader.branch_pull_requests[main] = [pull(reader, 801, "hotfix-1", main)]
    if main != "main":
        reader.branch_commits["test"] = []
        reader.branch_pull_requests["test"] = []
    reader.code_pr_commits["801"] = [HOTFIX]
    reader.code_links["801"] = ["216"]
    load_work_items.load(settings, reader, folder, dry_run=False)
    load_code.load(settings, reader, folder, dry_run=False)
    shared = [str(c["commitId"]) for c in reader.code_commits]
    with store.connect(folder) as db:
        db.executemany(
            "INSERT INTO tag (name, repository, commit_id, tagged_at) VALUES (?,?,?,?)",
            [
                (FINAL, "Example-Project", shared[0], "2026-10-12T09:00:00Z"),
                (MAINTENANCE, "Example-Project", HOTFIX, "2026-10-14T09:00:00Z"),
            ],
        )
        db.execute(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run)"
            " VALUES ('tags', 'T', '2026-10-14T10:00:00Z', '{}', 0)"
        )
        db.executemany(
            "INSERT INTO tag_commit (tag, commit_id) VALUES (?,?)",
            [(FINAL, c) for c in shared] + [(MAINTENANCE, c) for c in [*shared, HOTFIX]],
        )
        db.commit()
    return settings


def test_a_hotfix_on_the_release_branch_reads_not_merged_back_until_its_change_is(
    tmp_path: Path,
) -> None:
    reader = FakeReader()
    settings = released(tmp_path, reader)
    report = audit.rows(settings, tmp_path, MAINTENANCE, None)
    assert report.since == FINAL
    [row] = report.rows
    assert (row["Commit"], row["Pull request"], row["Change"], row["Status"]) == (
        HOTFIX[:8],
        801,
        216,
        audit.NOT_MERGED_BACK,
    )
    assert report.result == "fail"
    reader.code_pull_requests.append(pull(reader, 802, "main", "DevMaster"))
    reader.code_links["802"] = ["216"]
    load_code.load(settings, reader, tmp_path, dry_run=False)
    [row] = audit.rows(settings, tmp_path, MAINTENANCE, None).rows
    assert row["Status"] == "authorized"


def test_without_a_release_branch_the_hotfix_reads_off_branch(tmp_path: Path) -> None:
    reader = FakeReader()
    settings = released(tmp_path, reader)
    loaded = settings_module.load(tmp_path)
    own = {r: replace(lines, release_branch="") for r, lines in loaded.repository_lines.items()}
    plain = replace(loaded, release_branch="", repository_lines=own)
    [row] = audit.rows(plain, tmp_path, MAINTENANCE, None).rows
    assert row["Status"] == audit.OFF_BRANCH
    assert settings.release_branch == "main"


def test_the_contents_leave_out_the_links_of_a_promotion_into_the_release_branch(
    tmp_path: Path,
) -> None:
    from cmkit.release import contents

    reader = FakeReader()
    settings = released(tmp_path, reader)
    promotion = pull(reader, 803, "DevMaster", "main")
    reader.branch_pull_requests["main"].append(promotion)
    reader.code_pr_commits["803"] = [HOTFIX]
    reader.code_links["803"] = ["217", "223"]
    load_code.load(settings, reader, tmp_path, dry_run=False)
    found = contents.rows(settings, tmp_path, MAINTENANCE, None)
    assert [r["Change"] for r in found.rows] == [216]


def test_a_merge_back_adds_no_change_to_the_release_its_commits_came_from(
    tmp_path: Path,
) -> None:
    from cmkit.release import contents

    reader = FakeReader()
    settings = released(tmp_path, reader)
    shared = str(reader.code_commits[0]["commitId"])
    reader.code_pull_requests.append(pull(reader, 805, "main", "DevMaster"))
    reader.code_pr_commits["805"] = [HOTFIX, shared]
    reader.code_links["805"] = ["216"]
    load_code.load(settings, reader, tmp_path, dry_run=False)
    final = contents.rows(settings, tmp_path, FINAL, None)
    assert 216 not in [r["Change"] for r in final.rows]
    assert [r["Change"] for r in contents.rows(settings, tmp_path, MAINTENANCE, None).rows] == [216]


def test_a_promotion_leaves_the_integration_branchs_commits_judged_as_before(
    tmp_path: Path,
) -> None:
    from cmkit.change import listing

    reader = FakeReader()
    settings = released(tmp_path, reader)
    before = {r["Commit"]: r["Status"] for r in listing.rows(settings, tmp_path)}
    shared = [str(c["commitId"]) for c in reader.code_commits]
    promotion = {
        **pull(reader, 803, "DevMaster", "main"),
        "lastMergeCommit": {"commitId": "e" * 40},
    }
    reader.branch_pull_requests["main"].append(promotion)
    reader.code_pr_commits["803"] = shared
    reader.code_links["803"] = ["217", "223"]
    load_code.load(settings, reader, tmp_path, dry_run=False)
    after = {r["Commit"]: r["Status"] for r in listing.rows(settings, tmp_path)}
    assert after == before and "unapproved" in before.values()


def test_a_promotions_merge_commit_reads_promotion_and_passes(tmp_path: Path) -> None:
    from cmkit.change import listing

    reader = FakeReader()
    settings = released(tmp_path, reader)
    merge = "e" * 40
    reader.branch_commits["main"].append({**reader.code_commits[0], "commitId": merge})
    promotion = {**pull(reader, 803, "DevMaster", "main"), "lastMergeCommit": {"commitId": merge}}
    reader.branch_pull_requests["main"].append(promotion)
    reader.code_pr_commits["803"] = [str(c["commitId"]) for c in reader.code_commits]
    reader.code_links["803"] = ["217", "218"]
    load_code.load(settings, reader, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("INSERT INTO tag_commit (tag, commit_id) VALUES (?,?)", (MAINTENANCE, merge))
        db.commit()
    rows = {
        r["Commit"]: r["Status"] for r in audit.rows(settings, tmp_path, MAINTENANCE, None).rows
    }
    assert rows[merge[:8]] == listing.PROMOTION
    assert listing.PROMOTION in listing.PASSING


def test_a_hotfix_on_one_of_several_release_branches_reads_not_merged_back_until_its_change_is(
    tmp_path: Path,
) -> None:
    reader = FakeReader()
    settings = released(tmp_path, reader, SEVERAL, "release/1.0")
    [row] = audit.rows(settings, tmp_path, MAINTENANCE, None).rows
    assert (row["Pull request"], row["Status"]) == (801, audit.NOT_MERGED_BACK)
    reader.code_pull_requests.append(pull(reader, 802, "release/1.0", "DevMaster"))
    reader.code_links["802"] = ["216"]
    load_code.load(settings, reader, tmp_path, dry_run=False)
    [row] = audit.rows(settings, tmp_path, MAINTENANCE, None).rows
    assert row["Status"] == "authorized"


def test_a_promotion_from_one_release_branch_into_another_is_no_change_and_no_hotfix(
    tmp_path: Path,
) -> None:
    from cmkit.release import contents

    reader = FakeReader()
    settings = released(tmp_path, reader, SEVERAL, "release/1.0")
    reader.branch_pull_requests["release/1.0"].append(pull(reader, 803, "test", "release/1.0"))
    reader.code_pr_commits["803"] = [HOTFIX]
    reader.code_links["803"] = ["217", "223"]
    load_code.load(settings, reader, tmp_path, dry_run=False)
    assert [r["Change"] for r in contents.rows(settings, tmp_path, MAINTENANCE, None).rows] == [216]
    [row] = audit.rows(settings, tmp_path, MAINTENANCE, None).rows
    assert (row["Pull request"], row["Status"]) == (801, audit.NOT_MERGED_BACK)


def test_a_tags_commit_on_a_branch_no_release_item_fits_reads_off_branch(tmp_path: Path) -> None:
    reader = FakeReader()
    settings = released(tmp_path, reader, '[branching]\nrelease_branches = ["lts"]\n', "side")
    [row] = audit.rows(settings, tmp_path, MAINTENANCE, None).rows
    assert row["Status"] == audit.OFF_BRANCH


def test_the_release_status_names_the_branch_the_tags_commit_is_on(tmp_path: Path) -> None:
    from cmkit.release import shipping

    reader = FakeReader()
    settings = released(tmp_path, reader, SEVERAL, "release/1.0")
    by = {r["Check"]: r for r in shipping.status(settings, tmp_path, MAINTENANCE)}
    assert (by["Branch"]["State"], by["Branch"]["Detail"]) == ("release/1.0", "release branch")
    by = {r["Check"]: r for r in shipping.status(settings, tmp_path, FINAL)}
    assert (by["Branch"]["State"], by["Branch"]["Detail"]) == ("DevMaster", "integration branch")
    with store.connect(tmp_path) as db:
        db.execute('UPDATE "commit" SET branch = ? WHERE id = ?', ("side", HOTFIX))
    by = {r["Check"]: r for r in shipping.status(settings, tmp_path, MAINTENANCE)}
    assert (by["Branch"]["State"], by["Branch"]["Detail"]) == ("side", "off branch")
    assert not shipping.blocked([by["Branch"]])


def test_a_release_item_that_fits_the_integration_branch_leaves_it_the_integration_branch(
    tmp_path: Path,
) -> None:
    reader = FakeReader()
    lines = '[branching]\nrelease_branches = ["test", "release/*", "Dev*"]\n'
    settings = released(tmp_path, reader, lines, "release/1.0")
    final = audit.rows(settings, tmp_path, FINAL, None)
    assert final.commits == len(reader.code_commits)
    assert audit.NOT_MERGED_BACK not in [r["Status"] for r in final.rows]
    reader.code_pull_requests.append(pull(reader, 802, "release/1.0", "DevMaster"))
    reader.code_links["802"] = ["216"]
    read = load_code.load(settings, reader, tmp_path, dry_run=False).read
    assert "commit on DevMaster" not in read
    [row] = audit.rows(settings, tmp_path, MAINTENANCE, None).rows
    assert row["Status"] == "authorized"
