from typing import Any

import pytest
from kitcore import sqlserver_tables as tables
from kitcore.sqlserver_tables import Column, Index, Key, Listed, Listing, Table

ID = Column("id", "int IDENTITY(1,1)", False)
NAME = Column("name", "nvarchar(255)", False, "What the row is called")


def site(schema: str, **more: Any) -> Table:
    """Return a table named `site` in the schema, with an id and a name."""
    return Table(schema, "site", "dimension", "Each site", (ID, NAME), ("pk_site", ("id",)), **more)


class Catalog:
    """Stands in for a connection whose cursor answers each catalog query with set rows."""

    def __init__(self, answers: dict[str, list[list[Any]]]) -> None:
        self.answers = answers
        self.given: list[tuple[Any, ...]] = []
        self.rows: list[list[Any]] = []
        self.description = None

    def cursor(self) -> "Catalog":
        return self

    def execute(self, text: str, values: tuple[Any, ...] = ()) -> None:
        self.given.append(tuple(values))
        name = next(n for n, q in tables.QUERIES.items() if q == text)
        self.rows = self.answers.get(name, [])

    def fetchall(self) -> list[list[Any]]:
        return self.rows

    def nextset(self) -> bool:
        return False


@pytest.mark.parametrize(
    ("parts", "written"),
    [
        (("nvarchar", 510, 0, 0), "nvarchar(255)"),
        (("varchar", 40, 0, 0), "varchar(40)"),
        (("nvarchar", -1, 0, 0), "nvarchar(max)"),
        (("decimal", 9, 18, 2), "decimal(18,2)"),
        (("int", 4, 10, 0), "int"),
    ],
    ids=["wide text by half its length", "narrow text by its length", "max", "exact", "other"],
)
def test_a_catalog_type_is_written_as_the_plan_writes_it(
    parts: tuple[Any, ...], written: str
) -> None:
    assert tables.type_of(*parts) == written


@pytest.mark.parametrize("schema", ["wh", "cm"])
def test_the_catalog_is_read_for_the_schema_named(schema: str) -> None:
    catalog = Catalog(
        {
            "schemas": [["dbo"], [schema]],
            "columns": [
                ["site", "id", "int", 4, 10, 0, 0],
                ["site", "note", "nvarchar", -1, 0, 0, 1],
            ],
            "references": [["site", "region_id", "region"]],
            "indexes": [["site", "ix_site_name"]],
            "keys": [["site", "fk_site_region"]],
            "checks": [["site", "ck_site_status"]],
            "descriptions": [["site", None, "Each site"], ["site", "note", "A note"]],
        }
    )
    found = tables.read(catalog, schema)
    assert found.schemas == {"dbo", schema}
    held = found.tables["site"]
    assert held.columns == {"id": ("int", False), "note": ("nvarchar(max)", True)}
    assert held.references == {"region_id": "region"}
    assert (held.indexes, held.keys, held.checks) == (
        {"ix_site_name"},
        {"fk_site_region"},
        {"ck_site_status"},
    )
    assert (held.description, held.column_descriptions) == ("Each site", {"note": "A note"})
    assert (schema,) in catalog.given
    assert () in catalog.given


@pytest.mark.parametrize("schema", ["wh", "cm"])
def test_a_table_the_database_lacks_is_created_in_its_schema_with_its_key_and_checks(
    schema: str,
) -> None:
    table = site(schema, checks=(("ck_site_name", "len([name]) > 0"),))
    assert tables.create_table(table) == (
        f"CREATE TABLE [{schema}].[site] (\n"
        "  [id] int IDENTITY(1,1) NOT NULL,\n"
        "  [name] nvarchar(255) NOT NULL,\n"
        "  CONSTRAINT [pk_site] PRIMARY KEY ([id]),\n"
        "  CONSTRAINT [ck_site_name] CHECK (len([name]) > 0)\n);"
    )


def test_a_column_with_a_default_is_written_with_its_named_default() -> None:
    stamped = Column("created_at", "datetime2", False, default="SYSUTCDATETIME()")
    assert tables.add_column(site("cm"), stamped) == (
        "ALTER TABLE [cm].[site] ADD [created_at] datetime2 NOT NULL"
        " CONSTRAINT [df_site__created_at] DEFAULT SYSUTCDATETIME();"
    )


def test_a_name_with_a_bracket_is_quoted_and_a_text_with_a_quote_is_doubled() -> None:
    assert tables.quote("odd]name") == "[odd]]name]"
    assert tables.literal("it's") == "N'it''s'"


def test_each_statement_names_the_table_with_its_schema() -> None:
    table = site("wh")
    assert tables.create_schema("wh") == "CREATE SCHEMA [wh];"
    assert tables.create_index(
        table, Index("ux_site_name", ("name",), True, "[name] IS NOT NULL")
    ) == ("CREATE UNIQUE INDEX [ux_site_name] ON [wh].[site] ([name]) WHERE [name] IS NOT NULL;")
    assert tables.create_index(table, Index("ix_site_name", ("name",), False)) == (
        "CREATE INDEX [ix_site_name] ON [wh].[site] ([name]);"
    )
    assert tables.drop_table(table) == "DROP TABLE [wh].[site];"
    assert tables.drop_index(table, "ix_old") == "DROP INDEX [ix_old] ON [wh].[site];"
    assert tables.add_key(table, Key("fk_site_region", "region_id", "region")) == (
        "ALTER TABLE [wh].[site] ADD CONSTRAINT [fk_site_region] FOREIGN KEY ([region_id])"
        " REFERENCES [wh].[region] ([id]);"
    )
    assert tables.add_check(table, "ck_x", "[id] > 0") == (
        "ALTER TABLE [wh].[site] ADD CONSTRAINT [ck_x] CHECK ([id] > 0);"
    )


@pytest.mark.parametrize(
    ("exists", "procedure"),
    [(False, "sp_addextendedproperty"), (True, "sp_updateextendedproperty")],
)
def test_a_description_is_added_or_updated_on_the_table_or_the_column(
    exists: bool, procedure: str
) -> None:
    assert tables.describe("cm", "site", None, "Each site", exists) == (
        f"EXEC {procedure} @name = N'MS_Description', @value = N'Each site', "
        "@level0type = N'SCHEMA', @level0name = N'cm', "
        "@level1type = N'TABLE', @level1name = N'site';"
    )
    assert tables.describe("cm", "site", "name", "A name", exists).endswith(
        ", @level2type = N'COLUMN', @level2name = N'name';"
    )


def test_a_script_ends_each_batch_with_go_after_the_settings_batch() -> None:
    assert (
        tables.script(["CREATE SCHEMA [wh];"]) == f"{tables.HEADER}\nGO\nCREATE SCHEMA [wh];\nGO\n"
    )


def test_a_script_of_nothing_says_the_database_is_ready_in_the_kits_words() -> None:
    assert tables.script([]) == tables.READY + "\n"
    assert tables.script([], "-- Ready.") == "-- Ready.\n"


@pytest.mark.parametrize("schema", ["wh", "cm"])
def test_an_empty_database_gets_the_schema_then_each_table_then_its_descriptions(
    schema: str,
) -> None:
    table = site(
        schema,
        indexes=(Index("ix_site_name", ("name",), False),),
        keys=(Key("fk_x", "id", "site"),),
    )
    found = tables.statements([table], Listing())
    assert found == [
        f"CREATE SCHEMA [{schema}];",
        tables.create_table(table),
        tables.create_index(table, table.indexes[0]),
        tables.add_key(table, table.keys[0]),
        tables.describe(schema, "site", None, "Each site", False),
        tables.describe(schema, "site", "name", "What the row is called", False),
    ]


def test_a_held_table_gets_only_what_it_lacks() -> None:
    table = site(
        "cm",
        indexes=(Index("ix_site_name", ("name",), False),),
        keys=(Key("fk_x", "id", "site"),),
        checks=(("ck_site_name", "len([name]) > 0"),),
    )
    held = Listed(columns={"id": ("int", False)}, description="Each site")
    found = tables.statements([table], Listing({"cm"}, {"site": held}))
    assert found == [
        tables.add_column(table, NAME),
        tables.create_index(table, table.indexes[0]),
        tables.add_key(table, table.keys[0]),
        tables.add_check(table, "ck_site_name", "len([name]) > 0"),
        tables.describe("cm", "site", "name", "What the row is called", False),
    ]


def test_a_held_table_with_all_of_the_plan_needs_nothing() -> None:
    table = site("cm")
    held = Listed(
        columns={"id": ("int", False), "name": ("nvarchar(255)", False)},
        description="Each site",
        column_descriptions={"name": "What the row is called"},
    )
    assert tables.statements([table], Listing({"cm"}, {"site": held})) == []


def test_a_description_stated_otherwise_is_updated() -> None:
    held = Listed(description="Old words", column_descriptions={"name": "Old"})
    assert tables.described([site("wh")], Listing({"wh"}, {"site": held})) == [
        tables.describe("wh", "site", None, "Each site", True),
        tables.describe("wh", "site", "name", "What the row is called", True),
    ]


def test_an_index_the_plan_replaces_is_dropped_before_the_rest() -> None:
    table = site("wh", indexes=(Index("ix_new", ("name",), False),), replaces=("ix_old", "ix_gone"))
    held = Listed(
        columns={"id": ("int", False), "name": ("nvarchar(255)", False)},
        indexes={"ix_old"},
        description="Each site",
        column_descriptions={"name": "What the row is called"},
    )
    assert tables.statements([table], Listing({"wh"}, {"site": held})) == [
        tables.drop_index(table, "ix_old"),
        tables.create_index(table, table.indexes[0]),
    ]


def test_a_column_typed_otherwise_is_a_difference_and_its_identity_is_ignored() -> None:
    held = Listed(columns={"id": ("int", False), "name": ("nvarchar(100)", True)})
    assert tables.differences([site("wh")], Listing({"wh"}, {"site": held}), "wh") == [
        "wh.site.name is nvarchar(100) NULL, and the plan states nvarchar(255) NOT NULL"
    ]


def test_a_table_the_source_does_not_state_is_named_with_the_schema_and_the_source() -> None:
    listing = Listing({"cm"}, {"site": Listed(), "spare": Listed()})
    assert tables.differences([site("cm")], listing, "cm", "model") == [
        "cm.spare is not a table the model states"
    ]


def test_with_no_table_planned_the_schema_given_names_each_held_table() -> None:
    listing = Listing({"wh"}, {"spare": Listed()})
    assert tables.differences([], listing, "wh") == ["wh.spare is not a table the plan states"]
