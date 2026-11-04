import json

from cmkit import table


def test_rows_print_as_aligned_columns_with_a_header() -> None:
    text = table.render(
        [{"Record type": "work_item", "Rows": 3}, {"Record type": "load_run", "Rows": 10}]
    )
    lines = text.splitlines()
    assert lines[0] == "Record type  Rows"
    assert lines[1] == "work_item    3"
    assert lines[2] == "load_run     10"


def test_with_json_rows_print_as_json() -> None:
    rows = [{"Record type": "work_item", "Rows": 3}]
    assert json.loads(table.render(rows, as_json=True)) == rows


def test_empty_rows_print_a_line_saying_so() -> None:
    assert table.render([]) == "(no rows)"


def test_a_column_over_its_limit_is_cut_with_three_dots_in_the_table_and_whole_in_json() -> None:
    rows = [{"Title": "Show the route summary on the planning screen", "Status": "authorized"}]
    text = table.render(rows, limits={"Title": 20})
    assert text.splitlines()[1] == "Show the route su...  authorized"
    assert json.loads(table.render(rows, as_json=True, limits={"Title": 20})) == rows
