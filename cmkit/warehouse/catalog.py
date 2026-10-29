"""What a database has in one schema, read from its catalog."""

from dataclasses import dataclass, field
from typing import Any

from cmkit.warehouse import database

TABLES = """
FROM sys.tables t
JOIN sys.schemas s ON s.schema_id = t.schema_id
"""
WIDE = ("nvarchar", "nchar")
SIZED = ("nvarchar", "nchar", "varchar", "char", "varbinary", "binary")
EXACT = ("decimal", "numeric")
QUERIES = {
    "schemas": "SELECT name FROM sys.schemas ORDER BY name",
    "columns": "SELECT t.name, c.name, ty.name, c.max_length, c.precision, c.scale, c.is_nullable"
    + TABLES
    + """JOIN sys.columns c ON c.object_id = t.object_id
JOIN sys.types ty ON ty.user_type_id = c.user_type_id
WHERE s.name = %s ORDER BY t.name, c.column_id""",
    "references": "SELECT t.name, c.name, target.name"
    + TABLES
    + """JOIN sys.foreign_key_columns k ON k.parent_object_id = t.object_id
JOIN sys.columns c ON c.object_id = k.parent_object_id AND c.column_id = k.parent_column_id
JOIN sys.tables target ON target.object_id = k.referenced_object_id
WHERE s.name = %s ORDER BY t.name, c.name""",
    "indexes": "SELECT t.name, i.name"
    + TABLES
    + """JOIN sys.indexes i ON i.object_id = t.object_id
WHERE s.name = %s AND i.is_primary_key = 0 AND i.name IS NOT NULL ORDER BY t.name, i.name""",
    "keys": "SELECT t.name, k.name"
    + TABLES
    + """JOIN sys.foreign_keys k ON k.parent_object_id = t.object_id
WHERE s.name = %s ORDER BY t.name, k.name""",
    "checks": "SELECT t.name, k.name"
    + TABLES
    + """JOIN sys.check_constraints k ON k.parent_object_id = t.object_id
WHERE s.name = %s ORDER BY t.name, k.name""",
    "descriptions": "SELECT t.name, c.name, CAST(p.value AS nvarchar(4000))"
    + TABLES
    + """JOIN sys.extended_properties p ON p.major_id = t.object_id
LEFT JOIN sys.columns c ON c.object_id = p.major_id AND c.column_id = p.minor_id
WHERE s.name = %s AND p.class = 1 AND p.name = 'MS_Description' AND p.minor_id >= 0
ORDER BY t.name, c.name""",
}


@dataclass
class Listed:
    """What a database has for one table."""

    columns: dict[str, tuple[str, bool]] = field(default_factory=dict)
    references: dict[str, str] = field(default_factory=dict)
    indexes: set[str] = field(default_factory=set)
    keys: set[str] = field(default_factory=set)
    checks: set[str] = field(default_factory=set)
    description: str | None = None
    column_descriptions: dict[str, str] = field(default_factory=dict)


@dataclass
class Listing:
    """What a database has: its schemas, and its tables in one schema."""

    schemas: set[str] = field(default_factory=set)
    tables: dict[str, Listed] = field(default_factory=dict)


def type_of(name: str, length: int, precision: int = 0, scale: int = 0) -> str:
    """Return a column's type as the plan writes it, from its name, length, precision, and scale."""
    if name in SIZED:
        if length == -1:
            return f"{name}(max)"
        return f"{name}({length // 2 if name in WIDE else length})"
    if name in EXACT:
        return f"{name}({precision},{scale})"
    return name


def listing_of(rows: dict[str, list[list[Any]]]) -> Listing:
    """Return the listing the catalog's rows state."""
    found = Listing({str(row[0]) for row in rows["schemas"]})
    for table, column, name, length, precision, scale, nullable in rows["columns"]:
        held = found.tables.setdefault(table, Listed())
        held.columns[column] = (type_of(name, length, precision, scale), bool(nullable))
    for table, column, target in rows["references"]:
        found.tables.setdefault(table, Listed()).references[column] = target
    for kind in ("indexes", "keys", "checks"):
        for table, name in rows[kind]:
            getattr(found.tables.setdefault(table, Listed()), kind).add(name)
    for table, column, text in rows["descriptions"]:
        held = found.tables.setdefault(table, Listed())
        if column is None:
            held.description = text
        else:
            held.column_descriptions[column] = text
    return found


def rows_of(connection: Any, schema: str) -> dict[str, list[list[Any]]]:
    """Return the catalog's rows for one schema, by query."""
    return {
        name: [
            list(row) for row in database.query(connection, text, (schema,) if "%s" in text else ())
        ]
        for name, text in QUERIES.items()
    }
