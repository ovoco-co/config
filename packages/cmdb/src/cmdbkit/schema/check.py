"""The faults in a workspace's schema files, read as written so a repeated name is seen."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cmdbkit import model
from cmdbkit.schema import uaf_rules
from cmdbkit.tables.plan import KINDS
from cmdbkit.workbooks import attestation as attest

Pairs = list[tuple[str, Any]]


@dataclass(frozen=True)
class Fault:
    """A type, an attribute where the fault is in one, and what is wrong."""

    type: str
    attribute: str
    rule: str


def parsed(text: str) -> Any:
    """Return a schema file's JSON with each object as its list of pairs, repeats kept."""
    return json.loads(text, object_pairs_hook=lambda pairs: pairs)


def repeated(names: list[str]) -> list[str]:
    """Return each name that appears more than once, once, in the order it first repeats."""
    seen: set[str] = set()
    found: list[str] = []
    for name in names:
        if name in seen and name not in found:
            found.append(name)
        seen.add(name)
    return found


def definition_faults(
    type_name: str, attribute: str, definition: Pairs, declared: set[str]
) -> list[Fault]:
    """Return one attribute's faults: an undeclared type, no description, or an unknown kind."""
    values = dict(definition)
    found = []
    if values.get("type") == 1:
        stated = values.get("referenceType")
        targets = [stated] if isinstance(stated, str) else list(stated or [])
        found += [
            Fault(type_name, attribute, f"names {t}, which the structure does not declare")
            for t in targets
            if t not in declared
        ]
    elif values.get("type") != 0 or values.get("defaultTypeId") not in KINDS:
        found.append(Fault(type_name, attribute, "is of a kind the kit does not know"))
    if not str(values.get("description") or "").strip():
        found.append(Fault(type_name, attribute, "has no description"))
    return found


def single_reference(definition: dict[str, Any] | None) -> str | None:
    """Return the one type a single reference names, or None for any other attribute."""
    if not definition or definition.get("type") != 1 or definition.get("max") == -1:
        return None
    stated = definition.get("referenceType")
    return stated if isinstance(stated, str) else None


def agreement_faults(
    type_name: str, attribute: str, definition: Pairs, attributes: dict[str, dict[str, Any]]
) -> list[Fault]:
    """Return the faults in an attribute's agreesOn: not a list, or a name both cannot compare."""
    values = dict(definition)
    if "agreesOn" not in values:
        return []
    agreed = values["agreesOn"]
    if not isinstance(agreed, list) or not all(isinstance(a, str) for a in agreed):
        return [Fault(type_name, attribute, "agreesOn is not a list of attribute names")]
    target = single_reference(values)
    own = attributes.get(type_name, {})
    found = []
    for shared in agreed:
        ours = single_reference(own.get(shared))
        if ours is None:
            found.append(
                Fault(
                    type_name,
                    attribute,
                    f"agreesOn names {shared}, which is not a single reference here",
                )
            )
        elif target is None or single_reference(attributes.get(target, {}).get(shared)) != ours:
            found.append(
                Fault(
                    type_name,
                    attribute,
                    f"agreesOn names {shared}, which {target} does not name a {ours} by",
                )
            )
    return found


def faults_of(structure: list[Pairs], attributes: Pairs) -> list[Fault]:
    """Return each fault: a name declared twice, an undeclared parent or type, a bad attribute."""
    entries = [dict(entry) for entry in structure]
    names = [str(e.get("name")) for e in entries]
    declared = set(names)
    found = [Fault(n, "", "is declared twice in the structure") for n in repeated(names)]
    found += [
        Fault(str(e["name"]), "", f"has parent {e['parent']}, which the structure does not declare")
        for e in entries
        if e.get("parent") and e["parent"] not in declared
    ]
    found += [
        Fault(t, "", "has attributes declared twice") for t in repeated([t for t, _ in attributes])
    ]
    flat = {t: {a: dict(d) for a, d in definitions} for t, definitions in attributes}
    for type_name, definitions in attributes:
        if type_name not in declared:
            found.append(
                Fault(type_name, "", "has attributes, and the structure does not declare it")
            )
            continue
        found += [
            Fault(type_name, a, "is declared twice") for a in repeated([a for a, _ in definitions])
        ]
        for attribute, definition in definitions:
            found += definition_faults(type_name, attribute, definition, declared)
            found += agreement_faults(type_name, attribute, definition, flat)
    return found


def faults_in(folder: Path) -> list[Fault]:
    """Return the faults in a model folder's structure and attributes files."""
    structure = parsed((folder / "schema-structure.json").read_text(encoding="utf-8"))
    attributes = parsed((folder / "schema-attributes.json").read_text(encoding="utf-8"))
    found = faults_of(structure, attributes)
    if not found and (folder / uaf_rules.NAMES_FILE).is_file():
        names = json.loads((folder / uaf_rules.NAMES_FILE).read_text(encoding="utf-8"))
        flat = {str(n): {a: dict(d) for a, d in defs} for n, defs in attributes}
        entries = [dict(e) for e in structure]
        found = [Fault(*f) for f in uaf_rules.faults_of(entries, flat, names)]
    if found or not (folder / attest.FILE).is_file():
        return found
    raw = json.loads((folder / attest.FILE).read_text(encoding="utf-8"))
    return [
        Fault(attest.FILE, where, rule) for where, rule in attest.faults_of(raw, model.load(folder))
    ]
