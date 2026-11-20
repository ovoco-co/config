import subprocess
from pathlib import Path

from cmkit import settings
from cmkit.pipeline import gate


def _single(tmp_path: Path) -> settings.Settings:
    return settings.parse('[workspace]\nname = "A"\nnetwork = "b"\n', tmp_path / "settings.toml")


def test_the_settings_evidence_names_the_layout_commit_tag_and_build_values(
    tmp_path: Path,
) -> None:
    found = gate.settings_evidence(
        _single(tmp_path),
        {"BUILD_DEFINITIONVERSION": "7", "CM_COMPLIANCE_STAGE": "true"},
        lambda folder: ("abc123", "settings-1"),
    )
    assert found == {
        "layout": "single",
        "commit": "abc123",
        "tag": "settings-1",
        "definition_version": "7",
        "compliance_tag": "settings-1",
        "compliance_commit": "abc123",
    }


def test_each_missing_settings_value_reads_none(tmp_path: Path) -> None:
    found = gate.settings_evidence(_single(tmp_path), {}, lambda folder: (None, None))
    assert found["commit"] == "none"
    assert found["tag"] == "none"
    assert found["definition_version"] == "none"
    assert found["compliance_tag"] == "none"
    assert found["compliance_commit"] == "none"


def test_describe_reads_none_for_a_folder_that_is_not_a_clone(tmp_path: Path) -> None:
    assert gate.describe(tmp_path) == (None, None)


def test_describe_reads_the_commit_and_the_tag_of_a_clone(tmp_path: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init", "-q")
    git("-c", "user.name=a", "-c", "user.email=a@b", "commit", "-q", "--allow-empty", "-m", "x")
    git("tag", "settings-1")
    commit, tag = gate.describe(tmp_path)
    assert commit is not None and len(commit) == 40
    assert tag == "settings-1"


def test_describe_reads_no_tag_for_an_untagged_commit(tmp_path: Path) -> None:
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(tmp_path),
            "-c",
            "user.name=a",
            "-c",
            "user.email=a@b",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "x",
        ],
        check=True,
    )
    assert gate.describe(tmp_path)[1] is None


def test_the_compliance_stage_reads_the_settings_commit_and_tag_inside_the_stage(
    tmp_path: Path,
) -> None:
    found = gate.settings_evidence(
        _single(tmp_path), {"CM_COMPLIANCE_STAGE": "true"}, lambda folder: ("c", "settings-4")
    )
    assert found["compliance_tag"] == "settings-4"
    assert found["compliance_commit"] == "c"
