"""The table of settings lines: each line declared once, and the parser's sections from it."""

from pathlib import Path

import pytest

from cmkit.settings import lines, parse_app
from cmkit.settings.model import KNOWN, BadSettingsFile


def test_each_line_is_declared_once() -> None:
    names = [line.name for line in lines.LINES]
    assert len(names) == len(set(names))


def test_every_line_has_a_file_a_type_and_a_meaning() -> None:
    for line in lines.LINES:
        assert line.files and set(line.files) <= {
            lines.APP,
            lines.REPOSITORY,
            lines.LOCAL,
            lines.JOINED,
        }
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


def test_a_file_s_faults_are_named_together(tmp_path: Path) -> None:
    body = (
        'format = 2\n[workspace]\nname = "app"\nnetwork = "local"\ncolour = "blue"\n'
        '[code]\nreport_period_days = "ninety"\n[nonsense]\nx = 1\n'
        '[settings]\nrepository = "app"\n'
        '[repositories.app]\nproject = "P"\nintegration_branch = "develop"\n'
    )
    with pytest.raises(BadSettingsFile) as raised:
        parse_app(body, tmp_path / "settings.toml")
    said = str(raised.value)
    assert "no line workspace.colour" in said
    assert "code.report_period_days has to be a whole number" in said
    assert "no section nonsense" in said


def test_a_repository_table_s_lines_are_checked() -> None:
    found = lines.faults(
        {"code": {"repositories": {"app": {"integration_branch": 7, "colour": "x"}}}}, lines.APP
    )
    assert found == [
        "Settings file code.repositories.app.integration_branch has to be text in quotation marks",
        "Settings file has no line code.repositories.app.colour",
    ]


def test_a_joined_line_is_read_and_in_no_file_s_schema() -> None:
    by_name = {line.name: line for line in lines.LINES}
    assert by_name["code.repositories"].files == (lines.JOINED,)
    assert "repositories" in (KNOWN["code"] or ())
    assert not by_name["work_tracking.project"].project


def test_a_line_s_home_comes_from_the_table() -> None:
    assert lines.home_of("branching.release_branches", lines.APP) == lines.REPOSITORY
    assert lines.home_of("warehouse.certificate", lines.APP) == lines.LOCAL
    assert lines.home_of("code.clone", lines.APP) == f"the clones section of {lines.LOCAL}"
    assert lines.home_of("workspace.name", lines.REPOSITORY) == lines.APP
    assert lines.home_of("svd.title", lines.REPOSITORY) is None
    assert lines.home_of("kit.wheels", lines.LOCAL) is None
