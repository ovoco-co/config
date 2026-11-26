import csv
import re
from pathlib import Path

from cmkit import settings as settings_module
from cmkit.record import model
from cmkit.store import types

MODEL = Path(__file__).parent.parent.parent / "model" / "modules.md"


def test_the_modules_in_code_are_the_modules_the_model_page_states() -> None:
    rows = re.findall(r"^\| (\w+) \| ([^|]+) \| ([^|]+) \|", MODEL.read_text(), re.MULTILINE)
    stated = [(name, capability.strip(), view.strip()) for name, capability, view in rows[1:]]
    assert [(m.name, m.capability, m.view) for m in model.MODULES] == stated


def test_every_owner_of_a_record_type_is_a_module() -> None:
    assert {t.module for t in types.RECORD_TYPES} <= {m.name for m in model.MODULES}


def test_elements_have_the_capabilities_the_modules_and_the_record_types() -> None:
    elements = model.elements()
    kinds = {kind for kind, _, _ in elements}
    assert kinds == {"Capability", "Module", "Record type"}
    assert ("Module", "Change", "Rs-Cn Resources Connectivity") in elements
    assert ("Module", "Transfer", "Sc-Cn Security Connectivity") in elements
    views = {view for kind, _, view in elements if kind == "Record type"}
    assert views == {"Rs-If Resources Information Model"}
    assert ("Capability", "Change control in code", "") in elements
    names = [name for kind, name, _ in elements if kind == "Record type"]
    assert names == [t.name for t in types.RECORD_TYPES]


def test_a_capability_two_modules_serve_is_one_element() -> None:
    capabilities = [name for kind, name, _ in model.elements() if kind == "Capability"]
    assert capabilities.count("Status accounting") == 1
    assert len(capabilities) == len(set(capabilities))


def test_relations_tie_a_module_to_its_capability_and_to_the_record_types_it_owns() -> None:
    relations = model.relations()
    assert ("Change", "serves", "Change control in code") in relations
    assert ("Record", "owns", "work_item") in relations
    assert ("Intake", "owns", "change_request") in relations
    assert len([r for r in relations if r[1] == "serves"]) == len(model.MODULES)
    assert len([r for r in relations if r[1] == "owns"]) == len(types.RECORD_TYPES)


def test_export_writes_the_two_files_under_the_cameo_folder(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "office"\n')
    s = settings_module.load(tmp_path)
    written = model.export(s)
    assert [p.name for p in written] == ["elements.csv", "relations.csv", "model.xmi"]
    assert written[0].parent == tmp_path / "output" / "cameo"
    with written[0].open(newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == ["Kind", "Name", "View"] and len(rows) == len(model.elements()) + 1
    with written[1].open(newline="") as handle:
        assert next(csv.reader(handle)) == ["From", "Relation", "To"]


def test_export_writes_a_uml_file_whose_references_all_resolve(tmp_path: Path) -> None:
    from xml.etree import ElementTree

    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "north"\n')
    written = model.export(settings_module.load(tmp_path))
    path = tmp_path / "output" / "cameo" / "model.xmi"
    assert path in written
    xmi = "{http://www.omg.org/spec/XMI/20131001}"
    root = ElementTree.parse(path).getroot()
    assert root.tag == f"{xmi}XMI"
    top = root.find("{http://www.omg.org/spec/UML/20131001}Model")
    assert top is not None and top.get("name") == "Configuration Management Kit"
    ids = [e.get(f"{xmi}id") for e in root.iter() if e.get(f"{xmi}id")]
    assert len(ids) == len(set(ids))
    refs = [e.get(f"{xmi}idref") for e in root.iter() if e.get(f"{xmi}idref")]
    assert refs and set(refs) <= set(ids)
    by_type: dict[str, list[str]] = {}
    for element in root.iter("packagedElement"):
        by_type.setdefault(str(element.get(f"{xmi}type")), []).append(str(element.get("name")))
    assert by_type["uml:Package"] == ["Capabilities", "Modules", "Record Types", "Relations"]
    assert sorted(by_type["uml:Component"]) == sorted(m.name for m in model.MODULES)
    classes = set(by_type["uml:Class"])
    assert {m.capability for m in model.MODULES} <= classes
    assert {t.name for t in types.RECORD_TYPES} <= classes
    assert len(by_type["uml:Dependency"]) == len(model.relations())
    fields = sum(len(t.fields) for t in types.RECORD_TYPES)
    assert len(list(root.iter("ownedAttribute"))) == fields
    record = next(e for e in root.iter("packagedElement") if e.get("name") == "work_item")
    body = record.find("ownedComment")
    assert body is not None and body.get("body")


def test_the_uml_file_is_the_same_on_a_second_run(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "north"\n')
    s = settings_module.load(tmp_path)
    first = model.export(s)[-1].read_bytes()
    assert model.export(s)[-1].read_bytes() == first


def test_a_serves_relation_runs_from_the_module_to_its_capability_when_they_share_a_name() -> None:
    from xml.etree import ElementTree

    xmi = "{http://www.omg.org/spec/XMI/20131001}"
    root = ElementTree.fromstring(model.uml())
    ends = {}
    for element in root.iter("packagedElement"):
        if element.get(f"{xmi}type") == "uml:Dependency":
            client = element.find("client")
            supplier = element.find("supplier")
            assert client is not None and supplier is not None
            ends[element.get(f"{xmi}id")] = (
                element.get("name"),
                client.get(f"{xmi}idref"),
                supplier.get(f"{xmi}idref"),
            )
    assert all(client != supplier for _, client, supplier in ends.values())
    assert ("serves", "mod-transfer", "cap-transfer") in ends.values()
    assert ("serves", "mod-governance", "cap-governance") in ends.values()
    assert all(str(c).startswith("mod-") for _, c, _ in ends.values())
    assert "dep-serves-transfer-transfer" in ends and "dep-owns-record-work_item" in ends


def test_no_module_claims_the_actual_resources_layer_cmdb_kit_owns() -> None:
    actual = [m.view for m in model.MODULES if m.view.startswith("Ar-")]
    assert not actual and "Actual Resources" not in {m.view for m in model.MODULES}
    record_type_views = {view for kind, _, view in model.elements() if kind == "Record type"}
    assert record_type_views == {"Rs-If Resources Information Model"}
