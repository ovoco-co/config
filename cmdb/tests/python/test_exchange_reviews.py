"""`cmdb exchange reviews` loads cm-kit's reviews sheet as Document Review Reports."""

import json
import shutil
from pathlib import Path
from typing import Any

from toml_text import toml_string

from cmdbkit import cli
from cmdbkit.exchange import reviews

ROOT = Path(__file__).resolve().parents[2]
HEADER = "Document,Revision,Reviewer,Reviewed On,Comments,Open\n"
SHEET = (
    HEADER
    + "SDD-12,B,EXAMPLE\\avery.quill,2026-11-02,4,1\n"
    + "SDD-12,B,Blair Bellweather,2026-11-05,3,0\n"
)


def records(**more: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Return a document revision, two people, and an account for one of them."""
    found: dict[str, list[dict[str, Any]]] = {
        "Information": [
            {"Name": "Route Planner SDD B", "documentNumber": "SDD-12", "revision": "B"}
        ],
        "Actual Person": [{"Name": "Avery Quill"}, {"Name": "Blair Bellweather"}],
        "Account Access": [
            {
                "Name": "avery.quill on EXAMPLE",
                "accountFor": "Avery Quill",
                "domain": "EXAMPLE",
                "accountName": "avery.quill",
            }
        ],
        "Document Review Report": [],
    }
    return found | more


def test_each_document_and_revision_is_one_report_with_its_reviewers_and_counts() -> None:
    rows, skipped = reviews.rows_of(SHEET)
    made, left = reviews.reports(rows, records())
    assert skipped == [] and left == []
    assert made == [
        {
            "Name": "SDD-12 B review",
            "reportNumber": "SDD-12 B review",
            "document": "Route Planner SDD B",
            "reviewers": ["Avery Quill", "Blair Bellweather"],
            "reviewDate": "2026-11-05",
            "commentCount": "7",
            "openCount": "1",
        }
    ]


def test_a_row_the_sheet_s_rules_fault_is_skipped_with_its_line() -> None:
    rows, skipped = reviews.rows_of(
        HEADER + "SDD-12,B,Blair Bellweather,2026-11-05,1,2\nSDD-12,B,,2026-11-05,1,0\n"
    )
    assert rows == []
    assert skipped == [(2, "more open than comments"), (3, "no Reviewer")]


def test_a_sheet_lacking_a_column_is_refused_naming_it() -> None:
    try:
        reviews.rows_of("Document,Revision\nSDD-12,B\n")
    except reviews.Unreadable as error:
        assert "Reviewer" in str(error)
    else:
        raise AssertionError("refused nothing")


def test_a_document_no_record_states_is_left_out_naming_it() -> None:
    rows, _ = reviews.rows_of(HEADER + "SDD-99,A,Blair Bellweather,2026-11-05,1,0\n")
    made, left = reviews.reports(rows, records())
    assert made == []
    assert left == ["SDD-99 A: no Information record states the document and revision"]


def test_a_reviewer_no_person_or_account_names_is_left_out_of_the_list_and_named() -> None:
    rows, _ = reviews.rows_of(HEADER + "SDD-12,B,EXAMPLE\\nobody,2026-11-05,1,0\n")
    made, left = reviews.reports(rows, records())
    assert "reviewers" not in made[0]
    assert left == ["SDD-12 B: the reviewer EXAMPLE\\nobody matches no person"]


def test_the_merge_adds_a_new_report_corrects_a_changed_one_and_keeps_its_other_values() -> None:
    rows, _ = reviews.rows_of(SHEET)
    made, _ = reviews.reports(rows, records())
    held = [{**made[0], "openCount": "3", "chairedBy": "Avery Quill"}]
    merged, outcomes = reviews.merged(held, made)
    assert merged == [{**made[0], "chairedBy": "Avery Quill"}]
    assert outcomes == {"added": [], "corrected": ["SDD-12 B review"], "unchanged": []}
    again, outcomes = reviews.merged(merged, made)
    assert again == merged
    assert outcomes == {"added": [], "corrected": [], "unchanged": ["SDD-12 B review"]}


def workspace(folder: Path) -> Path:
    shutil.copytree(ROOT / "schema" / "uaf" / "data", folder / "data")
    information = folder / "data" / "information.json"
    held = json.loads(information.read_text())
    held.append({"Name": "Route Planner SDD B", "documentNumber": "SDD-12", "revision": "B"})
    information.write_text(json.dumps(held))
    (folder / "settings.toml").write_text(f"""
[workspace]
name = "local"
network = "unclassified"

[database]
server = "127.0.0.1"
port = 1
name = "CM"
user = "cmdbkit"

[model]
folder = {toml_string(ROOT / "schema" / "uaf")}
data = {toml_string(folder / "data")}
""")
    return folder


def test_the_command_writes_the_reports_and_a_second_run_writes_nothing(tmp_path: Path) -> None:
    folder = workspace(tmp_path / "workspace")
    sheet = tmp_path / "reviews.csv"
    sheet.write_text(HEADER + "SDD-12,B,Blair Bellweather,2026-11-05,3,0\n")
    report = folder / "data" / "document-review-report.json"
    before = report.read_text()
    words = ["--workspace", str(folder), "exchange", "reviews", str(sheet)]
    assert cli.main([*words, "--dry-run"]) == 0
    assert report.read_text() == before
    assert cli.main(words) == 0
    written = report.read_text()
    assert "SDD-12 B review" in written
    assert cli.main(words) == 0
    assert report.read_text() == written
    assert cli.main(["--workspace", str(folder), "records", "check"]) == 0


def test_the_command_writes_into_a_working_set_s_folder_when_named(tmp_path: Path) -> None:
    folder = workspace(tmp_path / "workspace")
    into = tmp_path / "set"
    shutil.copytree(folder / "data", into)
    sheet = tmp_path / "reviews.csv"
    sheet.write_text(HEADER + "SDD-12,B,Blair Bellweather,2026-11-05,3,0\n")
    before = (folder / "data" / "document-review-report.json").read_text()
    words = ["--workspace", str(folder), "exchange", "reviews", str(sheet), "--into", str(into)]
    assert cli.main(words) == 0
    assert "SDD-12 B review" in (into / "document-review-report.json").read_text()
    assert (folder / "data" / "document-review-report.json").read_text() == before
