"""What a record type is: its fields, its key, its loader, and the module that owns it."""

from dataclasses import dataclass

ACRONYMS = ("atc", "sbom")


@dataclass(frozen=True)
class Field:
    """One field of a record type."""

    name: str
    type: str
    description: str


@dataclass(frozen=True)
class RecordType:
    """One record type: its fields, its key, its loader, and whether an export writes it unasked."""

    name: str
    description: str
    loader: str
    key: tuple[str, ...]
    fields: tuple[Field, ...]
    exported: bool = True
    # fact: read from a system or made by the kit's own runs; decision: a record a person makes;
    # copy: a copy of a record the CMDB keeps; bookkeeping: the kit's own, or worked out from rows
    kind: str = "fact"

    @property
    def module(self) -> str:
        """Return the module that owns the record: the one whose loader writes it."""
        return OWNERS[self.loader]


OWNERS = {
    "work-items": "record",
    "code": "record",
    "every": "record",
    "items": "record",
    "tags": "record",
    "files": "record",
    "objectives": "record",
    "people": "record",
    "intake": "intake",
    "pipeline": "pipeline",
    "collect": "pipeline",
    "release": "release",
    "install": "install",
    "document": "document",
    "transfer": "transfer",
    "excerpt": "excerpt",
    "service": "service",
    "governance": "governance",
}
