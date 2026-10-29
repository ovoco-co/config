import subprocess
from pathlib import Path

import pytest

from cmkit import checksum
from cmkit import settings as settings_module
from cmkit.document import bundle
from cmkit.record import store

WORKSPACE = '[workspace]\nname = "Demo"\nnetwork = "north"\n'


def git(folder: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(folder), "-c", "user.name=T", "-c", "user.email=t@example.test", *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()


@pytest.fixture
def clone(tmp_path: Path) -> Path:
    folder = tmp_path / "clone"
    folder.mkdir()
    git(folder, "init", "-q", "-b", "main")
    (folder / "build.sh").write_text("make\n")
    git(folder, "add", ".")
    git(folder, "commit", "-q", "-m", "first")
    git(folder, "tag", "Release-1.0")
    (folder / "more.txt").write_text("later\n")
    git(folder, "add", ".")
    git(folder, "commit", "-q", "-m", "second")
    return folder


@pytest.fixture
def workspace(tmp_path: Path) -> settings_module.Settings:
    folder = tmp_path / "prog"
    folder.mkdir()
    (folder / "settings.toml").write_text(WORKSPACE)
    store.create(folder)
    return settings_module.load(folder)


def test_build_writes_a_verified_bundle_of_the_tag_and_records_its_checksum(
    workspace: settings_module.Settings, clone: Path
) -> None:
    built = bundle.build(workspace, "Release-1.0", clone, "T1", dry_run=False)
    assert built.file == workspace.folder / "output" / "bundles" / "Release-1.0.bundle"
    assert built.file.is_file() and built.sha256 == checksum.of(built.file)
    assert built.commit == git(clone, "rev-parse", "Release-1.0^{commit}")
    assert "Release-1.0" in git(clone, "bundle", "list-heads", str(built.file))
    rows = bundle.rows(workspace.folder)
    assert list(rows[0]) == bundle.COLUMNS == ["Tag", "Commit", "File", "Built at", "Result"]
    assert (rows[0]["Tag"], rows[0]["Commit"], rows[0]["Built at"], rows[0]["Result"]) == (
        "Release-1.0",
        built.commit[:8],
        "T1",
        "intact",
    )


def test_a_dry_run_names_the_file_and_writes_no_bundle_and_no_record(
    workspace: settings_module.Settings, clone: Path
) -> None:
    built = bundle.build(workspace, "Release-1.0", clone, "T1", dry_run=True)
    assert built.sha256 == "" and not built.file.exists() and bundle.rows(workspace.folder) == []
    assert built.commit == git(clone, "rev-parse", "Release-1.0^{commit}")


def test_a_second_build_replaces_the_record_and_an_edited_or_removed_file_is_named(
    workspace: settings_module.Settings, clone: Path
) -> None:
    bundle.build(workspace, "Release-1.0", clone, "T1", dry_run=False)
    built = bundle.build(workspace, "Release-1.0", clone, "T2", dry_run=False)
    assert [r["Built at"] for r in bundle.rows(workspace.folder)] == ["T2"]
    built.file.write_bytes(b"damaged")
    assert bundle.rows(workspace.folder)[0]["Result"] == "altered"
    assert bundle.flagged(bundle.rows(workspace.folder))
    built.file.unlink()
    assert bundle.rows(workspace.folder)[0]["Result"] == "missing"


def test_build_refuses_an_unknown_tag_and_a_folder_that_is_no_repository(
    workspace: settings_module.Settings, clone: Path, tmp_path: Path
) -> None:
    with pytest.raises(bundle.Refused) as tag:
        bundle.build(workspace, "Release-9", clone, "T", dry_run=False)
    assert str(tag.value) == f"Tag Release-9 is not in the repository at {clone}"
    (tmp_path / "plain").mkdir()
    with pytest.raises(bundle.Refused) as plain:
        bundle.build(workspace, "Release-1.0", tmp_path / "plain", "T", dry_run=False)
    assert str(plain.value) == f"{tmp_path / 'plain'} is not a Git repository"
    with pytest.raises(bundle.Refused, match="is not a Git repository"):
        bundle.build(workspace, "Release-1.0", tmp_path / "none", "T", dry_run=False)


def test_a_tag_with_a_slash_gets_a_dash_in_the_bundles_name(
    workspace: settings_module.Settings, clone: Path
) -> None:
    git(clone, "tag", "rel/2.0")
    built = bundle.build(workspace, "rel/2.0", clone, "T", dry_run=False)
    assert built.file.name == "rel-2.0.bundle" and built.file.is_file()


POINTER = (
    "version https://git-lfs.github.com/spec/v1\n"
    "oid sha256:acfcaf307ec3f76fcb21877e653f72b7aacb3a1fdc3bee4ccd4fddc4b257ec29\n"
    "size 180318\n"
)


def test_a_tag_with_large_file_pointers_names_the_files_left_outside_the_bundle(
    clone: Path, workspace: settings_module.Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    assert bundle.build(workspace, "Release-1.0", clone, "T", True).large == []
    (clone / "images").mkdir()
    (clone / "images" / "layout.png").write_text(POINTER)
    (clone / "notes.txt").write_text("the words version https://git-lfs.github.com/spec/v1\n")
    git(clone, "add", ".")
    git(clone, "commit", "-q", "-m", "third")
    git(clone, "tag", "Release-2.0")
    assert bundle.build(workspace, "Release-2.0", clone, "T", True).large == ["images/layout.png"]
    base = ["--workspace", str(workspace.folder), "document", "bundle", "Release-2.0"]
    for more in (["--dry-run"], []):
        assert cli.main([*base, "--repository", str(clone), *more]) == 0
        out = capsys.readouterr().out
        assert "Outside the bundle: 1 file kept with Git Large File Storage" in out
        assert "  images/layout.png" in out
    assert cli.main([*base[:4], "Release-1.0", "--repository", str(clone)]) == 0
    assert "Outside the bundle" not in capsys.readouterr().out


def test_a_clone_whose_tag_marks_another_commit_than_the_record_is_refused(
    clone: Path, workspace: settings_module.Settings
) -> None:
    with store.connect(workspace.folder) as db:
        db.execute(
            "INSERT INTO tag VALUES (?,?,?,?,?,?,?)",
            ("Release-1.0", "repo", "f" * 40, 0, "", "", ""),
        )
    with pytest.raises(bundle.Refused, match="marks ffffffff in the record and .* in the clone"):
        bundle.build(workspace, "Release-1.0", clone, "T", dry_run=True)
    with store.connect(workspace.folder) as db:
        db.execute(
            "UPDATE tag SET commit_id = ?", (git(clone, "rev-parse", "Release-1.0^{commit}"),)
        )
    assert bundle.build(workspace, "Release-1.0", clone, "T", dry_run=True).commit
