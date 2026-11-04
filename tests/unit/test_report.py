import json
from pathlib import Path

from cmkit.record import report


def sample() -> report.Report:
    return report.Report(
        loader="work-items",
        started="2026-10-10T20:00:00Z",
        finished="2026-10-10T20:00:03Z",
        dry_run=False,
        read={"Feature": 5, "Bug": 2},
        new={"work_item": 20, "work_item_state": 11},
        parents_absent=[220],
        absent_from_server=[],
    )


def test_text_lists_read_by_type_new_by_table_and_the_two_lists() -> None:
    lines = report.text(sample()).splitlines()
    assert lines[0] == "Load work-items, 2026-10-10T20:00:00Z to 2026-10-10T20:00:03Z"
    assert "Read: Feature 5, Bug 2" in lines
    assert "New: work_item 20, work_item_state 11" in lines
    assert "Parents absent from the store: 220" in lines
    assert "Absent from the server: none" in lines
    dry = sample()
    dry.dry_run = True
    assert "Dry run: nothing written" in report.text(dry)


def test_flagged_when_either_list_has_an_entry() -> None:
    assert sample().flagged()
    clean = sample()
    clean.parents_absent = []
    assert not clean.flagged()


def test_keep_puts_the_json_under_output_reports_named_for_loader_and_time(tmp_path: Path) -> None:
    from cmkit import output

    one = sample()
    assert output.keep(tmp_path / "output", one.loader, one.started, report.as_json(one)) == ""
    path = tmp_path / "output" / "reports" / "work-items-20261010-200000.json"
    assert json.loads(path.read_text())["new"] == {"work_item": 20, "work_item_state": 11}
