"""A page of the named types, readable without the schema files open."""

from cmdbkit.model import Definition, Model
from cmdbkit.tables.plan import identity_of, kind_of, targets_of

KIND_WORDS = {"text": "text", "number": "whole number", "flag": "yes or no", "date": "date"}


def kind_words(definition: Definition) -> str:
    """Return what an attribute takes, in words: a kind, or one or several records of a type."""
    kind = kind_of(definition)
    if kind in ("reference", "references"):
        count = "one" if kind == "reference" else "several"
        return f"{count} {' or '.join(targets_of(definition))}"
    return KIND_WORDS.get(str(kind), "an unknown kind")


def row(cells: list[str]) -> str:
    """Return a table row, an empty cell written as one space."""
    return "|" + "|".join(f" {c} " if c else " " for c in cells) + "|"


def section_of(model: Model, type_name: str) -> list[str]:
    """Return a type's section: what a record is, and each attribute with its identity place."""
    attributes = model.attributes.get(type_name, {})
    place = {name: str(n) for n, name in enumerate(identity_of(attributes), start=1)}
    lines = [f"## {type_name}", "", model.description_of(type_name), ""]
    lines += [
        "| Attribute | What goes in it | Kind | Required | Identity |",
        "| --- | --- | --- | --- | --- |",
        row(["Name", "The record's name", "text", "yes", place.get("Name", "")]),
    ]
    for attribute, definition in attributes.items():
        required = "yes" if definition.get("required") is True else ""
        description = str(definition.get("description") or "").replace("|", "/")
        lines.append(
            row(
                [attribute, description, kind_words(definition), required, place.get(attribute, "")]
            )
        )
    return [*lines, ""]


def named_by(model: Model, types: list[str]) -> list[str]:
    """Return the types the named types name, other than themselves, in the order first named."""
    found = [
        target
        for type_name in types
        for definition in model.attributes.get(type_name, {}).values()
        if kind_of(definition) in ("reference", "references")
        for target in targets_of(definition)
        if target not in types
    ]
    return list(dict.fromkeys(found))


def links_of(model: Model, types: list[str]) -> list[str]:
    """Return a line for each attribute of a named type that names a named type."""
    lines = []
    for type_name in types:
        for attribute, definition in model.attributes.get(type_name, {}).items():
            kind = kind_of(definition)
            if kind not in ("reference", "references"):
                continue
            for target in targets_of(definition):
                if target in types:
                    named = f"one {target}" if kind == "reference" else f"several {target} records"
                    article = "An" if type_name[0] in "AEIOU" else "A"
                    lines.append(f"- {article} {type_name} names {named} in `{attribute}`.")
    return lines


def page_of(model: Model, types: list[str]) -> str:
    """Return the page of the named types, how they link, and the types they name."""
    lines = ["# Types", ""]
    for type_name in types:
        lines += section_of(model, type_name)
    links = links_of(model, types)
    if links:
        lines += ["## How These Types Link", "", *links, ""]
    lines += ["## Types These Name", ""]
    lines += [f"- {t}: {model.description_of(t)}" for t in named_by(model, types)]
    return "\n".join(lines) + "\n"
