from cmkit.warehouse import sql
from cmkit.warehouse.plan import Column, Index, Key, Table


def test_a_name_doubles_its_closing_bracket_and_a_literal_doubles_its_quote() -> None:
    assert sql.quote("odd]name") == "[odd]]name]"
    assert sql.literal("the site's name") == "N'the site''s name'"


SITE = Table(
    "wh",
    "dim_site",
    "dimension",
    "Sites.",
    (
        Column("dim_site_key", "int IDENTITY(1,1)", False),
        Column("name", "nvarchar(255)", False),
        Column("row_status", "nvarchar(16)", True),
    ),
    ("pk_dim_site", ("dim_site_key",)),
    checks=(("ck_dim_site__row_status", "[row_status] IN ('current', 'retired')"),),
)


def test_a_table_is_created_with_its_columns_key_and_checks() -> None:
    assert sql.create_table(SITE) == (
        "CREATE TABLE [wh].[dim_site] (\n"
        "  [dim_site_key] int IDENTITY(1,1) NOT NULL,\n"
        "  [name] nvarchar(255) NOT NULL,\n"
        "  [row_status] nvarchar(16) NULL,\n"
        "  CONSTRAINT [pk_dim_site] PRIMARY KEY ([dim_site_key]),\n"
        "  CONSTRAINT [ck_dim_site__row_status] CHECK ([row_status] IN ('current', 'retired'))\n"
        ");"
    )


def test_an_index_is_unique_where_it_is_and_filtered_where_it_is() -> None:
    current = Index("ux_dim_site__current", ("natural_key",), True, "[is_current] = 1")
    history = Index("ix_dim_site__natural_key", ("natural_key", "effective_from"), False)
    assert sql.create_index(SITE, current) == (
        "CREATE UNIQUE INDEX [ux_dim_site__current] ON [wh].[dim_site] ([natural_key])"
        " WHERE [is_current] = 1;"
    )
    assert sql.create_index(SITE, history) == (
        "CREATE INDEX [ix_dim_site__natural_key] ON [wh].[dim_site] "
        "([natural_key], [effective_from]);"
    )


def test_a_foreign_key_names_its_column_and_the_column_it_names_in_the_same_schema() -> None:
    key = Key("fk_fact_install__dim_site", "dim_site_key", "dim_site", "dim_site_key")
    install = Table("wh", "fact_install", "fact", "", (), ("pk_fact_install", ()))
    assert sql.add_key(install, key) == (
        "ALTER TABLE [wh].[fact_install] ADD CONSTRAINT [fk_fact_install__dim_site] "
        "FOREIGN KEY ([dim_site_key]) REFERENCES [wh].[dim_site] ([dim_site_key]);"
    )


TARGET = (
    "@level0type = N'SCHEMA', @level0name = N'wh', "
    "@level1type = N'TABLE', @level1name = N'dim_site'"
)


def test_a_description_is_added_where_none_is_held_and_updated_where_one_is() -> None:
    assert sql.describe("wh", "dim_site", None, "Sites.", exists=False) == (
        f"EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'Sites.', {TARGET};"
    )
    assert sql.describe("wh", "dim_site", "name", "The Name.", exists=True) == (
        "EXEC sp_updateextendedproperty @name = N'MS_Description', @value = N'The Name.', "
        f"{TARGET}, @level2type = N'COLUMN', @level2name = N'name';"
    )


def test_a_script_ends_each_statement_with_go_after_the_header() -> None:
    assert sql.script(["CREATE SCHEMA [wh];", "CREATE TABLE [wh].[t] ();"]) == (
        "SET ANSI_NULLS, QUOTED_IDENTIFIER, ANSI_PADDING, ANSI_WARNINGS, ARITHABORT, "
        "CONCAT_NULL_YIELDS_NULL ON;\nSET NUMERIC_ROUNDABORT OFF;\nGO\n"
        "CREATE SCHEMA [wh];\nGO\nCREATE TABLE [wh].[t] ();\nGO\n"
    )


def test_a_script_of_no_statements_is_the_ready_line_alone() -> None:
    assert sql.script([]) == (
        "-- The database is ready. "
        "It has every table, column, key, index, check, and description the plan states.\n"
    )
