from pathlib import Path

import pytest

from cmkit import sheet


def test_a_sheet_saved_in_the_windows_encoding_is_read(tmp_path: Path) -> None:
    path = tmp_path / "s.csv"
    path.write_bytes("Service,Owner\nCafé,Renée\n".encode("cp1252"))
    assert sheet.read(path, ["Service", "Owner"]) == [(2, {"Service": "Café", "Owner": "Renée"})]


def test_a_sheet_saved_as_utf8_with_its_mark_is_read(tmp_path: Path) -> None:
    path = tmp_path / "s.csv"
    path.write_bytes("Service,Owner\nCafé,Edo\n".encode("utf-8-sig"))
    assert sheet.read(path, ["Service", "Owner"])[0][1]["Service"] == "Café"


def test_a_sheet_with_semicolons_between_its_columns_says_so(tmp_path: Path) -> None:
    path = tmp_path / "s.csv"
    path.write_text("Service;Owner\nMail;Edo\n")
    with pytest.raises(sheet.NoColumn, match="commas between the columns"):
        sheet.read(path, ["Service", "Owner"])
