"""Writes the SVD of a test workspace release from the server's records, then takes a value away."""

import csv
import os
import re
from pathlib import Path

import pytest

from cmkit import cli
from cmkit.release import svd

pytestmark = pytest.mark.integration

TAG = "Release-1.0"
SECTION = (
    '\n[svd]\nsections_folder = "svd"\nsystem = "Rehearsal Features"\n'
    'prepared_for = "The program office"\nprepared_by = "The configuration management lead"\n'
    'distribution = "Distribution A"\n'
)
FIELDS = {
    "DocNumber": ("EXT0000599", "Information.documentNumber"),
    "DocDate": ("2026-10-28", "Information.publishDate"),
    "Version": ("1.0", "Version.versionNumber"),
    "DeliveryOrder": ("DO-7", "CDRL.deliveryOrder"),
    "CDRL": ("A001", "CDRL.cdrlNumber"),
    "Contract": ("N00000-26-D-0001", "CDRL.contract"),
    "DiskDate": ("2026-10-28", "Release.diskDate"),
    "SVD Rev": ("A", "Information.revision"),
}


def write_values(path: Path, fields: dict[str, tuple[str, str]]) -> None:
    with path.open("w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["Tag", "Part", "Name", "Value", "Detail", "Record"])
        for name, (value, record) in fields.items():
            out.writerow([TAG, "field", name, value, "", record])
        out.writerow([TAG, "component", "Mission Planner", "1.0", "", "Component"])
        out.writerow([TAG, "document", "SVD-1", "A", "Software Version Description", "Information"])


def cm(folder: Path, *args: str) -> int:
    return cli.main(["--workspace", str(folder), *args])


def test_the_release_gets_its_svd_and_a_value_taken_away_is_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    # The test's own svd section takes the place of any the workspace's settings file states.
    text = re.sub(r"\n\[svd\]\n(?:[^\[\n][^\n]*\n|\n)*", "\n", source.read_text())
    (tmp_path / "settings.toml").write_text(text + SECTION)
    (tmp_path / "svd").mkdir()
    for number in svd.FROM_FILES:
        (tmp_path / "svd" / svd.file_name(number)).write_text(f"Text of section {number}.\n")
    (tmp_path / "media").mkdir()
    (tmp_path / "media" / "readme.txt").write_text("release media\n")
    write_values(tmp_path / "values.csv", FIELDS)
    assert cm(tmp_path, "record", "create") == 0
    assert cm(tmp_path, "record", "load", "work-items") in (0, 1)
    assert cm(tmp_path, "record", "load", "code") == 0
    assert cm(tmp_path, "record", "load", "tags") == 0
    assert cm(tmp_path, "release", "problems", TAG) == 0
    assert cm(tmp_path, "release", "media", TAG, str(tmp_path / "media")) == 0
    assert cm(tmp_path, "release", "values", str(tmp_path / "values.csv")) == 0
    capsys.readouterr()

    assert cm(tmp_path, "release", "svd", TAG) == 0
    out = capsys.readouterr().out.splitlines()
    assert "DocNumber: EXT0000599, from Information.documentNumber" in out
    written = Path(out[-1].removeprefix("Wrote "))
    document = written.read_text()
    headings = [line for line in document.splitlines() if line.startswith("### ")]
    assert headings == [f"### {n} {t}" for n, t in svd.SECTIONS if "." in n]
    problems = document.split("### 3.7 Possible Problems And Known Errors")[1]
    rows = [line for line in problems.splitlines() if line[:3].strip("| ").isdigit()]
    assert rows
    assert all("Correct it in the next" in r and "Refresh the screen" in r for r in rows)
    assert "<div>" not in problems

    write_values(tmp_path / "values.csv", {k: v for k, v in FIELDS.items() if k != "DocNumber"})
    assert cm(tmp_path, "release", "values", str(tmp_path / "values.csv")) == 0
    capsys.readouterr()
    assert cm(tmp_path, "release", "svd", TAG) == 1
    out = capsys.readouterr().out.splitlines()
    assert "absent: DocNumber, from Information.documentNumber" in out
    assert out[-1] == "No document written"
    assert sorted(written.parent.glob(f"svd-{TAG}-*.md")) == [written]
