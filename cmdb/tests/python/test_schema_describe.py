from pathlib import Path
from typing import Any

from cmdbkit import model
from cmdbkit.schema import describe

ATTRIBUTES: dict[str, dict[str, Any]] = {
    "Site System": {
        "site": {
            "type": 1,
            "referenceType": "Deployment Site",
            "required": True,
            "description": "The site the system is at.",
        },
        "networkLevel": {"type": 1, "referenceType": "Network Level", "description": "Its level."},
        "parts": {"type": 1, "referenceType": "Part", "max": -1, "description": "Its parts."},
        "fielded": {"type": 0, "defaultTypeId": 4, "description": "When it was fielded."},
        "parent": {
            "type": 1,
            "referenceType": "Site System",
            "description": "The system above it.",
        },
    },
    "Deployment Site": {"code": {"type": 0, "description": "The site's code.", "identity": 1}},
    "Network Level": {},
    "Part": {},
}
STRUCTURE = [
    {"name": "Site System", "description": "A system at a site."},
    {"name": "Deployment Site", "description": "A product deployed at one place."},
    {"name": "Network Level", "description": "A network's level."},
    {"name": "Part", "description": "A part."},
]
MODEL = model.Model(Path("."), STRUCTURE, ATTRIBUTES)


def test_a_type_has_a_section_with_what_a_record_is_and_a_row_per_attribute() -> None:
    page = describe.page_of(MODEL, ["Site System"])
    assert "## Site System\n\nA system at a site." in page
    assert "| site | The site the system is at. | one Deployment Site | yes | |" in page
    assert "| parts | Its parts. | several Part | | |" in page
    assert "| fielded | When it was fielded. | date | | |" in page


def test_the_page_lists_the_types_the_named_types_name_once_each() -> None:
    page = describe.page_of(MODEL, ["Site System", "Deployment Site"])
    named = page.split("## Types These Name")[1]
    assert named.count("- Network Level: A network's level.") == 1
    assert "- Part: A part." in named
    assert "Deployment Site:" not in named and "Site System:" not in named


def test_the_identity_column_marks_the_attributes_that_tell_one_record_from_another() -> None:
    page = describe.page_of(MODEL, ["Deployment Site", "Site System"])
    assert "| code | The site's code. | text | | 1 |" in page
    assert "| Name | The record's name | text | yes | 1 |" in page.split("## Site System")[1]


def test_the_page_says_how_the_named_types_link() -> None:
    page = describe.page_of(MODEL, ["Site System", "Deployment Site"])
    links = page.split("## How These Types Link")[1].split("## Types These Name")[0]
    assert "- A Site System names one Deployment Site in `site`." in links
    assert "- A Site System names one Site System in `parent`." in links
    assert "Network Level" not in links and "Part" not in links
    alone = describe.page_of(MODEL, ["Deployment Site"])
    assert "## How These Types Link" not in alone


def test_the_kit_s_site_types_say_what_each_is_and_is_not() -> None:
    kit = model.load(Path(__file__).resolve().parents[2] / "schema" / "uaf")
    page = describe.page_of(
        kit,
        [
            "Actual Location",
            "Fielded Capability",
            "Capability Configuration",
            "Actual Resource Role",
            "Version",
        ],
    )
    sections = {s.split("\n", 1)[0]: s for s in page.split("\n## ")[1:]}
    assert "a site named for its command" in sections["Actual Location"]
    system = sections["Fielded Capability"]
    assert "North Site T4" in system
    place = next(line for line in system.splitlines() if line.startswith("| location |"))
    assert "North Site" in place and "Never the customer, such as Customer A" in place
    installed = sections["Actual Resource Role"]
    build = next(line for line in installed.splitlines() if line.startswith("| version |"))
    assert "b412" in build
    delivered = next(line for line in installed.splitlines() if line.startswith("| deliveredIn |"))
    assert "Q125" in delivered
    assert "Customer A" in sections["Capability Configuration"]


def test_a_type_whose_name_starts_with_a_vowel_takes_an() -> None:
    kit = model.load(Path(__file__).resolve().parents[2] / "schema" / "uaf")
    links = describe.links_of(kit, ["Actual Location", "Fielded Capability"])
    assert "- An Actual Location names one Actual Location in `parent`." in links
    assert "- A Fielded Capability names one Actual Location in `location`." in links
