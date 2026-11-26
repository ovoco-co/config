import json
from pathlib import Path

import pytest

from cmdbkit import cli, wave
from cmdbkit.workbooks import xlsx

ROOT = Path(__file__).resolve().parents[2]
ORG = "Actual Organization"


def test_the_sample_size_is_the_discovery_plan_table_and_any_wave_between() -> None:
    sizes = {n: wave.size_of(n) for n in (50, 100, 200, 500, 1000, 2000, 10000)}
    assert sizes == {50: 27, 100: 37, 200: 41, 500: 43, 1000: 44, 2000: 45, 10000: 45}
    assert wave.size_of(20) == 19
    assert wave.size_of(1) == 1
    assert wave.size_of(0) == 0
    assert wave.size_of(1000, limit=10) < wave.size_of(1000)
    assert wave.size_of(1000, confidence=95) > wave.size_of(1000)


def test_the_same_seed_draws_the_same_records_in_the_wave_s_order() -> None:
    the_wave = [(ORG, {"Name": f"Team {n}"}) for n in range(100)]
    first = wave.drawn(the_wave, 37, 7)
    assert first == wave.drawn(the_wave, 37, 7)
    assert len(first) == 37
    names = [r["Name"] for _, r in first]
    assert names == sorted(names, key=lambda n: int(n.split()[1]))


def started(tmp_path: Path) -> Path:
    folder = tmp_path / "workspace"
    arguments = ["start", str(folder), "--model", str(ROOT / "schema" / "uaf")]
    arguments += ["--name", "local", "--network", "unclassified"]
    assert cli.main([*arguments, "--server", "127.0.0.1", "--database", "CM"]) == 0
    data = folder / "model" / "data"
    (data / "actual-organization.json").write_text(
        json.dumps([{"Name": f"Team {n}", "scope": f"work {n}"} for n in range(50)]),
        encoding="utf-8",
    )
    return folder


def run(folder: Path, *words: str) -> int:
    return cli.main(["--workspace", str(folder), *words])


def test_a_wave_s_sample_is_drawn_checked_and_recorded_as_a_sampling_gate(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = tmp_path / "sample.xlsx"
    capsys.readouterr()
    assert run(folder, "wave", "sample", "--types", ORG, "--seed", "3", "--out", str(book)) == 0
    assert "has 50 records; check 27, drawn with seed 3" in capsys.readouterr().out
    assert run(folder, "wave", "sample", "--types", ORG, "--out", str(book)) == 2
    sheets = xlsx.read(book)
    assert [s.name for s in sheets] == ["Sample", "Wave", "Drawn"]
    assert len(sheets[0].rows) == 2 + 27
    capsys.readouterr()
    assert run(folder, "wave", "check", str(book)) == 0
    out = capsys.readouterr().out
    assert "Added Sampling Gate to the Assessment Type list" in out
    assert "The wave Actual Organization passes: 27 records and 27 values checked, 0 wrong" in out
    data = folder / "model" / "data"
    gate = json.loads((data / "assessment.json").read_text())[-1]
    assert gate["assessmentType"] == "Sampling Gate" and gate["findings"].startswith("Passed")
    row = sheets[0].rows[2]
    row += [None] * (8 - len(row))
    row[6], row[7] = "x", "the right work"
    xlsx.write(book, sheets)
    capsys.readouterr()
    assert run(folder, "wave", "check", str(book)) == 1
    out = capsys.readouterr().out
    assert "does not pass" in out and "right value 'the right work'" in out
    assert "Added Sampling Gate" not in out
    gates = json.loads((data / "assessment.json").read_text())
    assert len([g for g in gates if g["assessmentType"] == "Sampling Gate"]) == 1
    assert run(folder, "records", "check") == 0


def test_measures_count_each_team_s_records_values_sources_and_grades(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    capsys.readouterr()
    assert run(folder, "records", "measures") == 0
    out = capsys.readouterr().out
    team = next(line for line in out.splitlines() if "50 records" in line)
    assert "50 values, 0 percent with a source; grades none 50; 0 open questions" in team


def test_records_read_from_another_folder_keep_the_sources_the_data_files_give(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    kept = folder / "model" / "data" / "provenance"
    kept.mkdir()
    entry = {"source": "list.md, line 2", "grade": "B"}
    (kept / "actual-organization.json").write_text(
        json.dumps({f"Team {n}": entry for n in range(50)}), encoding="utf-8"
    )
    drafts = tmp_path / "drafts"
    drafts.mkdir()
    (drafts / "actual-person.json").write_text("[]", encoding="utf-8")
    capsys.readouterr()
    assert run(folder, "records", "measures", "--from", str(drafts)) == 0
    out = capsys.readouterr().out
    team = next(line for line in out.splitlines() if "50 records" in line)
    assert "50 values, 100 percent with a source; grades B 50" in team
    assert run(folder, "records", "check", "--grades", "--from", str(drafts)) == 0
    assert "Actual Organization: B 50" in capsys.readouterr().out
    book = tmp_path / "sample.xlsx"
    words = ["wave", "sample", "--types", ORG, "--from", str(drafts), "--out", str(book)]
    assert run(folder, *words) == 0
    assert xlsx.read(book)[0].rows[2][4] == "list.md, line 2"


def test_a_sample_with_no_row_is_refused_and_no_wave_passes_on_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = tmp_path / "sample.xlsx"
    assert run(folder, "wave", "sample", "--types", ORG, "--out", str(book)) == 0
    sheets = xlsx.read(book)
    del sheets[0].rows[2:]
    xlsx.write(book, sheets)
    capsys.readouterr()
    assert run(folder, "wave", "check", str(book)) == 2
    assert "the Sample sheet has no row; no value was checked" in capsys.readouterr().err
    assert not (folder / "model" / "data" / "assessment.json").exists()


def drawn_sample(tmp_path: Path) -> tuple[Path, Path, list[xlsx.Sheet]]:
    folder = started(tmp_path)
    book = tmp_path / "sample.xlsx"
    assert run(folder, "wave", "sample", "--types", ORG, "--seed", "3", "--out", str(book)) == 0
    return folder, book, xlsx.read(book)


def test_a_sample_records_each_row_it_drew_on_its_drawn_sheet(tmp_path: Path) -> None:
    _, _, sheets = drawn_sample(tmp_path)
    assert sheets[2].rows[0] == ["Type", "Name", "Attribute"]
    assert sheets[2].rows[1:] == [r[:3] for r in sheets[0].rows[2:]]


def test_a_sample_that_lacks_a_drawn_row_is_refused_with_the_row_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, book, sheets = drawn_sample(tmp_path)
    gone = sheets[0].rows[3]
    del sheets[0].rows[3]
    xlsx.write(book, sheets)
    capsys.readouterr()
    assert run(folder, "wave", "check", str(book)) == 2
    error = capsys.readouterr().err
    assert f"the Sample sheet lacks 1 row the sample drew: {ORG} {gone[1]} scope" in error
    assert not (folder / "model" / "data" / "assessment.json").exists()


def test_a_sample_with_a_row_that_was_not_drawn_is_refused_with_the_row_named(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, book, sheets = drawn_sample(tmp_path)
    sheets[0].rows.append([ORG, "Team By Hand", "scope", "work"])
    xlsx.write(book, sheets)
    capsys.readouterr()
    assert run(folder, "wave", "check", str(book)) == 2
    error = capsys.readouterr().err
    assert f"the Sample sheet has 1 row the sample did not draw: {ORG} Team By Hand scope" in error
    assert not (folder / "model" / "data" / "assessment.json").exists()


def test_a_sample_with_no_drawn_sheet_is_refused_with_the_seed_to_draw_it_again(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder, book, sheets = drawn_sample(tmp_path)
    xlsx.write(book, sheets[:2])
    capsys.readouterr()
    assert run(folder, "wave", "check", str(book)) == 2
    error = capsys.readouterr().err
    assert "no Drawn sheet; draw the sample again with --seed 3" in error
    assert not (folder / "model" / "data" / "assessment.json").exists()


def test_the_rows_compared_are_those_the_sheet_lacks_and_those_it_adds() -> None:
    drawn = xlsx.Sheet("Drawn", [["Type", "Name", "Attribute"], ["T", "A", "x"], ["T", "B", "x"]])
    sample = xlsx.Sheet("Sample", [[], [], ["T", "B", "x", "1"], ["T", "C", "x", "2"]])
    found = wave.compared({"Sample": sample, "Drawn": drawn})
    assert found == ([("T", "A", "x")], [("T", "C", "x")])


def test_a_wave_named_with_name_is_recorded_under_that_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = started(tmp_path)
    book = tmp_path / "sample.xlsx"
    words = ["wave", "sample", "--types", ORG, "Actual Person", "--name", "Directory"]
    assert run(folder, *words, "--seed", "3", "--out", str(book)) == 0
    assert "The wave Directory has 50 records" in capsys.readouterr().out
    assert run(folder, "wave", "check", str(book)) == 0
    gate = json.loads((folder / "model" / "data" / "assessment.json").read_text())[-1]
    assert gate["Name"].startswith("Sampling Gate Directory ")
    assert run(folder, "records", "check") == 0


def test_a_wave_of_many_types_with_no_name_is_refused_before_its_name_is_too_long(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmdbkit import model

    folder = started(tmp_path)
    types = [t for t in model.load(ROOT / "schema" / "uaf").types() if t != ORG][:40]
    book = tmp_path / "sample.xlsx"
    assert run(folder, "wave", "sample", "--types", ORG, *types, "--out", str(book)) == 2
    assert "name the wave with --name" in capsys.readouterr().err
    assert not book.exists()
