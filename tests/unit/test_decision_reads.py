"""A person's decisions are read entered, merged, or written, and the newest of a chain is in
effect."""

import subprocess
from pathlib import Path
from typing import Any

import pytest

from cmkit.decision import files, reads
from cmkit.warehouse import catalog

RECORDED = "2026-11-19T14:05:00+00:00"
LATER = "2026-11-20T09:00:00+00:00"


def git(clone: Path, *words: str) -> str:
    done = subprocess.run(
        [
            "git",
            "-C",
            str(clone),
            "-c",
            "user.email=t@example.invalid",
            "-c",
            "user.name=t",
            *words,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout


def proposal() -> files.DecisionFile:
    return files.decision(
        "Acceptance",
        "Route-Planner",
        {"acceptanceNumber": "A-1", "decision": "Proposed"},
        RECORDED,
        "EXAMPLE\\avery",
    )


def approval(first: files.DecisionFile) -> files.DecisionFile:
    return files.decision(
        "Acceptance",
        "Route-Planner",
        {"acceptanceNumber": "A-1", "decision": "Approved", "supersedes": first.name},
        LATER,
        "EXAMPLE\\blair",
    )


@pytest.fixture
def clone(tmp_path: Path) -> Path:
    """A clone whose main has the proposal merged, pushed to a bare origin, and a branch with the
    approval written."""
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    folder = tmp_path / "Route-Planner"
    subprocess.run(
        ["git", "clone", "-q", str(origin), str(folder)], check=True, capture_output=True
    )
    git(folder, "symbolic-ref", "HEAD", "refs/heads/main")
    git(folder, "commit", "-q", "--allow-empty", "-m", "first")
    git(folder, "switch", "-q", "-c", "proposal")
    first = proposal()
    files.write(folder, "main", first)
    git(folder, "add", ".")
    git(folder, "commit", "-q", "-m", "proposal")
    git(folder, "switch", "-q", "main")
    git(folder, "merge", "-q", "--no-ff", "proposal", "-m", "merge")
    git(folder, "push", "-q", "origin", "main")
    git(folder, "switch", "-q", "-c", "approval")
    files.write(folder, "main", approval(first))
    return folder


def test_a_file_reads_back_as_the_decision_it_was_written_as() -> None:
    made = proposal()
    assert reads.parsed(made.text(), "x.json") == made


def test_a_file_that_is_not_a_decision_is_refused_naming_it() -> None:
    with pytest.raises(reads.BadFile) as refused:
        reads.parsed('{"name": "x"}', "cm-decisions/x.json")
    assert "cm-decisions/x.json" in str(refused.value)


def test_the_merged_decisions_are_read_from_the_server_s_integration_branch() -> None:
    first = proposal()

    class Server:
        def folder_files(self, project: str, repository: str, path: str, branch: str) -> list[str]:
            assert (project, repository, path, branch) == ("Demo", "r-1", "/cm-decisions", "main")
            return [f"/cm-decisions/{first.name}.json"]

        def file_text(self, project: str, repository: str, path: str, branch: str) -> str:
            return first.text()

    assert reads.merged(Server(), "Demo", "r-1", "main") == [first]


def test_with_the_server_unreached_the_merged_decisions_come_from_the_clone_s_origin(
    clone: Path,
) -> None:
    assert reads.on_ref(clone, "origin/main") == [proposal()]


def test_a_decision_on_a_local_branch_or_in_the_working_tree_the_merge_lacks_is_written(
    clone: Path,
) -> None:
    merged = reads.on_ref(clone, "origin/main")
    found = reads.written(clone, {d.name for d in merged})
    assert found == [approval(proposal())]


def test_a_row_reads_back_as_its_attributes_with_each_reference_as_a_name() -> None:
    listed = catalog.Listed(
        columns={
            "id": ("int", False),
            "name": ("nvarchar(255)", False),
            "acceptance_number": ("nvarchar(255)", True),
            "decision_id": ("int", True),
            "supersedes_id": ("int", True),
            "recorded_at": ("nvarchar(255)", True),
            "recorded_by_as_written": ("nvarchar(255)", True),
            "withdrawn": ("bit", True),
            "created_at": ("datetime2", False),
            "updated_at": ("datetime2", False),
        },
        references={"decision_id": "board_decision_outcome", "supersedes_id": "acceptance"},
    )
    row: dict[str, Any] = {
        "id": 2,
        "name": "acceptance-route-planner-2",
        "acceptance_number": "A-1",
        "decision_id": 7,
        "supersedes_id": 1,
        "recorded_at": LATER,
        "recorded_by_as_written": "EXAMPLE\\blair",
        "withdrawn": False,
        "created_at": None,
        "updated_at": None,
    }
    names = {"board_decision_outcome": {7: "Approved"}, "acceptance": {1: "first"}}
    assert reads.from_row("Acceptance", listed, row, names) == files.DecisionFile(
        "acceptance-route-planner-2",
        "Acceptance",
        {
            "acceptanceNumber": "A-1",
            "decision": "Approved",
            "supersedes": "first",
            "withdrawn": False,
        },
        LATER,
        "EXAMPLE\\blair",
    )


def test_a_type_s_table_is_its_name_in_lower_case_with_underscores() -> None:
    assert reads.table_of("Release State History") == "release_state_history"


def test_a_row_is_the_decision_where_a_file_has_its_name_and_merged_comes_before_written() -> None:
    first = proposal()
    second = approval(first)
    found = reads.joined([first], [first, second], [second], "Route-Planner")
    assert [(r.decision.name, r.state) for r in found] == [
        (first.name, "entered"),
        (second.name, "merged"),
    ]


def test_the_newest_record_of_a_chain_is_the_decision_in_effect() -> None:
    first = proposal()
    second = approval(first)
    other = files.decision(
        "Acceptance", "Route-Planner", {"acceptanceNumber": "A-2"}, RECORDED, "x"
    )
    found = reads.joined([first], [second, other], [], "Route-Planner")
    assert sorted(r.decision.name for r in reads.in_effect(found)) == sorted(
        [second.name, other.name]
    )
