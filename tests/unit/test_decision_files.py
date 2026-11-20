"""A person's decision is written as a file in its repository's clone."""

import json
import subprocess
from pathlib import Path

import pytest

from cmkit.decision import files

RECORDED = "2026-11-19T14:05:00+00:00"


def git(clone: Path, *words: str) -> None:
    subprocess.run(["git", "-C", str(clone), *words], check=True, capture_output=True)


@pytest.fixture
def clone(tmp_path: Path) -> Path:
    """A clone with one commit on main and a branch for the decision checked out."""
    folder = tmp_path / "Route-Planner"
    subprocess.run(["git", "init", "-q", "-b", "main", str(folder)], check=True)
    git(
        folder,
        "-c",
        "user.email=t@example.invalid",
        "-c",
        "user.name=t",
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "first",
    )
    git(folder, "switch", "-q", "-c", "decisions")
    return folder


def acceptance(**attributes: str) -> files.DecisionFile:
    return files.decision(
        "Acceptance",
        "Route-Planner",
        {"acceptanceNumber": "A-1", "decision": "Proposed", **attributes},
        RECORDED,
        "EXAMPLE\\avery.quill",
    )


def test_the_name_is_the_kind_the_repository_and_a_hash_of_what_was_decided() -> None:
    made = acceptance()
    kind, *repository, digest = made.name.split("-")
    assert kind == "acceptance"
    assert "-".join(repository) == "route-planner"
    assert len(digest) == 12 and all(c in "0123456789abcdef" for c in digest)


def test_the_name_leaves_out_when_and_by_whom_so_a_second_recording_has_the_same_name() -> None:
    later = files.decision(
        "Acceptance",
        "Route-Planner",
        {"acceptanceNumber": "A-1", "decision": "Proposed"},
        "2026-11-20T09:00:00+00:00",
        "EXAMPLE\\blair",
    )
    assert later.name == acceptance().name
    assert acceptance(decision="Approved").name != acceptance().name


def test_a_type_of_several_words_and_a_repository_with_characters_a_file_cannot_have() -> None:
    made = files.decision("Accepted Commit", 'Team: "A"/B', {}, RECORDED, "x")
    assert made.name.startswith("accepted-commit-team---a--b-")


def test_the_settings_repository_is_named_settings() -> None:
    made = files.decision("Transfer", files.SETTINGS, {"reference": "T-1"}, RECORDED, "x")
    assert made.name.startswith("transfer-settings-")


def test_the_file_has_the_fields_cmdb_kit_s_add_reads() -> None:
    made = acceptance()
    assert json.loads(made.text()) == {
        "name": made.name,
        "type": "Acceptance",
        "recorded": RECORDED,
        "recordedBy": "EXAMPLE\\avery.quill",
        "attributes": {"acceptanceNumber": "A-1", "decision": "Proposed"},
    }


def test_a_received_transfer_s_items_go_in_its_file_and_its_name() -> None:
    items = [
        {
            "path": "a.zip",
            "size": 1,
            "sourceHash": "ab",
            "destinationHash": "ab",
            "result": "intact",
        }
    ]
    with_items = files.decision(
        "Transfer", files.SETTINGS, {"reference": "T-1"}, RECORDED, "x", items
    )
    without = files.decision("Transfer", files.SETTINGS, {"reference": "T-1"}, RECORDED, "x")
    assert json.loads(with_items.text())["items"] == items
    assert with_items.name != without.name


def test_the_decision_is_written_in_the_clone_s_decisions_folder(clone: Path) -> None:
    made = acceptance()
    written = files.write(clone, "main", made)
    assert written.outcome == "written"
    assert written.path == clone / "cm-decisions" / f"{made.name}.json"
    assert json.loads(written.path.read_text())["name"] == made.name


def test_a_second_write_of_the_same_decision_is_unchanged_and_keeps_the_first(clone: Path) -> None:
    files.write(clone, "main", acceptance())
    again = files.decision(
        "Acceptance",
        "Route-Planner",
        {"acceptanceNumber": "A-1", "decision": "Proposed"},
        "2026-11-20T09:00:00+00:00",
        "EXAMPLE\\blair",
    )
    written = files.write(clone, "main", again)
    assert written.outcome == "unchanged"
    assert json.loads(written.path.read_text())["recorded"] == RECORDED


def test_a_dry_run_writes_nothing(clone: Path) -> None:
    written = files.write(clone, "main", acceptance(), dry_run=True)
    assert written.outcome == "written"
    assert not (clone / "cm-decisions").exists()


def test_a_clone_on_the_integration_branch_is_refused_with_the_step_to_make_a_branch(
    clone: Path,
) -> None:
    git(clone, "switch", "-q", "main")
    with pytest.raises(files.OnIntegrationBranch) as refused:
        files.write(clone, "main", acceptance())
    assert "git -C" in str(refused.value) and "switch -c" in str(refused.value)
    assert not (clone / "cm-decisions").exists()


def test_a_folder_that_is_not_a_clone_is_refused(tmp_path: Path) -> None:
    with pytest.raises(files.NotAClone):
        files.write(tmp_path, "main", acceptance())
