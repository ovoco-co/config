"""The model holds no type or attribute that no check, report, or record uses."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "schema" / "uaf"
GONE = ("Code Review", "Produced Report", "Report Location")


def test_the_model_has_none_of_the_types_taken_out() -> None:
    structure = json.loads((MODEL / "schema-structure.json").read_text())
    attributes = json.loads((MODEL / "schema-attributes.json").read_text())
    assert [t["name"] for t in structure if t["name"] in GONE] == []
    assert [t for t in GONE if t in attributes] == []
    assert "workPackage" not in attributes["Document Review Report"]


def test_the_sample_records_hold_none_of_them() -> None:
    data = MODEL / "data"
    assert [
        n
        for n in ("code-review.json", "produced-report.json", "report-location.json")
        if (data / n).exists()
    ] == []
    reports = json.loads((data / "document-review-report.json").read_text())
    assert [r["Name"] for r in reports if "workPackage" in r] == []
