import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from toml_text import toml_string

import cmdbkit
from cmdbkit import cli, manual
from cmdbkit.workbooks import xlsx

ROOT = Path(__file__).resolve().parents[2]


def workspace(folder: Path, extra: str = "") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "settings.toml").write_text(f"""
[workspace]
name = "local"
network = "unclassified"

[database]
server = "127.0.0.1"
port = 1
name = "CM"
user = "cmdbkit"

[model]
folder = {toml_string(ROOT / "schema" / "uaf")}
{extra}""")
    return folder


def test_a_warehouse_command_is_refused_as_a_command_the_kit_does_not_know(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as stopped:
        cli.main(["--workspace", str(workspace(tmp_path)), "warehouse", "tables", "plan"])
    assert stopped.value.code == 2
    assert "invalid choice: 'warehouse'" in capsys.readouterr().err


def test_plan_prints_each_database_with_its_tables(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["--workspace", str(workspace(tmp_path)), "tables", "plan"]) == 0
    assert "CM: 263 tables and 40 link tables in cm" in capsys.readouterr().out


def test_plan_as_json_states_each_table_s_columns_keys_and_indexes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["--workspace", str(workspace(tmp_path)), "--json", "tables", "plan"]) == 0
    found = json.loads(capsys.readouterr().out)
    table = next(t for t in found["tables"] if t["name"] == "software")
    assert table["database"] == "CM"
    assert "readiness_id" in [c["name"] for c in table["columns"]]
    assert any(k["name"] == "fk_software__readiness" for k in table["keys"])


def test_script_empty_writes_a_script_under_output_scripts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    assert cli.main(["--workspace", str(folder), "tables", "script", "--empty"]) == 0
    text = (folder / "output" / "scripts" / "CM.sql").read_text()
    assert text.count("CREATE TABLE [cm].") == 303
    assert "Wrote" in capsys.readouterr().out


def test_a_settings_file_fault_exits_2_naming_the_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    text = (folder / "settings.toml").read_text().replace('name = "CM"', 'name = ""')
    (folder / "settings.toml").write_text(text)
    assert cli.main(["--workspace", str(folder), "tables", "plan"]) == 2
    assert "database.name" in capsys.readouterr().err


def test_a_command_that_reads_the_database_exits_2_when_no_server_answers(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CMDB_PASSWORD", "nothing")
    assert cli.main(["--workspace", str(workspace(tmp_path)), "tables", "check"]) == 2
    assert "127.0.0.1:1" in capsys.readouterr().err


def broken_data(folder: Path) -> Path:
    data = folder / "data"
    shutil.copytree(ROOT / "schema" / "uaf" / "data", data)
    path = data / "version.json"
    records = json.loads(path.read_text())
    records[0]["of"] = "No Such Component"
    path.write_text(json.dumps(records))
    return folder


def test_records_check_on_schema_uaf_prints_the_count_with_no_finding(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["--workspace", str(workspace(tmp_path)), "records", "check"]) == 0
    count = sum(len(json.loads(p.read_text())) for p in (ROOT / "schema/uaf/data").glob("*.json"))
    assert f"{count} records, no finding" in capsys.readouterr().out


def test_a_finding_prints_its_type_name_and_rule_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = broken_data(workspace(tmp_path, 'data = "data"\n'))
    assert cli.main(["--workspace", str(folder), "records", "check"]) == 1
    out = capsys.readouterr().out
    assert ": no-such-record: of: No Such Component" in out and out.startswith("Version ")


def test_a_load_with_a_finding_refuses_before_reaching_a_database(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CMDB_PASSWORD", "nothing")
    folder = broken_data(workspace(tmp_path, 'data = "data"\n'))
    assert cli.main(["--workspace", str(folder), "records", "load"]) == 2
    err = capsys.readouterr().err
    assert "run cmdb records check" in err and "127.0.0.1" not in err


def test_records_check_from_a_folder_checks_the_records_there(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    broken_data(folder)
    assert (
        cli.main(["--workspace", str(folder), "records", "check", "--from", str(folder / "data")])
        == 1
    )
    assert "no-such-record" in capsys.readouterr().out


def test_an_export_into_the_model_folder_refuses_before_reaching_the_database(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CMDB_PASSWORD", "nothing")
    out = ROOT / "schema" / "uaf" / "set"
    assert (
        cli.main(["--workspace", str(workspace(tmp_path)), "sets", "export", "--out", str(out)])
        == 2
    )
    err = capsys.readouterr().err
    assert "inside the model folder" in err and "127.0.0.1" not in err
    assert not out.exists()


def test_a_cutover_confirm_naming_another_database_refuses_before_reaching_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CMDB_PASSWORD", "nothing")
    assert (
        cli.main(
            [
                "--workspace",
                str(workspace(tmp_path)),
                "cutover",
                "record",
                "--by",
                "Jo",
                "--confirm",
                "CM-Other",
            ]
        )
        == 2
    )
    err = capsys.readouterr().err
    assert "CM-Other" in err and "127.0.0.1" not in err


def test_a_rebuild_of_a_database_not_marked_rebuildable_refuses_before_reaching_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CMDB_PASSWORD", "nothing")
    assert cli.main(["--workspace", str(workspace(tmp_path)), "rebuild", "--confirm", "CM"]) == 2
    err = capsys.readouterr().err
    assert "rebuildable" in err and "127.0.0.1" not in err


def copied(tmp_path: Path) -> Path:
    folder = workspace(tmp_path, 'data = "data"\n')
    shutil.copytree(ROOT / "schema" / "uaf" / "data", folder / "data")
    return folder


def test_workbooks_teams_lists_each_team_with_its_types(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["--workspace", str(workspace(tmp_path)), "workbooks", "teams"]) == 0
    out = capsys.readouterr().out
    assert "Configuration Management: 157 types" in out
    assert "Software Development: 7 types\n  Software\n" in out


def test_every_team_s_workbook_written_and_read_back_changes_no_record(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = copied(tmp_path)
    before = {p.name: p.read_bytes() for p in (folder / "data").glob("*.json")}
    assert cli.main(["--workspace", str(folder), "workbooks", "teams"]) == 0
    teams = [
        line.split(": ")[0]
        for line in capsys.readouterr().out.splitlines()
        if not line.startswith(" ")
    ]
    assert len(teams) == 11
    for number, team in enumerate(teams):
        book = tmp_path / f"team-{number}.xlsx"
        assert (
            cli.main(
                [
                    "--workspace",
                    str(folder),
                    "workbooks",
                    "write",
                    "--team",
                    team,
                    "--out",
                    str(book),
                ]
            )
            == 0
        )
        assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    assert {p.name: p.read_bytes() for p in (folder / "data").glob("*.json")} == before


def returned(folder: Path, tmp_path: Path, change: Any) -> Path:
    book = tmp_path / "returned.xlsx"
    assert (
        cli.main(
            [
                "--workspace",
                str(folder),
                "workbooks",
                "write",
                "--team",
                "Software Development",
                "--out",
                str(book),
            ]
        )
        == 0
    )
    sheets = xlsx.read(book)
    change(sheets)
    xlsx.write(book, sheets)
    return book


def test_a_returned_workbook_takes_the_filled_blank_and_new_row_and_lists_the_change(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = copied(tmp_path)

    def change(sheets: list[xlsx.Sheet]) -> None:
        sheet = next(s for s in sheets if s.name == "Software")
        heads = sheet.rows[0]
        for row in sheet.rows[2:]:
            row.extend([None] * (len(heads) - len(row)))
        filled = heads.index("buildOutputName")
        next(r for r in sheet.rows[2:] if r[filled] is None)[filled] = "Filled by the team"
        sheet.rows[2][heads.index("description")] = "Changed by the team"
        sheet.rows.append(["New Component"] + [None] * (len(heads) - 1))
        sheet.rows[-1][heads.index("componentIdentifier")] = "Kestrel.NEW"

    book = returned(folder, tmp_path, change)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 1
    out = capsys.readouterr().out
    assert "Software: added 1, filled 1 blank" in out
    assert "description: recorded" in out and "returned 'Changed by the team'" in out
    records = json.loads((folder / "data" / "software.json").read_text())
    assert [r for r in records if r["Name"] == "New Component"] == [
        {"Name": "New Component", "componentIdentifier": "Kestrel.NEW"}
    ]
    assert sum(r.get("buildOutputName") == "Filled by the team" for r in records) == 1
    assert not any(r.get("description") == "Changed by the team" for r in records)


def test_a_sheet_that_names_no_type_refuses_and_writes_no_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = copied(tmp_path)
    book = returned(folder, tmp_path, lambda s: s.append(xlsx.Sheet("My Notes", [["x"]])))
    before = {p.name: p.read_bytes() for p in (folder / "data").glob("*.json")}
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 2
    assert "sheet My Notes: no type has this sheet" in capsys.readouterr().err
    assert {p.name: p.read_bytes() for p in (folder / "data").glob("*.json")} == before


def test_a_row_that_breaks_a_rule_refuses_listing_the_finding_and_writes_no_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = copied(tmp_path)

    def change(sheets: list[xlsx.Sheet]) -> None:
        sheet = next(s for s in sheets if s.name == "Software")
        heads = sheet.rows[0]
        sheet.rows.append(["Broken"] + [None] * (len(heads) - 1))
        reference = next(i for i, h in enumerate(heads) if h == "replacedBy")
        sheet.rows[-1][reference] = "No Such Component"

    book = returned(folder, tmp_path, change)
    before = {p.name: p.read_bytes() for p in (folder / "data").glob("*.json")}
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 2
    captured = capsys.readouterr()
    assert "replacedBy: names Software" in captured.out
    assert "No file written" in captured.err
    assert {p.name: p.read_bytes() for p in (folder / "data").glob("*.json")} == before


def test_a_dry_run_of_a_returned_workbook_writes_no_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = copied(tmp_path)

    def change(sheets: list[xlsx.Sheet]) -> None:
        sheet = next(s for s in sheets if s.name == "Software")
        heads = sheet.rows[0]
        sheet.rows.append(["Dry Run Component"] + [None] * (len(heads) - 1))
        sheet.rows[-1][heads.index("componentIdentifier")] = "Kestrel.DRY"

    book = returned(folder, tmp_path, change)
    before = {p.name: p.read_bytes() for p in (folder / "data").glob("*.json")}
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book), "--dry-run"]) == 0
    assert "added 1" in capsys.readouterr().out
    assert {p.name: p.read_bytes() for p in (folder / "data").glob("*.json")} == before


def test_the_exchange_writes_the_files_and_names_what_it_left_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "exchange"
    assert (
        cli.main(["--workspace", str(workspace(tmp_path)), "exchange", "write", "--out", str(out)])
        == 1
    )
    printed = capsys.readouterr().out
    assert "install-expected.csv: " in printed
    assert (out / "services.csv").read_text().startswith("Service,Owner,Host,Version,")
    assert "release-values.csv: " in printed
    first = {p.name: p.read_bytes() for p in out.iterdir()}
    assert (
        cli.main(["--workspace", str(workspace(tmp_path)), "exchange", "write", "--out", str(out)])
        == 1
    )
    assert {p.name: p.read_bytes() for p in out.iterdir()} == first


def test_records_with_a_finding_write_no_exchange_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = broken_data(workspace(tmp_path, 'data = "data"\n'))
    assert (
        cli.main(
            ["--workspace", str(folder), "exchange", "write", "--out", str(tmp_path / "exchange")]
        )
        == 2
    )
    assert not (tmp_path / "exchange").exists()


def test_a_line_of_the_wrong_kind_names_the_kind_in_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    text = (folder / "settings.toml").read_text().replace("port = 1", 'port = "1433"')
    (folder / "settings.toml").write_text(text)
    assert cli.main(["--workspace", str(folder), "tables", "plan"]) == 2
    assert capsys.readouterr().err.strip() == (
        "Settings file database.port: must be a whole number"
    )


def test_a_model_file_that_cannot_be_read_exits_2_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    model = tmp_path / "model"
    model.mkdir()
    folder = workspace(tmp_path / "workspace")
    text = (folder / "settings.toml").read_text()
    text = text.replace(toml_string(ROOT / "schema" / "uaf"), toml_string(model))
    (folder / "settings.toml").write_text(text)
    assert cli.main(["--workspace", str(folder), "tables", "plan"]) == 2
    err = capsys.readouterr().err.strip()
    missing = model / "schema-structure.json"
    assert err == f"Could not finish: No such file or directory: {missing}"


def test_a_reconcile_of_another_database_s_working_set_refuses_before_reaching_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path / "workspace")
    working = tmp_path / "set"
    working.mkdir()
    (working / "manifest.json").write_text(
        json.dumps(
            {
                "workspace": "local",
                "database": "Other",
                "server": "s",
                "collation": "c",
                "taken_at": "2026-10-15T08:00:00",
                "counts": {},
            }
        )
    )
    words = ["--workspace", str(folder), "sets", "reconcile", "--from", str(working)]
    assert cli.main(words) == 2
    assert capsys.readouterr().err.strip() == (
        "The working set was taken from Other, and the settings file names CM"
    )


def test_a_refused_round_trip_prints_its_step_before_the_reason(tmp_path: Path) -> None:
    import subprocess
    import sys

    folder = workspace(tmp_path / "workspace")
    full = tmp_path / "full"
    full.mkdir()
    (full / "x").write_text("")
    words = ["--workspace", str(folder), "sets", "round-trip", "--out", str(full)]
    done = subprocess.run(
        [sys.executable, "-m", "cmdbkit.cli", *words],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    assert done.returncode == 2
    assert done.stdout.splitlines()[:2] == ["Export", "Stopped at Export"]


def started(tmp_path: Path) -> Path:
    folder = tmp_path / "workspace"
    arguments = ["start", str(folder), "--model", str(ROOT / "schema" / "uaf")]
    arguments += ["--name", "local", "--network", "unclassified"]
    assert cli.main([*arguments, "--server", "127.0.0.1", "--database", "CM"]) == 0
    return folder


def test_start_needs_no_settings_file_and_prints_the_lists_it_kept(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    out = capsys.readouterr().out
    assert (folder / "settings.toml").is_file()
    assert "Version Status: " in out and "left empty" in out


def test_a_started_folder_passes_the_check_and_plans_the_tables_the_kit_s_model_plans(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "records", "check"]) == 0
    assert cli.main(["--workspace", str(folder), "tables", "plan"]) == 0
    assert "CM: 263 tables and 40 link tables in cm" in capsys.readouterr().out


def test_start_with_other_values_exits_2_naming_each_line_and_the_same_values_exit_0(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    capsys.readouterr()
    arguments = ["start", str(folder), "--model", str(ROOT / "schema" / "uaf")]
    arguments += ["--name", "T", "--network", "unclassified", "--server", "127.0.0.1"]
    assert cli.main([*arguments, "--database", "d"]) == 2
    err = capsys.readouterr().err
    assert "differs from the values given; the folder is left as it was" in err
    assert 'workspace.name: "local" in the folder, "T" given' in err
    assert (
        cli.main(
            [
                "start",
                str(folder),
                *arguments[2:4],
                "--name",
                "local",
                *arguments[6:],
                "--database",
                "CM",
            ]
        )
        == 0
    )
    assert "is already started; the folder is left as it was" in capsys.readouterr().out


def typed_workbook(tmp_path: Path, folder: Path, *types: str) -> Path:
    book = tmp_path / "records.xlsx"
    arguments = ["--workspace", str(folder), "workbooks", "write", "--types", *types]
    assert cli.main([*arguments, "--out", str(book)]) == 0
    return book


def filled(book: Path, rows: dict[str, list[dict[str, str]]]) -> Path:
    sheets = xlsx.read(book)
    for sheet in sheets:
        for values in rows.get(sheet.name, []):
            sheet.rows.append([values.get(str(head)) for head in sheet.rows[0]])
    xlsx.write(book, sheets)
    return book


def test_a_workbook_of_named_types_starts_with_the_fill_order_and_its_sheets_are_blank(
    tmp_path: Path,
) -> None:
    book = typed_workbook(tmp_path, started(tmp_path), "System", "Actual Organization")
    sheets = xlsx.read(book)
    assert [s.name for s in sheets if not s.hidden] == [
        "Fill Order",
        "Actual Organization",
        "System",
        "Questions",
        "Evidence",
    ]
    assert sheets[0].rows[2][1:3] == ["System", "Actual Organization"]
    assert all(len(s.rows) == 2 for s in sheets[1:3])
    assert "Source" in sheets[2].rows[0] and "Grade" in sheets[2].rows[0]
    assert sheets[3].rows[0][:4] == ["Type", "Name", "Attribute", "Question"]
    assert sheets[4].rows[0] == ["Type", "Name", "Attribute", "Source", "Grade", "By", "Date"]


def test_a_type_the_model_lacks_is_refused_with_the_closest_names(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    arguments = ["--workspace", str(folder), "workbooks", "write", "--types", "Sytem"]
    assert cli.main([*arguments, "--out", str(tmp_path / "b.xlsx")]) == 2
    assert "No type Sytem; the closest are System" in capsys.readouterr().err


def test_a_filled_workbook_with_faults_names_each_by_sheet_row_and_column_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = filled(
        typed_workbook(tmp_path, folder, "Actual Organization", "System"),
        {
            "Actual Organization": [{"Name": "Example Solutions"}],
            "System": [
                {"Name": "Kestrel", "developedBy": "Example Solushuns"},
                {"Name": "kestrel "},
            ],
        },
    )
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 2
    out = capsys.readouterr().out
    assert 'System, row 3, developedBy: names Actual Organization "Example Solushuns"' in out
    assert "System, rows 3 and 4: the same Name, Kestrel" in out
    assert not (folder / "model" / "data" / "system.json").exists()


def test_a_filled_workbook_writes_the_records_and_their_sources_and_a_second_read_changes_none(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = filled(
        typed_workbook(tmp_path, folder, "Actual Organization", "System"),
        {
            "Actual Organization": [{"Name": "Example Solutions", "Source": "Orgs.xlsx, row 2"}],
            "System": [{"Name": "Kestrel", "developedBy": "Example Solutions"}],
        },
    )
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    out = capsys.readouterr().out
    assert "System: 1 row with no Source" in out
    data = folder / "model" / "data"
    assert json.loads((data / "system.json").read_text()) == [
        {"Name": "Kestrel", "developedBy": "Example Solutions"}
    ]
    assert json.loads((data / "provenance" / "actual-organization.json").read_text()) == {
        "Example Solutions": "Orgs.xlsx, row 2"
    }
    before = {p: p.read_bytes() for p in data.rglob("*.json")}
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    assert {p: p.read_bytes() for p in data.rglob("*.json")} == before


def test_start_writes_the_port_and_the_sql_login_when_given(tmp_path: Path) -> None:
    folder = tmp_path / "p"
    arguments = ["start", str(folder), "--model", str(ROOT / "schema" / "uaf")]
    arguments += ["--name", "T", "--network", "n", "--server", "s", "--database", "d"]
    assert cli.main([*arguments, "--port", "14335", "--user", "cmdbkit"]) == 0
    text = (folder / "settings.toml").read_text()
    assert "port = 14335\n" in text and 'user = "cmdbkit"\n' in text


def test_start_agents_writes_the_rules_into_a_started_folder_and_changes_nothing_else(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    (folder / "AGENTS.md").unlink()
    before = sorted(p.relative_to(folder) for p in folder.rglob("*"))
    assert cli.main(["start", str(folder), "--agents"]) == 0
    after = sorted(p.relative_to(folder) for p in folder.rglob("*"))
    assert sorted(set(after) - set(before)) == [Path("AGENTS.md")]


def test_model_describe_writes_the_page_of_the_named_types(tmp_path: Path) -> None:
    folder = started(tmp_path)
    out = tmp_path / "types.md"
    arguments = ["--workspace", str(folder), "model", "describe"]
    assert (
        cli.main(
            [*arguments, "--types", "Fielded Capability", "Actual Location", "--out", str(out)]
        )
        == 0
    )
    page = out.read_text()
    assert (
        "## Fielded Capability" in page
        and "## Actual Location" in page
        and "## Types These Name" in page
    )


def test_model_describe_refuses_a_type_the_schema_lacks(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    arguments = ["--workspace", str(folder), "model", "describe", "--types", "Fielded Capabilty"]
    assert cli.main([*arguments, "--out", str(tmp_path / "t.md")]) == 2
    assert (
        "No type Fielded Capabilty; the closest are Fielded Capability" in capsys.readouterr().err
    )


def test_trial_gaps_lists_the_unstated_attributes_of_a_trial_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    data = folder / "trial" / "data"
    data.mkdir(parents=True)
    (data / "actual-location.json").write_text(json.dumps([{"Name": "North", "description": "x"}]))
    capsys.readouterr()
    arguments = ["--workspace", str(folder), "trial", "gaps", "--from", str(data)]
    assert cli.main([*arguments, "--types", "Actual Location", "Fielded Capability"]) == 0
    out = capsys.readouterr().out
    assert "Actual Location: 1 record" in out and "  not stated: " in out
    assert "Fielded Capability: no trial records" in out


def test_trial_gaps_names_a_file_that_is_no_type_s(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    data = folder / "trial" / "data"
    data.mkdir(parents=True)
    (data / "hardware-package.json").write_text("[]")
    capsys.readouterr()
    arguments = ["--workspace", str(folder), "trial", "gaps", "--from", str(data)]
    assert cli.main([*arguments, "--types", "Fielded Capability"]) == 1
    assert "hardware-package.json: no type has this file" in capsys.readouterr().out


def test_model_check_finds_no_fault_in_a_started_folder_and_names_one_after_a_bad_edit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "model", "check"]) == 0
    assert "no fault" in capsys.readouterr().out
    path = folder / "model" / "schema-attributes.json"
    attributes = json.loads(path.read_text())
    attributes["Fielded Capability"]["hardwarePackage"] = {
        "type": 1,
        "referenceType": "Hardware Package",
    }
    path.write_text(json.dumps(attributes))
    assert cli.main(["--workspace", str(folder), "model", "check"]) == 1
    out = capsys.readouterr().out
    assert (
        "Fielded Capability hardwarePackage: names Hardware Package, which the structure "
        "does not declare" in out
    )
    assert "Fielded Capability hardwarePackage: has no description" in out


def test_a_trial_folder_with_no_manifest_finds_the_lists_in_the_data_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    data = folder / "trial" / "data"
    data.mkdir(parents=True)
    system = {"Name": "NF-01", "readiness": "InService"}
    (data / "fielded-capability.json").write_text(json.dumps([system]))
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "records", "check", "--from", str(data)]) == 0
    assert "no finding" in capsys.readouterr().out


def test_a_working_set_with_a_manifest_is_still_read_alone(tmp_path: Path) -> None:
    folder = started(tmp_path)
    data = folder / "set"
    data.mkdir()
    (data / "manifest.json").write_text("{}")
    (data / "fielded-capability.json").write_text(
        json.dumps([{"Name": "NF-01", "readiness": "InService"}])
    )
    assert cli.main(["--workspace", str(folder), "records", "check", "--from", str(data)]) == 1


def test_a_workbook_read_into_a_new_trial_folder_makes_it_and_finds_the_lists(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    book = filled(
        typed_workbook(tmp_path, folder, "Fielded Capability"),
        {
            "Fielded Capability": [
                {"Name": "NF-01", "readiness": "InService", "Source": "systems.csv, row 2"}
            ]
        },
    )
    into = folder / "trial" / "data"
    assert (
        cli.main(["--workspace", str(folder), "workbooks", "read", str(book), "--into", str(into)])
        == 0
    )
    assert json.loads((into / "fielded-capability.json").read_text())[0]["readiness"] == "InService"


def test_model_describe_of_one_type_says_one_type(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    capsys.readouterr()
    arguments = ["--workspace", str(folder), "model", "describe", "--types", "Fielded Capability"]
    assert cli.main([*arguments, "--out", str(tmp_path / "t.md")]) == 0
    assert capsys.readouterr().out.rstrip().endswith(": 1 type")


def test_a_workbook_read_into_a_trial_writes_with_its_faults_listed_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = filled(
        typed_workbook(tmp_path, folder, "Fielded Capability"),
        {"Fielded Capability": [{"Name": "NF-01", "location": "Eastport"}]},
    )
    into = folder / "trial" / "data"
    capsys.readouterr()
    assert (
        cli.main(["--workspace", str(folder), "workbooks", "read", str(book), "--into", str(into)])
        == 1
    )
    assert (
        'Fielded Capability, row 3, location: names Actual Location "Eastport"'
        in capsys.readouterr().out
    )
    assert json.loads((into / "fielded-capability.json").read_text()) == [
        {"Name": "NF-01", "location": "Eastport"}
    ]


def test_a_workbook_read_into_a_working_set_is_refused_on_a_fault_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = filled(
        typed_workbook(tmp_path, folder, "Fielded Capability"),
        {"Fielded Capability": [{"Name": "NF-01", "location": "Eastport"}]},
    )
    into = folder / "set"
    into.mkdir()
    (into / "manifest.json").write_text("{}")
    capsys.readouterr()
    assert (
        cli.main(["--workspace", str(folder), "workbooks", "read", str(book), "--into", str(into)])
        == 2
    )
    assert (
        'Fielded Capability, row 3, location: names Actual Location "Eastport"'
        in capsys.readouterr().out
    )
    assert sorted(p.name for p in into.iterdir()) == ["manifest.json"]


def test_one_sheet_and_one_mark_are_said_in_the_singular(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = typed_workbook(tmp_path, folder, "Actual Organization")
    assert "1 sheet of types," in capsys.readouterr().out
    filled(
        book,
        {"Actual Organization": [{"Name": "Example Solutions", "Note to CM": "Check the name"}]},
    )
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book), "--dry-run"]) == 1
    captured = capsys.readouterr()
    assert "; 1 mark for the CM Lead" in captured.out and "1 mark to decide" in captured.err


def test_a_workbook_written_from_a_trial_folder_has_its_records_and_the_lists(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    data = folder / "trial" / "data"
    data.mkdir(parents=True)
    (data / "fielded-capability.json").write_text(
        json.dumps([{"Name": "NF-01", "readiness": "InService"}])
    )
    book = tmp_path / "again.xlsx"
    arguments = ["--workspace", str(folder), "workbooks", "write", "--types", "Fielded Capability"]
    assert cli.main([*arguments, "--out", str(book), "--from", str(data)]) == 0
    sheets = {s.name: s for s in xlsx.read(book)}
    assert sheets["Fielded Capability"].rows[2][0] == "NF-01"
    assert any("InService" in row for row in sheets["_Lookups"].rows)


def test_a_workbook_fills_each_row_s_source_from_the_folder_it_was_written_from(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    data = folder / "trial" / "data"
    (data / "provenance").mkdir(parents=True)
    (data / "fielded-capability.json").write_text(json.dumps([{"Name": "NF-01"}]))
    (data / "provenance" / "fielded-capability.json").write_text(
        json.dumps({"NF-01": "systems.csv, row 2"})
    )
    book = tmp_path / "again.xlsx"
    arguments = ["--workspace", str(folder), "workbooks", "write", "--types", "Fielded Capability"]
    assert cli.main([*arguments, "--out", str(book), "--from", str(data)]) == 0
    sheet = next(s for s in xlsx.read(book) if s.name == "Fielded Capability")
    assert sheet.rows[2][sheet.rows[0].index("Source")] == "systems.csv, row 2"


# The PowerShell values a reader working from Linux gives, since a Linux path stays out of them.
POWERSHELL = (
    "\n[manual.powershell]\n"
    'workspace-folder = "C:\\\\cm\\\\projects\\\\cmdb-workspace"\n'
    'kit-folder = "C:\\\\cm\\\\kits\\\\cmdb-kit"\n'
    'docs-folder = "C:\\\\cm\\\\kits\\\\cmdb-kit\\\\docs"\n'
)


def manual_docs(tmp_path: Path) -> Path:
    docs = tmp_path / "docs"
    (docs / "Tasks").mkdir(parents=True)
    (docs / "Manual.md").write_text("# Manual\n\nHome.\n")
    (docs / "Tasks" / "Page.md").write_text(
        "# Page\n\n```powershell\ncmdb records load --workspace <workspace-folder>\n"
        "cd <kit-folder>; cmdb manual <docs-folder>\n```\n\n"
        "```bash\ncd <kit-folder> && cmdb manual <docs-folder>\n```\n"
    )
    (docs / "Tasks" / "picture.png").write_bytes(b"\x89PNG")
    return docs


def test_manual_writes_the_filled_copy_into_the_output_folder_and_reports_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    with (folder / "settings.toml").open("a") as file:
        file.write(POWERSHELL)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "manual", str(manual_docs(tmp_path))]) == 0
    out = folder / "output" / "manual"
    assert (out / "Manual.md").read_text() == "# Manual\n\nHome.\n"
    page = (out / "Tasks" / "Page.md").read_text()
    assert "cmdb records load --workspace C:\\cm\\projects\\cmdb-workspace" in page
    assert f"cmdb manual {manual.posix(str(ROOT / 'docs'))}" in page
    assert (out / "Tasks" / "picture.png").read_bytes() == b"\x89PNG"
    assert capsys.readouterr().out.splitlines() == [
        "Manual filled: 2 pages, 2 blocks with your values",
        "Values unused: none",
        "A settings line would fill: none",
        "Lines with several entries: none",
        "For the PowerShell blocks: none",
        "The reader's: none",
        f"Folder: {out}",
    ]


def test_manual_names_a_line_no_placeholder_has_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    with (folder / "settings.toml").open("a") as file:
        file.write('kit-flder = "C:\\\\kit"\n')
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "manual", str(manual_docs(tmp_path))]) == 1
    assert "Values unused: kit-flder" in capsys.readouterr().out


def test_manual_refuses_a_folder_with_no_manual_the_copy_itself_and_a_page_not_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    docs = manual_docs(tmp_path)
    run = ["--workspace", str(folder), "manual"]
    assert cli.main([*run, str(tmp_path / "nowhere")]) == 2
    assert "has no Manual.md; give the kit's docs folder" in capsys.readouterr().err
    assert cli.main([*run, str(docs)]) == 0
    assert cli.main([*run, str(folder / "output" / "manual")]) == 2
    assert "is the filled copy; give the kit's docs folder" in capsys.readouterr().err
    (docs / "Tasks" / "Bad.md").write_bytes(b"\xff\xfe")
    (docs / "Tasks" / "Page.md").write_text("# Changed\n")
    assert cli.main([*run, str(docs)]) == 2
    assert "Bad.md is not UTF-8 text" in capsys.readouterr().err
    assert "# Page" in (folder / "output" / "manual" / "Tasks" / "Page.md").read_text()


def test_manual_of_the_kit_s_docs_fills_the_server_database_and_folder_and_refills_the_same(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    with (folder / "settings.toml").open("a") as file:
        file.write(POWERSHELL)
    run = ["--workspace", str(folder), "manual"]
    capsys.readouterr()
    assert cli.main([*run, str(ROOT / "docs")]) == 0
    first = capsys.readouterr().out.splitlines()[0]
    out = folder / "output" / "manual"
    known = ("<sql-server>", "<database>", "<workspace-folder>")
    filled = 0
    for name in ("User-Guide/Round-Trip", "User-Guide/Record-Collection"):
        blocks = (out / f"{name}.md").read_text().split("```")[1::2]
        for at, block in enumerate(blocks):
            if block.startswith(("powershell", "bash")) and any(k in block for k in known):
                labeled = blocks[at + 1]
                assert not any(k in labeled for k in known)
                filled += 1
    assert filled
    pages = {p: p.read_bytes() for p in out.rglob("*.md")}
    copy = tmp_path / "copy"
    shutil.copytree(out, copy)
    assert cli.main([*run, str(copy)]) == 0
    assert {p: p.read_bytes() for p in out.rglob("*.md")} == pages
    assert capsys.readouterr().out.splitlines()[0] == first


def with_manual(folder: Path) -> Path:
    (folder / "output" / "manual").mkdir(parents=True, exist_ok=True)
    (folder / "output" / "manual" / "Manual.md").write_text("x")
    return folder


def test_resume_prints_each_step_done_then_the_next_with_its_command_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = with_manual(started(tmp_path))
    (folder / "trial" / "files").mkdir(parents=True)
    (folder / "trial" / "files" / "systems.csv").write_text("site\n")
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "resume"]) == 1
    out = capsys.readouterr().out.splitlines()
    assert out[0] == (
        "Done: cm-kit's manual, Workspaces, CMDB-kit Workspace: "
        "settings.toml, model, and AGENTS.md are there"
    )
    assert out[1] == (
        "Done: cm-kit's manual, Filled Manuals, CMDB-kit Manual: output/manual/Manual.md is there"
    )
    assert out[2] == ("Done: Record Collection, Schema Fit, Site Paperwork: trial/files has 1 file")
    assert out[3] == ("Next: Record Collection, Schema Fit, under Site Types: no trial/types.md")
    assert out[4].startswith("  cmdb model describe --types")
    assert not (folder / "trial" / "types.md").exists()


def test_resume_run_runs_a_step_that_is_one_command_and_returns_its_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = with_manual(started(tmp_path))
    (folder / "trial" / "files").mkdir(parents=True)
    (folder / "trial" / "files" / "systems.csv").write_text("site\n")
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "resume", "--run"]) == 0
    out = capsys.readouterr().out
    assert "Running: cmdb model describe" in out and "Wrote" in out
    assert (folder / "trial" / "types.md").is_file()


def test_resume_run_on_a_step_no_one_command_does_exits_2_naming_the_page(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = with_manual(started(tmp_path))
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "resume", "--run"]) == 2
    err = capsys.readouterr().err
    assert err.strip() == (
        "This step is not one cmdb command; walk Record Collection, Schema Fit, "
        "under Site Paperwork"
    )
    assert not (folder / "trial").exists()


def test_resume_after_start_names_the_manual_fill_next(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "resume"]) == 1
    out = capsys.readouterr().out.splitlines()
    assert out[1].startswith("Next: cm-kit's manual, Filled Manuals, under CMDB-kit Manual")


def test_resume_in_a_folder_with_no_settings_file_names_start(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["--workspace", str(tmp_path), "resume"]) == 1
    out = capsys.readouterr().out
    assert out.startswith(
        "Next: cm-kit's manual, Workspaces, under CMDB-kit Workspace: no settings.toml"
    )


def test_resume_as_json_states_the_steps_done_and_the_next(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = with_manual(started(tmp_path))
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "--json", "resume"]) == 1
    found = json.loads(capsys.readouterr().out)
    assert found["done"][0] == {
        "manual": "cm-kit",
        "page": "Workspaces",
        "task": "",
        "section": "CMDB-kit Workspace",
        "was": "Start The Workspace",
        "shown": "settings.toml, model, and AGENTS.md are there",
        "command": "cmdb start <workspace-folder>",
        "runs": False,
    }
    assert (found["next"]["manual"], found["next"]["page"]) == ("cmdb-kit", "Record Collection")
    assert (found["next"]["task"], found["next"]["section"]) == ("Schema Fit", "Site Paperwork")
    assert found["next"]["runs"] is False


def test_resume_without_the_password_names_build_the_cm_tables_with_the_reason(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = started(tmp_path)
    for name, text in (
        ("trial/files/systems.csv", "x"),
        ("trial/types.md", "x"),
        ("trial/data/actual-location.json", "[]"),
        ("trial/findings.md", "x"),
        ("model/data/actual-organization.json", '[{"Name": "Example Solutions"}]'),
        ("output/manual/Manual.md", "x"),
    ):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text)
    monkeypatch.delenv("CMDB_PASSWORD", raising=False)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "resume"]) == 1
    out = capsys.readouterr().out.splitlines()
    assert (
        "Left out: Record Collection, Record Drafts: no trial/mapping.md; "
        "walk it where an assistant is allowed"
    ) in out
    assert out[-2] == (
        "Next: cm-kit's manual, CM Database, under CM Tables: not checked: "
        "Cannot reach CM on 127.0.0.1:1433: CMDB_PASSWORD is not set"
    )
    assert out[-1] == "  cmdb tables apply"


def walked_folder(tmp_path: Path) -> Path:
    folder = started(tmp_path)
    for name in ("trial/files/systems.csv", "trial/types.md", "output/manual/Manual.md"):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text("x")
    return folder


def test_restart_lists_what_it_would_empty_and_a_no_changes_nothing_and_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = walked_folder(tmp_path)
    monkeypatch.setattr("builtins.input", lambda prompt="": "no")
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "restart"]) == 2
    captured = capsys.readouterr()
    assert captured.out.splitlines() == ["Would empty:", "  trial/types.md"]
    assert "Not emptied: the answer was not yes" in captured.err
    assert (folder / "trial" / "types.md").is_file()


def test_restart_with_yes_empties_in_place_and_prints_the_first_step_to_walk(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = walked_folder(tmp_path)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "restart", "--yes"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[:2] == ["Emptied:", "  trial/types.md"]
    assert out[2] == ("Next: Record Collection, Schema Fit, under Site Types: no trial/types.md")
    assert (folder / "trial" / "files" / "systems.csv").is_file()
    assert (folder / "output" / "manual" / "Manual.md").is_file()
    assert cli.main(["--workspace", str(folder), "restart", "--yes"]) == 0
    assert capsys.readouterr().out.startswith(
        f"{folder} is as cmdb start left it, with no step's results to empty"
    )


def test_restart_dry_run_lists_and_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = walked_folder(tmp_path)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "restart", "--dry-run"]) == 0
    assert capsys.readouterr().out.startswith("Would empty:\n  trial/types.md")
    assert (folder / "output" / "manual" / "Manual.md").is_file()


def test_restart_answered_yes_empties(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = walked_folder(tmp_path)
    monkeypatch.setattr("builtins.input", lambda prompt="": "yes")
    assert cli.main(["--workspace", str(folder), "restart"]) == 0
    assert not (folder / "trial" / "types.md").exists()


def test_restart_names_a_data_folder_outside_the_workspace_folder_and_leaves_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path / "outside")
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "restart", "--yes"]) == 0
    out = capsys.readouterr().out
    assert f"Left {ROOT / 'schema' / 'uaf' / 'data'}: it is outside the workspace" in out


def moving_folders(tmp_path: Path, extra_record: dict[str, Any] | None = None) -> tuple[Path, Path]:
    old = tmp_path / "workspace" / "model"
    new = tmp_path / "new"
    for folder, attributes in (
        (old, {"Product": {"owner": {"type": 0}}}),
        (new, {"System": {"description": {"type": 0}}}),
    ):
        (folder / "data").mkdir(parents=True)
        structure = [{"name": "Things", "parent": None}] + [
            {"name": n, "parent": "Things"} for n in attributes
        ]
        (folder / "schema-structure.json").write_text(json.dumps(structure))
        (folder / "schema-attributes.json").write_text(json.dumps(attributes))
        (folder / "collection-owners.json").write_text(json.dumps({"default": "CM"}))
    records: list[dict[str, Any]] = [
        {"Name": "Kestrel", "owner": "CM"},
        *([extra_record] if extra_record else []),
    ]
    (old / "data" / "product.json").write_text(json.dumps(records))
    the_map = {
        "types": {
            "Product": {"to": "System", "describe": {"owner": "Owned by {value}."}},
        }
    }
    (new / "move-map.json").write_text(json.dumps(the_map))
    workspace(tmp_path / "workspace", f"data = {toml_string(old / 'data')}").joinpath(
        "settings.toml"
    ).write_text(
        (tmp_path / "workspace" / "settings.toml")
        .read_text()
        .replace(toml_string(ROOT / "schema" / "uaf"), toml_string(old))
    )
    return tmp_path / "workspace", new


def test_a_move_writes_the_new_model_folder_with_the_moved_records(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, new = moving_folders(tmp_path)
    out = tmp_path / "moved"
    assert (
        cli.main(["--workspace", str(folder), "records", "move", str(new), "--out", str(out)]) == 0
    )
    assert json.loads((out / "data" / "system.json").read_text()) == [
        {"Name": "Kestrel", "description": "Owned by CM."}
    ]
    assert (out / "schema-structure.json").is_file() and (out / "collection-owners.json").is_file()
    printed = capsys.readouterr().out
    assert "Moved:\n  Product -> System: 1" in printed
    assert f"Moved 1 records into {out}" in printed


def test_a_dry_run_prints_the_report_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, new = moving_folders(tmp_path)
    out = tmp_path / "moved"
    words = [
        "--workspace",
        str(folder),
        "records",
        "move",
        str(new),
        "--out",
        str(out),
        "--dry-run",
    ]
    assert cli.main(words) == 0
    assert not out.exists()
    assert "Would move 1 records" in capsys.readouterr().out


def test_a_move_with_a_record_it_cannot_place_ends_1_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, new = moving_folders(tmp_path, {"Name": "kestrel", "owner": "SE"})
    out = tmp_path / "moved"
    assert (
        cli.main(["--workspace", str(folder), "records", "move", str(new), "--out", str(out)]) == 1
    )
    assert not out.exists()
    assert "Not placed:\n  System kestrel: from Product and Product" in capsys.readouterr().out


def test_a_move_refuses_an_out_folder_that_exists_or_a_model_with_no_map(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, new = moving_folders(tmp_path)
    (tmp_path / "moved").mkdir()
    words = ["--workspace", str(folder), "records", "move"]
    assert cli.main([*words, str(new), "--out", str(tmp_path / "moved")]) == 2
    assert "already exists" in capsys.readouterr().err
    (new / "move-map.json").unlink()
    assert cli.main([*words, str(new), "--out", str(tmp_path / "other")]) == 2
    assert "has no move-map.json" in capsys.readouterr().err


def test_a_move_as_json_gives_a_list_per_section(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, new = moving_folders(tmp_path)
    words = ["--workspace", str(folder), "--json", "records", "move", str(new)]
    assert cli.main([*words, "--out", str(tmp_path / "moved"), "--dry-run"]) == 0
    found = json.loads(capsys.readouterr().out)
    assert found["report"]["Moved"] == ["Product -> System: 1"] and found["records"] == 1


def component_workbook(tmp_path: Path, folder: Path, role: bool = True) -> Path:
    """A workbook that adds a System and two Software, each a component of it where role is True."""
    rows: dict[str, list[dict[str, str]]] = {
        "System": [{"Name": "Kestrel"}],
        "Software": [{"Name": "Route Engine"}, {"Name": "Map View"}],
    }
    if role:
        rows["Resource Role"] = [
            {
                "Name": f"Kestrel, {n}",
                "whole": "Kestrel",
                "filledBy": n,
                "roleName": n,
                "roleKind": "Component",
            }
            for n in ("Route Engine", "Map View")
        ]
    return filled(typed_workbook(tmp_path, folder, "System", "Software", "Resource Role"), rows)


def ci_numbers(folder: Path) -> list[tuple[str, str, str]]:
    path = folder / "model" / "data" / "alias.json"
    found = json.loads(path.read_text()) if path.is_file() else []
    return [
        (a["Name"], a["of"], a["issuedDate"]) for a in found if a.get("aliasKind") == "CI Number"
    ]


def test_a_workbook_that_adds_components_issues_their_ci_numbers_and_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmdbkit.workbooks import commands as workbook_commands

    monkeypatch.setattr(workbook_commands, "today", lambda: "2026-10-25")
    folder = started(tmp_path)
    book = component_workbook(tmp_path, folder)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    out = capsys.readouterr().out
    assert ci_numbers(folder) == [
        ("CI-00001", "Software: Map View", "2026-10-25"),
        ("CI-00002", "Software: Route Engine", "2026-10-25"),
    ]
    assert "Issued CI-00001 to Map View" in out and "Issued CI-00002 to Route Engine" in out
    assert cli.main(["--workspace", str(folder), "records", "check"]) == 0
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    assert len(ci_numbers(folder)) == 2


def test_a_dry_run_names_the_numbers_it_would_issue_and_writes_none(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = component_workbook(tmp_path, folder)
    capsys.readouterr()
    arguments = ["--workspace", str(folder), "workbooks", "read", str(book), "--dry-run"]
    assert cli.main(arguments) == 0
    assert "Would issue CI-00001 to Map View" in capsys.readouterr().out
    assert ci_numbers(folder) == []


def test_software_with_no_component_role_gets_no_number_until_its_role_is_added(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    book = component_workbook(tmp_path, folder, role=False)
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    assert ci_numbers(folder) == []
    book.unlink()
    roles = [
        {
            "Name": f"Kestrel, {n}",
            "whole": "Kestrel",
            "filledBy": n,
            "roleName": n,
            "roleKind": "Component",
        }
        for n in ("Route Engine", "Map View")
    ]
    book = filled(typed_workbook(tmp_path, folder, "Resource Role"), {"Resource Role": roles})
    assert cli.main(["--workspace", str(folder), "workbooks", "read", str(book)]) == 0
    assert [n for n, _, _ in ci_numbers(folder)] == ["CI-00001", "CI-00002"]


def test_manual_fills_a_folder_that_has_no_settings_file_from_the_default_layout(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "new"
    assert cli.main(["--workspace", str(folder), "manual", str(manual_docs(tmp_path))]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == f"No settings file in {folder}; filled from the default folder layout"
    assert lines[2] == "Values unused: none"
    page = (folder / "output" / "manual" / "Tasks" / "Page.md").read_text()
    kit, docs = manual.posix(str(ROOT)), manual.posix(str(ROOT / "docs"))
    assert f"cd {kit} && cmdb manual {docs}" in page
    assert not (folder / "settings.toml").exists()


def test_manual_states_in_json_whether_it_read_a_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = manual_docs(tmp_path)
    assert cli.main(["--workspace", str(tmp_path / "new"), "--json", "manual", str(docs)]) == 0
    assert json.loads(capsys.readouterr().out)["settings_file"] is False
    folder = started(tmp_path)
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "--json", "manual", str(docs)]) == 0
    assert json.loads(capsys.readouterr().out)["settings_file"] is True


def test_manual_refuses_a_settings_file_it_cannot_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text("[workspace\n")
    assert cli.main(["--workspace", str(tmp_path), "manual", str(manual_docs(tmp_path))]) == 2
    assert "Settings file" in capsys.readouterr().err
    assert not (tmp_path / "output").exists()


def test_version_shows_the_command_and_the_kit_s_version(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as stopped:
        cli.main(["--version"])
    assert stopped.value.code == 0
    assert capsys.readouterr().out == f"cmdb {cmdbkit.__version__}\n"


def test_manual_names_no_line_of_the_kit_s_own_install_from_before_0_18_0(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    with (folder / "settings.toml").open("a") as file:
        file.write('cmdb-env = "C:/env"\ncmdb-wheel-folder = "C:/wheels"\n')
    capsys.readouterr()
    assert cli.main(["--workspace", str(folder), "manual", str(manual_docs(tmp_path))]) == 0
    assert "Values unused: none" in capsys.readouterr().out
