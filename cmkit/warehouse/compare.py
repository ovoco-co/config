"""What a database lacks of the plan, and where it differs from it."""

from cmkit.warehouse import sql
from cmkit.warehouse.catalog import Listed, Listing
from cmkit.warehouse.plan import Table


def base(sql_type: str) -> str:
    """Return a column type without its identity clause, in lower case."""
    return " ".join(sql_type.lower().split()).replace(" identity(1,1)", "")


def phrase(sql_type: str, nullable: bool) -> str:
    """Return a column's type and nullability as one phrase."""
    return f"{base(sql_type)} {'NULL' if nullable else 'NOT NULL'}"


def described(tables: list[Table], listing: Listing) -> list[str]:
    """Return the statements that set the descriptions a database lacks or states otherwise."""
    found = []
    for table in tables:
        held = listing.tables.get(table.name)
        stated = held.description if held else None
        if table.description and stated != table.description:
            found.append(
                sql.describe(table.schema, table.name, None, table.description, stated is not None)
            )
        for column in table.columns:
            stated = held.column_descriptions.get(column.name) if held else None
            if column.description and stated != column.description:
                found.append(
                    sql.describe(
                        table.schema,
                        table.name,
                        column.name,
                        column.description,
                        stated is not None,
                    )
                )
    return found


def lacking(tables: list[Table], listing: Listing) -> list[str]:
    """Return the statements of the schema, tables, indexes, keys, and checks a database lacks."""
    schemas = sorted({t.schema for t in tables} - listing.schemas)
    created, added, indexed, keyed, checked = [], [], [], [], []
    for table in tables:
        held: Listed | None = listing.tables.get(table.name)
        if held is None:
            created.append(sql.create_table(table))
        else:
            added += [sql.add_column(table, c) for c in table.columns if c.name not in held.columns]
        indexed += [
            sql.create_index(table, i)
            for i in table.indexes
            if held is None or i.name not in held.indexes
        ]
        keyed += [
            sql.add_key(table, k) for k in table.keys if held is None or k.name not in held.keys
        ]
        if held is not None:
            checked += [
                sql.add_check(table, name, rule)
                for name, rule in table.checks
                if name not in held.checks
            ]
    return [*map(sql.create_schema, schemas), *created, *added, *indexed, *keyed, *checked]


def replaced(tables: list[Table], listing: Listing) -> list[str]:
    """Return the DROP INDEX of each held index a planned table replaces."""
    found = []
    for table in tables:
        held = listing.tables.get(table.name)
        if held is not None:
            found += [sql.drop_index(table, n) for n in table.replaces if n in held.indexes]
    return found


def statements(tables: list[Table], listing: Listing) -> list[str]:
    """Return the statements a database lacks, in the order they can run.

    The indexes the plan replaces are dropped first, so none stands beside the index that takes
    its place.
    """
    return [*replaced(tables, listing), *lacking(tables, listing), *described(tables, listing)]


def differences(tables: list[Table], listing: Listing) -> list[str]:
    """Return the columns a database types otherwise, and the tables the plan does not state."""
    found = []
    for table in tables:
        held = listing.tables.get(table.name)
        if held is None:
            continue
        for column in table.columns:
            stated = held.columns.get(column.name)
            if stated is not None and (base(stated[0]), stated[1]) != (
                base(column.sql_type),
                column.nullable,
            ):
                found.append(
                    f"{table.schema}.{table.name}.{column.name} is {phrase(*stated)}, "
                    f"and the plan states {phrase(column.sql_type, column.nullable)}"
                )
    planned = {t.name for t in tables}
    schema = next(iter({t.schema for t in tables}), "wh")
    found += [
        f"{schema}.{name} is not a table the plan states"
        for name in sorted(listing.tables)
        if name not in planned
    ]
    return found
