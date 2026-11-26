from pathlib import Path
from typing import Any

from cmdbkit import model, trial
from cmdbkit.records.files import Found

ATTRIBUTES: dict[str, dict[str, Any]] = {
    "Site System": {"site": {"type": 0}, "networkLevel": {"type": 0}, "parts": {"type": 0}},
    "Deployment Site": {"code": {"type": 0}},
}
MODEL = model.Model(Path("."), [{"name": n} for n in ATTRIBUTES], ATTRIBUTES)


def test_each_attribute_is_counted_and_an_empty_list_counts_as_unstated() -> None:
    found = Found(
        {
            "Site System": [
                {"Name": "A", "site": "North", "parts": []},
                {"Name": "B", "site": "South", "networkLevel": "High"},
            ]
        }
    )
    gaps = trial.gaps_of(MODEL, found, ["Site System"])
    assert gaps == [trial.Gaps("Site System", 2, {"networkLevel": 1, "parts": 0, "site": 2})]
    assert gaps[0].unstated() == ["parts"]


def test_a_type_with_no_trial_records_is_named_as_having_none() -> None:
    gaps = trial.gaps_of(MODEL, Found({"Deployment Site": []}), ["Deployment Site"])
    assert gaps == [trial.Gaps("Deployment Site", 0, {"code": 0})]
    assert gaps[0].unstated() == []
    assert trial.lines_of(gaps) == ["Deployment Site: no trial records"]


def test_the_lines_list_the_unstated_attributes_first_then_the_counts() -> None:
    gaps = [trial.Gaps("Site System", 2, {"networkLevel": 1, "parts": 0, "site": 2})]
    assert trial.lines_of(gaps) == [
        "Site System: 2 records",
        "  not stated: parts",
        "  networkLevel: 1 of 2",
        "  site: 2 of 2",
    ]
