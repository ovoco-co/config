"""The kit's model follows the UAF 1.3 domain metamodel."""

import json
import re
from pathlib import Path
from typing import Any

from cmdbkit import model
from cmdbkit.records import files
from cmdbkit.schema import check

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "schema" / "uaf"
STRUCTURE: list[dict[str, Any]] = json.loads((MODEL / "schema-structure.json").read_text())
ATTRIBUTES: dict[str, dict[str, Any]] = json.loads((MODEL / "schema-attributes.json").read_text())
PARENT = {t["name"]: t.get("parent") for t in STRUCTURE}
AREAS = {
    "Strategic": ["Capability"],
    "Operational": ["Operational Activity"],
    "Services": ["Service", "Service Contract", "Required Service Level", "Actual Service"],
    "Resources": ["Software", "Hardware Model", "System", "Resource Role", "Version"],
    "Actual Resources": ["Actual Resource", "Actual Resource Role", "Fielded Capability"],
    "Security": ["Security Enclave", "Actual Enclave", "Authorization", "Actual Risk"],
    "Personnel": ["Actual Organization", "Actual Person", "Actual Post", "Fills Post"],
    "Projects": ["Project", "Actual Project", "Actual Project Milestone", "Release"],
    "Standards": ["Standard", "Protocol", "Information"],
    "Parameters": ["Actual Location", "Measure", "Actual Measurement"],
    "Architecture Management": ["Alias"],
    "Requirements": ["Requirement"],
    "Deliverables": ["CDRL", "Contract"],
    "Change Records": ["Process Change Request"],
    "Audits And Reviews": ["Configuration Audit", "Assessment"],
    "Status Accounting": ["Import Run"],
    "Lookup Types": ["Readiness Kind", "Platform Role"],
}
REAL_THINGS = [
    "Actual Person",
    "Actual Organization",
    "Actual Location",
    "Actual Post",
    "Actual Responsibility",
    "Actual Resource",
    "Actual Resource Role",
    "Actual Resource Relationship",
    "Actual Service",
    "Actual Enclave",
    "Actual Risk",
    "Actual Project",
    "Fielded Capability",
    "Fills Post",
]


def area_of(name: str) -> str:
    while PARENT.get(name) is not None:
        name = str(PARENT[name])
    return name


def is_list(name: str) -> bool:
    return area_of(name) == "Lookup Types"


def targets(type_name: str, attribute: str) -> list[str]:
    stated = ATTRIBUTES[type_name][attribute]["referenceType"]
    return [stated] if isinstance(stated, str) else list(stated)


def identity(type_name: str) -> list[str]:
    marked = sorted(
        (d["identity"], a) for a, d in ATTRIBUTES[type_name].items() if d.get("identity")
    )
    return [a for _, a in marked]


def names_in(list_type: str) -> list[str]:
    file = "-".join(list_type.lower().split()) + ".json"
    return [r["Name"] for r in json.loads((MODEL / "data" / file).read_text())]


def test_the_areas_are_the_uaf_viewpoints_and_the_extensions_each_with_its_types() -> None:
    assert sorted(n for n, p in PARENT.items() if p is None) == sorted(AREAS)
    for area, types in AREAS.items():
        assert [t for t in types if area_of(t) != area] == []


def test_every_type_names_its_uaf_element_its_element_or_says_it_extends_uaf() -> None:
    unnamed = [
        t["name"]
        for t in STRUCTURE
        if t.get("parent") is not None
        if not any(w in t.get("description", "") for w in ("UAF element", "A kind of", "extends"))
    ]
    assert unnamed == []


def test_no_type_keeps_the_name_of_a_type_it_replaced() -> None:
    assert [n for n in PARENT if n.startswith(("SS ", "SCCM "))] == []
    assert [n for n in ("Person", "Product", "Product Component", "Server") if n in PARENT] == []


def test_every_real_thing_has_a_start_and_an_end_date() -> None:
    assert [t for t in REAL_THINGS if not {"startDate", "endDate"} <= set(ATTRIBUTES[t])] == []


def test_the_references_take_the_records_the_old_records_move_into() -> None:
    assert targets("Actual Resource Role", "whole") == ["Actual Resource", "Fielded Capability"]
    assert {"Version", "Software"} <= set(targets("Security Constraint", "appliesTo"))
    assert targets("Security Control Assessment", "assessmentKind") == ["Assessment Type"]
    assert "Software" in targets("Resource Role", "whole")
    assert {"System", "Software", "Actual Location", "Credential", "Service Contract"} <= set(
        targets("Actual Responsibility", "scopeOf")
    )
    assert targets("Actual Resource Role", "installedBy") == ["Actual Person"]
    assert targets("Information", "definesItem") == ["Software", "Information"]
    assert targets("Authorization", "authorizingOfficial") == [
        "Actual Person",
        "Actual Organization",
    ]
    assert targets("Required Service Level", "service") == ["Service", "System"]
    assert targets("Capability Configuration", "platformRole") == ["Platform Role"]
    assert "Security Control Assessment" in targets("Information", "governs")
    assert {"revision", "format"} <= set(ATTRIBUTES["Information"])


def test_an_attribute_the_old_records_leave_empty_is_not_required() -> None:
    optional = [
        ("Actual Resource", "resourceType"),
        ("Software", "softwareKind"),
        ("Version", "of"),
        ("Security Constraint", "appliesTo"),
        ("Actual Resource Role", "whole"),
        ("Authorization", "subject"),
        ("Actual Resource Relationship", "from"),
        ("Actual Resource Relationship", "to"),
        ("Actual Enclave", "enclave"),
        ("Security Control Assessment", "subject"),
    ]
    assert [(t, a) for t, a in optional if ATTRIBUTES[t][a].get("required")] == []


def test_each_identity_tells_apart_the_records_the_workspace_keeps() -> None:
    assert identity("Actual Responsibility") == [
        "responsibility",
        "assignedTo",
        "scopeOf",
        "scopeNote",
        "startDate",
    ]
    assert identity("Actual Resource Role") == [
        "whole",
        "part",
        "resourceRole",
        "partName",
        "version",
        "startDate",
    ]
    assert "increment" in identity("Version")
    assert "actualDate" in identity("Actual Project Milestone")


def test_a_merged_list_keeps_one_value_for_each_meaning() -> None:
    assert names_in("Readiness Kind") == ["InService", "Deployed", "OutOfService", "NoLongerUsed"]
    gone = {
        "Location Kind": ["Laboratory"],
        "Security Level": ["Controlled unclassified", "Not stated"],
        "Authorization Type": ["Authority to Operate"],
        "Credential Status": ["Current", "Expiring"],
        "Contract Kind": ["Software license", "Support agreement"],
        "Service Family": ["Configuration Management Tooling", "Development Support"],
    }
    assert [(t, v) for t, values in gone.items() for v in values if v in names_in(t)] == []
    assert {"Board", "Command"} <= set(names_in("Organization Type"))
    assert "CID" in names_in("Document Type")
    assert "Certificate" in names_in("Credential Type")
    assert "OnceAYear" in names_in("Periodicity")


def test_the_model_has_no_fault() -> None:
    assert check.faults_in(MODEL) == []


MADE_UP_DOMAINS = ("example.com", "example.mil")
ADDRESS = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
PHONE = re.compile(r"\(?\d{3}\)?[ .-]?(\d{3})[ .-]\d{4}")


def contact_faults(records: dict[str, list[dict[str, Any]]]) -> list[str]:
    """Return each address outside the made-up domains and each phone outside the 555 range."""
    found = []
    for type_name, listed in records.items():
        for record in listed:
            for attribute, value in record.items():
                for text in value if isinstance(value, list) else [value]:
                    if not isinstance(text, str):
                        continue
                    found += [
                        f"{type_name} {record.get('Name')}.{attribute}: {m.group(0)}"
                        for m in ADDRESS.finditer(text)
                        if m.group(1).lower() not in MADE_UP_DOMAINS
                        and not m.group(1).lower().endswith(".example")
                    ]
                    found += [
                        f"{type_name} {record.get('Name')}.{attribute}: {m.group(0)}"
                        for m in PHONE.finditer(text)
                        if m.group(1) != "555"
                    ]
    return found


def test_a_real_looking_address_or_phone_is_refused() -> None:
    record = {
        "Name": "Avery Quill",
        "workEmail": "avery.quill@agency.mil",
        "restrictedEmail": "avery.quill@example.mil",
        "employerEmail": "avery.quill@example.com",
        "employerPhone": "(555) 555-0142",
        "workPhone": "619-553-0142",
    }
    assert contact_faults({"Actual Person": [record]}) == [
        "Actual Person Avery Quill.workEmail: avery.quill@agency.mil",
        "Actual Person Avery Quill.workPhone: 619-553-0142",
    ]


def test_the_kit_s_records_have_only_made_up_addresses_and_phones() -> None:
    found_model = model.load(MODEL)
    present = [t for t in found_model.types() if (MODEL / "data" / files.file_of(t)).is_file()]
    records = {t: files.parsed(MODEL / "data" / files.file_of(t)) for t in present}
    assert contact_faults(records) == []


def test_a_reference_names_its_type_only_where_two_listed_types_share_the_name() -> None:
    from cmdbkit.tables.plan import targets_of, typed_of

    found_model = model.load(MODEL)
    records = files.read(found_model, MODEL / "data").records
    names = {t: {str(r["Name"]) for r in held} for t, held in records.items()}
    needless = []
    for type_name, held in records.items():
        for record in held:
            for attribute, definition in found_model.attributes[type_name].items():
                listed = targets_of(definition)
                value = record.get(attribute)
                for each in value if isinstance(value, list) else [value]:
                    typed, bare = typed_of(str(each), listed) if each else (None, "")
                    if typed and sum(bare in names.get(t, set()) for t in listed) < 2:
                        needless.append(f"{type_name} {record['Name']}.{attribute}: {each}")
    assert needless == []


def test_a_person_has_a_work_email_and_a_work_phone() -> None:
    assert {"workEmail", "workPhone"} <= set(ATTRIBUTES["Actual Person"])


def test_the_sample_organizations_have_neutral_names() -> None:
    names = [r["Name"] for r in files.parsed(MODEL / "data" / files.file_of("Actual Organization"))]
    assert [n for n in names if re.search(r"\bprogram\b", n, re.IGNORECASE)] == []


def test_no_type_attribute_or_record_is_named_for_a_program() -> None:
    """The work belongs to the team, so the model names no program as the frame it runs in."""
    word = re.compile(r"\bprograms?\b", re.IGNORECASE)
    part = re.compile(r"[Pp]rograms?[A-Z]")

    def said(name: str) -> bool:
        return bool(word.search(name) or part.search(name))

    named = [t["name"] for t in STRUCTURE if said(t["name"])]
    named += [
        f"{type_name}.{attribute}"
        for type_name, attributes in ATTRIBUTES.items()
        for attribute in attributes
        if said(attribute)
    ]
    for entry in STRUCTURE:
        data = MODEL / "data" / files.file_of(entry["name"])
        if data.exists():
            named += [
                f"{entry['name']}: {r['Name']}"
                for r in files.parsed(data)
                if said(str(r.get("Name", "")))
            ]
    assert named == []


def description(type_name: str) -> str:
    return next(str(t.get("description", "")) for t in STRUCTURE if t["name"] == type_name)


def records_of(type_name: str) -> list[dict[str, Any]]:
    file = "-".join(type_name.lower().split()) + ".json"
    return list(json.loads((MODEL / "data" / file).read_text()))


def test_a_baseline_is_a_version_of_a_line_and_not_the_line() -> None:
    for name in ("Baseline", "Management Baseline"):
        assert "A kind of VersionOfConfiguration" in description(name)
        assert "WholeLifeConfiguration" not in description(name).split("A kind of")[1].split(".")[0]


def test_a_baselines_membership_is_an_extension_named_for_what_it_is() -> None:
    assert "Version Of Configuration" not in PARENT
    assert "extends UAF" in description("Baseline Member")
    assert targets("Baseline Member", "baseline") == ["Baseline"]
    assert records_of("Baseline Member")
    assert not (MODEL / "data" / "version-of-configuration.json").exists()


def test_a_resource_constraint_is_uafs_and_names_what_it_constrains() -> None:
    assert "UAF element: ResourceConstraint" in description("Resource Constraint")
    assert area_of("Resource Constraint") == "Resources"
    assert targets("Resource Constraint", "ruleKind") == ["Rule Kind"]
    constrained = targets("Resource Constraint", "constrains")
    assert {"Controlled Branch", "Pipeline", "Repository", "Software", "Actual Resource"} <= set(
        constrained
    )
    assert {"statement", "inForceFrom", "inForceTo"} <= set(ATTRIBUTES["Resource Constraint"])
    kinds = {r["ruleKind"] for r in records_of("Resource Constraint")}
    assert {"Constraint", "ActionAssertion", "SecurityPolicy"} <= kinds


def test_the_rule_kinds_are_the_domain_metamodels_eight() -> None:
    assert names_in("Rule Kind") == [
        "StructuralAssertion",
        "ActionAssertion",
        "Derivation",
        "Contract",
        "Constraint",
        "Guidance",
        "SecurityPolicy",
        "Caveat",
    ]


def test_an_actual_risk_has_an_owner_and_a_risk_as_its_kind() -> None:
    assert set(targets("Actual Risk", "owner")) == {"Actual Person", "Actual Organization"}
    assert "a Risk" in description("Actual Risk")
    assert "SecurityRisk" in description("Actual Risk")


def test_a_release_can_own_a_measured_value() -> None:
    assert "Release" in targets("Actual Measurement", "subject")


def test_fills_post_names_the_domain_metamodels_viewpoint() -> None:
    assert "(Personnel, Roadmap)" in description("Fills Post")


def test_the_sample_records_name_the_chief_engineers_duty() -> None:
    assert "Chief Engineer" in names_in("Responsibility")
    assert any(r["responsibility"] == "Chief Engineer" for r in records_of("Actual Responsibility"))


UAF_NAMES: dict[str, Any] = json.loads((MODEL / "uaf-names.json").read_text())
KNOWN_NAMES = (
    set(UAF_NAMES["elements"]) | set(UAF_NAMES["enumerations"]) | set(UAF_NAMES["measurements"])
)
PART_2: dict[str, list[str]] = UAF_NAMES["part_2"]
FROM_PART_2 = "Part 2"
CITING = re.compile(r"UAF elements?: ([^.]*)|[Aa] kind of ([^.;,]*)|as an? ([A-Z][A-Za-z]+) of")
NAME_WORD = re.compile(r"\b[A-Z][a-z]+(?:[A-Z][a-z]*)*\b")
PLACED = re.compile(r"UAF element: ([A-Za-z]+) \(([^)]+)\)")
# Words a citation uses around the names, as in "in the Measurements Library" and "from UAF's
# Modeling Language, Part 2".
AROUND_NAMES = {"Measurements", "Library", "Modeling", "Language", "Part"}


def cited_names(description: str) -> set[str]:
    """Return the UAF names a description cites as its element, its kind, or what it extends."""
    text = re.sub(r"\([^)]*\)", "", description)
    found: set[str] = set()
    for match in CITING.finditer(text):
        phrase = next(group for group in match.groups() if group)
        found |= set(NAME_WORD.findall(phrase))
    return found - AROUND_NAMES


def unknown_names(description: str) -> set[str]:
    """Return the cited names Part 1 lacks, and Part 2 too unless the description names Part 2."""
    allowed = KNOWN_NAMES | (set(PART_2) if FROM_PART_2 in description else set())
    return cited_names(description) - allowed


def misplaced(description: str) -> list[str]:
    """Return each element cited with a domain and package other than the one UAF gives it."""
    wrong = []
    for name, placed in PLACED.findall(description):
        if name in UAF_NAMES["elements"]:
            domain, package = UAF_NAMES["elements"][name]
        elif name in PART_2 and name not in KNOWN_NAMES:
            domain, package = PART_2[name]
        else:
            continue
        if placed not in (f"{domain}, {package}", domain):
            wrong.append(f"{name} ({placed}), not ({domain}, {package})")
    return wrong


def test_each_cited_uaf_name_is_one_the_domain_metamodel_or_the_measurements_library_defines() -> (
    None
):
    unknown = {t["name"]: sorted(unknown_names(t.get("description", ""))) for t in STRUCTURE}
    assert {name: names for name, names in unknown.items() if names} == {}


def test_a_cited_element_names_the_domain_and_package_the_domain_metamodel_gives_it() -> None:
    wrong = {t["name"]: misplaced(t.get("description", "")) for t in STRUCTURE}
    assert {name: found for name, found in wrong.items() if found} == {}


def test_a_made_up_element_or_a_wrong_package_is_found() -> None:
    made_up = "One thing. UAF element: ActualWidget (Actual Resources, Taxonomy)."
    assert cited_names(made_up) - KNOWN_NAMES == {"ActualWidget"}
    assert misplaced("A duty. UAF element: Responsibility (Personnel, Roadmap).") == [
        "Responsibility (Personnel, Roadmap), not (Personnel, Taxonomy)"
    ]
    assert misplaced("A duty. UAF element: Responsibility (Personnel).") == []
    part_2 = "A part. UAF element: ActualResourceRole (Actual Resources, Structure)"
    assert unknown_names(part_2 + ".") == {"ActualResourceRole"}
    assert unknown_names(part_2 + ", from UAF's Modeling Language, Part 2.") == set()
    assert misplaced(part_2 + ", from Part 2.") == []
    assert cited_names(
        "A rank. UAF element: the Criticality measure, in the Measurements Library."
    ) == {"Criticality"}


def test_record_edit_action_s_description_names_each_action_of_its_list() -> None:
    description = next(t["description"] for t in STRUCTURE if t["name"] == "Record Edit Action")
    actions = json.loads((MODEL / "data" / "record-edit-action.json").read_text())
    assert [a["Name"] for a in actions if a["Name"].lower() not in description] == []


EXTENDS = re.compile(r"(?:the values of |, |and )([A-Z][A-Za-z ]+?)'s `(\w+)`")


def test_a_list_that_extends_uaf_names_each_attribute_it_gives_values_to() -> None:
    faults = []
    for t in STRUCTURE:
        if t.get("parent") is None or not is_list(t["name"]):
            continue
        text = t.get("description", "")
        if "extends UAF" not in text:
            continue
        named = EXTENDS.findall(text.split("extends UAF", 1)[1])
        if not named and "no attribute of the model uses it" not in text:
            faults.append(f"{t['name']}: names no attribute")
        for type_name, attribute in named:
            if attribute not in ATTRIBUTES.get(type_name, {}):
                faults.append(f"{t['name']}: {type_name} has no {attribute}")
            elif t["name"] not in targets(type_name, attribute):
                faults.append(f"{t['name']}: {type_name}'s {attribute} does not reference it")
    assert faults == []


def test_each_cited_uaf_name_has_its_document_and_page_or_its_library_set() -> None:
    pages = UAF_NAMES.get("pages", {})
    missing = sorted(
        {
            f"{t['name']}: {name}"
            for t in STRUCTURE
            for name in cited_names(t.get("description", ""))
            if name not in pages and name not in UAF_NAMES["measurements"]
        }
    )
    assert missing == []


def test_the_names_list_has_the_enumerations_the_figures_draw_and_no_literal() -> None:
    assert "Time" not in UAF_NAMES["enumerations"]
    assert "PoliticalExtentTypeKind" not in UAF_NAMES["enumerations"]
    for name in ("GeoPoliticalExtentTypeKind", "WholeLifeConfigurationKind", "ValueItemKind"):
        assert name in UAF_NAMES["enumerations"] or name in PART_2


def test_the_mapping_section_has_a_row_for_each_type_with_its_place() -> None:
    from cmdbkit import uaf_mapping

    text = uaf_mapping.section(MODEL, MODEL / "uaf-names.json")
    assert "formal/25-10-01" in text and "formal/25-10-03" in text
    body = [line for line in text.splitlines() if line.startswith("| ") and "---" not in line][1:]
    assert len(body) == len([t for t in STRUCTURE if t.get("parent") is not None])
    assert "| Actual Location | " in text and "formal/25-10-01, page 237" in text


def test_record_types_has_the_mapping_section_the_command_writes() -> None:
    from cmdbkit import uaf_mapping

    page = (ROOT / "docs" / "Reference" / "Record-Types.md").read_text(encoding="utf-8")
    start = page.index("## UAF Mapping")
    end = page.find("\n## ", start + 1)
    shown = page[start : end + 1 if end != -1 else len(page)]
    assert shown == uaf_mapping.section(MODEL, MODEL / "uaf-names.json")


# The decision records cm-kit's decision files enter. A value is "text", "date", "flag", or the
# type a reference names.
DECIDED = {"recordedAt": "text", "recordedByAsWritten": "text", "decisionOrigin": "Decision Origin"}
DECISION_TYPES: dict[str, tuple[str, str, dict[str, str]]] = {
    "Acceptance": (
        "Projects",
        "A kind of ActualProjectMilestone",
        {
            "description": "text",
            "acceptanceNumber": "text",
            "branch": "Controlled Branch",
            "branchAsWritten": "text",
            "acceptanceClass": "Acceptance Class",
            "rationale": "text",
            "effectivity": "Effectivity",
            "until": "date",
            "limitations": "text",
            "cause": "text",
            "correctiveAction": "text",
            "owner": "Actual Person",
            "ownerAsWritten": "text",
            "dueDate": "date",
            "closure": "text",
            "proposedBy": "Actual Person",
            "proposedByAsWritten": "text",
            "proposedDate": "date",
            "evidence": "text",
            "decision": "Board Decision Outcome",
            "decidedBy": "Actual Person",
            "decidedByAsWritten": "text",
            "decisionDate": "date",
            "decisionReason": "text",
            "supersedes": "Acceptance",
            "withdrawn": "flag",
            **DECIDED,
        },
    ),
    "Accepted Commit": (
        "Change Records",
        "extends UAF",
        {
            "description": "text",
            "branch": "Controlled Branch",
            "branchAsWritten": "text",
            "commitHash": "text",
            "acceptance": "Acceptance",
            "statusWhenProposed": "text",
            "acceptedBy": "Actual Person",
            "acceptedByAsWritten": "text",
            "acceptedDate": "date",
            "supersedes": "Accepted Commit",
            "withdrawn": "flag",
            **DECIDED,
        },
    ),
    "Problem Declaration": (
        "Change Records",
        "extends UAF",
        {
            "description": "text",
            "release": "Release",
            "releaseAsWritten": "text",
            "declarationNumber": "text",
            "declaredOn": "date",
            "declaredOnSource": "Problem Source",
            "problemCount": "text",
            "areaPath": "text",
            "recordedBy": "Actual Person",
            "recordedByAsWritten": "text",
            "supersedes": "Problem Declaration",
            "withdrawn": "flag",
            "recordedAt": "text",
            "decisionOrigin": "Decision Origin",
        },
    ),
    "Excerpt Mark": (
        "Change Records",
        "extends UAF",
        {
            "description": "text",
            "changeId": "text",
            "componentName": "text",
            "markedBy": "Actual Person",
            "markedByAsWritten": "text",
            "markedDate": "date",
            "supersedes": "Excerpt Mark",
            "withdrawn": "flag",
            **DECIDED,
        },
    ),
}
ADDED: dict[str, dict[str, str]] = {
    "Control Change": {
        "branch": "Controlled Branch",
        "branchAsWritten": "text",
        "controlKind": "Control Kind",
        "commitHash": "text",
        "auditedKind": "Audited Kind",
        "auditedRelease": "Release",
        "auditedReleaseAsWritten": "text",
        "auditRecord": "text",
        "plan": "text",
        "decidedByAsWritten": "text",
        "withdrawn": "flag",
        **DECIDED,
    },
    "Release State History": {
        "branch": "Controlled Branch",
        "branchAsWritten": "text",
        "releaseAsWritten": "text",
        "changedByAsWritten": "text",
        "commitHash": "text",
        "acceptance": "Acceptance",
        "supersedes": "Release State History",
        "withdrawn": "flag",
        **DECIDED,
    },
    "Audit Action Item": {
        "release": "Release",
        "releaseAsWritten": "text",
        "commitHash": "text",
        "findingSubject": "text",
        "acceptedByAsWritten": "text",
        "ownerAsWritten": "text",
        "acceptedDate": "date",
        "acceptanceReason": "text",
        "supersedes": "Audit Action Item",
        **DECIDED,
    },
    "Board Decision": {
        "release": "Release",
        "releaseAsWritten": "text",
        "releaseDecisionKind": "Release Decision Kind",
        "decidedBy": "Actual Person",
        "decidedByAsWritten": "text",
        "commitHash": "text",
        "supersedes": "Board Decision",
        **DECIDED,
    },
    "Transfer": {
        "reference": "text",
        "requestedByAsWritten": "text",
        "reviewer": "Actual Person",
        "reviewerAsWritten": "text",
        "agentAsWritten": "text",
        "requestedDate": "date",
        "approvedDate": "date",
        "receivedDate": "date",
        "receivedBy": "Actual Person",
        "receivedByAsWritten": "text",
        "transferState": "Transfer State",
        "manifest": "text",
        "directionAsWritten": "text",
        "mediaAsWritten": "text",
        "supersedes": "Transfer",
        **DECIDED,
    },
    "Transfer Item": {"size": "text"},
    "Document Review Report": {"commentCount": "text", "openCount": "text"},
}
NEW_LISTS = {
    "Acceptance Class": ["Minor", "Major"],
    "Control Kind": ["Day", "Commit"],
    "Audited Kind": ["Converted", "Audited release"],
    "Effectivity": ["Commits", "Period"],
    "Release Decision Kind": ["Promoted", "Scan Exception", "Baseline Confirmed"],
    "Problem Source": ["Baseline confirmed", "Tagged"],
    "Transfer State": ["Requested", "Approved", "Received"],
    "Decision Origin": ["Recorded", "Moved"],
}


def kind_of(definition: dict[str, Any]) -> str:
    """Return an attribute's kind as the tables above name it."""
    if definition["type"] == 1:
        return str(definition["referenceType"])
    return {4: "date", 2: "flag"}.get(definition.get("defaultTypeId", 0), "text")


def wrong_attributes(type_name: str, wanted: dict[str, str]) -> list[str]:
    """Return each wanted attribute the type lacks or keeps with another kind."""
    have = ATTRIBUTES.get(type_name, {})
    return [
        f"{type_name}.{name}: {kind_of(have[name]) if name in have else 'missing'}, not {kind}"
        for name, kind in wanted.items()
        if name not in have or kind_of(have[name]) != kind
    ]


def test_each_decision_type_has_its_area_its_place_and_its_attributes() -> None:
    faults = []
    for type_name, (area, place, wanted) in DECISION_TYPES.items():
        if type_name not in PARENT:
            faults.append(f"{type_name}: missing")
            continue
        if area_of(type_name) != area or place not in description(type_name):
            faults.append(f"{type_name}: not {area}, {place}")
        faults += wrong_attributes(type_name, wanted)
        faults += [f"{type_name}.{a}: not wanted" for a in ATTRIBUTES[type_name] if a not in wanted]
    assert faults == []


def test_the_decision_types_extending_uaf_name_information_but_cite_no_element() -> None:
    for type_name in ("Problem Declaration", "Excerpt Mark"):
        text = description(type_name)
        assert "Information" in text and "UAF element" not in text
        assert cited_names(text) == set()


def test_the_types_a_decision_file_reaches_have_the_attributes_it_brings() -> None:
    faults = [f for type_name, wanted in ADDED.items() for f in wrong_attributes(type_name, wanted)]
    assert faults == []


def test_each_new_list_has_its_values_and_names_what_it_gives_values_to() -> None:
    assert {n: names_in(n) for n in NEW_LISTS if n in PARENT} == NEW_LISTS
    extending = "This list extends UAF: the values of"
    assert [n for n in NEW_LISTS if extending not in description(n)] == []


def test_a_board_decision_outcome_can_be_proposed_or_closed() -> None:
    assert {"Proposed", "Closed"} <= set(names_in("Board Decision Outcome"))
    assert "Acceptance's `decision`" in description("Board Decision Outcome")
