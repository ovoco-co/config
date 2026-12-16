"""The table of settings lines: each line declared once, and the parser's sections from it."""

from cmkit.settings import lines
from cmkit.settings.model import KNOWN


def test_each_line_is_declared_once() -> None:
    names = [line.name for line in lines.LINES]
    assert len(names) == len(set(names))


def test_every_line_has_a_file_a_type_and_a_meaning() -> None:
    for line in lines.LINES:
        assert line.files and set(line.files) <= {lines.APP, lines.REPOSITORY, lines.LOCAL}
        assert line.type and line.doc and not line.doc.endswith(".")


def test_the_parser_reads_the_table_s_sections() -> None:
    assert KNOWN == lines.known()
    assert KNOWN["designs"] is None
    assert "clone" in (KNOWN["code"] or ()) and "runs" not in (KNOWN["atc"] or ())


def test_a_project_may_set_a_rule_and_not_the_server() -> None:
    by_name = {line.name: line for line in lines.LINES}
    assert by_name["work_tracking.approved_state"].project
    assert not by_name["work_tracking.collection"].project
    assert not by_name["warehouse.server"].project
