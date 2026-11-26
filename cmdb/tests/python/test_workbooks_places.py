from pathlib import Path
from typing import Any

import pytest

from cmdbkit import model
from cmdbkit.records.files import Finding
from cmdbkit.workbooks import intake, places

ATTRIBUTES: dict[str, dict[str, Any]] = {
    "Product": {
        "owner": {"type": 1, "referenceType": "Team", "required": True},
        "fielded": {"type": 0, "defaultTypeId": 4},
        "sites": {"type": 1, "referenceType": "Site", "max": -1},
    },
    "Team": {},
    "Site": {},
}
MODEL = model.Model(Path("."), [{"name": n} for n in ATTRIBUTES], ATTRIBUTES)
HEAD = ["Name", "owner", "fielded", "sites", "Source", "Note to CM"]
RETURNED = intake.rows_of(
    MODEL,
    "Product",
    [
        HEAD,
        ["descriptions"],
        ["Kestrel", "Planning Teem", "soon", "North; North", "Products.xlsx, row 2"],
        [None, "Planning"],
    ],
)
WHERE = {"Product": places.Place("Products", RETURNED)}


@pytest.mark.parametrize(
    ("finding", "line"),
    [
        (
            Finding("Product", "Kestrel", "no-such-record", "owner: Planning Teem"),
            'Products, row 3, owner: names Team "Planning Teem", which no row or record has',
        ),
        (
            Finding("Product", "Kestrel", "wrong-kind", "fielded"),
            "Products, row 3, fielded: soon is not a day written as YYYY-MM-DD",
        ),
        (
            Finding("Product", "Kestrel", "listed-twice", "sites: North"),
            'Products, row 3, sites: names "North" twice',
        ),
        (Finding("Product", "", "no-name", ""), "Products, row 4: has no Name"),
        (
            Finding("Product", "Kestrel", "no-value", "owner"),
            "Products, row 3, owner: is required and is blank",
        ),
        (
            Finding("Product", "Kestrel", "too-long", "Name"),
            "Products, row 3, Name: is longer than the column holds",
        ),
    ],
)
def test_a_finding_in_a_sheet_s_row_is_named_by_sheet_row_and_column_in_words(
    finding: Finding, line: str
) -> None:
    assert places.placed(MODEL, finding, WHERE) == line


def test_a_finding_in_a_record_no_sheet_holds_keeps_its_type_and_name() -> None:
    finding = Finding("Team", "Ops", "no-value", "lead")
    assert places.placed(MODEL, finding, WHERE) == "Team Ops: no-value: lead"


def test_a_name_two_rows_of_a_sheet_have_is_named_with_both_rows() -> None:
    returned = intake.rows_of(MODEL, "Product", [HEAD, [], ["Kestrel"], ["kestrel "]])
    assert places.repeats({"Product": places.Place("Products", returned)}) == [
        "Products, rows 3 and 4: the same Name, Kestrel"
    ]
