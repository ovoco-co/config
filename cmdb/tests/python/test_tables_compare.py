from cmdbkit.tables import compare, sql
from cmdbkit.tables.listing import Listed, Listing
from cmdbkit.tables.plan import Column, Index, Key, Plan, Table

STATUS = Table(
    "cm",
    "status",
    "type",
    "A status",
    (
        Column("id", "int IDENTITY(1,1)", False, "The row's key"),
        Column("name", "nvarchar(255)", False, "The record's name"),
    ),
    ("pk_status", ("id",)),
    (Index("ux_status__name", ("name",), True),),
)
PART = Table(
    "cm",
    "part",
    "type",
    "A part",
    (
        Column("id", "int IDENTITY(1,1)", False, "The row's key"),
        Column("name", "nvarchar(255)", False, "The record's name"),
        Column("status_id", "int", True, "Its status"),
        Column("serial", "nvarchar(255)", True, "Its serial"),
        Column("created_at", "datetime2", False, "When written", "SYSUTCDATETIME()"),
    ),
    ("pk_part", ("id",)),
    (
        Index("ux_part__name", ("name",), True),
        Index("ux_part__serial", ("serial",), True, "[serial] IS NOT NULL"),
        Index("ix_part__status", ("status_id",), False),
    ),
    (Key("fk_part__status", "status_id", "status"),),
)
PLANNED = Plan([STATUS, PART])


def full() -> Listing:
    return Listing(
        schemas={"cm"},
        tables={
            "status": Listed(
                columns={"id": ("int", False), "name": ("nvarchar(255)", False)},
                indexes={"ux_status__name"},
                keys=set(),
                checks=set(),
                description="A status",
                column_descriptions={"id": "The row's key", "name": "The record's name"},
            ),
            "part": Listed(
                columns={
                    "id": ("int", False),
                    "name": ("nvarchar(255)", False),
                    "status_id": ("int", True),
                    "serial": ("nvarchar(255)", True),
                    "created_at": ("datetime2", False),
                },
                indexes={"ux_part__name", "ux_part__serial", "ix_part__status"},
                keys={"fk_part__status"},
                checks=set(),
                description="A part",
                column_descriptions={
                    "id": "The row's key",
                    "name": "The record's name",
                    "status_id": "Its status",
                    "serial": "Its serial",
                    "created_at": "When written",
                },
            ),
        },
    )


def test_an_empty_database_lacks_the_schema_tables_indexes_keys_and_descriptions_in_order() -> None:
    statements = compare.lacking(PLANNED, Listing())
    text = "\n".join(statements)
    order = [
        "CREATE SCHEMA [cm]",
        "CREATE TABLE [cm].[status]",
        "CREATE TABLE [cm].[part]",
        "CREATE UNIQUE INDEX [ux_part__serial]",
        "ADD CONSTRAINT [fk_part__status]",
        "sp_addextendedproperty",
    ]
    places = [text.index(part) for part in order]
    assert places == sorted(places)
    assert "CONSTRAINT [pk_part] PRIMARY KEY ([id])" in text
    assert (
        "[created_at] datetime2 NOT NULL CONSTRAINT [df_part__created_at] DEFAULT "
        "SYSUTCDATETIME()" in text
    )
    assert "WHERE [serial] IS NOT NULL" in text
    assert "REFERENCES [cm].[status] ([id])" in text


def test_a_database_with_part_of_the_tables_lacks_only_the_rest() -> None:
    held = full()
    del held.tables["part"].columns["serial"]
    held.tables["part"].indexes.discard("ux_part__serial")
    statements = compare.lacking(PLANNED, held)
    text = "\n".join(statements)
    assert "CREATE TABLE" not in text and "CREATE SCHEMA" not in text
    assert "ALTER TABLE [cm].[part] ADD [serial] nvarchar(255) NULL;" in text
    assert "[ux_part__serial]" in text
    assert "DROP" not in text and "ALTER COLUMN" not in text


def test_a_database_with_everything_lacks_nothing() -> None:
    assert compare.lacking(PLANNED, full()) == []
    assert compare.differences(PLANNED, full()) == []


def test_a_column_typed_otherwise_is_a_difference_and_is_not_altered() -> None:
    held = full()
    held.tables["status"].columns["name"] = ("nvarchar(100)", False)
    assert compare.differences(PLANNED, held) == [
        "cm.status.name is nvarchar(100) NOT NULL, and the plan states nvarchar(255) NOT NULL"
    ]
    assert "ALTER COLUMN" not in "\n".join(compare.lacking(PLANNED, held))


def test_a_table_the_plan_does_not_state_is_named_as_unknown_to_the_model() -> None:
    held = full()
    held.tables["old_thing"] = Listed()
    assert compare.differences(PLANNED, held) == ["cm.old_thing is not a table the model states"]


def test_a_description_that_differs_from_the_model_is_rewritten() -> None:
    held = full()
    held.tables["part"].column_descriptions["serial"] = "Old words"
    [statement] = compare.lacking(PLANNED, held)
    assert "sp_updateextendedproperty" in statement and "Its serial" in statement


def test_a_description_with_a_quotation_mark_is_written_with_it_doubled() -> None:
    statement = sql.describe("cm", "part", "serial", "The part's serial", exists=False)
    assert "N'The part''s serial'" in statement


def test_the_script_ends_each_batch_with_go_and_an_empty_one_says_ready() -> None:
    written = sql.script(["SELECT 1;", "SELECT 2;"])
    assert written.count("\nGO\n") == 3 and written.endswith("SELECT 2;\nGO\n")
    assert "ready" in sql.script([])
