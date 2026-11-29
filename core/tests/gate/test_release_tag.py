import subprocess
from pathlib import Path

import pytest
from kitcore.gate import release_tag


def git(folder: Path, *words: str) -> str:
    return subprocess.run(
        ["git", "-C", str(folder), *words], capture_output=True, text=True, check=True
    ).stdout


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    (tmp_path / "README.md").write_text("Read me\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "start")
    git(tmp_path, "config", "user.name", "t")
    git(tmp_path, "config", "user.email", "t@t")
    return tmp_path


def test_the_name_is_the_engineering_form_with_the_product_and_build() -> None:
    assert release_tag.name("atcv1", "0.2.15", 1) == "Release-atcv1-0.2.15-ER-B1"


def test_a_version_with_no_tag_gets_an_annotated_tag_with_build_one(repository: Path) -> None:
    made = release_tag.tag(repository, "cm-kit", "0.18.0", "cm-kit 0.18.0 from source abc1234")
    assert made == "Release-cm-kit-0.18.0-ER-B1"
    assert git(repository, "tag", "--points-at", "HEAD").split() == [made]
    assert git(repository, "cat-file", "-t", made).strip() == "tag"
    assert git(repository, "tag", "-l", "--format=%(contents:subject)", made).strip() == (
        "cm-kit 0.18.0 from source abc1234"
    )


def test_a_version_tagged_already_gets_no_second_tag(repository: Path) -> None:
    release_tag.tag(repository, "cm-kit", "0.18.0", "first")
    assert release_tag.tag(repository, "cm-kit", "0.18.0", "second") is None
    assert git(repository, "tag", "--list").split() == ["Release-cm-kit-0.18.0-ER-B1"]


def test_a_version_with_a_tag_made_before_the_form_gets_no_second_tag(repository: Path) -> None:
    git(repository, "tag", "v0.17.2")
    assert release_tag.tag(repository, "cm-kit", "0.17.2", "again") is None


def test_an_atc_build_takes_its_build_number_from_the_local_part() -> None:
    assert release_tag.atc_build("6.14.0+local.1") == ("6.14.0", 1)
    assert release_tag.atc_build("6.13.0+local.3") == ("6.13.0", 3)


def test_an_atc_release_with_no_local_part_has_no_build_of_its_own() -> None:
    assert release_tag.atc_build("6.14.0") is None


def test_an_atc_build_tag_names_the_wheel_version(repository: Path) -> None:
    made = release_tag.tag_atc_build(repository, "6.14.0+local.1")
    assert made == "Release-ATC-6.14.0-ER-B1"
    assert "atc-6.14.0+local.1" in git(repository, "tag", "-l", "--format=%(contents)", made)
    assert release_tag.tag_atc_build(repository, "6.14.0+local.1") is None
