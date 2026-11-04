from pathlib import Path
from typing import Any

from cmkit import settings as settings_module
from cmkit.record import store
from cmkit.release import contents
from cmkit.status import matrix, requirement_changes
from tests.unit.atc_store import EARLIER, requirement, store_run
from tests.unit.status_store import FR
from tests.unit.test_matrix import collected, ready, table


def changed(
    tmp_path: Path,
    s: settings_module.Settings,
    files: dict[str, list[str]],
    scanned: bool = True,
) -> dict[int, str]:
    """Give the release's commits their changed files: the first commit of each change gets the
    paths its change number names. Return each change's first commit."""
    with store.connect(tmp_path) as db:
        firsts = {c.id: c.commits[0] for c in matrix.changes(db, s, FR)[1]}
        added = contents.span(db, FR, None)[1]
        if scanned:
            db.executemany(
                "INSERT INTO commit_scan (commit_id, files, scanned_at) VALUES (?, 0, '')",
                [(commit,) for commit in added],
            )
        for change, paths in files.items():
            db.executemany(
                "INSERT INTO commit_file (commit_id, path, change) VALUES (?, ?, 'edit')",
                [(firsts[int(change)], path) for path in paths],
            )
    return firsts


def run_with(tmp_path: Path, s: settings_module.Settings, records: list[dict[str, Any]]) -> None:
    store_run(tmp_path / "evidence-store", exports={"requirements": records})
    collected(tmp_path, s)


REFERENCE = "1000/10-0001 The planner shall zoom to a route."


def referenced(tmp_path: Path, number: str, reference: str) -> None:
    with store.connect(tmp_path) as db:
        db.execute("UPDATE change_request SET reference = ? WHERE number = ?", (reference, number))


def test_a_change_request_shows_its_category_its_reference_as_written_and_its_parent(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path)
    referenced(tmp_path, "CR-7", REFERENCE)
    run_with(tmp_path, s, [requirement("CR-7", ["1000/10-0001"], level="HLR")])
    first = changed(tmp_path, s, {"217": ["requirements/CR-7.req.md", "src/Zoom.cs"]})
    trace = requirement_changes.changes(s, tmp_path, FR)
    assert [t.name for t in trace.tables] == ["files", "requests"]
    assert [t.title for t in trace.tables][1] == "Change Requests Of The Release"
    assert table(trace, "files") == [
        {
            "File": "requirements/CR-7.req.md",
            "Commits": first[217][:8],
            "Changes": "217",
            "Change requests": "CR-7",
            "Status": "under a change request",
        }
    ]
    assert table(trace, "requests") == [
        {
            "Change request": "CR-7",
            "Change": 217,
            "Category": "ER",
            "Requirement reference": REFERENCE,
            "Parents": "1000/10-0001",
            "Status": "in the run",
        }
    ]
    assert not trace.flagged
    assert "1 change request, 0 not in the run." in trace.statement


def test_a_file_changed_under_a_change_with_no_change_request_is_flagged(tmp_path: Path) -> None:
    s = ready(tmp_path)
    run_with(tmp_path, s, [requirement("CR-7", ["SRS-1"], level="HLR")])
    changed(tmp_path, s, {"217": ["requirements/SRS.req.md"], "218": ["requirements/SRS.req.md"]})
    trace = requirement_changes.changes(s, tmp_path, FR)
    (row,) = table(trace, "files")
    assert (row["Changes"], row["Change requests"], row["Status"]) == (
        "217, 218",
        "CR-7",
        "no change request",
    )
    assert trace.flagged
    assert "1 under no change request" in trace.statement


def test_two_change_requests_changing_one_file_pass(tmp_path: Path) -> None:
    s = ready(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO change_request (number, title, type, feature_id, fields)"
            " VALUES ('CR-8', 'Pan', 'Change Request', 218, '{}')"
        )
    run_with(
        tmp_path,
        s,
        [requirement("CR-7", ["SRS-1"], level="HLR"), requirement("CR-8", ["SRS-2"], level="HLR")],
    )
    changed(tmp_path, s, {"217": ["requirements/SRS.req.md"], "218": ["requirements/SRS.req.md"]})
    trace = requirement_changes.changes(s, tmp_path, FR)
    (row,) = table(trace, "files")
    assert (row["Change requests"], row["Status"]) == ("CR-7, CR-8", "under a change request")
    assert not trace.flagged


def test_a_change_request_whose_requirement_names_two_parents_is_in_the_run_and_passes(
    tmp_path: Path,
) -> None:
    s = ready(tmp_path)
    run_with(tmp_path, s, [requirement("cr-7", ["SRS-1", "SRS-4"], level="HLR")])
    changed(tmp_path, s, {})
    trace = requirement_changes.changes(s, tmp_path, FR)
    (row,) = table(trace, "requests")
    assert (row["Parents"], row["Status"]) == ("SRS-1, SRS-4", "in the run")
    assert not trace.flagged


def test_a_change_request_that_adds_a_requirement_with_no_parent_passes(tmp_path: Path) -> None:
    s = ready(tmp_path)
    referenced(tmp_path, "CR-7", "New Requirement")
    run_with(tmp_path, s, [requirement("CR-7", level="HLR")])
    changed(tmp_path, s, {})
    trace = requirement_changes.changes(s, tmp_path, FR)
    (row,) = table(trace, "requests")
    assert (row["Requirement reference"], row["Parents"], row["Status"]) == (
        "New Requirement",
        "",
        "in the run",
    )
    assert not trace.flagged


def test_a_change_request_with_no_requirement_in_the_run_is_flagged(tmp_path: Path) -> None:
    s = ready(tmp_path)
    run_with(tmp_path, s, [requirement("CR-9", ["SRS-1"], level="HLR")])
    changed(tmp_path, s, {})
    trace = requirement_changes.changes(s, tmp_path, FR)
    assert table(trace, "requests")[0]["Status"] == "not in the run"
    assert trace.flagged
    assert "1 change request, 1 not in the run." in trace.statement


def test_a_commit_not_scanned_is_named_and_flags_the_report(tmp_path: Path) -> None:
    s = ready(tmp_path)
    run_with(tmp_path, s, [requirement("CR-7", ["SRS-1"], level="HLR")])
    changed(tmp_path, s, {}, scanned=False)
    with store.connect(tmp_path) as db:
        count = len(contents.span(db, FR, None)[1])
    trace = requirement_changes.changes(s, tmp_path, FR)
    assert trace.flagged
    words = f"{count} commits of the release are not scanned; run cm record load files"
    assert words in trace.statement


def test_a_release_with_no_run_of_its_commit_says_so_and_is_flagged(tmp_path: Path) -> None:
    s = ready(tmp_path)
    store_run(tmp_path / "evidence-store", commit=EARLIER, exports={"requirements": []})
    collected(tmp_path, s)
    changed(tmp_path, s, {})
    trace = requirement_changes.changes(s, tmp_path, FR)
    assert trace.flagged
    assert f"No build of {FR} has been loaded" in trace.statement
    assert table(trace, "requests")[0]["Status"] == "not in the run"
