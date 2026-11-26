import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.api import moment
from cmkit.document import register, reviews, submissions
from cmkit.status import evidence
from cmkit.store import store

WORKSPACE = '[workspace]\nname = "Demo"\nnetwork = "north"\n'
REVISIONS = (
    "Document,Title,Revision,Approved On,Approved By,File\n"
    "SRS-1,Requirements,B,2026-10-01,Fen,srs-b.txt\n"
    "IDD-2,Interfaces,A,2026-09-15,Jem,idd-a.txt\n"
)
REVIEWS = (
    "Document,Revision,Reviewer,Reviewed On,Comments,Open\n"
    "SRS-1,B,Riley,2026-09-25,3,0\n"
    "IDD-2,A,Riley,2026-09-10,2,1\n"
)
SUBMISSIONS = (
    "Deliverable,Document,Revision,Due,Submitted,Letter,Tracking\n"
    "A001,SRS-1,B,2026-10-05,2026-10-04,L-10,T-1\n"
    "A002,IDD-2,A,2026-09-20,,,\n"
    "A003,STP-3,A,2026-12-20,,,\n"
)


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    for name, text in (("srs-b.txt", "srs\n"), ("idd-a.txt", "idd\n")):
        (tmp_path / name).write_text(text)
    for name, text, loader in (
        ("r.csv", REVISIONS, register.load),
        ("v.csv", REVIEWS, reviews.load),
        ("s.csv", SUBMISSIONS, submissions.load),
    ):
        (tmp_path / name).write_text(text)
        loader(s, tmp_path / name, tmp_path, False)
    with store.connect(tmp_path) as db:
        db.execute(
            "UPDATE load_run SET finished = '2026-10-11T08:00:00Z' WHERE loader = 'submissions'"
        )
    return s


def states(rows: list[dict[str, object]]) -> dict[object, object]:
    return {r["Item"]: r["State"] for r in rows}


def test_a_deliverable_with_each_piece_in_place_has_no_gap(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    found = evidence.rows(tmp_path, "a001")
    assert [list(r) for r in found.rows][0] == ["Item", "State", "Detail"]
    assert states(found.rows) == {
        "Submission": "submitted",
        "Decision": "awaiting",
        "Revision": "registered",
        "Library copy": "intact",
        "Reviews": "reviewed",
        "CDRL": "not checked",
    }
    assert found.deliverable == "A001" and found.as_of == "2026-10-11T08:00:00Z"
    assert not evidence.flagged(found.rows)
    detail = {r["Item"]: r["Detail"] for r in found.rows}
    assert detail["Submission"] == "due 2026-10-05, submitted 2026-10-04, letter L-10, tracking T-1"
    assert detail["Revision"] == "SRS-1 B, approved 2026-10-01 by Fen"
    assert str(detail["Library copy"]).endswith("srs-b.txt")
    assert detail["Reviews"] == "1 reviewers, 0 comments open"


def test_an_overdue_deliverable_with_open_comments_and_an_altered_copy_has_gaps(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    (tmp_path / "idd-a.txt").write_text("edited\n")
    found = evidence.rows(tmp_path, "A002")
    assert states(found.rows) == {
        "Submission": "overdue",
        "Decision": "",
        "Revision": "registered",
        "Library copy": "altered",
        "Reviews": "open comments",
        "CDRL": "not checked",
    }
    assert evidence.flagged(found.rows)


def test_a_deliverable_whose_revision_is_not_registered_and_is_not_yet_due(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    found = evidence.rows(tmp_path, "A003")
    assert states(found.rows) == {
        "Submission": "due",
        "Decision": "",
        "Revision": "not registered",
        "Library copy": "",
        "Reviews": "no review",
        "CDRL": "not checked",
    }
    assert evidence.flagged(found.rows)
    assert not evidence.flagged([r for r in found.rows if r["Item"] == "Submission"])


def test_an_unknown_deliverable_and_a_missing_load_raise(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with pytest.raises(evidence.NoDeliverable) as error:
        evidence.rows(tmp_path, "A999")
    assert str(error.value) == "Deliverable A999 is not in the submissions"
    (tmp_path / "bare").mkdir()
    (tmp_path / "bare" / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path / "bare")
    with pytest.raises(moment.NoLoad, match="No submissions load has run"):
        evidence.rows(tmp_path / "bare", "A001")


def test_write_leaves_a_file_with_the_rows_and_the_checksum(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    found = evidence.rows(tmp_path, "A001")
    path = evidence.write(ready, found, "2026-10-11T10:00:00Z")
    assert path == tmp_path / "output" / "evidence" / "deliverable-A001-20261011-100000.json"
    data = json.loads(path.read_text())
    assert (data["workspace"], data["network"], data["deliverable"]) == (
        "Demo",
        "north",
        "A001",
    )
    assert data["rows"] == found.rows and data["as_of"] == found.as_of and len(data["sha256"]) == 64
    assert data["complete"] is True
    assert "project" in data and data["project"] == ready.project


def test_the_latest_due_row_of_a_deliverable_is_the_one_reported(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    later = SUBMISSIONS + "A001,SRS-1,B,2026-11-05,,,\n"
    (tmp_path / "s.csv").write_text(later)
    submissions.load(ready, tmp_path / "s.csv", tmp_path, False)
    with store.connect(tmp_path) as db:
        db.execute(
            "UPDATE load_run SET finished = '2026-10-11T08:00:00Z' WHERE loader = 'submissions'"
        )
    found = evidence.rows(tmp_path, "A001")
    assert states(found.rows)["Submission"] == "due"
