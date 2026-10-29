from datetime import datetime
from typing import Any

from cmkit.warehouse import history, load, plan
from tests.unit.warehouse_driver import Connection


class Recording(Connection):
    """Stands in for the driver's connection, answering every read with the rows it was given."""

    def __init__(self, answer: list[list[Any]] | None = None) -> None:
        super().__init__()
        self.given = answer or []

    def answer(self, text: str, values: tuple[Any, ...]) -> list[list[Any]]:
        return self.given


def test_the_unknown_row_is_added_with_key_minus_one_only_where_it_is_absent() -> None:
    connection = Recording()
    load.add_unknown(connection, "wh", "dim_site")
    assert connection.ran == [
        (
            "IF NOT EXISTS (SELECT 1 FROM [wh].[dim_site] WHERE [dim_site_key] = -1)\nBEGIN\n"
            "SET IDENTITY_INSERT [wh].[dim_site] ON;\n"
            "INSERT INTO [wh].[dim_site] ([dim_site_key], [natural_key], [name], [effective_from], "
            "[is_current], [row_status]) VALUES (-1, N'', N'Unknown', '0001-01-01', 0, N'unknown');"
            "\nSET IDENTITY_INSERT [wh].[dim_site] OFF;\nEND",
            (),
        )
    ]


AT = datetime(2026, 10, 19, 21, 0)
SITE = plan.Dimension("dim_site", "deployment_site", (plan.Attribute("code", "text", "code"),))


def test_closing_a_row_ends_it_at_the_loads_time_and_keeps_its_status() -> None:
    connection = Recording()
    load.change_dimension(connection, "wh", SITE, history.Changes(closed=[4]), AT)
    assert connection.ran == [
        (
            "UPDATE [wh].[dim_site] SET [effective_to] = %s, [is_current] = 0 "
            "WHERE [dim_site_key] = %s",
            (AT, 4),
        )
    ]


def test_retiring_a_row_ends_it_and_marks_it_retired() -> None:
    connection = Recording()
    load.change_dimension(connection, "wh", SITE, history.Changes(retired=[5]), AT)
    assert connection.ran == [
        (
            "UPDATE [wh].[dim_site] SET [effective_to] = %s, [is_current] = 0, "
            "[row_status] = N'retired' WHERE [dim_site_key] = %s",
            (AT, 5),
        )
    ]


def test_opening_a_row_inserts_its_columns_as_current_from_the_loads_time() -> None:
    connection = Recording()
    row = {"natural_key": "site b", "name": "Site B", "code": "SB"}
    load.change_dimension(connection, "wh", SITE, history.Changes(opened=[row]), AT)
    assert connection.ran == [
        (
            "INSERT INTO [wh].[dim_site] ([natural_key], [name], [code], [effective_from], "
            "[is_current], [row_status]) VALUES (%s, %s, %s, %s, 1, N'current')",
            ("site b", "Site B", "SB", AT),
        )
    ]


def test_every_close_retire_and_open_of_one_load_carries_its_one_time() -> None:
    connection = Recording()
    row = {"natural_key": "site b", "name": "Site B", "code": "SB"}
    changes = history.Changes(opened=[row], closed=[4], retired=[5])
    load.change_dimension(connection, "wh", SITE, changes, AT)
    assert [values.count(AT) for _, values in connection.ran] == [1, 1, 1]


def test_the_current_rows_are_keyed_by_name() -> None:
    connection = Recording([[4, "site a", "Site A", "SA"]])
    assert load.current_rows(connection, "wh", SITE) == {
        "site a": {"dim_site_key": 4, "natural_key": "site a", "name": "Site A", "code": "SA"}
    }
    assert connection.ran[0][0] == (
        "SELECT [dim_site_key], [natural_key], [name], [code] FROM [wh].[dim_site] "
        "WHERE [is_current] = 1"
    )


def test_the_versions_a_fact_joins_leave_out_the_unknown_row() -> None:
    start = datetime(2026, 3, 1)
    connection = Recording([[4, "site a", start, None]])
    assert load.versions(connection, "wh", "dim_site") == [
        history.Version(4, "site a", start, None)
    ]
    assert connection.ran[0][0] == (
        "SELECT [dim_site_key], [natural_key], [effective_from], [effective_to] "
        "FROM [wh].[dim_site] WHERE [row_status] <> N'unknown'"
    )


def test_a_run_updates_its_loaders_row_of_its_network_or_none_and_inserts_one_where_none() -> None:
    connection = Recording()
    load.record_run(connection, "wh", "dimensions", AT, None, "dim_site opened 2", "south", "Demo")
    assert connection.ran == [
        (
            "UPDATE [wh].[load_control] SET [network] = %s, [workspace] = %s, [last_run] = %s,"
            " [watermark] = %s, [message] = %s WHERE [loader] = %s AND ([network] = %s OR"
            " [network] IS NULL) AND ([workspace] = %s OR [workspace] IS NULL)",
            ("south", "Demo", AT, None, "dim_site opened 2", "dimensions", "south", "Demo"),
        ),
        (
            "IF NOT EXISTS (SELECT 1 FROM [wh].[load_control] "
            "WHERE [loader] = %s AND [network] = %s AND [workspace] = %s) "
            "INSERT INTO [wh].[load_control] "
            "([loader], [network], [workspace], [last_run], [watermark], [message]) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (
                "dimensions",
                "south",
                "Demo",
                "dimensions",
                "south",
                "Demo",
                AT,
                None,
                "dim_site opened 2",
            ),
        ),
    ]


def test_a_fact_row_the_table_lacks_is_inserted_and_one_that_differs_updated() -> None:
    from cmkit.warehouse import facts

    connection = Recording()
    new = {"install_number": 2, "dim_site_key": 1}
    moved = {"install_number": 1, "dim_site_key": 3, "network": "south"}
    found = facts.Changes([new], [moved], 0)
    load.change_facts(connection, "wh", "fact_install", found, ("install_number",), "south", "Demo")
    assert connection.ran == [
        (
            "INSERT INTO [wh].[fact_install] ([install_number], [dim_site_key]) VALUES (%s, %s)",
            (2, 1),
        ),
        (
            "UPDATE [wh].[fact_install] SET [dim_site_key] = %s, [network] = %s "
            "WHERE [install_number] = %s AND ([network] = %s OR [network] IS NULL)"
            " AND ([workspace] = %s OR [workspace] IS NULL)",
            (3, "south", 1, "south", "Demo"),
        ),
    ]


def test_the_held_fact_rows_are_those_of_the_exports_network_or_none_keyed_by_identity() -> None:
    connection = Recording([[1, 3, None]])
    columns = ["install_number", "dim_site_key", "network"]
    assert load.held_facts(
        connection, "wh", "fact_install", columns, ("install_number",), "south", "Demo"
    ) == {(1,): {"install_number": 1, "dim_site_key": 3, "network": None}}
    assert connection.ran == [
        (
            "SELECT [install_number], [dim_site_key], [network] FROM [wh].[fact_install] "
            "WHERE ([network] = %s OR [network] IS NULL)"
            " AND ([workspace] = %s OR [workspace] IS NULL)",
            ("south", "Demo"),
        )
    ]


def test_every_statement_either_load_runs_to_change_a_row_names_only_the_warehouse() -> None:
    from cmkit.warehouse import facts

    connection = Recording()
    row = {"natural_key": "site b", "name": "Site B", "code": "SB"}
    load.add_unknown(connection, "facts_wh", "dim_site")
    changes = history.Changes(opened=[row], closed=[4], retired=[5])
    load.change_dimension(connection, "facts_wh", SITE, changes, AT)
    fact = {"install_number": 2, "dim_site_key": 1}
    load.change_facts(
        connection,
        "facts_wh",
        "fact_install",
        facts.Changes([fact], [fact], 0),
        ("install_number",),
    )
    load.record_run(connection, "facts_wh", "facts", AT, None, "")
    # one unknown row, a close, a retire, an open, a fact added, one changed, and the run twice
    assert len(connection.ran) == 8
    for text, _ in connection.ran:
        assert "[facts_wh]." in text, text
        assert "[cm]." not in text, text


def test_the_versions_a_fact_joins_carry_when_each_row_stopped_being_in_effect() -> None:
    start, end = datetime(2026, 3, 1), datetime(2026, 3, 10)
    connection = Recording([[4, "site a", start, end]])
    assert load.versions(connection, "wh", "dim_site") == [history.Version(4, "site a", start, end)]


def test_a_changed_fact_rows_update_sets_each_column_but_its_identity_separated_by_commas() -> None:
    from cmkit.warehouse import facts

    connection = Recording()
    moved = {"install_number": 1, "dim_site_key": 3, "media": "Disc"}
    load.change_facts(
        connection,
        "wh",
        "fact_install",
        facts.Changes([], [moved], 0),
        ("install_number",),
        "north",
        "Demo",
    )
    assert connection.ran == [
        (
            "UPDATE [wh].[fact_install] SET [dim_site_key] = %s, [media] = %s "
            "WHERE [install_number] = %s AND ([network] = %s OR [network] IS NULL)"
            " AND ([workspace] = %s OR [workspace] IS NULL)",
            (3, "Disc", 1, "north", "Demo"),
        )
    ]


def test_a_fact_row_whose_identity_is_two_columns_is_updated_where_both_match() -> None:
    from cmkit.warehouse import facts

    connection = Recording()
    moved = {"work_item_number": 7, "revision": 2, "to_state": "Done"}
    identity = ("work_item_number", "revision")
    table = "fact_work_item_transition"
    load.change_facts(
        connection, "wh", table, facts.Changes([], [moved], 0), identity, "south", "Demo"
    )
    assert connection.ran == [
        (
            "UPDATE [wh].[fact_work_item_transition] SET [to_state] = %s "
            "WHERE [work_item_number] = %s AND [revision] = %s "
            "AND ([network] = %s OR [network] IS NULL)"
            " AND ([workspace] = %s OR [workspace] IS NULL)",
            ("Done", 7, 2, "south", "Demo"),
        )
    ]
