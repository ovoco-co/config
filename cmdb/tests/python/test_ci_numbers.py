"""Each configuration item gets the next CI number, issued once and never again."""

from pathlib import Path

from cmdbkit import model
from cmdbkit.records import check, files, numbers
from cmdbkit.records.files import Found, Record

KIT_MODEL = Path(__file__).resolve().parents[2] / "schema" / "uaf"

DAY = "2026-10-25"


def role(whole: str, part: str, kind: str = "Component") -> Record:
    return {"Name": f"{whole}, {part}", "whole": whole, "filledBy": part, "roleKind": kind}


def number(name: str, of: str | None, retired: str | None = None) -> Record:
    found: Record = {"Name": name, "aliasKind": "CI Number", "reissuable": False}
    if of is not None:
        found["of"] = of
    if retired:
        found["retiredDate"] = retired
    return found


def records(**types: list[Record]) -> Found:
    keys = {"software": "Software", "roles": "Resource Role", "aliases": "Alias"}
    return Found({keys[k]: v for k, v in types.items()})


def test_the_items_are_the_software_that_fill_a_component_role() -> None:
    found = records(
        software=[{"Name": "Route Engine"}, {"Name": "Oracle"}, {"Name": "Map View"}],
        roles=[
            role("PLN", "route engine"),
            role("PLN", "Map View"),
            role("Host", "Oracle", "Host"),
        ],
    )
    assert numbers.items(found) == ["Map View", "Route Engine"]


def test_the_next_number_is_after_the_highest_ci_number_retired_or_not() -> None:
    found = records(
        aliases=[
            number("CI-00002", "A"),
            number("CI-00007", "B", retired="2026-01-01"),
            number("SS-00040", None),
            {"Name": "PN-9", "aliasKind": "Part Number"},
        ]
    )
    assert numbers.next_number(found) == 8
    assert numbers.next_number(records()) == 1


def test_each_item_with_no_number_gets_the_next_one_in_the_order_of_names() -> None:
    found = records(
        software=[{"Name": "Route Engine"}, {"Name": "Map View"}, {"Name": "Data Store"}],
        roles=[role("PLN", "Route Engine"), role("PLN", "Map View"), role("PLN", "Data Store")],
        aliases=[number("CI-00025", "data store")],
    )
    assert numbers.issue(found, DAY) == [
        {
            "Name": "CI-00026",
            "description": "Issued to Map View.",
            "of": "Software: Map View",
            "issuedDate": DAY,
            "reissuable": False,
            "aliasKind": "CI Number",
            "recordName": "CI-00026",
        },
        {
            "Name": "CI-00027",
            "description": "Issued to Route Engine.",
            "of": "Software: Route Engine",
            "issuedDate": DAY,
            "reissuable": False,
            "aliasKind": "CI Number",
            "recordName": "CI-00027",
        },
    ]


def test_an_item_with_a_number_gets_none() -> None:
    found = records(
        software=[{"Name": "Route Engine"}],
        roles=[role("PLN", "Route Engine")],
        aliases=[number("CI-00001", "ROUTE ENGINE")],
    )
    assert numbers.issue(found, DAY) == []


def test_a_retired_item_gets_none_and_an_item_whose_number_alone_is_retired_gets_a_new_one() -> (
    None
):
    found = records(
        software=[
            {"Name": "Old View", "retiredDate": "2026-05-01"},
            {"Name": "Route Engine"},
        ],
        roles=[role("PLN", "Old View"), role("PLN", "Route Engine")],
        aliases=[
            number("CI-00001", "Old View", retired="2026-05-01"),
            number("CI-00002", "Route Engine", retired="2026-06-01"),
        ],
    )
    assert numbers.items(found) == ["Route Engine"]
    assert [(a["Name"], a["of"]) for a in numbers.issue(found, DAY)] == [
        ("CI-00003", "Software: Route Engine")
    ]


# The item an alias or a role names, by its type


def test_a_typed_alias_counts_as_the_items_number_and_another_type_does_not() -> None:
    found = records(
        software=[{"Name": "Workflow Control"}, {"Name": "Route Engine"}],
        roles=[role("PLN", "Workflow Control"), role("PLN", "Route Engine")],
        aliases=[
            number("CI-00001", "Software: Workflow Control"),
            number("CI-00002", "Actual Resource: Route Engine"),
        ],
    )
    assert [a["of"] for a in numbers.issue(found, DAY)] == ["Software: Route Engine"]
    assert [f.name for f in numbers.missing(found)] == ["Route Engine"]


def test_a_typed_filled_by_names_an_item_and_another_type_does_not() -> None:
    found = records(
        software=[{"Name": "Route Engine"}, {"Name": "Map View"}],
        roles=[
            role("PLN", "Software: Route Engine"),
            role("PLN", "Hardware Model: Map View"),
        ],
    )
    assert numbers.items(found) == ["Route Engine"]


def test_a_number_written_in_lower_case_is_counted() -> None:
    found = records(
        software=[{"Name": "Route Engine"}],
        roles=[role("PLN", "Route Engine")],
        aliases=[number("ci-00026", "route engine")],
    )
    assert numbers.next_number(found) == 27
    assert numbers.issue(found, DAY) == []


def test_a_number_issued_to_an_item_whose_name_another_record_has_passes_the_check() -> None:
    kit = model.load(KIT_MODEL)
    found = files.read(kit, KIT_MODEL / "data")
    names = {
        str(r["Name"]).casefold()
        for t, rows in found.records.items()
        if t != "Software"
        for r in rows
    }
    numbered = {numbers.item_of(a).casefold() for a in found.records["Alias"]}
    shared = next(
        str(s["Name"])
        for s in found.records["Software"]
        if str(s["Name"]).casefold() in names and str(s["Name"]).casefold() not in numbered
    )
    found.records["Resource Role"] = [*found.records["Resource Role"], role("PLN", shared)]
    issued = numbers.issue(found, DAY)
    assert [a["of"] for a in issued] == [f"Software: {shared}"]
    found.records["Alias"] = [*found.records["Alias"], *issued]
    assert [f for f in check.findings(kit, found) if f.name in (shared, issued[0]["Name"])] == []
