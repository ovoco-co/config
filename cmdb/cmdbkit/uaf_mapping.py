"""Write the UAF Mapping section: each type of the model with the UAF 1.3 names it cites."""

import json
import re
from pathlib import Path
from typing import Any

NAMES_FILE = "uaf-names.json"
CITING = re.compile(r"UAF elements?: ([^.]*)|[Aa] kind of ([^.;,]*)|as an? ([A-Z][A-Za-z]+) of")
NAME_WORD = re.compile(r"\b[A-Z][a-z]+(?:[A-Z][a-z]*)*\b")
AROUND_NAMES = {"Measurements", "Library", "Modeling", "Language", "Part"}
DOCUMENTS = {
    "formal-25-10-01": "formal/25-10-01, *Unified Architecture Framework (UAF) Domain Metamodel,"
    " Version 1.3*",
    "formal-25-10-03": "formal/25-10-03, *Unified Architecture Framework Modeling Language"
    " (UAFML), Version 1.3*",
}
LIBRARY = "dtc/24-11-07, the UAF 1.3 Measurements Library"


def cited_names(description: str) -> list[str]:
    """Return the UAF names a description cites as its element or as what it is a kind of."""
    text = re.sub(r"\([^)]*\)", "", description)
    found: list[str] = []
    for match in CITING.finditer(text):
        phrase = next(group for group in match.groups() if group)
        for name in NAME_WORD.findall(phrase):
            if name not in AROUND_NAMES and name not in found:
                found.append(name)
    return found


def stance(description: str) -> str:
    """Return how a type stands to UAF: an element, a kind of one, or an extension."""
    if "UAF element" in description:
        return "element"
    if re.search(r"[Aa] kind of", description):
        return "a kind of"
    return "extends"


def where(name: str, names: dict[str, Any]) -> str:
    """Return the document and printed page a name's entry is on, or the library it is in."""
    place = names.get("pages", {}).get(name)
    if place is None:
        return "Measurements Library" if name in names.get("measurements", []) else ""
    document = str(place["document"]).replace("formal-", "formal/", 1)
    found = f"{document}, page {place['page']}"
    return f"{found}, figure" if place.get("figure") else found


def rows(model_folder: Path, names: dict[str, Any]) -> list[list[str]]:
    """Return a row for each type: the type, its area, its stance, the names, and where each is."""
    structure = json.loads((model_folder / "schema-structure.json").read_text(encoding="utf-8"))
    parent = {t["name"]: t.get("parent") for t in structure}

    def area(name: str) -> str:
        while parent.get(name) is not None:
            name = str(parent[name])
        return name

    found = []
    for item in structure:
        if item.get("parent") is None:
            continue
        description = item.get("description", "")
        cited = cited_names(description)
        found.append(
            [
                item["name"],
                area(item["name"]),
                stance(description),
                ", ".join(cited),
                ", and ".join(w for w in (where(n, names) for n in cited) if w),
            ]
        )
    return found


def section(model_folder: Path, names_file: Path) -> str:
    """Return the UAF Mapping section, as Record Types has it."""
    names = json.loads(names_file.read_text(encoding="utf-8"))
    lines = [
        "## UAF Mapping",
        "",
        "Each type, with how it stands to UAF 1.3 and the UAF names it cites. An element is the",
        "UAF element itself. A kind of one specializes it. A type that extends UAF stands outside",
        "UAF's elements, and its description says which type and attribute it gives values to.",
        "The place is the document and the page its footer prints, where the name's entry is.",
        "",
        "- " + DOCUMENTS["formal-25-10-01"] + ".",
        "- " + DOCUMENTS["formal-25-10-03"] + ".",
        "- " + LIBRARY + ".",
        "",
        "| Type | Area | Stands to UAF as | UAF names | Place |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines += [f"| {' | '.join(cell or ' ' for cell in row)} |" for row in rows(model_folder, names)]
    return "\n".join(lines) + "\n"


def names_file(model_folder: Path) -> Path:
    """Return the names list beside the model, or the kit's own where the workspace has none."""
    from cmdbkit import start

    beside = model_folder / NAMES_FILE
    if beside.is_file():
        return beside
    kit = start.kit_folder(start.kit_places())
    return (kit / "schema" / "uaf" / NAMES_FILE) if kit else beside


def show(found: Any) -> int:
    """Print the workspace model's UAF Mapping section; exit 2 where no names list is found."""
    import sys

    names = names_file(found.model_folder)
    if not names.is_file():
        print(f"No {NAMES_FILE} beside the model or the kit: {names}", file=sys.stderr)
        return 2
    print(section(found.model_folder, names), end="")
    return 0
