"""The acceptance scenarios of listing the Features with no design document."""

import csv
import json
from pathlib import Path

import pytest

from cmkit import cli
from tests.unit.test_status_design import item, loaded, workspace


def run(folder: Path, capsys: pytest.CaptureFixture[str], *more: str) -> tuple[int, str]:
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), *more, "status", "design-documents"])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_a_feature_with_no_design_document_is_listed_and_written_and_the_report_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace(tmp_path)
    loaded(tmp_path)
    item(tmp_path, 217, "Feature", "Approved", None)
    item(tmp_path, 218, "Feature", "Active", "SDD-14 rev B")
    code, out = run(tmp_path, capsys)
    assert code == 1
    assert out.splitlines()[0] == "As of 2026-10-24T10:01:00Z (work-items load)"
    written = Path(out.splitlines()[-1].removeprefix("File: "))
    assert written.name.startswith("status-design-documents-")
    with written.open(encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    assert [r[:3] for r in rows] == [
        ["Feature", "Title", "State"],
        ["217", "Title 217", "Approved"],
    ]


def test_every_feature_naming_a_design_document_gives_no_row_and_exit_0(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace(tmp_path)
    loaded(tmp_path)
    item(tmp_path, 218, "Feature", "Active", "SDD-14 rev B")
    code, out = run(tmp_path, capsys)
    assert code == 0 and "(no rows)" in out


@pytest.mark.parametrize(
    ("line", "load", "message"),
    [
        (False, True, "Settings file names no work_tracking.design_document_field"),
        (True, False, "No work-items load has run; run cm record load work-items"),
    ],
)
def test_the_report_refuses_with_exit_2_naming_why(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], line: bool, load: bool, message: str
) -> None:
    workspace(tmp_path, line=line)
    if load:
        loaded(tmp_path)
    code, out = run(tmp_path, capsys)
    assert (code, out.strip()) == (2, message)


def test_a_load_that_did_not_read_the_field_is_refused_with_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace(tmp_path)
    loaded(tmp_path, fields=[])
    code, out = run(tmp_path, capsys)
    assert code == 2
    assert out.strip() == (
        "The latest work-items load did not read Custom.DesignDocument;"
        " run cm record load work-items"
    )


def test_the_json_gives_the_rows_the_time_the_load_and_the_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace(tmp_path)
    loaded(tmp_path)
    item(tmp_path, 217, "Feature", "Approved", None)
    code, out = run(tmp_path, capsys, "--json")
    body = json.loads(out)
    assert code == 1
    assert (body["as_of"], body["load"]) == ("2026-10-24T10:01:00Z", "work-items")
    assert body["rows"] == [{"Feature": 217, "Title": "Title 217", "State": "Approved"}]
    assert Path(body["file"]).is_file()
