"""The tables the model needs."""

from dataclasses import dataclass, field

from kitcore.sqlserver_tables import Column as Column
from kitcore.sqlserver_tables import Index as Index
from kitcore.sqlserver_tables import Key as Key
from kitcore.sqlserver_tables import Table as Table

from cmdbkit.model import Definition, Model
from cmdbkit.names import name_of, quote

SCHEMA = "cm"
INDEXED_TEXT = "nvarchar(255)"
KINDS = {None: "text", 1: "number", 2: "flag", 4: "date"}
VALUE_TYPES = {"text": "nvarchar(max)", "number": "int", "flag": "bit", "date": "date"}
STAMP = "SYSUTCDATETIME()"


@dataclass
class Plan:
    """The tables the model needs, and the attributes that do not map to one."""

    tables: list[Table] = field(default_factory=list)
    unmapped: list[str] = field(default_factory=list)

    @property
    def ready(self) -> bool:
        """Return whether every attribute maps."""
        return not self.unmapped


def kind_of(definition: Definition) -> str | None:
    """Return an attribute's kind: text, number, flag, date, reference, or references."""
    if definition.get("type") == 1:
        return "references" if definition.get("max") == -1 else "reference"
    if definition.get("type") == 0:
        return KINDS.get(definition.get("defaultTypeId"))
    return None


def targets_of(definition: Definition) -> list[str]:
    """Return the types a reference names, one or several."""
    stated = definition.get("referenceType")
    return [stated] if isinstance(stated, str) else list(stated or [])


def identity_of(attributes: dict[str, Definition]) -> list[str]:
    """Return the attributes that identify a record, in the model's order, or Name."""
    marked = sorted(
        (definition["identity"], name)
        for name, definition in attributes.items()
        if isinstance(definition.get("identity"), int) and definition["identity"] > 0
    )
    return [name for _, name in marked] or ["Name"]


def typed_of(value: str, targets: list[str]) -> tuple[str | None, str]:
    """Return the type a value names before a colon, where it is a target, and the Name."""
    for target in targets:
        if value.startswith(f"{target}: "):
            return target, value[len(target) + 2 :]
    return None, value


def either_of(attribute: str, definition: Definition) -> dict[str, str]:
    """Return the key column of each type a single reference to several types names."""
    targets = targets_of(definition)
    if kind_of(definition) != "reference" or len(targets) < 2:
        return {}
    return {f"{name_of(attribute)}_{name_of(t)}_id": t for t in targets}


def column_of(attribute: str, definition: Definition) -> str:
    """Return the column an attribute keeps one value or one record's id in."""
    base = name_of(attribute)
    return f"{base}_id" if kind_of(definition) == "reference" else base


def unmapped_in(model: Model, type_name: str) -> list[str]:
    """Return a line for each attribute of a type that maps to no column or link table."""
    found = []
    for attribute, definition in model.attributes[type_name].items():
        kind = kind_of(definition)
        label = f"{type_name}.{attribute}"
        if kind is None:
            found.append(f"{label}: of a kind the kit does not know")
            continue
        if kind in ("reference", "references"):
            targets = targets_of(definition)
            if not targets:
                found.append(f"{label}: names no type")
            found += [
                f"{label}: names {t}, which the model lacks"
                for t in targets
                if t not in model.attributes
            ]
    return found


def table_of(model: Model, type_name: str) -> Table:
    """Return a type's table, with its columns, keys, and indexes."""
    attributes = model.attributes[type_name]
    table = name_of(type_name)
    identity = identity_of(attributes)
    columns = [
        Column("id", "int IDENTITY(1,1)", False, "The row's key"),
        Column("name", INDEXED_TEXT, False, "The record's name"),
    ]
    keys: list[Key] = []
    checks: list[tuple[str, str]] = []
    indexes = [Index(f"ux_{table}__name", ("name",), True)]
    for attribute, definition in attributes.items():
        kind = kind_of(definition)
        if kind in (None, "references"):
            continue
        column = column_of(attribute, definition)
        required = definition.get("required") is True
        unique = definition.get("unique") is True
        description = str(definition.get("description") or "")
        either = either_of(attribute, definition)
        if either:
            for column, target in either.items():
                columns.append(Column(column, "int", True, description))
                if target in model.attributes:
                    keys.append(
                        Key(f"fk_{table}__{column.removesuffix('_id')}", column, name_of(target))
                    )
                indexes.append(Index(f"ix_{table}__{column.removesuffix('_id')}", (column,), False))
            one = " + ".join(f"IIF({quote(c)} IS NULL, 0, 1)" for c in either) + " <= 1"
            checks.append((f"ck_{table}__{name_of(attribute)}", one))
            continue
        if kind == "reference":
            target = targets_of(definition)[0]
            nullable = not required or target == type_name
            columns.append(Column(column, "int", nullable, description))
            if target in model.attributes:
                keys.append(Key(f"fk_{table}__{name_of(attribute)}", column, name_of(target)))
            indexes.append(Index(f"ix_{table}__{name_of(attribute)}", (column,), False))
            continue
        indexed = unique or attribute in identity
        sql_type = INDEXED_TEXT if kind == "text" and indexed else VALUE_TYPES[str(kind)]
        columns.append(Column(column, sql_type, not required, description))
        if unique and attribute not in identity:
            where = None if required else f"{quote(column)} IS NOT NULL"
            indexes.append(Index(f"ux_{table}__{column}", (column,), True, where))
    if identity != ["Name"]:
        named = tuple(
            column
            for a in identity
            for column in either_of(a, attributes[a]) or [column_of(a, attributes[a])]
        )
        indexes.append(Index(f"ux_{table}__identity", named, True))
    columns += [
        Column("created_at", "datetime2", False, "When the row was written", STAMP),
        Column("updated_at", "datetime2", False, "When the row last changed", STAMP),
    ]
    return Table(
        SCHEMA,
        table,
        "type",
        model.description_of(type_name),
        tuple(columns),
        (f"pk_{table}", ("id",)),
        tuple(indexes),
        tuple(keys),
        tuple(checks),
    )


def link_of(model: Model, type_name: str, attribute: str, definition: Definition) -> Table:
    """Return the link table of one many-valued reference."""
    source = name_of(type_name)
    link = f"{source}__{name_of(attribute)}"
    description = str(definition.get("description") or "")
    position = Column("position", "int", False, "The place in the list the record states")
    targets = targets_of(definition)
    source_key = Key(f"fk_{link}__source", "source_id", source)
    if len(targets) == 1:
        single = (
            Column("source_id", "int", False, "The record that names the other"),
            Column("target_id", "int", False, "The record it names"),
            position,
        )
        return Table(
            SCHEMA,
            link,
            "link",
            description,
            single,
            (f"pk_{link}", ("source_id", "target_id")),
            (Index(f"ix_{link}__target", ("target_id",), False),),
            (source_key, Key(f"fk_{link}__target", "target_id", name_of(targets[0]))),
        )
    target_columns = [f"{name_of(t)}_id" for t in targets]
    several = (
        Column("id", "int IDENTITY(1,1)", False, "The row's key"),
        Column("source_id", "int", False, "The record that names the other"),
        *(
            Column(c, "int", True, f"The {t} it names")
            for c, t in zip(target_columns, targets, strict=True)
        ),
        position,
    )
    one = " + ".join(f"IIF({quote(c)} IS NULL, 0, 1)" for c in target_columns) + " = 1"
    keys = (
        source_key,
        *(
            Key(f"fk_{link}__{c.removesuffix('_id')}", c, name_of(t))
            for c, t in zip(target_columns, targets, strict=True)
        ),
    )
    return Table(
        SCHEMA,
        link,
        "link",
        description,
        several,
        (f"pk_{link}", ("id",)),
        (Index(f"ux_{link}__target", ("source_id", *target_columns), True),),
        keys,
        ((f"ck_{link}__one_target", one),),
    )


def links_of(model: Model, type_name: str) -> list[Table]:
    """Return the link tables of a type's many-valued references."""
    return [
        link_of(model, type_name, attribute, definition)
        for attribute, definition in model.attributes[type_name].items()
        if kind_of(definition) == "references"
        and targets_of(definition)
        and all(t in model.attributes for t in targets_of(definition))
    ]


def plan(model: Model) -> Plan:
    """Return every table the model needs, and the attributes that do not map."""
    found = Plan()
    for type_name in model.types():
        found.unmapped += unmapped_in(model, type_name)
        found.tables.append(table_of(model, type_name))
        found.tables += links_of(model, type_name)
    return found


def identities(found: Plan) -> dict[str, tuple[str, ...]]:
    """Return each type table's identity columns, as its identity index holds them."""
    return {
        table.name: index.columns
        for table in found.tables
        for index in table.indexes
        if index.name == f"ux_{table.name}__identity"
    }
