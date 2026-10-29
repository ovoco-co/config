import csv
from pathlib import Path

from cmkit.status import csvfile


def test_rows_are_written_with_the_columns_then_as_of(tmp_path: Path) -> None:
    rows = [{"Change": 217, "Title": 'Show "it", twice'}, {"Change": 218, "Title": "Plain"}]
    path = csvfile.write(tmp_path / "output", "changes", ["Change", "Title"], rows, "M", "T1")
    assert path == tmp_path / "output" / "reports" / "status-changes-T1.csv"
    with path.open(newline="") as handle:
        read = list(csv.reader(handle))
    assert read == [
        ["Change", "Title", "As of"],
        ["217", 'Show "it", twice', "M"],
        ["218", "Plain", "M"],
    ]


def test_no_rows_writes_the_header_alone(tmp_path: Path) -> None:
    path = csvfile.write(tmp_path / "output", "approved", ["Change"], [], "M", "T1")
    assert path.read_text().strip() == "Change,As of"


def test_the_stamp_is_the_time_without_its_punctuation() -> None:
    assert csvfile.stamp("2026-10-11T17:07:10Z") == "20261011-170710"


def test_a_second_report_in_the_same_second_gets_a_file_of_its_own(tmp_path: Path) -> None:
    first = csvfile.write(tmp_path / "output", "changes", ["Change"], [{"Change": 1}], "M", "T1")
    second = csvfile.write(tmp_path / "output", "changes", ["Change"], [{"Change": 2}], "M", "T1")
    third = csvfile.write(tmp_path / "output", "changes", ["Change"], [{"Change": 3}], "M", "T1")
    assert [p.name for p in (first, second, third)] == [
        "status-changes-T1.csv",
        "status-changes-T1-2.csv",
        "status-changes-T1-3.csv",
    ]
    assert "1" in first.read_text() and "2" in second.read_text()
