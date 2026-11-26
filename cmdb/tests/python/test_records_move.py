"""The move of a folder's records from one model to another, by the new model's map."""

from pathlib import Path
from typing import Any

import pytest

from cmdbkit import model, settings
from cmdbkit.records import move

Records = dict[str, list[dict[str, Any]]]


def model_of(attributes: dict[str, dict[str, Any]], lists: tuple[str, ...] = ()) -> model.Model:
    structure: list[dict[str, Any]] = [{"name": "Things", "parent": None}]
    structure.append({"name": "Lookup Types", "parent": None})
    structure += [
        {"name": n, "parent": "Lookup Types" if n in lists else "Things"} for n in attributes
    ]
    return model.Model(Path("."), structure, attributes)


OLD = model_of(
    {
        "Product": {
            "owner": {"type": 1, "referenceType": "Team"},
            "status": {"type": 1, "referenceType": "Product Status"},
            "kind": {"type": 0},
            "since": {"type": 0, "defaultTypeId": 4},
        },
        "Team": {"lead": {"type": 0}},
        "Vendor": {"status": {"type": 0}},
        "Organization": {"orgType": {"type": 1, "referenceType": "Organization Type"}},
        "Organization Type": {},
        "Product Status": {},
        "Note": {"text": {"type": 0}},
        "Gone": {},
        "Waived": {"waiver": {"type": 1, "referenceType": "Waiver"}, "control": {"type": 0}},
        "Waiver": {},
        "Fitted": {"product": {"type": 1, "referenceType": "Product"}},
    },
    lists=("Organization Type", "Product Status"),
)
NEW = model_of(
    {
        "System": {
            "readiness": {"type": 1, "referenceType": "Readiness Kind"},
            "kind": {"type": 0},
            "description": {"type": 0},
        },
        "Actual Organization": {
            "organizationType": {"type": 1, "referenceType": "Organization Type"},
            "description": {"type": 0},
        },
        "Duty": {
            "assignedTo": {"type": 1, "referenceType": "Actual Organization"},
            "scopeOf": {"type": 1, "referenceType": ["System", "Actual Organization"]},
        },
        "Note": {"text": {"type": 0}},
        "Waiver": {"controls": {"type": 1, "referenceType": "Control", "max": -1}},
        "Control": {},
        "Organization Type": {},
        "Readiness Kind": {},
    },
    lists=("Organization Type", "Readiness Kind"),
)
MAP: dict[str, Any] = {
    "sameName": ["Actual Organization"],
    "types": {
        "Product": {
            "to": "System",
            "attributes": {"owner": None, "status": "readiness", "since": None},
            "describe": {"since": "In production since {value}."},
            "write": [
                {
                    "from": "owner",
                    "type": "Duty",
                    "values": {
                        "Name": "Owner, {NewName}",
                        "assignedTo": "{value}",
                        "scopeOf": "{NewType}: {NewName}",
                    },
                }
            ],
        },
        "Team": {
            "to": "Actual Organization",
            "set": {"organizationType": "Team"},
            "describe": {"lead": "Led by {value}."},
        },
        "Vendor": {
            "to": "Actual Organization",
            "set": {"organizationType": "Vendor"},
            "carriedValues": {"status": ["Active"]},
            "describe": {"status": "Status: {value}."},
        },
        "Organization": {
            "to": "Actual Organization",
            "attributes": {"orgType": "organizationType"},
        },
        "Product Status": {"to": "Readiness Kind"},
        "Gone": {"drop": "nothing of it is kept"},
        "Waived": {
            "fold": {
                "into": "Waiver",
                "by": "waiver",
                "attribute": "controls",
                "value": "{control}",
                "ensure": "Control",
            }
        },
    },
    "lists": {
        "Readiness Kind": {"Active": "InService"},
        "Organization Type": {"Supplier": "Vendor"},
    },
    "records": {},
}
SEEDED: Records = {
    "Readiness Kind": [{"Name": "InService"}, {"Name": "Deployed"}],
    "Organization Type": [{"Name": "Team"}, {"Name": "Vendor"}, {"Name": "Company"}],
}


def moved(records: Records, the_map: dict[str, Any] | None = None) -> move.Moved:
    return move.move_all(OLD, records, NEW, SEEDED, the_map or MAP, "local")


def one(found: move.Moved, type_name: str, name: str) -> dict[str, Any]:
    return next(r for r in found.records[type_name] if r["Name"] == name)


def test_a_record_takes_its_new_type_and_attribute_names_and_keeps_its_name() -> None:
    found = moved(
        {"Product": [{"Name": "Kestrel", "kind": "System of Systems", "status": "Active"}]}
    )
    assert one(found, "System", "Kestrel") == {
        "Name": "Kestrel",
        "kind": "System of Systems",
        "readiness": "InService",
    }
    assert found.report["Moved"] == ["Product -> System: 1"]


def test_a_value_with_no_attribute_of_its_own_goes_into_the_description_with_a_label() -> None:
    found = moved({"Product": [{"Name": "Kestrel", "since": "2025-10-01"}]})
    assert one(found, "System", "Kestrel")["description"] == "In production since 2025-10-01."


def test_a_value_the_map_says_needs_no_words_is_not_described() -> None:
    found = moved(
        {"Vendor": [{"Name": "Dell", "status": "Active"}, {"Name": "Acme", "status": "Gone"}]}
    )
    assert "description" not in one(found, "Actual Organization", "Dell")
    assert one(found, "Actual Organization", "Acme")["description"] == "Status: Gone."


def test_a_write_makes_a_record_from_a_value_with_its_type_where_names_are_shared() -> None:
    found = moved(
        {
            "Product": [{"Name": "Example Solutions", "owner": "Example Solutions"}],
            "Team": [{"Name": "Example Solutions"}],
        }
    )
    assert one(found, "Duty", "Owner, Example Solutions") == {
        "Name": "Owner, Example Solutions",
        "assignedTo": "Example Solutions",
        "scopeOf": "System: Example Solutions",
    }
    assert found.report["Typed"] == [
        "Duty Owner, Example Solutions.scopeOf: System: Example Solutions"
    ]


def test_a_typed_value_whose_name_no_other_type_shares_is_written_bare() -> None:
    found = moved({"Product": [{"Name": "Kestrel", "owner": "CM"}], "Team": [{"Name": "CM"}]})
    assert one(found, "Duty", "Owner, Kestrel")["scopeOf"] == "Kestrel"


def test_records_of_one_name_in_a_joined_type_are_one_record_with_both_descriptions() -> None:
    found = moved(
        {
            "Organization": [
                {"Name": "Dell", "orgType": "Supplier", "description": "Sells servers."}
            ],
            "Vendor": [{"Name": "Dell", "description": "Hardware."}],
        }
    )
    assert one(found, "Actual Organization", "Dell") == {
        "Name": "Dell",
        "organizationType": "Vendor",
        "description": "Hardware. Sells servers.",
    }
    assert found.report["Joined"] == ["Actual Organization Dell: Vendor and Organization"]
    assert "Differs" not in found.report


def test_a_value_the_map_sets_by_default_yields_to_one_a_record_states() -> None:
    found = moved(
        {
            "Organization": [{"Name": "Example Solutions", "orgType": "Company"}],
            "Vendor": [{"Name": "Example Solutions"}],
        }
    )
    assert one(found, "Actual Organization", "Example Solutions")["organizationType"] == "Company"
    assert "Differs" not in found.report


def test_two_records_of_one_name_in_a_type_not_joined_are_not_placed() -> None:
    the_map = {**MAP, "types": {**MAP["types"], "Note": {"to": "System"}}}
    found = moved({"Product": [{"Name": "Kestrel"}], "Note": [{"Name": "Kestrel"}]}, the_map)
    assert found.report["Not placed"] == ["System Kestrel: from Product and Note"]


def test_a_dropped_type_is_left_out_with_its_reason() -> None:
    found = moved({"Gone": [{"Name": "G1"}, {"Name": "G2"}]})
    assert found.report["Left out"] == ["Gone: 2 records; nothing of it is kept"]
    assert "Gone" not in found.records


def test_a_folded_record_becomes_a_value_of_the_record_it_names() -> None:
    found = moved(
        {
            "Waiver": [{"Name": "W1"}],
            "Waived": [{"Name": "W1 covers C1", "waiver": "W1", "control": "C1"}],
        }
    )
    assert one(found, "Waiver", "W1")["controls"] == ["C1"]
    assert one(found, "Control", "C1") == {"Name": "C1"}
    assert found.report["Folded"] == ["Waived W1 covers C1 into Waiver W1"]


def test_a_list_value_is_rewritten_and_keeps_the_folder_s_own_words() -> None:
    found = moved(
        {
            "Product Status": [{"Name": "Active", "description": "In use"}, {"Name": "Planned"}],
            "Product": [{"Name": "Kestrel", "status": "Active"}],
        }
    )
    assert one(found, "Readiness Kind", "InService")["description"] == "Active: In use"
    assert one(found, "Readiness Kind", "Planned") == {"Name": "Planned"}
    assert "list value Readiness Kind: Planned" in found.report["Kept"]


def test_a_type_and_an_attribute_the_map_does_not_name_are_carried_as_they_are() -> None:
    found = moved(
        {"Fitted": [{"Name": "F1", "product": "Kestrel"}], "Product": [{"Name": "Kestrel"}]}
    )
    assert one(found, "Fitted", "F1") == {"Name": "F1", "product": "Kestrel"}
    assert "type Fitted, with 1 records" in found.report["Kept"]
    assert found.attributes["Fitted"]["product"]["referenceType"] == "System"


def test_an_attribute_a_merged_type_lacks_is_not_placed() -> None:
    old = model_of({"Product": {"colour": {"type": 0}}})
    found = move.move_all(
        old, {"Product": [{"Name": "Kestrel", "colour": "red"}]}, NEW, {}, MAP, "T"
    )
    assert found.report["Not placed"] == ["Product Kestrel: colour has no place in System"]


def test_a_reference_is_spelled_as_the_record_it_names_spells_itself() -> None:
    found = moved(
        {"Product": [{"Name": "Kestrel", "owner": "cm team"}], "Team": [{"Name": "CM Team"}]}
    )
    assert one(found, "Duty", "Owner, Kestrel")["assignedTo"] == "CM Team"


def test_a_fill_sets_a_value_on_the_records_it_finds_or_writes_one() -> None:
    old = model_of({"Site": {"product": {"type": 0}}, "Box": {"site": {"type": 0}}})
    new = model_of(
        {
            "Place": {},
            "Box": {"location": {"type": 1, "referenceType": "Place"}, "kind": {"type": 0}},
        }
    )
    the_map = {
        "types": {
            "Site": {
                "to": "Place",
                "attributes": {"product": None},
                "fill": [
                    {
                        "from": "product",
                        "type": "Box",
                        "where": {"location": "{NewName}"},
                        "set": {"kind": "{value}"},
                        "otherwise": {
                            "Name": "{NewName} {value}",
                            "location": "{NewName}",
                            "kind": "{value}",
                        },
                    }
                ],
            },
            "Box": {"attributes": {"site": "location"}},
        }
    }
    found = move.move_all(
        old,
        {
            "Site": [
                {"Name": "North", "product": "Kestrel"},
                {"Name": "South", "product": "Kestrel"},
            ],
            "Box": [{"Name": "North box", "site": "North"}],
        },
        new,
        {},
        the_map,
        "T",
    )
    assert one(found, "Box", "North box")["kind"] == "Kestrel"
    assert one(found, "Box", "South Kestrel") == {
        "Name": "South Kestrel",
        "location": "South",
        "kind": "Kestrel",
    }


def test_a_same_value_is_described_only_where_it_differs_from_the_other_record() -> None:
    old = model_of(
        {
            "Place": {},
            "Box": {"site": {"type": 0}},
            "Install": {"box": {"type": 0}, "site": {"type": 0}},
        }
    )
    new = model_of(
        {
            "Place": {},
            "Box": {"location": {"type": 1, "referenceType": "Place"}},
            "Install": {"whole": {"type": 1, "referenceType": "Box"}, "description": {"type": 0}},
        }
    )
    the_map = {
        "types": {
            "Box": {"attributes": {"site": "location"}},
            "Install": {
                "attributes": {"box": "whole", "site": None},
                "same": {"site": "whole.location"},
            },
        }
    }
    found = move.move_all(
        old,
        {
            "Place": [{"Name": "North"}],
            "Box": [{"Name": "B1", "site": "North"}],
            "Install": [
                {"Name": "I1", "box": "B1", "site": "North"},
                {"Name": "I2", "box": "B1", "site": "South"},
            ],
        },
        new,
        {},
        the_map,
        "T",
    )
    assert "description" not in one(found, "Install", "I1")
    assert one(found, "Install", "I2")["description"] == "Site: South."


def test_a_semicolon_splits_only_a_many_valued_reference_or_a_write_marked_each() -> None:
    old = model_of({"Person": {"role": {"type": 0}}})
    new = model_of({"Person": {}, "Role": {}})
    write = {"from": "role", "type": "Role", "values": {"Name": "{value}"}}
    split = {
        "types": {"Person": {"attributes": {"role": None}, "write": [{**write, "each": True}]}}
    }
    whole = {"types": {"Person": {"attributes": {"role": None}, "write": [write]}}}
    record: Records = {"Person": [{"Name": "Ann", "role": "ISSM; Chair"}]}
    assert [r["Name"] for r in move.move_all(old, record, new, {}, split, "T").records["Role"]] == [
        "ISSM",
        "Chair",
    ]
    assert [r["Name"] for r in move.move_all(old, record, new, {}, whole, "T").records["Role"]] == [
        "ISSM; Chair"
    ]


def test_by_value_moves_each_record_by_the_spec_of_its_value() -> None:
    old = model_of({"Assessment": {"kind": {"type": 0}}})
    new = model_of({"Audit": {}, "Security Assessment": {}, "Assessment": {"kind": {"type": 0}}})
    the_map = {
        "types": {
            "Assessment": {
                "byValue": {
                    "attribute": "kind",
                    "specs": {
                        "FCA": {"to": "Audit", "attributes": {"kind": None}},
                        "Security": {"to": "Security Assessment", "attributes": {"kind": None}},
                    },
                    "otherwise": {},
                }
            }
        }
    }
    found = move.move_all(
        old,
        {
            "Assessment": [
                {"Name": "A1", "kind": "FCA"},
                {"Name": "A2", "kind": "Security"},
                {"Name": "A3", "kind": "SQA"},
            ]
        },
        new,
        {},
        the_map,
        "T",
    )
    assert [r["Name"] for r in found.records["Audit"]] == ["A1"]
    assert [r["Name"] for r in found.records["Security Assessment"]] == ["A2"]
    assert found.records["Assessment"] == [{"Name": "A3", "kind": "SQA"}]


def test_a_list_from_the_new_model_is_seeded_only_where_it_names_no_record() -> None:
    new = model_of(
        {"Kind": {}, "Tag": {"owner": {"type": 1, "referenceType": "Owner"}}, "Owner": {}},
        lists=("Kind", "Tag"),
    )
    seeded = move.seeded_of(new, {"Kind": [{"Name": "K"}], "Tag": [{"Name": "T", "owner": "O"}]})
    assert seeded == {"Kind": [{"Name": "K"}]}


def test_the_map_s_keys_must_name_types_and_attributes_the_models_have() -> None:
    bad = {
        "types": {
            "Nothing": {"to": "System"},
            "Product": {"to": "Nowhere", "attributes": {"colour": "x"}},
        }
    }
    assert move.map_faults(bad, OLD, NEW) == [
        "Nothing: the old model has no such type",
        "Product: the new model has no type Nowhere",
        "Product.colour: the old model has no such attribute",
    ]


def test_a_folder_with_no_map_is_refused(tmp_path: Path) -> None:
    with pytest.raises(settings.Refused, match="move-map.json"):
        move.read_map(tmp_path)


KIT_MODEL = Path(__file__).resolve().parents[2] / "schema" / "uaf"
SHIPPED = move.read_map(KIT_MODEL)
KIT = model.load(KIT_MODEL)
TEXT: dict[str, Any] = {"type": 0}


def ref(target: str, many: bool = False) -> dict[str, Any]:
    return {"type": 1, "referenceType": target, **({"max": -1} if many else {})}


def shipped(attributes: dict[str, dict[str, Any]], records: Records) -> move.Moved:
    return move.move_all(model_of(attributes), records, KIT, {}, SHIPPED, "local")


def test_a_person_s_title_team_and_role_become_a_post_a_fill_and_a_duty() -> None:
    found = shipped(
        {
            "Person": {
                "jobTitle": TEXT,
                "team": ref("Team"),
                "role": TEXT,
                "active": {"type": 0, "defaultTypeId": 2},
            },
            "Team": {},
        },
        {
            "Team": [{"Name": "CM"}],
            "Person": [
                {
                    "Name": "Ann Lee",
                    "jobTitle": "Analyst",
                    "team": "CM",
                    "role": "ISSM; Chair",
                    "active": False,
                }
            ],
        },
    )
    assert one(found, "Post", "Analyst") == {"Name": "Analyst"}
    assert one(found, "Actual Post", "Analyst (Ann Lee)")["organization"] == "CM"
    assert (
        one(found, "Fills Post", "Ann Lee in Analyst (Ann Lee)")["employmentStatus"] == "Departed"
    )
    assert one(found, "Actual Responsibility", "ISSM, Ann Lee")["responsibility"] == "ISSM"
    assert one(found, "Actual Responsibility", "Chair, Ann Lee")["assignedTo"] == "Ann Lee"
    assert one(found, "Actual Person", "Ann Lee")["description"] == "Not on the team now."


def test_an_owner_and_an_organization_become_duties_for_the_record() -> None:
    found = shipped(
        {
            "Product": {
                "owner": ref("Team"),
                "organization": ref("Organization"),
                "inProductionSince": TEXT,
            },
            "Team": {},
            "Organization": {},
        },
        {
            "Team": [{"Name": "SE"}],
            "Organization": [{"Name": "Example Office"}],
            "Product": [
                {
                    "Name": "Kestrel",
                    "owner": "SE",
                    "organization": "Example Office",
                    "inProductionSince": "2025-10-01",
                }
            ],
        },
    )
    owner = one(found, "Actual Responsibility", "Owner, Kestrel, SE")
    assert owner["responsibleRoleKind"] == "ResponsibleOwner" and owner["scopeOf"] == "Kestrel"
    assert (
        one(found, "Actual Responsibility", "Accountable Organization, Kestrel, Example Office")[
            "assignedTo"
        ]
        == "Example Office"
    )
    assert one(found, "System", "Kestrel")["description"] == "In production since 2025-10-01."


def test_a_component_is_part_of_its_product_or_its_parent_with_its_ci_number_an_alias() -> None:
    found = shipped(
        {
            "Product": {},
            "Product Component": {
                "product": ref("Product"),
                "parentComponent": ref("Product Component"),
                "ciNumber": TEXT,
                "componentType": TEXT,
            },
        },
        {
            "Product": [{"Name": "Kestrel"}],
            "Product Component": [
                {
                    "Name": "Planner",
                    "product": "Kestrel",
                    "ciNumber": "CI-00001",
                    "componentType": "CSC",
                },
                {"Name": "Router", "product": "Kestrel", "parentComponent": "Planner"},
            ],
        },
    )
    assert one(found, "Resource Role", "Kestrel, Planner")["whole"] == "Kestrel"
    assert one(found, "Resource Role", "Planner, Router")["whole"] == "Planner"
    assert "Kestrel, Router" not in [r["Name"] for r in found.records["Resource Role"]]
    assert one(found, "Alias", "CI-00001") == {
        "Name": "CI-00001",
        "aliasKind": "CI Number",
        "of": "Planner",
    }
    assert one(found, "Software", "Planner")["softwareKind"] == "CSC"


def test_a_server_s_operating_system_and_sizes_become_records_of_their_own() -> None:
    found = shipped(
        {
            "Server": {
                "operatingSystem": ref("Operating System"),
                "ram": TEXT,
                "inProductionSince": TEXT,
                "status": ref("CI Status"),
            },
            "Operating System": {},
            "CI Status": {},
        },
        {
            "Operating System": [{"Name": "RHEL 8"}],
            "Server": [
                {
                    "Name": "build-01",
                    "operatingSystem": "RHEL 8",
                    "ram": "64 GB",
                    "inProductionSince": "2025-10-01",
                    "status": "In Service",
                }
            ],
        },
    )
    server = one(found, "Actual Resource", "build-01")
    assert server["startDate"] == "2025-10-01" and server["readiness"] == "InService"
    assert one(found, "Actual Resource", "build-01 RHEL 8")["version"] == "RHEL 8"
    assert (
        one(found, "Actual Resource Role", "build-01, build-01 RHEL 8")["roleKind"]
        == "HostedSoftware"
    )
    memory = one(found, "Actual Measurement", "Memory, build-01")
    assert (memory["value"], memory["unit"], memory["measure"]) == ("64", "GB", "Memory")


def test_a_site_s_product_fills_its_fielded_system_and_its_contacts_become_duties() -> None:
    found = shipped(
        {
            "Deployment Site": {
                "product": ref("Product"),
                "version": ref("Product Version"),
                "sitePOC": ref("Person"),
            },
            "Site System": {"site": ref("Deployment Site")},
            "Product": {},
            "Product Version": {"product": ref("Product"), "versionNumber": TEXT},
            "Person": {},
        },
        {
            "Product": [{"Name": "Kestrel"}],
            "Product Version": [
                {"Name": "Kestrel 7.0.5", "product": "Kestrel", "versionNumber": "7.0.5"}
            ],
            "Person": [{"Name": "Ann Lee"}],
            "Deployment Site": [
                {
                    "Name": "North",
                    "product": "Kestrel",
                    "version": "Kestrel 7.0.5",
                    "sitePOC": "Ann Lee",
                },
                {"Name": "South", "product": "Kestrel"},
            ],
            "Site System": [{"Name": "North MPS", "site": "North"}],
        },
    )
    assert one(found, "Fielded Capability", "North MPS")["resourceType"] == "Kestrel"
    assert one(found, "Fielded Capability", "South Kestrel")["location"] == "South"
    assert (
        one(found, "Capability Configuration", "North, Kestrel 7.0.5")["version"] == "Kestrel 7.0.5"
    )
    assert (
        one(found, "Actual Responsibility", "Site Point Of Contact, North, Ann Lee")["scopeOf"]
        == "North"
    )


def test_a_cid_is_a_document_of_its_own_that_defines_another() -> None:
    found = shipped(
        {
            "Document": {"revision": TEXT},
            "Configuration Identification Document": {
                "document": ref("Document"),
                "cidNumber": TEXT,
                "revision": TEXT,
                "releasedDate": TEXT,
                "releasedBy": ref("Person"),
            },
            "Person": {},
        },
        {
            "Person": [{"Name": "Ann Lee"}],
            "Document": [{"Name": "EXD0000030P", "revision": "B"}],
            "Configuration Identification Document": [
                {
                    "Name": "CID-0001",
                    "document": "EXD0000030P",
                    "cidNumber": "CID-0001",
                    "revision": "A",
                    "releasedDate": "2026-02-24",
                    "releasedBy": "Ann Lee",
                }
            ],
        },
    )
    cid = one(found, "Information", "CID-0001")
    assert cid["documentType"] == "CID" and cid["definesItem"] == "EXD0000030P"
    assert (cid["revision"], cid["publishDate"]) == ("A", "2026-02-24")
    assert one(found, "Information", "EXD0000030P")["revision"] == "B"
    assert (
        one(found, "Actual Responsibility", "Release Authority, CID-0001, Ann Lee")["startDate"]
        == "2026-02-24"
    )


def test_an_assessment_moves_by_its_kind() -> None:
    found = shipped(
        {
            "Assessment": {
                "assessmentType": ref("Assessment Type"),
                "assessmentDate": TEXT,
                "findings": TEXT,
            },
            "Assessment Type": {},
        },
        {
            "Assessment": [
                {
                    "Name": "FCA 7.0.5",
                    "assessmentType": "Functional Configuration Audit",
                    "assessmentDate": "2026-02-18",
                    "findings": "3 minor",
                },
                {"Name": "Scan", "assessmentType": "Security Assessment"},
                {"Name": "SQA audit", "findings": "None open"},
            ]
        },
    )
    audit = one(found, "Configuration Audit", "FCA 7.0.5")
    assert (audit["auditKind"], audit["auditDate"], audit["outcome"]) == (
        "Functional configuration audit",
        "2026-02-18",
        "3 minor",
    )
    assert (
        one(found, "Security Control Assessment", "Scan")["assessmentKind"] == "Security Assessment"
    )
    assert one(found, "Assessment", "SQA audit")["findings"] == "None open"


def test_an_identifier_record_is_an_alias_named_by_its_number() -> None:
    found = shipped(
        {
            "Part Number": {"partNumber": TEXT, "component": ref("Product Component")},
            "Product Component": {},
        },
        {
            "Product Component": [{"Name": "Planner"}],
            "Part Number": [
                {"Name": "Planner PN", "partNumber": "Kestrel-1001", "component": "Planner"}
            ],
        },
    )
    assert one(found, "Alias", "Kestrel-1001") == {
        "Name": "Kestrel-1001",
        "of": "Planner",
        "aliasKind": "Part Number",
        "recordName": "Planner PN",
    }


def test_an_ss_product_is_a_running_tool_with_its_software_and_its_host() -> None:
    found = shipped(
        {
            "SS Product": {"vendor": ref("Vendor"), "hostedOn": ref("SS Server"), "category": TEXT},
            "SS Server": {},
            "Vendor": {},
        },
        {
            "Vendor": [{"Name": "Microsoft"}],
            "SS Server": [{"Name": "azure-01"}],
            "SS Product": [
                {
                    "Name": "Azure DevOps",
                    "vendor": "Microsoft",
                    "hostedOn": "azure-01",
                    "category": "source control",
                }
            ],
        },
    )
    assert one(found, "Actual Resource", "Azure DevOps")["resourceType"] == "Azure DevOps"
    assert one(found, "Software", "Azure DevOps") == {
        "Name": "Azure DevOps",
        "vendor": "Microsoft",
        "description": "source control",
    }
    assert one(found, "Actual Resource Role", "azure-01, Azure DevOps")["whole"] == "azure-01"


def test_only_a_carried_attribute_has_its_references_renamed_by_the_map() -> None:
    old = model_of(
        {"Product": {"colour": {"type": 0}, "status": ref("Product Status")}, "Product Status": {}}
    )
    new = model_of(
        {"Product": {"status": ref("Product Status")}, "Product Status": {}, "System": {}}
    )
    the_map = {"types": {"Product Status": {"to": "System"}}}
    found = move.move_all(
        old, {"Product": [{"Name": "P1", "colour": "red"}]}, new, {}, the_map, "T"
    )
    assert found.attributes["Product"]["status"]["referenceType"] == "Product Status"
    assert found.attributes["Product"]["colour"] == {"type": 0}


def test_the_report_gives_a_repeated_line_once_with_its_count() -> None:
    found = moved(
        {
            "Organization": [
                {"Name": "A", "orgType": "Supplier"},
                {"Name": "B", "orgType": "Supplier"},
            ]
        }
    )
    assert found.report["Mapped"] == ["Organization Type: Supplier -> Vendor (2 records)"]


def test_a_kept_type_is_listed_under_kept_and_not_under_moved() -> None:
    found = moved({"Fitted": [{"Name": "F1"}]})
    assert found.report["Kept"] == ["type Fitted, with 1 records"]
    assert "Moved" not in found.report


def test_a_value_removed_from_a_list_says_no_value() -> None:
    the_map = {**MAP, "lists": {"Readiness Kind": {"Active": None}}}
    found = moved({"Product": [{"Name": "Kestrel", "status": "Active"}]}, the_map)
    assert found.report["Mapped"] == ["Readiness Kind: Active -> no value"]


def test_a_fill_whose_value_is_empty_sets_nothing() -> None:
    old = model_of({"Site": {"product": {"type": 0}, "other": {"type": 0}}})
    new = model_of({"Place": {}, "Box": {"tags": {"type": 0}, "location": ref("Place")}})
    the_map = {
        "types": {
            "Site": {
                "to": "Place",
                "attributes": {"product": None, "other": None},
                "fill": [
                    {
                        "from": "other",
                        "type": "Box",
                        "where": {"location": "{NewName}"},
                        "set": {"tags": "{product}"},
                        "add": True,
                        "otherwise": {"Name": "{NewName} box", "location": "{NewName}"},
                    }
                ],
            }
        }
    }
    found = move.move_all(
        old,
        {"Site": [{"Name": "North", "other": "x"}]},
        new,
        {"Box": [{"Name": "B1", "location": "North"}]},
        the_map,
        "T",
    )
    assert one(found, "Box", "B1") == {"Name": "B1", "location": "North"}
    assert "Filled" not in found.report


def test_the_moved_folder_holds_the_map_it_was_moved_by(tmp_path: Path) -> None:
    import json

    new_folder = tmp_path / "new"
    new_folder.mkdir()
    (new_folder / "collection-owners.json").write_text("{}")
    (new_folder / "move-map.json").write_text(json.dumps(MAP))
    move.write_folder(moved({"Note": [{"Name": "N1"}]}), new_folder, tmp_path / "out")
    assert json.loads((tmp_path / "out" / "move-map.json").read_text()) == MAP
