import sqlite3
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.document import cdrls, submissions
from cmkit.record import store
from cmkit.status import evidence

WORKSPACE = '[workspace]\nname = "Demo"\nnetwork = "north"\n'
HEADER = "Deliverable,Document,Revision,Due,Submitted,Letter,Tracking,Decision,Decided\n"
CDRLS = (
    "CDRL,Title,DID,Contract,Delivery Order,Direction\n"
    "A001,Software Requirements Specification,DI-IPSC-81433A,N1,25F1,Owed\n"
    "A002,Interface Design Description,DI-IPSC-81436A,N1,25F1,Owed\n"
)


@pytest.fixture
def workspace(tmp_path: Path) -> settings_module.Settings:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    return settings_module.load(tmp_path)


def write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text)
    return path


def as_of(folder: Path, day: str) -> None:
    with store.connect(folder) as db:
        db.execute(f"UPDATE load_run SET finished = '{day}T08:00:00Z' WHERE loader = 'submissions'")


def test_a_store_made_before_a_column_gains_it_and_keeps_its_rows(tmp_path: Path) -> None:
    store.create(tmp_path)
    with sqlite3.connect(tmp_path / store.STORE_FILE) as db:
        db.execute("DROP TABLE submission")
        db.execute("DROP TABLE contract_deliverable")
        db.execute(
            "CREATE TABLE submission (deliverable_key TEXT, deliverable TEXT, document_key TEXT,"
            " document TEXT, revision TEXT, due TEXT, submitted TEXT, letter TEXT, tracking TEXT,"
            " loaded_at TEXT, PRIMARY KEY (deliverable_key, due))"
        )
        db.execute(
            "INSERT INTO submission VALUES ('a001','A001','x','X','A','2026-10-05','','','','t')"
        )
    made = store.create(tmp_path)
    assert isinstance(made, store.Existed) and made.added == 1
    with store.connect(tmp_path) as db:
        columns = [r[1] for r in db.execute("PRAGMA table_info(submission)")]
        kept = db.execute("SELECT deliverable, decision, decided FROM submission").fetchall()
    assert columns[-6:-4] == ["decision", "decided"]
    assert kept == [("A001", None, None)]


def test_the_decision_columns_load_and_their_faults_are_named(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    good = (
        HEADER + "A001,SRS-1,B,2026-10-05,2026-10-04,L-10,T-1,Approved With Comments,2026-10-09\n"
        "A002,IDD-2,A,2026-09-20,2026-09-19,,,,\n"
    )
    report = submissions.load(workspace, write(tmp_path, "s.csv", good), tmp_path, False)
    assert (report.kept, report.skipped) == (2, [])
    with store.connect(tmp_path) as db:
        rows = db.execute("SELECT deliverable, decision, decided FROM submission ORDER BY 1")
        assert rows.fetchall() == [
            ("A001", "approved with comments", "2026-10-09"),
            ("A002", "", ""),
        ]
    bad = (
        HEADER + "A001,SRS-1,B,2026-10-05,,,,approved,\n"
        "A002,IDD-2,A,2026-09-20,2026-09-19,,,,2026-09-30\n"
        "A003,STP-3,A,2026-09-20,2026-09-19,,,approved,2026-09-18\n"
        "A004,SVD-4,A,2026-09-20,2026-09-19,,,accepted,2026-09-30\n"
        "A005,SVD-4,A,2026-09-20,2026-09-19,,,approved,30 Sep\n"
    )
    report = submissions.load(workspace, write(tmp_path, "s.csv", bad), tmp_path, False)
    assert report.skipped == [
        (2, "a decision with no Submitted day"),
        (3, "a Decided day with no Decision"),
        (4, "decided 2026-09-18, before it was submitted"),
        (5, "decision accepted is not approved, approved with comments, or disapproved"),
        (6, "date 30 Sep is not year-month-day"),
    ]
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM submission").fetchone()[0] == 2


def test_deliveries_show_the_decision_and_flag_a_disapproved_latest_row(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    sheet = (
        HEADER + "A001,SRS-1,A,2026-09-05,2026-09-04,,,disapproved,2026-09-10\n"
        "A001,SRS-1,B,2026-10-05,2026-10-04,,,,\n"
        "A002,IDD-2,A,2026-10-20,,,,,\n"
    )
    submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, False)
    as_of(tmp_path, "2026-10-11")
    rows = submissions.deliveries(tmp_path).rows
    assert submissions.COLUMNS[-5:] == [
        "Decision",
        "Decided",
        "Decision Letter",
        "Registered",
        "Status",
    ]
    assert [(r["Revision"], r["Decision"], r["Decided"]) for r in rows] == [
        ("A", "disapproved", "2026-09-10"),
        ("B", "awaiting", ""),
        ("A", "", ""),
    ]
    assert not submissions.flagged(rows)
    sheet = HEADER + "A001,SRS-1,B,2026-10-05,2026-10-04,,,Disapproved,2026-10-09\n"
    submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, False)
    as_of(tmp_path, "2026-10-11")
    assert submissions.flagged(submissions.deliveries(tmp_path).rows)


def test_a_sheet_without_the_decision_columns_loads_as_before(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    sheet = HEADER.replace(",Decision,Decided", "") + "A001,SRS-1,B,2026-10-05,2026-10-04,,\n"
    report = submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, False)
    assert (report.kept, report.skipped) == (1, [])
    as_of(tmp_path, "2026-10-11")
    assert submissions.deliveries(tmp_path).rows[0]["Decision"] == "awaiting"


def test_the_evidence_gives_the_decision_with_disapproved_a_gap(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    sheet = HEADER + "A001,SRS-1,B,2026-10-05,2026-10-04,L-1,T-1,disapproved,2026-10-09\n"
    submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, False)
    found = evidence.rows(tmp_path, "A001")
    decision = next(r for r in found.rows if r["Item"] == "Decision")
    assert (decision["State"], decision["Detail"]) == ("disapproved", "decided 2026-10-09")
    assert [r["Item"] for r in found.rows][:2] == ["Submission", "Decision"]
    assert evidence.GAPS["Decision"] == ("disapproved",)
    assert evidence.flagged([decision])
    assert not evidence.flagged([{**decision, "State": "approved"}])


def test_the_cdrl_list_loads_equal_to_the_sheet_and_names_bad_rows(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    report = cdrls.load(workspace, write(tmp_path, "c.csv", CDRLS), tmp_path, False)
    assert (report.read, report.kept, report.skipped, report.written) == (2, 2, [], True)
    with store.connect(tmp_path) as db:
        found = db.execute(
            "SELECT cdrl_key, cdrl, title, did FROM contract_deliverable ORDER BY 1"
        ).fetchall()
    assert found[0] == ("a001", "A001", "Software Requirements Specification", "DI-IPSC-81433A")
    bad = CDRLS + ",No number,,,,\n" + "a001,Again,,n1,25F1,\n"
    report = cdrls.load(workspace, write(tmp_path, "c.csv", bad), tmp_path, False)
    assert report.skipped == [(4, "no CDRL"), (5, "n1 25F1 a001 is on line 2 already")]
    assert not report.written
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM contract_deliverable").fetchone()[0] == 2
    assert "Read: 4" in cdrls.text(report) and "Nothing written" in cdrls.text(report)


def test_the_submissions_load_checks_each_deliverable_against_a_loaded_cdrl_list(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    sheet = HEADER + "A001,SRS-1,B,2026-10-05,,,,,\n" + "A0O2,IDD-2,A,2026-10-05,,,,,\n"
    report = submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, True)
    assert report.skipped == [] and report.cdrls == 0
    assert "CDRL list: not loaded; deliverables not checked" in submissions.text(report)
    cdrls.load(workspace, write(tmp_path, "c.csv", CDRLS), tmp_path, False)
    report = submissions.load(workspace, write(tmp_path, "s.csv", sheet), tmp_path, False)
    assert report.skipped == [(3, "A0O2 is not on the CDRL list")]
    assert report.cdrls == 2
    assert "CDRL list: 2 CDRLs, each deliverable checked" in submissions.text(report)
