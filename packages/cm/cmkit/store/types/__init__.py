"""The record types, as data: one file for each module that owns some."""

import json
from dataclasses import asdict

from cmkit.store.types import (
    document,
    excerpt,
    governance,
    install,
    intake,
    pipeline,
    record,
    release,
    service,
    transfer,
)
from cmkit.store.types.model import ACRONYMS, OWNERS, Field, RecordType

__all__ = [
    "ACRONYMS",
    "OWNERS",
    "RECORD_TYPES",
    "Field",
    "RecordType",
    "as_json",
    "by_name",
    "markdown",
]

RECORD_TYPES: tuple[RecordType, ...] = (
    *record.TYPES,
    *intake.TYPES,
    *pipeline.TYPES,
    *release.TYPES,
    *install.TYPES,
    *document.TYPES,
    *transfer.TYPES,
    *excerpt.TYPES,
    *service.TYPES,
    *governance.TYPES,
)


def by_name(name: str) -> RecordType:
    """Return the record type with the name."""
    for record_type in RECORD_TYPES:
        if record_type.name == name:
            return record_type
    raise KeyError(name)


def _writer(record_type: RecordType) -> str:
    if record_type.loader == "every":
        return "Owned by the `record` module and written by every loader."
    asked = (
        ""
        if record_type.exported
        else (f" `cm record export` writes it only where `--type {record_type.name}` names it.")
    )
    return (
        f"Owned by the `{record_type.module}` module and written by the {record_type.loader}"
        f" loader.{asked}"
    )


KINDS = {
    "fact": "a fact, read from a system or made by the kit's own runs",
    "decision": "a decision, a record a person makes",
    "copy": "a copy of a record the CMDB keeps, from the CMDB module's exchange sheets",
    "bookkeeping": "the kit's own bookkeeping, or rows worked out from other rows",
}


def _title(name: str) -> str:
    """Return a table's name as a heading, with an acronym in capitals."""
    return " ".join(word.upper() if word in ACRONYMS else word.title() for word in name.split("_"))


def markdown() -> str:
    """Render the records reference page."""
    lines = [
        "# Records",
        "",
        "A record type has a table of its own, and"
        " one module owns it, which means that module writes it and the others read it. The page"
        " is generated from the kit's definitions by `cm record types --markdown`.",
        "",
    ]
    for record_type in RECORD_TYPES:
        key = " with ".join(f"`{k}`" for k in record_type.key)
        lines += [
            f"## {_title(record_type.name)}",
            "",
            f"Table `{record_type.name}`. {record_type.description} {_writer(record_type)}"
            f" It is {KINDS[record_type.kind]}."
            f" Its key is {key}.",
            "",
            "| Field | Type | Description |",
            "| --- | --- | --- |",
        ]
        lines += [f"| `{f.name}` | {f.type} | {f.description} |" for f in record_type.fields]
        lines.append("")
    return "\n".join(lines)


def as_json() -> str:
    """Render the definitions as JSON."""
    return json.dumps([asdict(t) for t in RECORD_TYPES], indent=2)
