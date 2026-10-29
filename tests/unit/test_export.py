from pathlib import Path

import pytest

from cmkit.intake import export

EXPORT = Path(__file__).parent.parent / "fixtures" / "export"


def test_reads_key_title_and_fields_from_the_title_line_and_the_table() -> None:
    docs = export.read(EXPORT)
    by_file = {d.file: d for d in docs}
    doc = by_file["TST-0001.md"]
    assert doc.key == "CHGTEST-1"
    assert doc.title == "Add a column for the planning window"
    assert doc.fields["Type"] == "Change Request (CR)"
    assert doc.fields["Change Number"] == "TST-0001"
    assert doc.fields["Requirement Reference"] == "SRS-0101"
    assert doc.fields["Status Detail"] == "Approved"
    assert by_file["TST-0002.md"].fields["Requirement Reference"] == ""
    assert [d.file for d in docs] == ["PR-9.md", "TST-0001.md", "TST-0002.md"]


def test_a_document_with_no_table_has_no_fields(tmp_path: Path) -> None:
    (tmp_path / "X-1.md").write_text("# [#K-1] A title with no table\n\nSome prose.\n")
    docs = export.read(tmp_path)
    assert docs[0].fields == {}
    assert docs[0].key == "K-1"


def test_a_missing_or_empty_folder_raises_no_export(tmp_path: Path) -> None:
    with pytest.raises(export.NoExport) as caught:
        export.read(tmp_path / "missing")
    assert str(tmp_path / "missing") in str(caught.value)
    with pytest.raises(export.NoExport):
        export.read(tmp_path)


def test_the_description_section_is_read_up_to_the_next_heading() -> None:
    from cmkit.intake import export as export_module

    text = (
        "# [#K-1] T\n\n| Field | Value |\n|---|---|\n| Type | CR |\n\n"
        "## Description\n\nThe planner shall show the window.\n\nIt shall keep it.\n\n"
        "## Status Summary\n\n| Field | Value |\n"
    )
    found = export_module.parse(text, "K-1.md")
    assert found.description == "The planner shall show the window.\n\nIt shall keep it."
    assert export_module.parse("# [#K-2] T\n", "K-2.md").description == ""
