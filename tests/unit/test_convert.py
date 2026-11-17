import json
import shutil
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.intake import convert
from cmkit.record import store

EXPORT = Path(__file__).parent.parent / "fixtures" / "export"
WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[intake]\nexport_type = "Change Request (CR)"\nnumber_field = "Change Number"\n'
    'reference_field = "Requirement Reference"\n'
    '[intake.fields]\n"Change Number" = "Custom.Number"\n"Change Type" = "Custom.Kind"\n'
    '"Review Priority" = "Custom.Priority"\n'
)


def workspace(folder: Path) -> settings_module.Settings:
    (folder / "settings.toml").write_text(WORKSPACE)
    store.create(folder)
    return settings_module.load(folder)


def rows(folder: Path) -> list[tuple[str, str, str, int | None]]:
    with store.connect(folder) as db:
        return db.execute(
            "select number, title, reference, feature_id from change_request order by number"
        ).fetchall()


def test_rows_upserted_by_number_with_title_and_reference_updated_and_feature_kept(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    convert.run(s, EXPORT, tmp_path, dry_run=False)
    with store.connect(tmp_path) as db:
        db.execute("update change_request set feature_id = 500 where number = 'TST-0001'")
        db.commit()
    changed = tmp_path / "export2"
    shutil.copytree(EXPORT, changed)
    (changed / "TST-0001.md").write_text(
        (changed / "TST-0001.md").read_text().replace("Add a column", "Add two columns")
    )
    rep = convert.run(s, changed, tmp_path, dry_run=False)
    assert rows(tmp_path) == [
        ("TST-0001", "Add two columns for the planning window", "SRS-0101", 500),
        ("TST-0002", "Keep the task list sorted after a refresh", "", None),
    ]
    assert rep.converted == ["TST-0001"]
    assert rep.unchanged == ["TST-0002"]


def test_the_reports_lists(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    dup = tmp_path / "export-dup"
    shutil.copytree(EXPORT, dup)
    (dup / "TST-0001b.md").write_text((dup / "TST-0001.md").read_text())
    (dup / "NONUM.md").write_text(
        "# [#K-3] No number\n\n| Field | Value |\n|---|---|\n| Type | Change Request (CR) |\n"
    )
    rep = convert.run(s, dup, tmp_path, dry_run=False)
    assert rep.converted == ["TST-0001", "TST-0002"]
    assert rep.unchanged == []
    assert rep.skipped == [
        ("NONUM.md", "no Change Number"),
        ("TST-0001b.md", "duplicate of TST-0001"),
    ]
    assert rep.unresolved == ["TST-0002"]
    assert rep.flagged()


def test_dry_run_writes_no_row(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    rep = convert.run(s, EXPORT, tmp_path, dry_run=True)
    assert rep.dry_run and rep.converted == ["TST-0001", "TST-0002"]
    assert rows(tmp_path) == []


def test_a_conversion_records_the_change_requests_and_writes_no_file(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    first = convert.run(s, EXPORT, tmp_path, dry_run=False)
    second = convert.run(s, EXPORT, tmp_path, dry_run=False)
    assert first.converted == ["TST-0001", "TST-0002"]
    assert second.unchanged == ["TST-0001", "TST-0002"]
    assert [r[0] for r in rows(tmp_path)] == ["TST-0001", "TST-0002"]
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "record.db",
        "settings.toml",
        "workspace.toml",
    ]


def test_the_report_has_a_line_for_each_list_and_none_for_files(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    rep = convert.run(s, EXPORT, tmp_path, dry_run=False)
    assert convert.text(rep).splitlines() == [
        "Convert change requests",
        "Converted: TST-0001, TST-0002",
        "Unchanged: none",
        "Skipped: none",
        "Other types: PR-9.md (Problem Report)",
        "Unresolved references: TST-0002",
    ]
    assert sorted(json.loads(convert.as_json(rep))) == [
        "converted",
        "dry_run",
        "other",
        "skipped",
        "unchanged",
        "unresolved",
    ]


def test_a_store_whose_change_request_table_has_more_columns_takes_the_rows(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute("alter table change_request add column file text")
        db.commit()
    rep = convert.run(s, EXPORT, tmp_path, dry_run=False)
    assert rep.converted == ["TST-0001", "TST-0002"]
    assert [r[0] for r in rows(tmp_path)] == ["TST-0001", "TST-0002"]


CATEGORIES = (
    'category_field = "Change Type"\n[intake.categories]\n"er" = "ER"\n"dr preventative" = "DR"\n'
)


def categorized(folder: Path, lines: str = CATEGORIES) -> settings_module.Settings:
    """A workspace whose intake section names the CR Type field and maps its values."""
    text = WORKSPACE.replace(
        'reference_field = "Requirement Reference"\n',
        'reference_field = "Requirement Reference"\n' + lines.split("[intake.categories]")[0],
    )
    if "[intake.categories]" in lines:
        text += "[intake.categories]" + lines.split("[intake.categories]")[1]
    (folder / "settings.toml").write_text(text)
    store.create(folder)
    return settings_module.load(folder)


def categories(folder: Path) -> list[tuple[str, str | None]]:
    with store.connect(folder) as db:
        return db.execute("SELECT number, category FROM change_request ORDER BY number").fetchall()


def test_a_mapped_cr_type_gives_its_category_matched_ignoring_capitals(tmp_path: Path) -> None:
    s = categorized(tmp_path)
    rep = convert.run(s, EXPORT, tmp_path, dry_run=False)
    assert categories(tmp_path) == [("TST-0001", "ER"), ("TST-0002", "DR")]
    assert rep.skipped == []


def test_an_unmapped_or_empty_cr_type_is_skipped_named_and_not_written(tmp_path: Path) -> None:
    s = categorized(tmp_path, CATEGORIES.replace('"dr preventative" = "DR"\n', ""))
    folder = tmp_path / "export"
    shutil.copytree(EXPORT, folder)
    text = (folder / "TST-0001.md").read_text().replace("| Change Type | ER |", "| Change Type | |")
    (folder / "TST-0001.md").write_text(text)
    rep = convert.run(s, folder, tmp_path, dry_run=False)
    assert rep.skipped == [
        ("TST-0001.md", 'Change Type "" is in no line of intake.categories'),
        ("TST-0002.md", 'Change Type "DR Preventative" is in no line of intake.categories'),
    ]
    assert categories(tmp_path) == [] and rep.flagged()


def test_without_the_section_no_category_is_recorded_and_none_skipped(tmp_path: Path) -> None:
    s = categorized(tmp_path, 'category_field = "Change Type"\n')
    rep = convert.run(s, EXPORT, tmp_path, dry_run=False)
    assert categories(tmp_path) == [("TST-0001", ""), ("TST-0002", "")]
    assert rep.skipped == []


def test_a_later_export_with_another_cr_type_writes_the_new_category(tmp_path: Path) -> None:
    s = categorized(tmp_path)
    convert.run(s, EXPORT, tmp_path, dry_run=False)
    folder = tmp_path / "export"
    shutil.copytree(EXPORT, folder)
    text = (
        (folder / "TST-0002.md")
        .read_text()
        .replace("| Change Type | DR Preventative |", "| Change Type | ER |")
    )
    (folder / "TST-0002.md").write_text(text)
    rep = convert.run(s, folder, tmp_path, dry_run=False)
    assert categories(tmp_path) == [("TST-0001", "ER"), ("TST-0002", "ER")]
    assert rep.converted == ["TST-0002"]


def test_the_section_without_the_category_field_line_is_refused_naming_it(tmp_path: Path) -> None:
    import pytest

    s = categorized(tmp_path, '[intake.categories]\n"er" = "ER"\n')
    with pytest.raises(settings_module.SettingMissing, match="names no intake.category_field"):
        convert.run(s, EXPORT, tmp_path, dry_run=False)


def test_the_convert_command_names_a_skipped_cr_type_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    categorized(tmp_path, CATEGORIES.replace('"dr preventative" = "DR"\n', ""))
    code = cli.main(["--workspace", str(tmp_path), "intake", "convert", str(EXPORT)])
    out = capsys.readouterr().out
    assert code == 1
    assert 'TST-0002.md (Change Type "DR Preventative" is in no line of intake.categories)' in out
