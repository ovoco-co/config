import json
from pathlib import Path

import pytest
from toml_text import toml_string

from cmdbkit import cli, model
from cmdbkit.sources import cited, maps, prompts, tables, text

ROOT = Path(__file__).resolve().parents[2]
UAF = model.load(ROOT / "schema" / "uaf")
ORG = "Actual Organization"
PLAN = """# Support Plan

The Planning Team plans the routes for North Site.

| Doc Number | Description |
|---|---|
| DOC-0120 | Plan A |
| DOC-0122 | Plan B |

The Route Office answers to the Planning Team.
"""


def test_a_document_s_lines_keep_their_numbers_and_a_taken_table_is_one_line() -> None:
    lines = PLAN.splitlines()
    assert prompts.document(lines, {5, 6, 7, 8}) == [
        "1: # Support Plan",
        "3: The Planning Team plans the routes for North Site.",
        "(lines 5-8: a table the kit made records from)",
        "10: The Route Office answers to the Planning Team.",
    ]


def test_only_the_tables_of_a_mapped_layout_are_left_out() -> None:
    found = tables.tables_in("plan.md", PLAN.splitlines())
    [layout] = tables.layouts_of(found)
    listed = {"L1": (layout.kind, *layout.headings)}
    named = [maps.Row("L1", "Information", "Name", "{Doc Number}")]
    unnamed = [maps.Row("L1", "Information", "title", "{Description}")]
    assert prompts.mapped_lines(found, listed, named) == {"plan.md": {5, 6, 7, 8}}
    assert prompts.mapped_lines(found, listed, unnamed) == {}


def test_the_prompt_gives_its_rules_its_answer_file_its_lines_its_types_and_known_names() -> None:
    names = prompts.known(UAF, {ORG: [{"Name": "Planning Team"}]}, [ORG])
    text = prompts.prompt_text(UAF, "docs/plan.md", ["3: a line"], [ORG], names)
    assert "Write one file, trial\\answers\\docs\\plan.md.json, and nothing else." in text
    assert "\n## Document\n\n3: a line\n" in text
    assert f"\n### {ORG}\n" in text and "\n# Types\n" not in text
    assert text.endswith(
        "## Names Already Recorded\n\n### Actual Organization\n\n- Planning Team\n"
    )


def test_an_answer_s_lines_may_be_numbers_text_or_ranges_within_the_file() -> None:
    assert prompts.numbers_of([3, "10", "4-5"], 10) == [3, 10, 4, 5]
    assert prompts.numbers_of(3, 10) == [3]
    assert prompts.numbers_of([11], 10) is None
    assert prompts.numbers_of(["line 3"], 10) is None
    assert prompts.numbers_of(None, 10) is None


def test_an_answer_refuses_a_type_a_record_and_a_value_that_are_amiss_and_keeps_the_rest() -> None:
    raw = {
        ORG: [
            {"Name": "Planning Team", "description": "Plans routes.", "lines": [3]},
            {"Name": "Route Office", "colour": "blue", "lines": [10]},
            {"description": "no name", "lines": [3]},
            {"Name": "Ghost", "lines": [99]},
        ],
        "Actual Organisation": [],
    }
    found = prompts.answer_of(UAF, raw, 10)
    assert found.records == {
        ORG: [{"Name": "Planning Team", "description": "Plans routes."}, {"Name": "Route Office"}]
    }
    assert found.lines[(ORG, "Planning Team")] == [3]
    assert [r.split(":")[0] for r in found.refused] == [
        f"{ORG} Route Office",
        ORG,
        f"{ORG} Ghost",
        "Actual Organisation",
    ]
    assert "the closest are Actual Organization" in found.refused[-1]


def workspace(folder: Path) -> Path:
    (folder / "trial" / "files" / "docs").mkdir(parents=True)
    (folder / "trial" / "files" / "docs" / "plan.md").write_text(PLAN, encoding="utf-8")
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
""")
    return folder


def run(folder: Path, *words: str) -> int:
    return cli.main(["--workspace", str(folder), "trial", *words])


def test_prompt_and_take_bring_one_document_s_answer_into_the_trial_s_data(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    assert run(folder, "text") == 0
    assert run(folder, "prompt", "docs\\plan.md", "--types", ORG) == 0
    out = capsys.readouterr().out
    assert "Read trial\\prompts\\docs\\plan.md.md and do what it says." in out
    assert (folder / "trial" / "prompts" / "docs" / "plan.md.md").is_file()
    assert run(folder, "take", "docs/plan.md") == 2
    assert "give Codex the prompt first" in capsys.readouterr().err
    answer = folder / "trial" / "answers" / "docs" / "plan.md.json"
    answer.parent.mkdir(parents=True)
    answer.write_text(
        json.dumps(
            {
                ORG: [
                    {"Name": "Planning Team", "description": "Plans the routes.", "lines": [3]},
                    {"Name": "Route Office", "parent": "Planning Team", "lines": [10]},
                    {"Name": "Map Office", "lines": [3]},
                ]
            }
        ),
        encoding="utf-8",
    )
    assert run(folder, "take", "docs/plan.md") == 1
    out = capsys.readouterr().out
    assert "Actual Organization: added 3, filled 0 blanks" in out
    assert "Actual Organization Map Office: Name 'Map Office' is not on docs/plan.md, line 3" in out
    assert "Took 3 records: 1 of 4 values not on their lines" in out
    data = folder / "trial" / "data"
    assert json.loads((data / "provenance" / "actual-organization.json").read_text()) == {
        "Map Office": {"source": "docs/plan.md, line 3", "grade": "D"},
        "Planning Team": {"source": "docs/plan.md, line 3", "grade": "D"},
        "Route Office": {"source": "docs/plan.md, line 10", "grade": "D"},
    }
    assert run(folder, "prompt", "docs/plan.md", "--types", ORG) == 0
    prompt = (folder / "trial" / "prompts" / "docs" / "plan.md.md").read_text()
    assert "- Route Office" in prompt


def test_a_prompt_for_a_file_with_no_text_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    assert run(folder, "text") == 0
    assert run(folder, "prompt", "docs/other.md", "--types", ORG) == 2
    assert "No text of docs/other.md" in capsys.readouterr().err


def test_two_readings_say_the_same_in_other_capitals_or_another_form_of_the_day() -> None:
    assert prompts.same_reading("Planning Team", "planning  team")
    assert prompts.same_reading("14/May/25", "2025-05-14")
    assert prompts.same_reading(["A", "B"], "A; B")
    assert not prompts.same_reading("Planning Team", "Route Office")


def readings(tmp_path: Path) -> tuple[prompts.Answer, prompts.Answer, cited.Texts]:
    folder = tmp_path / "text"
    (folder / "docs").mkdir(parents=True)
    (folder / "docs" / "plan.md.txt").write_text(text.numbered(PLAN.splitlines()), encoding="utf-8")
    first = prompts.answer_of(
        UAF,
        {
            ORG: [
                {"Name": "Planning Team", "abbreviation": "PT", "lines": [3]},
                {"Name": "Route Office", "parent": "Planning Team", "lines": [10]},
                {"Name": "Ghost Office", "lines": [3]},
            ]
        },
        10,
    )
    second = prompts.answer_of(
        UAF,
        {
            ORG: [
                {"Name": "planning team", "abbreviation": "PLT", "lines": [3]},
                {
                    "Name": "Route Office",
                    "parent": "Planning Team",
                    "scope": "routes",
                    "lines": [10],
                },
                {"Name": "North Site", "lines": [3]},
            ]
        },
        10,
    )
    return first, second, cited.Texts.of(folder)


def test_two_readings_take_what_agrees_leave_what_differs_and_check_what_one_gives(
    tmp_path: Path,
) -> None:
    first, second, texts = readings(tmp_path)
    found = prompts.compared(first, second, texts, "docs/plan.md")
    assert found.answer.records == {
        ORG: [
            {"Name": "Planning Team"},
            {"Name": "Route Office", "parent": "Planning Team"},
            {"Name": "North Site"},
        ]
    }
    assert found.lines == [
        f"{ORG} Planning Team: abbreviation: the first reading gives 'PT', the second 'PLT'; "
        "left out",
        f"{ORG} Route Office: scope: one reading gives 'routes', and it is not on its lines; "
        "left out",
        f"{ORG} Ghost Office: only the first reading gives it, and its Name is not on its lines; "
        "left out",
        f"{ORG} North Site: only the second reading gives it",
    ]
    assert (found.agreed, found.one, found.left) == (1, 0, 3)
    assert found.answer.lines[(ORG, "Route Office")] == [10]


def test_take_with_a_second_reading_takes_only_what_the_readings_bear_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    assert run(folder, "text") == 0
    assert run(folder, "prompt", "docs/plan.md", "--types", ORG, "--second") == 0
    prompt = folder / "trial" / "prompts" / "docs" / "plan.md.second.md"
    assert "trial\\answers\\docs\\plan.md.second.json" in prompt.read_text()
    answers = folder / "trial" / "answers" / "docs"
    answers.mkdir(parents=True)
    for name, scope in (("plan.md.json", "routes"), ("plan.md.second.json", "maps")):
        (answers / name).write_text(
            json.dumps({ORG: [{"Name": "Route Office", "scope": scope, "lines": [10]}]}),
            encoding="utf-8",
        )
    capsys.readouterr()
    assert run(folder, "take", "docs/plan.md") == 1
    out = capsys.readouterr().out
    assert "scope: the first reading gives 'routes', the second 'maps'; left out" in out
    assert "Two readings: 0 values agreed, 0 from one reading on their lines, 1 left out" in out
    data = json.loads((folder / "trial" / "data" / "actual-organization.json").read_text())
    assert data == [{"Name": "Route Office"}]


def test_a_long_document_is_cut_at_its_headings_each_part_with_the_headings_above() -> None:
    body = [
        "1: # Plan",
        "2: intro",
        "3: ## Scope",
        "4: a",
        "5: b",
        "6: ## Teams",
        "7: c",
        "8: ### Route Office",
        "9: d",
        "10: e",
        "11: f",
    ]
    parts = prompts.parts_of(body, 5)
    assert [p for _, p in parts] == [body[:5], body[5:7], body[7:]]
    assert [a for a, _ in parts] == [[], ["Plan", "Scope"], ["Plan", "Teams"]]
    long_section = prompts.parts_of([f"{n}: line" for n in range(1, 13)], 5)
    assert [len(p) for _, p in long_section] == [5, 5, 2]


def test_the_parts_answers_are_one_answer_a_name_in_two_parts_one_record() -> None:
    first = prompts.answer_of(UAF, {ORG: [{"Name": "Route Office", "lines": [3]}]}, 10)
    second = prompts.answer_of(
        UAF,
        {
            ORG: [
                {"Name": "route office", "scope": "routes", "lines": [10]},
                {"Name": "X", "lines": [99]},
            ]
        },
        10,
    )
    found = prompts.joined_answers([first, second])
    assert found.records == {ORG: [{"Name": "Route Office", "scope": "routes"}]}
    assert found.lines[(ORG, "Route Office")] == [3, 10]
    assert found.refused == [f"part 2: {ORG} X: lines [99] are not lines of the file"]


def test_a_long_document_s_parts_are_prompted_and_taken_as_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    long_plan = PLAN + "".join(
        f"\n## Part {n}\n\nThe Route Office does task {n}.\n" for n in range(40)
    )
    (folder / "trial" / "files" / "docs" / "plan.md").write_text(long_plan, encoding="utf-8")
    assert run(folder, "text") == 0
    assert run(folder, "prompt", "docs/plan.md", "--types", ORG, "--lines", "40") == 2
    assert "a part needs at least 50 lines" in capsys.readouterr().err
    assert run(folder, "prompt", "docs/plan.md", "--types", ORG, "--lines", "60") == 0
    out = capsys.readouterr().out
    assert "so it has 2 parts" in out
    assert "plan.md.part2.md and do what it says." in out
    part = (folder / "trial" / "prompts" / "docs" / "plan.md.part2.md").read_text()
    assert "part 2 of 2 of one document" in part
    assert "trial\\answers\\docs\\plan.md.part2.json" in part
    answers = folder / "trial" / "answers" / "docs"
    answers.mkdir(parents=True)
    (answers / "plan.md.part1.json").write_text(
        json.dumps({ORG: [{"Name": "Planning Team", "lines": [3]}]}), encoding="utf-8"
    )
    assert run(folder, "take", "docs/plan.md") == 2
    assert "plan.md.part2.json; give Codex the prompt first" in capsys.readouterr().err
    (answers / "plan.md.part2.json").write_text(
        json.dumps({ORG: [{"Name": "Route Office", "lines": [10]}]}), encoding="utf-8"
    )
    assert run(folder, "take", "docs/plan.md") == 0
    assert "Actual Organization: added 2, filled 0 blanks" in capsys.readouterr().out


def example_texts(tmp_path: Path) -> cited.Texts:
    folder = tmp_path / "text"
    (folder / "docs").mkdir(parents=True)
    (folder / "other").mkdir()
    (folder / "docs" / "plan.md.txt").write_text(text.numbered(PLAN.splitlines()), encoding="utf-8")
    (folder / "other" / "list.md.txt").write_text(
        text.numbered(["Map Office, mapping", "Survey Office"]), encoding="utf-8"
    )
    return cited.Texts.of(folder)


def test_an_example_is_a_record_whose_every_value_is_on_its_one_file_s_lines(
    tmp_path: Path,
) -> None:
    texts = example_texts(tmp_path)
    record = {"Name": "Route Office", "description": "Anything."}
    assert prompts.example_of(texts, ORG, record, "docs/plan.md, line 10") == prompts.Example(
        ORG, record, "docs/plan.md", (10,)
    )
    assert prompts.example_of(texts, ORG, {"Name": "Ghost"}, "docs/plan.md, line 10") is None
    assert (
        prompts.example_of(texts, ORG, record, "docs/plan.md, line 10; other/list.md, line 1")
        is None
    )
    assert prompts.example_of(texts, ORG, record, "gone.md, line 1") is None


def test_the_nearest_fullest_example_of_each_type_is_shown_with_its_lines_and_answer(
    tmp_path: Path,
) -> None:
    texts = example_texts(tmp_path)
    records = {
        ORG: [
            {"Name": "Map Office", "scope": "mapping"},
            {"Name": "Survey Office"},
            {"Name": "Route Office"},
        ]
    }
    sources = {
        ORG: {
            "Map Office": "other/list.md, line 1",
            "Survey Office": "other/list.md, line 2",
            "Route Office": "docs/plan.md, line 10",
        }
    }
    near = prompts.examples(texts, records, sources, [ORG, "Information"], "docs/plan.md")
    assert near[near.index(f"### {ORG}") + 2] == "From docs/plan.md:"
    assert '{"Actual Organization": [{"Name": "Route Office", "lines": [10]}]}' in near
    far = prompts.examples(texts, records, sources, [ORG], "elsewhere/x.md")
    assert (
        '{"Actual Organization": [{"Name": "Map Office", "scope": "mapping", "lines": [1]}]}' in far
    )
    assert prompts.examples(texts, {}, {}, [ORG], "docs/plan.md") == []


def test_a_prompt_shows_worked_examples_unless_told_not_to(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    data = folder / "model" / "data"
    (data / "provenance").mkdir(parents=True)
    (folder / "settings.toml").write_text(
        (folder / "settings.toml").read_text() + 'data = "model/data"\n', encoding="utf-8"
    )
    (data / "actual-organization.json").write_text('[{"Name": "Route Office"}]', encoding="utf-8")
    (data / "provenance" / "actual-organization.json").write_text(
        '{"Route Office": "docs/plan.md, line 10"}', encoding="utf-8"
    )
    assert run(folder, "text") == 0
    assert run(folder, "prompt", "docs/plan.md", "--types", ORG) == 0
    prompt = folder / "trial" / "prompts" / "docs" / "plan.md.md"
    assert "## Worked Examples" in prompt.read_text()
    assert run(folder, "prompt", "docs/plan.md", "--types", ORG, "--no-examples") == 0
    assert "## Worked Examples" not in prompt.read_text()


def test_take_keeps_an_answer_s_lines_under_the_name_the_record_has(tmp_path: Path) -> None:
    folder = workspace(tmp_path)
    assert run(folder, "text") == 0
    data = folder / "trial" / "data"
    (data / "provenance").mkdir(parents=True)
    (data / "actual-organization.json").write_text(
        json.dumps([{"Name": "Planning Team"}]), encoding="utf-8"
    )
    held = data / "provenance" / "actual-organization.json"
    held.write_text(json.dumps({"Planning Team": "notes.md, line 1"}), encoding="utf-8")
    answer = folder / "trial" / "answers" / "docs" / "plan.md.json"
    answer.parent.mkdir(parents=True)
    given = {"Name": "PLANNING TEAM", "description": "plans the routes", "lines": [3]}
    answer.write_text(json.dumps({ORG: [given]}), encoding="utf-8")
    assert run(folder, "take", "docs/plan.md") == 0
    assert json.loads((data / "actual-organization.json").read_text()) == [
        {"Name": "Planning Team", "description": "plans the routes"}
    ]
    assert json.loads(held.read_text()) == {
        "Planning Team": {"source": "notes.md, line 1; docs/plan.md, line 3", "grade": "D"}
    }


def test_a_prompt_refuses_a_tables_workbook_it_cannot_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = workspace(tmp_path)
    assert run(folder, "text") == 0
    (folder / "trial" / maps.FILE).write_text("not a workbook", encoding="utf-8")
    assert run(folder, "prompt", "docs/plan.md", "--types", ORG) == 2
    assert "trial\\tables.xlsx: not a workbook the kit can read" in capsys.readouterr().err
