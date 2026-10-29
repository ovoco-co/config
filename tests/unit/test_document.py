import hashlib
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.document import listing, register, reviews, submissions
from cmkit.record import store
from cmkit.status import moment

WORKSPACE = '[workspace]\nname = "Demo"\nnetwork = "north"\n'
REVISIONS = (
    "Document,Title,Revision,Approved On,Approved By,File\n"
    "SRS-1,Requirements,A,2026-09-01,Fen,library/srs-a.txt\n"
    "SRS-1,Requirements,B,2026-10-01,Fen,library/srs-b.txt\n"
    "IDD-2,Interfaces,A,2026-09-15,Jem,library/idd-a.txt\n"
)
REVIEWS = (
    "Document,Revision,Reviewer,Reviewed On,Comments,Open\n"
    "SRS-1,A,Riley,2026-08-20,4,0\n"
    "SRS-1,B,Riley,2026-09-20,3,2\n"
    "SRS-1,B,Riley,2026-09-25,3,0\n"
    "SRS-1,B,Rue,2026-09-21,5,1\n"
)
SUBMISSIONS = (
    "Deliverable,Document,Revision,Due,Submitted,Letter,Tracking\n"
    "A001,SRS-1,B,2026-10-05,2026-10-04,L-10,T-1\n"
    "A002,IDD-2,A,2026-09-20,2026-09-22,L-9,T-2\n"
    "A003,STP-3,A,2026-10-20,,,\n"
    "A004,SVD-4,A,2026-10-01,,,\n"
    "A005,SVD-4,B,2026-09-01,2026-09-01,,\n"
)


@pytest.fixture
def workspace(tmp_path: Path) -> settings_module.Settings:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    library = tmp_path / "library"
    library.mkdir()
    for name in ("srs-a", "srs-b", "idd-a"):
        (library / f"{name}.txt").write_text(f"contents of {name}\n")
    return settings_module.load(tmp_path)


def write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text)
    return path


def test_the_checksum_is_the_sha_256_of_the_files_bytes(tmp_path: Path) -> None:
    path = write(tmp_path, "f.bin", "x" * 200_000)
    assert register.checksum(path) == hashlib.sha256(b"x" * 200_000).hexdigest()


def test_register_writes_each_revision_once_with_its_checksum(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    sheet = write(tmp_path, "r.csv", REVISIONS)
    first = register.load(workspace, sheet, tmp_path, dry_run=False)
    assert (first.read, first.new, first.already) == (3, 3, 0) and not first.flagged()
    second = register.load(workspace, sheet, tmp_path, dry_run=False)
    assert (second.new, second.already, second.changed) == (0, 3, [])
    with store.connect(tmp_path) as db:
        row = db.execute(
            "SELECT document, title, revision, approved_on, approved_by, file, sha256"
            " FROM document_revision WHERE document_key = 'srs-1' AND revision = 'B'"
        ).fetchone()
    expected = hashlib.sha256(b"contents of srs-b\n").hexdigest()
    assert row == (
        "SRS-1",
        "Requirements",
        "B",
        "2026-10-01",
        "Fen",
        str(tmp_path / "library" / "srs-b.txt"),
        expected,
    )


def test_a_registered_revision_that_differs_is_named_and_the_first_row_stays(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    sheet = write(tmp_path, "r.csv", REVISIONS)
    register.load(workspace, sheet, tmp_path, dry_run=False)
    (tmp_path / "library" / "srs-a.txt").write_text("edited\n")
    later = REVISIONS.replace("IDD-2,Interfaces,A,2026-09-15", "idd-2,Interfaces,A,2026-09-16")
    report = register.load(workspace, write(tmp_path, "r.csv", later), tmp_path, dry_run=False)
    assert report.changed == ["IDD-2 A (approval)", "SRS-1 A (file)"] and report.flagged()
    with store.connect(tmp_path) as db:
        kept = db.execute(
            "SELECT sha256 FROM document_revision WHERE document_key = 'srs-1' AND revision = 'A'"
        ).fetchone()[0]
    assert kept == hashlib.sha256(b"contents of srs-a\n").hexdigest()


def test_a_row_with_a_blank_a_bad_date_or_a_missing_file_is_skipped_and_named(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    text = (
        "Document,Title,Revision,Approved On,Approved By,File\n"
        "SRS-1,Requirements,,2026-09-01,Fen,library/srs-a.txt\n"
        "SRS-1,Requirements,A,09/01/2026,Fen,library/srs-a.txt\n"
        "SRS-1,Requirements,A,2026-09-01,Fen,library/none.txt\n"
        "SRS-1,Requirements,A,2026-09-01,Fen,library/srs-a.txt\n"
    )
    report = register.load(workspace, write(tmp_path, "r.csv", text), tmp_path, dry_run=False)
    assert report.skipped == [
        (2, "no Revision"),
        (3, "date 09/01/2026 is not year-month-day"),
        (4, f"no file {tmp_path / 'library' / 'none.txt'}"),
    ]
    assert report.new == 1


def test_a_dry_run_of_each_load_leaves_the_store_as_it_was(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    assert register.load(workspace, write(tmp_path, "r.csv", REVISIONS), tmp_path, True).new == 3
    assert reviews.load(workspace, write(tmp_path, "v.csv", REVIEWS), tmp_path, True).new == 4
    assert (
        submissions.load(workspace, write(tmp_path, "s.csv", SUBMISSIONS), tmp_path, True).kept == 5
    )
    with store.connect(tmp_path) as db:
        for name in ("document_revision", "document_review", "submission", "load_run"):
            assert db.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0] == 0


def test_verify_reads_intact_altered_and_missing(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    register.load(workspace, write(tmp_path, "r.csv", REVISIONS), tmp_path, dry_run=False)
    assert {r["Result"] for r in register.verify(tmp_path)} == {"intact"}
    assert not register.flagged(register.verify(tmp_path))
    (tmp_path / "library" / "srs-a.txt").write_text("edited\n")
    (tmp_path / "library" / "idd-a.txt").unlink()
    rows = {(r["Document"], r["Revision"]): r["Result"] for r in register.verify(tmp_path)}
    assert rows == {("IDD-2", "A"): "missing", ("SRS-1", "A"): "altered", ("SRS-1", "B"): "intact"}
    assert register.flagged(register.verify(tmp_path))
    assert list(register.verify(tmp_path)[0]) == ["Document", "Revision", "File", "Result"]


def test_reviews_are_written_once_and_a_bad_row_is_named(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    sheet = write(tmp_path, "v.csv", REVIEWS)
    assert reviews.load(workspace, sheet, tmp_path, dry_run=False).new == 4
    again = reviews.load(workspace, sheet, tmp_path, dry_run=False)
    assert (again.new, again.already) == (0, 4)
    bad = (
        "Document,Revision,Reviewer,Reviewed On,Comments,Open\n"
        "SRS-1,A,Riley,2026-08-20,four,0\n"
        "SRS-1,A,Riley,2026-08-21,2,3\n"
        "SRS-1,A,,2026-08-22,2,0\n"
        "SRS-1,A,Riley,22 Aug,2,0\n"
        "SRS-1,A,Riley,2026-08-23,2,-1\n"
    )
    report = reviews.load(workspace, write(tmp_path, "b.csv", bad), tmp_path, dry_run=False)
    assert report.skipped == [
        (2, "Comments four is not a whole number"),
        (3, "more open than comments"),
        (4, "no Reviewer"),
        (5, "date 22 Aug is not year-month-day"),
        (6, "Open -1 is not a whole number"),
    ]


def test_list_gives_each_revision_its_reviews_and_state(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    register.load(workspace, write(tmp_path, "r.csv", REVISIONS), tmp_path, dry_run=False)
    reviews.load(workspace, write(tmp_path, "v.csv", REVIEWS), tmp_path, dry_run=False)
    rows = listing.rows(tmp_path, latest=False)
    assert (
        list(rows[0])
        == listing.COLUMNS
        == [
            "Document",
            "Title",
            "Revision",
            "Approved on",
            "Approved by",
            "Reviewers",
            "Open comments",
            "Review state",
        ]
    )
    found = {(r["Document"], r["Revision"]): r for r in rows}
    assert found[("SRS-1", "A")]["Review state"] == "reviewed"
    assert (found[("SRS-1", "B")]["Reviewers"], found[("SRS-1", "B")]["Open comments"]) == (2, 1)
    assert found[("SRS-1", "B")]["Review state"] == "open comments"
    assert found[("IDD-2", "A")]["Review state"] == "no review"
    assert found[("IDD-2", "A")]["Reviewers"] == 0
    assert [(r["Document"], r["Revision"]) for r in rows] == [
        ("IDD-2", "A"),
        ("SRS-1", "A"),
        ("SRS-1", "B"),
    ]
    assert listing.flagged(rows) and not listing.flagged([found[("SRS-1", "A")]])


def test_list_latest_keeps_the_latest_approved_revision_of_each_document(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    register.load(workspace, write(tmp_path, "r.csv", REVISIONS), tmp_path, dry_run=False)
    rows = listing.rows(tmp_path, latest=True)
    assert [(r["Document"], r["Revision"]) for r in rows] == [("IDD-2", "A"), ("SRS-1", "B")]


def test_the_status_of_a_submission() -> None:
    assert submissions.status("2026-10-05", "2026-10-04", "2026-10-11") == "submitted"
    assert submissions.status("2026-10-05", "2026-10-05", "2026-10-11") == "submitted"
    assert submissions.status("2026-10-05", "2026-10-06", "2026-10-11") == "late"
    assert submissions.status("2026-10-11", "", "2026-10-11") == "due"
    assert submissions.status("2026-10-12", "", "2026-10-11") == "due"
    assert submissions.status("2026-10-10", "", "2026-10-11") == "overdue"


def test_submissions_load_makes_the_store_equal_to_the_sheet_and_names_bad_rows(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    report = submissions.load(workspace, write(tmp_path, "s.csv", SUBMISSIONS), tmp_path, False)
    assert (report.read, report.kept, report.skipped) == (5, 5, [])
    fewer = (
        "Deliverable,Document,Revision,Due,Submitted,Letter,Tracking\n"
        "A001,SRS-1,B,2026-10-05,2026-10-04,L-10,T-1\n"
        "A009,,B,2026-10-05,,,\n"
        "A010,SRS-1,B,5 Oct,,,\n"
        "A011,SRS-1,B,2026-10-05,yesterday,,\n"
        "a001,SRS-1,B,2026-10-05,,,\n"
    )
    report = submissions.load(workspace, write(tmp_path, "s.csv", fewer), tmp_path, False)
    assert report.kept == 1
    assert report.skipped == [
        (3, "no Document"),
        (4, "date 5 Oct is not year-month-day"),
        (5, "date yesterday is not year-month-day"),
        (6, "A001 due 2026-10-05 is on line 2 already"),
    ]
    with store.connect(tmp_path) as db:
        kept = db.execute("SELECT COUNT(*) FROM submission").fetchone()[0]
    assert kept == 5  # a sheet with a skipped row is not loaded, and the earlier rows stay


def test_deliveries_gives_each_row_its_status_and_whether_its_revision_is_registered(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    register.load(workspace, write(tmp_path, "r.csv", REVISIONS), tmp_path, dry_run=False)
    submissions.load(workspace, write(tmp_path, "s.csv", SUBMISSIONS), tmp_path, False)
    with store.connect(tmp_path) as db:
        db.execute(
            "UPDATE load_run SET finished = '2026-10-11T08:00:00Z' WHERE loader = 'submissions'"
        )
    report = submissions.deliveries(tmp_path)
    assert report.as_of == "2026-10-11T08:00:00Z"
    assert (
        list(report.rows[0])
        == submissions.COLUMNS
        == [
            "Deliverable",
            "Contract",
            "Delivery Order",
            "Document",
            "Revision",
            "Due",
            "Submitted",
            "Letter",
            "Tracking",
            "Decision",
            "Decided",
            "Decision Letter",
            "Registered",
            "Status",
        ]
    )
    found = {r["Deliverable"]: r for r in report.rows}
    assert {k: v["Status"] for k, v in found.items()} == {
        "A001": "submitted",
        "A002": "late",
        "A003": "due",
        "A004": "overdue",
        "A005": "submitted",
    }
    assert (found["A001"]["Registered"], found["A005"]["Registered"]) == ("yes", "no")
    assert found["A003"]["Registered"] == "no" and found["A001"]["Letter"] == "L-10"
    assert [r["Due"] for r in report.rows] == sorted(r["Due"] for r in report.rows)
    assert submissions.flagged(report.rows)
    assert not submissions.flagged([found["A002"], found["A003"]])


def test_deliveries_without_a_submissions_load_raises_naming_it(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    with pytest.raises(moment.NoLoad) as error:
        submissions.deliveries(tmp_path)
    assert str(error.value) == "No submissions load has run; run cm document submissions <file>"


def test_a_sheet_named_by_a_relative_path_registers_an_absolute_file_path(
    workspace: settings_module.Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write(tmp_path, "r.csv", REVISIONS)
    monkeypatch.chdir(tmp_path)
    register.load(workspace, Path("r.csv"), tmp_path, dry_run=False)
    monkeypatch.chdir(tmp_path.parent)
    rows = register.verify(tmp_path)
    assert {r["Result"] for r in rows} == {"intact"}
    assert all(Path(r["File"]).is_absolute() for r in rows)


def test_the_reviews_report_has_no_changed_line(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    report = reviews.load(workspace, write(tmp_path, "v.csv", REVIEWS), tmp_path, dry_run=False)
    lines = register.text(report, have="Already loaded", changed=False).splitlines()
    assert lines[1:] == [
        "Read: 4",
        "New: 4",
        "Already loaded: 0",
        "Corrected: none",
        "Skipped: none",
    ]
    assert "Changed: none" in register.text(report)


def test_the_state_of_a_revisions_reviews() -> None:
    assert listing.state([]) == (0, 0, "no review")
    assert listing.state([("Riley", "2026-09-20", 2), ("Riley", "2026-09-20", 0)]) == (
        1,
        0,
        "reviewed",
    )
    assert listing.state([("Riley", "2026-09-25", 0), ("Riley", "2026-09-20", 2)])[2] == "reviewed"
    assert listing.state([("Riley", "2026-09-20", 0), ("Rue", "2026-09-21", 1)]) == (
        2,
        1,
        "open comments",
    )


def test_a_registered_file_found_intact_at_another_path_has_its_path_updated(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    register.load(workspace, write(tmp_path, "r.csv", REVISIONS), tmp_path, dry_run=False)
    moved = tmp_path / "shelf"
    (tmp_path / "library").rename(moved)
    assert {r["Result"] for r in register.verify(tmp_path)} == {"missing"}
    sheet = write(tmp_path, "r.csv", REVISIONS.replace("library/", "shelf/"))
    report = register.load(workspace, sheet, tmp_path, dry_run=False)
    assert report.new == 0 and report.changed == [] and len(report.moved) == report.already
    assert "Moved: " in register.text(report)
    assert {r["Result"] for r in register.verify(tmp_path)} == {"intact"}


def test_a_submission_keeps_its_decision_letter_and_the_report_shows_it(
    workspace: settings_module.Settings, tmp_path: Path
) -> None:
    sheet_text = (
        "Deliverable,Document,Revision,Due,Submitted,Letter,Tracking,Decision,Decided,"
        "Decision Letter\n"
        "A001,SRS-1,B,2026-10-05,2026-10-04,L-10,T-1,approved,2026-10-10,GOV-77\n"
        "A002,IDD-2,A,2026-09-20,2026-09-22,L-9,T-2,,,GOV-78\n"
    )
    report = submissions.load(workspace, write(tmp_path, "s.csv", sheet_text), tmp_path, False)
    assert report.skipped == [(3, "a Decision Letter with no Decision")]
    sheet_text = sheet_text.replace(",,,GOV-78", ",,,")
    submissions.load(workspace, write(tmp_path, "s.csv", sheet_text), tmp_path, False)
    rows = {r["Deliverable"]: r for r in submissions.deliveries(tmp_path).rows}
    assert rows["A001"]["Decision Letter"] == "GOV-77" and rows["A002"]["Decision Letter"] == ""


def test_the_deliveries_report_gives_the_day_on_this_computers_clock(
    workspace: settings_module.Settings, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli
    from cmkit.status import moment

    submissions.load(workspace, write(tmp_path, "s.csv", SUBMISSIONS), tmp_path, False)
    cli.main(["--workspace", str(tmp_path), "document", "deliveries"])
    first = capsys.readouterr().out.splitlines()[0]
    as_of = first.removeprefix("As of ").split(",")[0]
    assert first == f"As of {as_of}, day {moment.day(as_of)} on this computer's clock"
