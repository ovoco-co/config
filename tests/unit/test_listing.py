from pathlib import Path

from cmkit import settings as settings_module
from cmkit.intake import convert, listing
from cmkit.record import store

EXPORT = Path(__file__).parent.parent / "fixtures" / "export"
WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[intake]\nexport_type = "Change Request (CR)"\nnumber_field = "Change Number"\n'
    'reference_field = "Requirement Reference"\n'
)


def test_the_latest_state_row_decides_approval_and_blank_otherwise(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    convert.run(s, EXPORT, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("update change_request set feature_id = 10 where number = 'TST-0001'")
        db.executemany(
            "insert into work_item_state values (?,?,?,?,?)",
            [
                (10, 1, "New", "Alice", "2026-10-01T10:00:00Z"),
                (10, 3, "Approved", "Owner", "2026-10-02T10:00:00Z"),
            ],
        )
        db.commit()
    rows = listing.rows(s, tmp_path)
    assert rows == [
        {
            "Number": "TST-0001",
            "Title": "Add a column for the planning window",
            "Feature": 10,
            "State": "Approved",
            "Approved by": "Owner",
            "Approved at": "2026-10-02T10:00:00Z",
        },
        {
            "Number": "TST-0002",
            "Title": "Keep the task list sorted after a refresh",
            "Feature": "",
            "State": "",
            "Approved by": "",
            "Approved at": "",
        },
    ]
    with store.connect(tmp_path) as db:
        db.execute(
            "insert into work_item_state values (10, 5, 'New', 'Owner', '2026-10-03T10:00:00Z')"
        )
        db.commit()
    rows = listing.rows(s, tmp_path)
    assert (
        rows[0]["State"] == "New" and rows[0]["Approved by"] == "" and rows[0]["Approved at"] == ""
    )


def test_the_requirement_file_column_reads_found_or_missing_in_the_atc_folder(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE + '[atc]\nrequirements = "reqs"\n')
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    convert.run(s, EXPORT, tmp_path, dry_run=False)
    (tmp_path / "reqs").mkdir()
    (tmp_path / "reqs" / "CHGTEST-1.req.md").write_text("# ATC Converted Requirement\n")
    (tmp_path / "reqs" / "CHGTEST-2.md").write_text("# another file\n")
    rows = listing.rows(s, tmp_path)
    assert [(r["Number"], r["Requirement file"]) for r in rows] == [
        ("TST-0001", "found"),
        ("TST-0002", "missing"),
    ]
    assert list(rows[0])[-1] == "Requirement file"


def test_the_list_has_no_requirement_file_column_without_the_atc_line(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    store.create(tmp_path)
    s = settings_module.load(tmp_path)
    convert.run(s, EXPORT, tmp_path, dry_run=False)
    (tmp_path / "requirements").mkdir()
    (tmp_path / "requirements" / "TST-0001.md").write_text("# a file\n")
    assert [list(r) for r in listing.rows(s, tmp_path)] == [
        ["Number", "Title", "Feature", "State", "Approved by", "Approved at"]
    ] * 2
