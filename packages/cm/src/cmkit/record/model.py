"""The kit's own model as data, and its export for a modeling tool."""

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from cmkit import settings as settings_module
from cmkit.database import types


@dataclass(frozen=True)
class Module:
    """One module: the capability it serves and the framework view it creates."""

    name: str
    capability: str
    view: str


RECORD_TYPE_VIEW = "Rs-If Resources Information Model"

MODULES = (
    Module("Record", "Record keeping", "Rs-If Resources Information Model"),
    Module("Intake", "Change intake", "Op-If Operational Information Model"),
    Module("Change", "Change control in code", "Rs-Cn Resources Connectivity"),
    Module("Pipeline", "Pipeline checks", "Rs-Pr Resources Processes"),
    Module("Status", "Status accounting", "Pm-Me Measurements"),
    Module("Document", "Document control", "Op-If Operational Information Model"),
    Module("Transfer", "Transfer", "Sc-Cn Security Connectivity"),
    Module("Excerpt", "Model excerpts", "Rs-Sr Resources Structure"),
    Module("Release", "Releases", "Pj-Rm Projects Roadmap"),
    Module("Install", "Field installs", "Pm-Me Measurements"),
    Module("Warehouse", "Status accounting", "Rs-If Resources Information Model"),
    Module("Service", "Service management", "Sv-Tx Services Taxonomy"),
    Module("Governance", "Governance", "Op-Ct Operational Constraints"),
)


def capabilities() -> list[str]:
    """Return each capability the modules serve, once, in the order the modules list them."""
    return list(dict.fromkeys(m.capability for m in MODULES))


def elements() -> list[tuple[str, str, str]]:
    """Return each capability, module, and record type as a kind, a name, and a view."""
    found = [("Capability", c, "") for c in capabilities()]
    found += [("Module", m.name, m.view) for m in MODULES]
    found += [("Record type", t.name, RECORD_TYPE_VIEW) for t in types.RECORD_TYPES]
    return found


def relations() -> list[tuple[str, str, str]]:
    """Return which capability each module serves and which record types it owns."""
    found = [(m.name, "serves", m.capability) for m in MODULES]
    found += [(t.module, "owns", t.name) for t in types.RECORD_TYPES]
    return found


XMI = "http://www.omg.org/spec/XMI/20131001"
UML = "http://www.omg.org/spec/UML/20131001"
MODEL_NAME = "Configuration Management Kit"


def _id(prefix: str, *names: str) -> str:
    return "-".join([prefix, *(re.sub(r"[^a-z0-9_]+", "-", n.lower()).strip("-") for n in names)])


def _element(
    parent: ElementTree.Element, tag: str, kind: str, ident: str, name: str
) -> ElementTree.Element:
    return ElementTree.SubElement(
        parent, tag, {f"{{{XMI}}}type": f"uml:{kind}", f"{{{XMI}}}id": ident, "name": name}
    )


def _comment(parent: ElementTree.Element, body: str) -> None:
    owner = str(parent.get(f"{{{XMI}}}id"))
    comment = ElementTree.SubElement(
        parent,
        "ownedComment",
        {f"{{{XMI}}}type": "uml:Comment", f"{{{XMI}}}id": f"{owner}-note", "body": body},
    )
    ElementTree.SubElement(comment, "annotatedElement", {f"{{{XMI}}}idref": owner})


def uml() -> bytes:
    """Return the model as a UML file in the XMI format, the same bytes on each run.

    The file has a package each for the capabilities, the modules, the record types with
    their fields, and the relations, which are dependencies from a module to what it serves
    or owns.
    """
    ElementTree.register_namespace("xmi", XMI)
    ElementTree.register_namespace("uml", UML)
    root = ElementTree.Element(f"{{{XMI}}}XMI")
    top = ElementTree.SubElement(
        root, f"{{{UML}}}Model", {f"{{{XMI}}}id": "model", "name": MODEL_NAME}
    )
    served = _element(top, "packagedElement", "Package", "pkg-capabilities", "Capabilities")
    modules = _element(top, "packagedElement", "Package", "pkg-modules", "Modules")
    records = _element(top, "packagedElement", "Package", "pkg-records", "Record Types")
    related = _element(top, "packagedElement", "Package", "pkg-relations", "Relations")
    for capability in capabilities():
        _element(served, "packagedElement", "Class", _id("cap", capability), capability)
    for module in MODULES:
        made = _element(
            modules, "packagedElement", "Component", _id("mod", module.name), module.name
        )
        _comment(made, f"Creates the framework view {module.view}")
    for record in types.RECORD_TYPES:
        made = _element(records, "packagedElement", "Class", _id("rec", record.name), record.name)
        _comment(made, record.description)
        for field in record.fields:
            owned = _element(
                made, "ownedAttribute", "Property", _id("rec", record.name, field.name), field.name
            )
            _comment(owned, f"{field.type}. {field.description}")
    targets = {"serves": "cap", "owns": "rec"}
    for source, relation, target in relations():
        made = _element(
            related, "packagedElement", "Dependency", _id("dep", relation, source, target), relation
        )
        ElementTree.SubElement(made, "client", {f"{{{XMI}}}idref": _id("mod", source)})
        ElementTree.SubElement(
            made, "supplier", {f"{{{XMI}}}idref": _id(targets[relation], target)}
        )
    ElementTree.indent(root)
    return bytes(ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)) + b"\n"


def export(settings: settings_module.Settings) -> list[Path]:
    """Write elements.csv, relations.csv, and model.xmi under the output folder's cameo folder."""
    folder = settings.output_folder / "cameo"
    folder.mkdir(parents=True, exist_ok=True)
    files = (
        ("elements.csv", ["Kind", "Name", "View"], elements()),
        ("relations.csv", ["From", "Relation", "To"], relations()),
    )
    written = []
    for name, header, rows in files:
        path = folder / name
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            writer.writerows(rows)
        written.append(path)
    path = folder / "model.xmi"
    path.write_bytes(uml())
    written.append(path)
    return written
