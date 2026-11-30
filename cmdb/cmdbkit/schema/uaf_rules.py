"""The UAF rules of a model: the names its types cite, and the dates of its real things.

The names come from `uaf-names.json`, read from UAF 1.3's Domain Metamodel, its Modeling
Language (Part 2), and its Measurements Library. A real thing is a type that cites one of UAF's
Individual elements as its element or its kind.
"""

import re
from typing import Any

NAMES_FILE = "uaf-names.json"
FROM_PART_2 = "Part 2"
CITING = re.compile(r"UAF elements?: ([^.]*)|[Aa] kind of ([^.;,]*)|as an? ([A-Z][A-Za-z]+) of")
NAME_WORD = re.compile(r"\b[A-Z][a-z]+(?:[A-Z][a-z]*)*\b")
PLACED = re.compile(r"UAF element: ([A-Za-z]+) \(([^)]+)\)")
# Words a citation uses around the names, as in "in the Measurements Library" and "from UAF's
# Modeling Language, Part 2".
AROUND_NAMES = {"Measurements", "Library", "Modeling", "Language", "Part"}
# Individuals UAF names without the Actual prefix.
OTHER_INDIVIDUALS = {"FieldedCapability", "FillsPost"}
LIFESPAN = {"start", "end", "both"}
DATE = 4


def cited_names(description: str) -> set[str]:
    """Return the UAF names a description cites as its element, its kind, or what it extends."""
    text = re.sub(r"\([^)]*\)", "", description)
    found: set[str] = set()
    for match in CITING.finditer(text):
        phrase = next(group for group in match.groups() if group)
        found |= set(NAME_WORD.findall(phrase))
    return found - AROUND_NAMES


def known(names: dict[str, Any]) -> set[str]:
    """Return the names Part 1 and the Measurements Library define."""
    return set(names["elements"]) | set(names["enumerations"]) | set(names["measurements"])


def unknown_names(description: str, names: dict[str, Any]) -> set[str]:
    """Return the cited names Part 1 lacks, and Part 2 too unless the description names Part 2."""
    allowed = known(names) | (set(names["part_2"]) if FROM_PART_2 in description else set())
    return cited_names(description) - allowed


def misplaced(description: str, names: dict[str, Any]) -> list[str]:
    """Return each element cited with a domain and package other than the one UAF gives it."""
    wrong = []
    for name, placed in PLACED.findall(description):
        if name in names["elements"]:
            domain, package = names["elements"][name]
        elif name in names["part_2"] and name not in known(names):
            domain, package = names["part_2"][name]
        else:
            continue
        if placed not in (f"{domain}, {package}", domain):
            wrong.append(f"{name} ({placed}), not ({domain}, {package})")
    return wrong


def individuals(names: dict[str, Any]) -> set[str]:
    """Return UAF's Individual elements: Actual, less the kinds, with the two others."""
    every = set(names["elements"]) | set(names["part_2"])
    actual = {n for n in every if n.startswith("Actual") and not n.endswith("Kind")}
    return actual | (OTHER_INDIVIDUALS & every)


def real_things(structure: list[dict[str, Any]], names: dict[str, Any]) -> list[str]:
    """Return each type that cites an Individual element as its element or its kind."""
    wanted = individuals(names)
    return [
        str(e["name"]) for e in structure if cited_names(str(e.get("description") or "")) & wanted
    ]


def date_faults(
    type_name: str,
    entry: dict[str, Any],
    attributes: dict[str, dict[str, Any]],
    real: set[str],
) -> list[tuple[str, str]]:
    """Return a real thing's date faults, as its attribute and the rule.

    Outcomes: a mark that is not start, end, or both, or on an attribute that is not a date; no
    start or no end; or a datedBy that names no reference to a real thing.
    """
    own = attributes.get(type_name, {})
    found: list[tuple[str, str]] = []
    marks: set[str] = set()
    for attribute, definition in own.items():
        mark = definition.get("lifespan")
        if mark is None:
            continue
        if mark not in LIFESPAN:
            found.append((attribute, f"lifespan is {mark}, not start, end, or both"))
        elif definition.get("defaultTypeId") != DATE:
            found.append((attribute, "has a lifespan mark, and is not a date"))
        else:
            marks |= {"start", "end"} if mark == "both" else {mark}
    whole = entry.get("datedBy")
    if whole is not None:
        target = own.get(str(whole), {})
        if target.get("type") != 1 or target.get("referenceType") not in real:
            found.append(("", f"datedBy names {whole}, which is no reference to a real thing"))
        return found
    found += [("", f"is a real thing with no {m} date") for m in ("start", "end") if m not in marks]
    return found


def faults_of(
    structure: list[dict[str, Any]], attributes: dict[str, dict[str, Any]], names: dict[str, Any]
) -> list[tuple[str, str, str]]:
    """Return each UAF fault, as its type, its attribute, and the rule."""
    found: list[tuple[str, str, str]] = []
    for entry in structure:
        name, description = str(entry["name"]), str(entry.get("description") or "")
        found += [
            (name, "", f"cites {n}, which UAF 1.3 does not define")
            for n in sorted(unknown_names(description, names))
        ]
        found += [(name, "", f"cites {w}") for w in misplaced(description, names)]
    real = set(real_things(structure, names))
    entries = {str(e["name"]): e for e in structure}
    for name in sorted(real):
        found += [(name, a, r) for a, r in date_faults(name, entries[name], attributes, real)]
    return found


def versions_line(names: dict[str, Any]) -> str:
    """Return the line that names the sources the list was read from, with their versions."""
    stated = names.get("versions", {})
    read = [f"{f} ({stated.get(f, 'no version stated')})" for f in names.get("read_from", [])]
    return "UAF names read from " + "; ".join(read)
