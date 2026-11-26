"""The faults a second reading of the release branch and repository work found."""

import json
from pathlib import Path
from typing import Any

import pytest

from cmkit import ado, branching, cli
from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.record import load_code, load_work_items
from cmkit.release import audit, contents, shipping
from cmkit.status import changes
from cmkit.store import store
from tests.fakes import FakeReader

SERVER = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\n'
    'project = "Example-Project"\n'
)
TWO = (
    SERVER + '[code]\ndefault = "Example-Project"\n'
    '[code.repositories."Example-Project"]\nintegration_branch = "DevMaster"\n'
    '[code.repositories.Tools]\nintegration_branch = "trunk"\n'
)
ON_TRUNK, HOTFIX, MERGE = "1" * 40, "f" * 40, "e" * 40
TOOLS_TAG = "Tools-1.0.1"


def _settings(folder: Path, body: str) -> settings_module.Settings:
    (folder / "settings.toml").write_text(body)
    store.create(folder)
    return settings_module.load(folder)


def test_a_branch_the_pattern_fits_outside_its_brackets_names_no_work_item() -> None:
    scheme = branching.Scheme((), (), "fix-([0-9]+)|[0-9]+-chore")
    assert scheme.work_item_of("12-chore") is None
    assert scheme.work_item_of("fix-12") == 12


def test_a_release_branch_two_repositories_have_is_counted_for_each_in_the_load_report(
    tmp_path: Path,
) -> None:
    lines = '[branching]\nrelease_branches = ["release/1.0", "old/*"]\n'
    settings = _settings(tmp_path, TWO + lines)
    reader = FakeReader()
    other = {**reader.code_commits[0], "commitId": "a" * 40}
    reader.repositories["Tools"] = {"commits": [other], "pull_requests": [], "branches": []}
    reader.branch_commits["release/1.0"] = []
    reader.branch_pull_requests["release/1.0"] = []
    read = load_code.load(settings, reader, tmp_path, dry_run=True).read
    assert read["commit on release/1.0 in Example-Project"] == 0
    assert read["commit on release/1.0 in Tools"] == 1
    assert read["release branch fitting old/* in Example-Project"] == 0
    assert read["release branch fitting old/* in Tools"] == 0
    assert "commit on release/1.0" not in read and "release branch fitting old/*" not in read


def _tools_release(folder: Path, lines: str = 'release_branches = ["release/*"]\n') -> None:
    """Fill the store with a release of Tools: a change, its promotion, and a hotfix.

    Pull request 900 brought change 216 to trunk, 903 promoted trunk into release/1.0, and
    901 brought a hotfix of change 216 to release/1.0. The tag is on the hotfix.
    """
    settings = _settings(folder, TWO + lines)
    load_work_items.load(settings, FakeReader(), folder, dry_run=False)
    commits = [
        (ON_TRUNK, "trunk", "2026-10-01T09:00:00Z"),
        (MERGE, "release/1.0", "2026-10-02T09:00:00Z"),
        (HOTFIX, "release/1.0", "2026-10-03T09:00:00Z"),
    ]
    pulls = [
        (900, "216", "trunk", ON_TRUNK),
        (901, "hotfix-1", "release/1.0", HOTFIX),
        (903, "trunk", "release/1.0", MERGE),
    ]
    with store.connect(folder) as db:
        db.executemany(
            'INSERT INTO "commit" VALUES (?,?,?,?,?,?,?,?,?)',
            [(c, "Tools", b, "Mara Vey", at, "Mara Vey", at, "", "Work") for c, b, at in commits],
        )
        db.executemany(
            "INSERT INTO pull_request (id, repository, status, title, source_branch,"
            " target_branch, merge_commit, bypass_policy) VALUES (?,?,?,?,?,?,?,0)",
            [
                (n, "Tools", "completed", "Work", source, target, m)
                for n, source, target, m in pulls
            ],
        )
        db.executemany(
            "INSERT INTO pull_request_work_item VALUES (?,?)", [(900, 216), (901, 216), (903, 217)]
        )
        db.executemany(
            "INSERT INTO pull_request_commit VALUES (?,?)",
            [(900, ON_TRUNK), (901, HOTFIX), (903, ON_TRUNK)],
        )
        db.execute(
            "INSERT INTO tag (name, repository, commit_id, tagged_at) VALUES (?,?,?,?)",
            (TOOLS_TAG, "Tools", HOTFIX, "2026-10-14T09:00:00Z"),
        )
        db.executemany(
            "INSERT INTO load_run (loader, started, finished, counts, dry_run)"
            " VALUES (?, 'T', '2026-10-14T10:00:00Z', '{}', 0)",
            [("code",), ("tags",)],
        )
        db.executemany(
            "INSERT INTO tag_commit (tag, commit_id) VALUES (?,?)",
            [(TOOLS_TAG, c) for c, _, _ in commits],
        )
        db.commit()


def test_a_promotion_in_a_repository_that_is_not_the_default_reads_promotion_in_its_audit(
    tmp_path: Path,
) -> None:
    _tools_release(tmp_path)
    settings = settings_module.load(tmp_path)
    rows = {r["Commit"]: r for r in audit.rows(settings, tmp_path, TOOLS_TAG, None).rows}
    assert rows[MERGE[:8]]["Status"] == listing.PROMOTION
    assert rows[HOTFIX[:8]]["Pull request"] == 901


def test_the_contents_of_a_release_of_another_repository_leave_out_its_promotions_links(
    tmp_path: Path,
) -> None:
    _tools_release(tmp_path)
    settings = settings_module.load(tmp_path)
    found = contents.rows(settings, tmp_path, TOOLS_TAG, None)
    assert [r["Change"] for r in found.rows] == [216]


OWN_APPROVERS = TWO.replace(
    'project = "Example-Project"\n', 'project = "Example-Project"\napprovers = ["cm-lead"]\n'
).replace(
    'integration_branch = "DevMaster"\n',
    'integration_branch = "DevMaster"\napprovers = ["Kim Roe"]\n',
)


def test_the_branch_list_of_a_named_repository_counts_that_repositorys_approvers(
    tmp_path: Path,
) -> None:
    _tools_release(tmp_path)
    settings = _settings(tmp_path, OWN_APPROVERS)
    assert settings.approvers == ["Kim Roe"] and settings.as_code("Tools").approvers == ["cm-lead"]
    [row] = listing.rows(settings, tmp_path, "Tools")
    assert (row["Change"], row["Status"], row["Approved by"]) == (216, "authorized", "cm-lead")
    by_name = {name: rows for name, _, rows in listing.each(settings, tmp_path)}
    assert [r["Status"] for r in by_name["Tools"]] == ["authorized"]


def test_the_audit_of_a_release_counts_the_approvers_of_the_tags_repository(
    tmp_path: Path,
) -> None:
    _tools_release(tmp_path)
    settings = _settings(tmp_path, OWN_APPROVERS + 'release_branches = ["release/*"]\n')
    rows = {r["Commit"]: r for r in audit.rows(settings, tmp_path, TOOLS_TAG, None).rows}
    assert rows[ON_TRUNK[:8]]["Status"] == "authorized"
    [change] = contents.rows(settings, tmp_path, TOOLS_TAG, None).rows
    assert (change["Change"], change["Approved by"]) == (216, "cm-lead")


def test_the_release_status_reads_the_branch_of_the_tags_own_repository(tmp_path: Path) -> None:
    _tools_release(tmp_path)
    settings = settings_module.load(tmp_path)
    at = "2026-10-03T09:00:00Z"
    with store.connect(tmp_path) as db:
        db.execute('DELETE FROM "commit" WHERE id = ?', (HOTFIX,))
        db.executemany(
            'INSERT INTO "commit" VALUES (?,?,?,?,?,?,?,?,?)',
            [
                (HOTFIX, name, branch, "Mara Vey", at, "Mara Vey", at, "", "Work")
                for name, branch in (("Example-Project", "DevMaster"), ("Tools", "release/1.0"))
            ],
        )
        db.commit()
    by = {r["Check"]: r for r in shipping.status(settings, tmp_path, TOOLS_TAG)}
    assert (by["Branch"]["State"], by["Branch"]["Detail"]) == ("release/1.0", "release branch")


def test_the_json_branch_list_leaves_out_a_repository_with_no_commit_and_lists_the_others(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _tools_release(tmp_path)
    capsys.readouterr()
    code = cli.main(["--workspace", str(tmp_path), "--json", "change", "list"])
    rows = json.loads(capsys.readouterr().out)
    assert code == 0
    assert [(r["Repository"], r["Branch"], r["Commit"]) for r in rows] == [
        ("Tools", "trunk", ON_TRUNK[:8])
    ]


def test_the_change_status_counts_no_commit_for_a_change_a_promotion_alone_links(
    tmp_path: Path,
) -> None:
    _tools_release(tmp_path)
    settings = settings_module.load(tmp_path)
    by = {r["Change"]: r for r in changes.rows(settings, tmp_path).rows}
    assert (by[216]["Pull requests"], by[216]["Commits"]) == (2, 1)
    assert (by[217]["Pull requests"], by[217]["Commits"]) == (0, 0)


class LacksTest(FakeReader):
    """A server whose repository has no branch named test, which it answers with a 404."""

    def commits(self, project: str, repository_id: str, branch: str) -> list[dict[str, Any]]:
        if branch == "test":
            raise ado.ServerError(
                "http://server/DefaultCollection answered 404 for http://server/commits:"
                " TF401175:The version descriptor <Branch: test > could not be resolved"
            )
        return super().commits(project, repository_id, branch)


def test_a_release_branch_named_outright_that_the_repository_lacks_is_a_line_and_no_failure(
    tmp_path: Path,
) -> None:
    lines = '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
    settings = _settings(
        tmp_path, SERVER + lines + '[branching]\nrelease_branches = ["test", "main"]\n'
    )
    reader = LacksTest()
    reader.branch_commits["main"] = []
    reader.branch_pull_requests["main"] = []
    read = load_code.load(settings, reader, tmp_path, dry_run=False).read
    assert read["release branch fitting test"] == 0
    assert read["commit on main"] == 0 and "commit on test" not in read
    assert "pull_requests test" not in reader.calls


def test_a_fault_other_than_a_missing_release_branch_still_stops_the_code_load(
    tmp_path: Path,
) -> None:
    class Down(FakeReader):
        def commits(self, project: str, repository_id: str, branch: str) -> list[dict[str, Any]]:
            if branch == "main":
                raise ado.ServerError("http://server/DefaultCollection answered 500 for a read")
            return super().commits(project, repository_id, branch)

    lines = '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
    settings = _settings(tmp_path, SERVER + lines + 'release_branch = "main"\n')
    with pytest.raises(ado.ServerError, match="answered 500"):
        load_code.load(settings, Down(), tmp_path, dry_run=False)
