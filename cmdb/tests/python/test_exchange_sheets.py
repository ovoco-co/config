from typing import Any

from cmdbkit.exchange import sheets

SITES: dict[str, list[dict[str, Any]]] = {
    "Fielded Capability": [
        {"Name": "Riverside SYS", "location": "Actual Location: Riverside"},
        {"Name": "Atl SYS", "location": "Atl"},
        {"Name": "Pac SYS", "location": "Pac"},
        {"Name": "Lab", "location": "Lab"},
    ],
    "Capability Configuration": [
        {
            "Name": "Riverside old",
            "location": "Riverside",
            "version": "7.0.5",
            "deploymentStatus": "Backed Out",
        },
        {
            "Name": "Riverside PWK",
            "location": "Riverside",
            "version": "8.0.0",
            "deploymentStatus": "Installed",
        },
        {
            "Name": "Riverside eKES",
            "location": "Riverside",
            "version": "8.0.0",
            "deploymentStatus": "Shipped",
        },
        {"Name": "Atl PWK", "location": "Atl", "version": "7.0.5", "deploymentStatus": "Installed"},
        {"Name": "Lab A", "location": "Lab", "version": "8.0.0", "deploymentStatus": "Installed"},
        {"Name": "Lab B", "location": "Lab", "version": "8.1.0", "deploymentStatus": "Installed"},
    ],
    "Actual Location": [{"Name": "Riverside"}],
}


def test_a_fielded_system_s_release_is_the_one_version_its_location_s_configurations_name() -> None:
    found = sheets.installs(SITES)
    assert found.header == ("Site", "System", "Release", "Updates")
    assert found.rows == [
        ("Atl", "Atl SYS", "7.0.5", ""),
        ("Riverside", "Riverside SYS", "8.0.0", ""),
    ]


def test_a_system_with_no_configuration_or_two_versions_is_left_out_with_why() -> None:
    assert sheets.installs(SITES).left_out == [
        (
            "Fielded Capability",
            "Lab",
            "its location's configurations name more than one version: 8.0.0, 8.1.0",
        ),
        (
            "Fielded Capability",
            "Pac SYS",
            "its location has no capability configuration shipped or installed",
        ),
    ]


SERVICES: dict[str, list[dict[str, Any]]] = {
    "Service": [
        {"Name": "Reporting", "criticality": "High"},
        {"Name": "Database"},
        {"Name": "Orphan"},
    ],
    "Actual Responsibility": [
        {
            "Name": "Owner, Reporting",
            "responsibleRoleKind": "ResponsibleOwner",
            "assignedTo": "Alex",
            "scopeOf": "Service: Reporting",
            "startDate": "2024-01-01",
        },
        {
            "Name": "Owner, Database",
            "responsibleRoleKind": "ResponsibleOwner",
            "assignedTo": "Actual Organization: CM Team",
            "scopeOf": "Database",
        },
        {
            "Name": "Old owner, Orphan",
            "responsibleRoleKind": "ResponsibleOwner",
            "assignedTo": "Sam",
            "scopeOf": "Orphan",
            "endDate": "2020-01-01",
        },
    ],
    "Actual Service": [
        {"Name": "Reporting now", "service": "Reporting", "providedBy": ["Tableau copy"]},
        {"Name": "Database now", "service": "Database", "providedBy": ["SQL copy"]},
    ],
    "Actual Resource": [
        {"Name": "Tableau copy", "version": "Tableau 2024.1"},
        {"Name": "SQL copy", "version": "SQL Server 2022"},
    ],
    "Version": [
        {"Name": "Tableau 2024.1", "versionNumber": "2024.1", "supportEndsOn": "2027-01-10"},
        {"Name": "SQL Server 2022", "versionNumber": "2022"},
    ],
    "Actual Resource Role": [
        {
            "Name": "reports-01, Tableau copy",
            "whole": "reports-01",
            "part": "Tableau copy",
            "roleKind": "HostedSoftware",
        },
    ],
    "Actual Resource Relationship": [
        {
            "Name": "Tableau copy depends on SQL copy",
            "from": "Tableau copy",
            "to": "SQL copy",
            "relationshipKind": "DependsOn",
        },
    ],
}


def test_a_service_is_a_row_with_whoever_owns_it_now_and_one_with_no_owner_is_left_out() -> None:
    found = sheets.services(SERVICES, "2026-10-23")
    assert found.header == (
        "Service",
        "Owner",
        "Host",
        "Version",
        "Support End",
        "Depends On",
        "Criticality",
    )
    assert found.rows == [
        ("Database", "CM Team", "SQL copy", "2022", "", "", ""),
        ("Reporting", "Alex", "reports-01", "2024.1", "2027-01-10", "Database", "High"),
    ]
    assert found.left_out == [("Service", "Orphan", "it has no owner")]


def test_an_interface_with_both_sides_is_a_row_and_one_lacking_a_side_is_left_out() -> None:
    found = sheets.interfaces(
        {
            "Resource Interface": [
                {
                    "Name": "Plugin API",
                    "fromComponent": "Core",
                    "toComponent": "Software: Extension",
                },
                {"Name": "Half", "fromComponent": "Core"},
            ]
        }
    )
    assert found.rows == [("Plugin API", "Core", "Extension")]
    assert found.left_out == [("Resource Interface", "Half", "it states no toComponent")]


def test_a_document_with_revision_date_and_library_file_is_a_row_approved_by_its_author() -> None:
    found = sheets.revisions(
        {
            "Information": [
                {
                    "Name": "SRS",
                    "documentNumber": "SRS-1",
                    "revision": "B",
                    "publishDate": "2026-10-01",
                },
                {"Name": "70M1", "revision": "P", "publishDate": "2009-01-01"},
                {"Name": "No Revision"},
                {"Name": "No File", "revision": "A", "publishDate": "2026-01-01"},
            ],
            "Actual Responsibility": [
                {
                    "Name": "Author, SRS, L. Writer",
                    "responsibility": "Author",
                    "assignedTo": "L. Writer",
                    "scopeOf": "Information: SRS",
                },
            ],
            "Library Item": [
                {"Name": "SRS file", "document": "SRS", "libraryLocation": "library/SRS-1-B.pdf"},
                {"Name": "Suite", "documents": ["70M1"], "libraryLocation": "dml/70M1.pdf"},
            ],
        }
    )
    assert found.rows == [
        ("70M1", "70M1", "P", "2009-01-01", "", "dml/70M1.pdf"),
        ("SRS-1", "SRS", "B", "2026-10-01", "L. Writer", "library/SRS-1-B.pdf"),
    ]
    assert found.left_out == [
        ("Information", "No File", "no library item with a location names it")
    ]


def test_a_revisions_title_is_its_records_title_or_its_name_where_it_states_none() -> None:
    found = sheets.revisions(
        {
            "Information": [
                {
                    "Name": "SVD-B5",
                    "title": "Version Description",
                    "revision": "A",
                    "publishDate": "2026-11-02",
                },
                {"Name": "Plain", "revision": "A", "publishDate": "2026-11-02"},
            ],
            "Library Item": [
                {"Name": "a", "document": "SVD-B5", "libraryLocation": "lib/svd.md"},
                {"Name": "b", "document": "Plain", "libraryLocation": "lib/plain.md"},
            ],
        }
    )
    assert [(row[0], row[1]) for row in found.rows] == [
        ("Plain", "Plain"),
        ("SVD-B5", "Version Description"),
    ]


def test_a_revision_takes_its_own_items_place_before_a_suite_that_lists_it() -> None:
    found = sheets.revisions(
        {
            "Information": [{"Name": "SVD", "revision": "A", "publishDate": "2026-11-01"}],
            "Library Item": [
                {"Name": "Suite", "documents": ["SVD"], "libraryLocation": "dml/r/Release-1/docs/"},
                {
                    "Name": "SVD A",
                    "document": "SVD",
                    "libraryLocation": "dml/docs/current/SVD-A.pdf",
                },
            ],
        }
    )
    assert found.rows == [("SVD", "SVD", "A", "2026-11-01", "", "dml/docs/current/SVD-A.pdf")]


def test_a_value_with_a_comma_or_a_quotation_mark_is_quoted() -> None:
    found = sheets.Sheet("x.csv", ("A", "B"), [("one, two", 'say "hi"')], [])
    assert sheets.text_of(found) == 'A,B\r\n"one, two","say ""hi"""\r\n'


CONTRACTS: dict[str, list[dict[str, Any]]] = {
    "Contract": [
        {"Name": "N1", "contractNumber": "N1", "status": "Closed"},
        {"Name": "M2", "contractNumber": "M2", "status": "Active"},
    ],
    "Delivery Order": [
        {"Name": "N1 25F1", "contract": "N1", "orderNumber": "25F1"},
        {"Name": "M2 26F1", "contract": "M2", "orderNumber": "26F1"},
    ],
    "CLIN": [
        {"Name": "N1 25F1 CLIN 0002", "contract": "N1", "clinNumber": "0002"},
        {"Name": "M2 26F1 CLIN 0002", "contract": "M2", "clinNumber": "0002"},
    ],
    "Charge Code": [
        {"Name": "FAKE.N1.CM", "code": "FAKE.N1.CM"},
        {"Name": "FAKE.M2.CM", "code": "FAKE.M2.CM"},
    ],
    "Data Item Description": [
        {"Name": "DI-IPSC-81427B", "didNumber": "DI-IPSC-81427", "revision": "B"},
        {"Name": "DI-IPSC-81427Z", "didNumber": "DI-IPSC-81427", "revision": "Z"},
        {"Name": "DI-ADMN-81505", "didNumber": "DI-ADMN-81505"},
    ],
}


def cdrl(order: str, number: str, did: str, **more: str) -> dict[str, str]:
    contract = order.split()[0]
    return {
        "Name": f"{order} {number} Plan",
        "cdrlNumber": number,
        "title": "Plan",
        "did": did,
        "contract": contract,
        "deliveryOrder": order,
        "direction": "Owed by the team",
        "clin": f"{order} CLIN 0002",
        "chargeCode": f"FAKE.{contract}.CM",
        **more,
    }


def test_the_cdrl_sheet_writes_every_contract_s_cdrls_by_their_numbers_in_nine_columns() -> None:
    found = sheets.cdrls(
        {
            **CONTRACTS,
            "CDRL": [
                cdrl("N1 25F1", "A002", "DI-IPSC-81427B"),
                cdrl("M2 26F1", "A002", "di-ipsc-81427z"),
                cdrl("M2 26F1", "A001", "DI-ADMN-81505"),
                cdrl("N1 25F1", "A001", "DI-ADMN-81505"),
            ],
        }
    )
    assert found.file == "cdrls.csv"
    assert found.header == (
        "CDRL",
        "Title",
        "DID",
        "Contract",
        "Delivery Order",
        "Direction",
        "CLIN",
        "Charge Code",
        "DID Revision",
    )
    owed = "Owed by the team"
    assert found.rows == [
        ("A001", "Plan", "DI-ADMN-81505", "M2", "26F1", owed, "0002", "FAKE.M2.CM", ""),
        ("A002", "Plan", "DI-IPSC-81427Z", "M2", "26F1", owed, "0002", "FAKE.M2.CM", "Z"),
        ("A001", "Plan", "DI-ADMN-81505", "N1", "25F1", owed, "0002", "FAKE.N1.CM", ""),
        ("A002", "Plan", "DI-IPSC-81427B", "N1", "25F1", owed, "0002", "FAKE.N1.CM", "B"),
    ]
    assert found.left_out == []


def test_a_cdrl_with_empty_references_has_empty_cells_and_one_with_no_number_is_left_out() -> None:
    found = sheets.cdrls(
        {
            **CONTRACTS,
            "CDRL": [{"Name": "A001 Minutes", "cdrlNumber": "A001"}, {"Name": "Unnumbered"}],
        }
    )
    assert found.rows == [("A001", "A001 Minutes", "", "", "", "", "", "", "")]
    assert found.left_out == [("CDRL", "Unnumbered", "it states no cdrlNumber")]


RELEASES: dict[str, list[dict[str, Any]]] = {
    "Release": [
        {
            "Name": "PLN 6.0.0.2",
            "releaseTags": "Release-8.0.0.2-FR-B1",
            "versionDescriptionDocument": "PLN 6.0.0.2 SVD",
            "baseline": "PLN 6.0.0.2 Product Baseline",
            "diskDate": "2026-09-27",
        },
        {"Name": "PLN 6.0.0", "versionDescriptionDocument": "PLN 6.0.0 SVD"},
        {
            "Name": "PLN 6.0.0.3",
            "releaseTags": "Release-8.0.0.3-FR-B1;Release-8.0.0.3-FR-B2",
            "versionDescriptionDocument": "PLN 6.0.0.3 SVD",
            "diskDate": "2026-10-26",
        },
    ],
    "Baseline": [
        {
            "Name": "PLN 6.0.0.2 Product Baseline",
            "version": "PLN 6.0.0.2",
            "components": "Route Builder;Data Management",
            "documents": "PLN 6.0.0.2 SRS Rev A;PLN 6.0.0.2 SVD",
        }
    ],
    "Version": [
        {
            "Name": "PLN 6.0.0.2",
            "of": "PLN",
            "versionNumber": "6.0.0.2",
            "companionVersions": "LUM 5.0.1",
            "centerVersion": "EXPC 6.0.0",
        },
        {"Name": "LUM 5.0.1", "of": "LUM", "versionNumber": "5.0.1"},
        {"Name": "EXPC 6.0.0", "of": "EXPC", "versionNumber": "6.0.0"},
    ],
    "Information": [
        {
            "Name": "PLN 6.0.0.2 SVD",
            "documentType": "SVD",
            "documentNumber": "PLN0726.0.0.2SVD",
            "publishDate": "2026-09-27",
            "deliveredUnder": "A00B",
        },
        {
            "Name": "PLN 6.0.0.2 SRS Rev A",
            "documentType": "SRS",
            "documentNumber": "EXD0000030Q",
            "title": "Software Requirements Specification",
            "revision": "A",
        },
        {"Name": "PLN 6.0.0.3 SVD", "documentType": "SVD"},
    ],
    "CDRL": [{"Name": "A00B", "cdrlNumber": "A00B", "contract": "C1", "deliveryOrder": "D1"}],
    "Contract": [{"Name": "C1", "contractNumber": "N00019-25-D-0001"}],
    "Delivery Order": [{"Name": "D1", "orderNumber": "0001"}],
}


def test_the_release_sheet_has_each_tagged_releases_fields_components_and_documents() -> None:
    found = sheets.release_values(RELEASES)
    assert found.file == "release-values.csv"
    assert found.header == ("Tag", "Part", "Name", "Value", "Detail", "Record")
    mine = [r for r in found.rows if r[0] == "Release-8.0.0.2-FR-B1"]
    fields = {r[2]: (r[3], r[5]) for r in mine if r[1] == "field"}
    assert fields == {
        "DocNumber": ("PLN0726.0.0.2SVD", "Information.documentNumber"),
        "DocDate": ("2026-09-27", "Information.publishDate"),
        "CDRL": ("A00B", "CDRL.cdrlNumber"),
        "DeliveryOrder": ("0001", "CDRL.deliveryOrder"),
        "Contract": ("N00019-25-D-0001", "CDRL.contract"),
        "Version": ("6.0.0.2", "Version.versionNumber"),
        "DiskDate": ("2026-09-27", "Release.diskDate"),
        "LUM_Version": ("5.0.1", "Version.versionNumber"),
        "EXPC_Version": ("6.0.0", "Version.versionNumber"),
        "SRS Rev": ("A", "Information.revision"),
    }
    assert [r[2] for r in mine if r[1] == "component"] == ["Data Management", "Route Builder"]
    assert [(r[2], r[3], r[4]) for r in mine if r[1] == "document"] == [
        ("EXD0000030Q", "A", "SRS: Software Requirements Specification"),
        ("PLN0726.0.0.2SVD", "", "SVD"),
    ]


def test_a_release_with_no_tag_is_left_out_and_a_value_it_lacks_is_named() -> None:
    found = sheets.release_values(RELEASES)
    assert {r[0] for r in found.rows} >= {"Release-8.0.0.3-FR-B1", "Release-8.0.0.3-FR-B2"}
    named = [entry for entry in found.left_out if entry[1] == "PLN 6.0.0.3"]
    assert (
        "Release",
        "PLN 6.0.0.3",
        "no Information.documentNumber on its version description document",
    ) in named
    assert ("Release", "PLN 6.0.0.3", "no Release.baseline") in named
    assert not [entry for entry in found.left_out if entry[1] == "PLN 6.0.0"]


def supplied_records() -> dict[str, list[dict[str, Any]]]:
    """The release records with versions supplied for the product version and its increment."""
    records = {kind: [dict(r) for r in rows] for kind, rows in RELEASES.items()}
    increment = next(v for v in records["Version"] if v["Name"] == "PLN 6.0.0.2")
    increment["increment"] = 2
    records["Software"] = [{"Name": "SQL Server"}]
    records["Version"] += [
        {"Name": "PLN 6.0.0", "of": "PLN", "versionNumber": "6.0.0"},
        {
            "Name": "SQL Server 16.0 for PLN 6.0.0",
            "of": "Software: SQL Server",
            "versionNumber": "16.0",
            "inVersion": "Version: PLN 6.0.0",
            "origin": "COTS",
        },
        {
            "Name": "Newtonsoft.Json 13.0.3",
            "of": "Newtonsoft.Json",
            "versionNumber": "13.0.3",
            "inVersion": "PLN 6.0.0.2",
            "origin": "Transitive",
        },
        {
            "Name": "Route Builder 6.0.0 build 1305",
            "of": "Route Builder",
            "versionNumber": "6.0.0",
            "inVersion": "PLN 6.0.0",
            "origin": "Built Here",
        },
        {"Name": "Map Data 2", "versionNumber": "2", "inVersion": "PLN 6.0.0.2", "origin": "GOTS"},
        {"Name": "No Origin 1", "of": "Tool", "versionNumber": "1", "inVersion": "PLN 6.0.0"},
        {
            "Name": "SQL Server 15.0 for PLN 5.0.5",
            "of": "SQL Server",
            "versionNumber": "15.0",
            "inVersion": "PLN 5.0.5",
            "origin": "COTS",
        },
    ]
    return records


def test_the_release_sheet_names_the_parts_supplied_for_the_product_version_and_its_increment() -> (
    None
):
    found = sheets.release_values(supplied_records())
    mine = [r for r in found.rows if r[0] == "Release-8.0.0.2-FR-B1" and r[1] == "supplied"]
    assert mine == [
        (
            "Release-8.0.0.2-FR-B1",
            "supplied",
            "Newtonsoft.Json",
            "13.0.3",
            "Transitive",
            "Version.inVersion",
        ),
        ("Release-8.0.0.2-FR-B1", "supplied", "SQL Server", "16.0", "COTS", "Version.inVersion"),
    ]
    assert ("Release", "PLN 6.0.0.2", "no Version.of on Map Data 2") in found.left_out
    assert not [r for r in sheets.release_values(RELEASES).rows if r[1] == "supplied"]


def test_a_revisions_place_takes_the_library_folder_in_front_where_the_settings_name_one() -> None:
    found = sheets.revisions(
        {
            "Information": [{"Name": "SVD", "revision": "A", "publishDate": "2026-11-01"}],
            "Library Item": [
                {"Name": "SVD A", "document": "SVD", "libraryLocation": "pln/docs/SVD-A.pdf"}
            ],
        },
        "D:/dml/",
    )
    assert found.rows == [("SVD", "SVD", "A", "2026-11-01", "", "D:/dml/pln/docs/SVD-A.pdf")]


def test_a_document_item_that_names_its_document_in_other_capitals_still_gives_the_place() -> None:
    found = sheets.revisions(
        {
            "Information": [
                {"Name": "Software Plan", "revision": "A", "publishDate": "2026-11-01"}
            ],
            "Library Item": [
                {"Name": "Suite", "documents": ["Software Plan"], "libraryLocation": "dml/suite/"},
                {
                    "Name": "Plan A",
                    "document": "software plan",
                    "libraryLocation": "dml/plan-a.pdf",
                },
            ],
        }
    )
    assert found.rows[0][5] == "dml/plan-a.pdf"
