"""A commit's line counts, read from a clone with Git."""

import re
import subprocess
from pathlib import Path

import pytest

from cmkit.record import numstat

NAME = ["-c", "user.name=Mara Vey", "-c", "user.email=mara@example.com"]


def git(folder: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(folder), *args], check=True, capture_output=True, text=True
    )
    return done.stdout.strip()


def commit(folder: Path, message: str) -> str:
    git(folder, "add", "-A")
    git(folder, *NAME, "commit", "-qm", message)
    return git(folder, "rev-parse", "HEAD")


@pytest.fixture
def origin(tmp_path: Path) -> tuple[Path, list[str]]:
    """A repository with three commits: files added, then changed with a rename and a binary."""
    folder = tmp_path / "origin"
    folder.mkdir()
    git(folder, "init", "-q", "-b", "main")
    (folder / "src").mkdir()
    (folder / "src" / "old.py").write_text("".join(f"{n}\n" for n in range(20)))
    (folder / "src" / "query.sql").write_text("select 1;\nselect 2;\nselect 3;\n")
    (folder / "logo.bin").write_bytes(b"\x00\x01binary")
    first = commit(folder, "add")
    (folder / "src" / "kept").mkdir()
    git(folder, "mv", "src/old.py", "src/kept/new.py")
    with (folder / "src" / "kept" / "new.py").open("a") as handle:
        handle.write("20\n")
    (folder / "src" / "query.sql").write_text("select 1;\n")
    (folder / "logo.bin").write_bytes(b"\x00\x02binary")
    second = commit(folder, "change")
    (folder / "notes.txt").write_text("one\ntwo\n")
    third = commit(folder, "notes")
    git(folder, "config", "uploadpack.allowAnySHA1InWant", "true")
    return folder, [first, second, third]


def test_the_counts_of_a_commit_that_adds_files(origin: tuple[Path, list[str]]) -> None:
    folder, (first, _, _) = origin
    assert numstat.counts(folder, first, None) == {
        "src/old.py": numstat.Count(20, 0),
        "src/query.sql": numstat.Count(3, 0),
        "logo.bin": numstat.Count(None, None),
    }


def test_a_renamed_files_counts_are_under_its_new_path_and_a_binary_has_none(
    origin: tuple[Path, list[str]],
) -> None:
    folder, (_, second, _) = origin
    assert numstat.counts(folder, second, None) == {
        "src/kept/new.py": numstat.Count(1, 0),
        "src/query.sql": numstat.Count(0, 2),
        "logo.bin": numstat.Count(None, None),
    }


def test_a_commit_the_clone_lacks_is_fetched_from_its_origin_and_counted(
    origin: tuple[Path, list[str]], tmp_path: Path
) -> None:
    folder, (first, _, _) = origin
    clone = tmp_path / "clone"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", f"file://{folder}", str(clone)], check=True
    )
    assert numstat.counts(clone, first, None) == {
        "src/old.py": numstat.Count(20, 0),
        "src/query.sql": numstat.Count(3, 0),
        "logo.bin": numstat.Count(None, None),
    }


def test_a_commit_the_origin_does_not_give_is_none(
    origin: tuple[Path, list[str]], tmp_path: Path
) -> None:
    folder, _ = origin
    assert numstat.counts(folder, "1" * 40, None) is None


def test_a_folder_that_is_not_a_git_repository_is_refused_naming_it(tmp_path: Path) -> None:
    with pytest.raises(
        numstat.NotAClone, match=f"code.clone {re.escape(str(tmp_path))} is not a Git repository"
    ):
        numstat.check(tmp_path)


def test_a_merge_commits_counts_are_its_changes_from_its_first_parent(
    origin: tuple[Path, list[str]],
) -> None:
    folder, _ = origin
    git(folder, "checkout", "-q", "-b", "feature")
    (folder / "feature.py").write_text("a\nb\n")
    commit(folder, "feature")
    git(folder, "checkout", "-q", "main")
    git(folder, *NAME, "merge", "-q", "--no-ff", "-m", "merge", "feature")
    merge = git(folder, "rev-parse", "HEAD")
    assert numstat.counts(folder, merge, None) == {"feature.py": numstat.Count(2, 0)}


def test_a_commit_at_the_edge_of_a_shallow_clone_is_counted_against_its_parent(
    origin: tuple[Path, list[str]], tmp_path: Path
) -> None:
    folder, (_, _, third) = origin
    clone = tmp_path / "shallow"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", f"file://{folder}", str(clone)], check=True
    )
    assert numstat.counts(clone, third, None) == {"notes.txt": numstat.Count(2, 0)}


def test_a_commit_whose_parent_the_clone_cannot_get_is_none(
    origin: tuple[Path, list[str]], tmp_path: Path
) -> None:
    folder, (_, _, third) = origin
    clone = tmp_path / "cut-off"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", f"file://{folder}", str(clone)], check=True
    )
    git(clone, "remote", "set-url", "origin", str(tmp_path / "gone"))
    assert numstat.counts(clone, third, None) is None


def test_a_commits_diff_is_against_its_first_parent_for_the_paths_given_with_full_context(
    origin: tuple[Path, list[str]],
) -> None:
    folder, (_, second, _) = origin
    shown = numstat.shown(folder, second, None, ["src/query.sql"])
    assert shown is not None
    assert shown.startswith("diff --git a/src/query.sql b/src/query.sql")
    assert " select 1;\n-select 2;\n-select 3;\n" in shown
    assert "logo.bin" not in shown and "new.py" not in shown


def test_a_commit_that_changed_no_file_under_the_paths_has_an_empty_diff(
    origin: tuple[Path, list[str]],
) -> None:
    folder, (_, _, third) = origin
    assert numstat.shown(folder, third, None, ["src"]) == ""


def test_a_merge_commits_diff_is_what_it_brought_from_its_first_parent(
    origin: tuple[Path, list[str]],
) -> None:
    folder, _ = origin
    git(folder, "checkout", "-q", "-b", "feature")
    (folder / "src" / "added.sql").write_text("CREATE TABLE T (A int);\n")
    commit(folder, "feature")
    git(folder, "checkout", "-q", "main")
    git(folder, *NAME, "merge", "-q", "--no-ff", "-m", "merge", "feature")
    merge = git(folder, "rev-parse", "HEAD")
    shown = numstat.shown(folder, merge, None, ["src"])
    assert shown is not None and "+CREATE TABLE T (A int);" in shown
    assert "query.sql" not in shown


def test_the_diff_of_a_commit_whose_parent_the_clone_cannot_get_is_none(
    origin: tuple[Path, list[str]], tmp_path: Path
) -> None:
    folder, (_, _, third) = origin
    clone = tmp_path / "cut-off"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", f"file://{folder}", str(clone)], check=True
    )
    git(clone, "remote", "set-url", "origin", str(tmp_path / "gone"))
    assert numstat.shown(clone, third, None, ["notes.txt"]) is None


def test_the_script_paths_of_a_folder_give_the_diff_of_its_sql_files_alone(tmp_path: Path) -> None:
    from cmkit.release import design

    folder = tmp_path / "repo"
    (folder / "db" / "tables").mkdir(parents=True)
    git(folder, "init", "-q", "-b", "main")
    (folder / "db" / "keep.sql").write_text("select 0;\n")
    first = commit(folder, "start")
    (folder / "db" / "tables" / "route.SQL").write_text("create table route (id int);\n")
    (folder / "db" / "notes.txt").write_text("create table note (id int);\n")
    (folder / "other.sql").write_text("create table other (id int);\n")
    second = commit(folder, "scripts")
    assert first != second
    paths = design.script_paths(["db/"])
    assert paths == [":(glob,icase)db/**/*.sql"]
    shown = numstat.shown(folder, second, None, paths)
    assert shown is not None and "create table route" in shown
    assert "notes.txt" not in shown and "other.sql" not in shown
