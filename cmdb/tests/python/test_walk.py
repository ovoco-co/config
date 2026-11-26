"""The walk of the manual's steps over a workspace, and what a restart empties."""

import json
import os
from collections.abc import Iterator
from pathlib import Path

from cmdbkit import settings, start, walk
from cmdbkit.walk import Outcome, Step

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "schema" / "uaf"
ORGANIZATION = [{"Name": "Example Solutions", "description": "The prime contractor."}]


def started(tmp_path: Path, fill: bool = True) -> Path:
    folder = tmp_path / "workspace"
    start.start(KIT, folder, "local", "unclassified", "sql-dev-01", "CM")
    if fill:
        write(folder / "output" / "manual" / "Manual.md")
    return folder


def write(path: Path, text: str = "x") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def fitted(folder: Path) -> Path:
    write(folder / "trial" / "files" / "systems.csv", "site,system\n")
    write(folder / "trial" / "types.md")
    write(folder / "trial" / "data" / "actual-location.json", "[]")
    write(folder / "trial" / "findings.md")
    return folder


def walked_to(folder: Path) -> walk.Walked:
    return walk.walked(walk.folder_steps(walk.seen(folder)))


def next_of(folder: Path) -> tuple[Step, Outcome]:
    found = walked_to(folder).next
    assert found is not None
    return found


def test_a_folder_with_no_settings_file_walks_from_start_with_no_command_to_run(
    tmp_path: Path,
) -> None:
    step, outcome = next_of(tmp_path)
    assert (step.manual, step.page, step.section, step.words) == (
        "cm-kit",
        "Workspaces",
        "CMDB-kit Workspace",
        (),
    )
    assert (step.where, step.was) == ("cm-kit's manual, Workspaces", "Start The Workspace")
    assert "no settings.toml" in outcome.shown
    assert step.command == "cmdb start <workspace-folder>"


def test_a_started_folder_asks_for_the_manual_fill_first(tmp_path: Path) -> None:
    folder = started(tmp_path, fill=False)
    step, outcome = next_of(folder)
    assert (step.page, step.command, outcome.shown) == (
        "Filled Manuals",
        "cmdb manual <docs-folder>",
        "no output/manual/Manual.md",
    )


def test_a_manual_filled_before_the_settings_file_was_written_is_the_next_step(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    os.utime(folder / "output" / "manual" / "Manual.md", (1, 1))
    step, outcome = next_of(folder)
    assert (step.page, outcome.done, outcome.shown) == (
        "Filled Manuals",
        False,
        "output/manual/Manual.md is older than settings.toml; fill it again",
    )


def test_a_manual_filled_in_the_same_instant_as_the_settings_file_is_done(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    for path in (folder / "settings.toml", folder / "output" / "manual" / "Manual.md"):
        os.utime(path, (1_000_000, 1_000_000))
    found = walked_to(folder)
    assert ("Filled Manuals", "output/manual/Manual.md is there") in [
        (s.page, o.shown) for s, o in found.done
    ]


def test_a_started_folder_with_its_manual_filled_asks_for_the_paperwork(tmp_path: Path) -> None:
    folder = started(tmp_path)
    found = walked_to(folder)
    assert [(s.page, o.shown) for s, o in found.done] == [
        ("Workspaces", "settings.toml, model, and AGENTS.md are there"),
        ("Filled Manuals", "output/manual/Manual.md is there"),
    ]
    assert found.next is not None
    step, outcome = found.next
    assert (step.section, step.words, outcome.shown) == (
        "Site Paperwork",
        (),
        "trial/files has no file",
    )


def test_a_folder_missing_only_its_agent_rules_runs_start_agents(tmp_path: Path) -> None:
    folder = started(tmp_path)
    (folder / start.AGENTS).unlink()
    step, outcome = next_of(folder)
    assert step.words == ("start", str(folder), "--agents")
    assert step.command == "cmdb start <workspace-folder> --agents"
    assert outcome.shown == "no AGENTS.md"


def test_paperwork_in_the_trial_names_the_describe_command_to_run(tmp_path: Path) -> None:
    folder = started(tmp_path)
    write(folder / "trial" / "files" / "systems.csv")
    found = walked_to(folder)
    assert found.done[-1][1].shown == "trial/files has 1 file"
    assert found.next is not None
    step, _ = found.next
    assert (step.page, step.task, step.section) == ("Record Collection", "Schema Fit", "Site Types")
    assert step.where == "Record Collection, Schema Fit"
    assert step.words[:3] == ("model", "describe", "--types")
    assert step.words[-2:] == ("--out", str(folder / "trial" / "types.md"))
    assert step.command.endswith('"Library Item" --out trial/types.md')


def test_the_types_page_leads_to_the_trial_records_which_no_one_command_writes(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    write(folder / "trial" / "files" / "systems.csv")
    write(folder / "trial" / "types.md")
    step, _ = next_of(folder)
    assert (step.section, step.words, step.command) == ("Trial Records By Hand", (), "")


def test_missing_trial_records_name_the_action_and_then_the_codex_page(tmp_path: Path) -> None:
    folder = started(tmp_path)
    write(folder / "trial" / "files" / "systems.csv")
    write(folder / "trial" / "types.md")
    _, outcome = next_of(folder)
    assert outcome.shown == (
        "trial/data has no data file; write it by hand, or have Codex draft it. "
        "See Record Drafts on Record Collection"
    )


def test_trial_records_lead_to_the_findings(tmp_path: Path) -> None:
    folder = started(tmp_path)
    write(folder / "trial" / "files" / "systems.csv")
    write(folder / "trial" / "types.md")
    write(folder / "trial" / "data" / "actual-location.json", "[]")
    step, outcome = next_of(folder)
    assert (step.section, outcome.shown) == ("Findings", "no trial/findings.md")


def test_a_fitted_folder_leaves_out_both_codex_pages_and_asks_for_the_workspace_records(
    tmp_path: Path,
) -> None:
    found = walked_to(fitted(started(tmp_path)))
    assert [(s.page, s.task) for s, _ in found.left_out] == [
        ("Record Collection", "Record Drafts"),
        ("Record Collection", "Component Outline"),
    ]
    assert found.next is not None
    step, outcome = found.next
    assert (step.page, step.task, step.section, step.words) == (
        "Workbooks",
        "First Workbook",
        "Workbook Taken In",
        (),
    )
    assert "--out <workbook-file>" in step.command
    assert outcome.shown == "no record of its own types in model/data"


def test_a_schema_fault_stops_the_walk_at_the_fit_s_check_with_the_model_check_to_run(
    tmp_path: Path,
) -> None:
    folder = fitted(started(tmp_path))
    path = folder / "model" / "schema-attributes.json"
    attributes = json.loads(path.read_text())
    attributes["Actual Organization"]["broken"] = {"type": 1, "referenceType": "Nowhere"}
    path.write_text(json.dumps(attributes))
    step, outcome = next_of(folder)
    assert (step.section, step.words) == ("Result", ("model", "check"))
    assert outcome.shown.startswith("cmdb model check finds")


def test_a_record_finding_stops_the_walk_at_the_fit_s_check_with_the_records_check_to_run(
    tmp_path: Path,
) -> None:
    folder = fitted(started(tmp_path))
    write(
        folder / "model" / "data" / "actual-organization.json", json.dumps([{"description": "x"}])
    )
    step, outcome = next_of(folder)
    assert (step.section, step.words) == ("Result", ("records", "check"))
    assert outcome.shown.startswith("cmdb records check finds")


def test_a_codex_page_begun_and_not_finished_is_the_next_step(tmp_path: Path) -> None:
    folder = fitted(started(tmp_path))
    write(folder / "trial" / "mapping.md")
    step, outcome = next_of(folder)
    assert (step.task, step.section) == ("Record Drafts", "Drafting Prompt")
    assert outcome.shown == "no file in trial/data/provenance"


def test_finished_codex_pages_are_done(tmp_path: Path) -> None:
    folder = fitted(started(tmp_path))
    for name in ("mapping.md", "data/provenance/actual-location.json", "outline.md"):
        write(folder / "trial" / name)
    write(folder / "trial" / "install-places.md")
    found = walked_to(folder)
    assert not found.left_out
    assert [s.task for s, _ in found.done][-2:] == ["Record Drafts", "Component Outline"]


def test_workspace_records_end_the_folder_s_steps(tmp_path: Path) -> None:
    folder = fitted(started(tmp_path))
    write(folder / "model" / "data" / "actual-organization.json", json.dumps(ORGANIZATION))
    found = walked_to(folder)
    assert found.next is None
    assert found.done[-1][1].shown == "model/data has 1 record of its own types"


def test_the_walk_stops_at_the_first_step_not_done_and_reads_no_later_step() -> None:
    first = Step("A", "a", "")
    second = Step("B", "b", "")

    def pairs() -> Iterator[tuple[Step, Outcome]]:
        yield first, Outcome(True, "there")
        yield second, Outcome(False, "missing")
        raise AssertionError("read a step after the first not done")

    found = walk.walked(pairs())
    assert found.done == [(first, Outcome(True, "there"))]
    assert found.next == (second, Outcome(False, "missing"))


def test_the_command_line_quotes_a_word_with_a_space() -> None:
    assert walk.command_line(("model", "describe", "--types", "Fielded Capability")) == (
        'cmdb model describe --types "Fielded Capability"'
    )


def walked_through(folder: Path) -> Path:
    fitted(folder)
    write(folder / "trial" / "site.xlsx")
    write(folder / "trial" / "mapping.md")
    write(folder / "model" / "data" / "actual-organization.json", json.dumps(ORGANIZATION))
    write(folder / "model" / "data" / "provenance" / "actual-organization.json", "{}")
    write(folder / "output" / "manual" / "Manual.md")
    write(folder / "output" / "scripts" / "CM.sql")
    write(folder / "trial-first" / "findings.md")
    write(folder / "model-before" / "schema-structure.json")
    return folder


def test_a_restart_empties_what_the_steps_made_and_keeps_the_rest(tmp_path: Path) -> None:
    folder = walked_through(started(tmp_path))
    (folder / "trial" / "tables.xlsx").write_bytes(b"map")
    found = walk.to_empty(settings.load(folder))
    assert [p.relative_to(folder).as_posix() for p in found.paths] == [
        "trial/data",
        "trial/findings.md",
        "trial/mapping.md",
        "trial/site.xlsx",
        "trial/types.md",
        "output/scripts",
        "model/data/actual-organization.json",
        "model/data/provenance/actual-organization.json",
    ]
    assert found.left == []
    lists = sorted(p.name for p in (folder / "model" / "data").glob("*.json"))
    walk.empty(found.paths)
    assert sorted(p.name for p in (folder / "trial").iterdir()) == ["files", "tables.xlsx"]
    assert (folder / "trial" / "files" / "systems.csv").is_file()
    assert [p.name for p in (folder / "output").iterdir()] == ["manual"]
    assert sorted(p.name for p in (folder / "model" / "data").glob("*.json")) == [
        n for n in lists if n != "actual-organization.json"
    ]
    for kept in ("settings.toml", "AGENTS.md", "trial-first/findings.md", "model-before"):
        assert (folder / kept).exists(), kept
    assert walk.to_empty(settings.load(folder)).paths == []


def test_a_fresh_folder_has_nothing_to_empty(tmp_path: Path) -> None:
    assert walk.to_empty(settings.load(started(tmp_path))).paths == []


def test_a_data_folder_outside_the_workspace_folder_is_left_as_it_is(tmp_path: Path) -> None:
    folder = started(tmp_path)
    text = (folder / "settings.toml").read_text().replace('"model"', json.dumps(str(KIT)))
    (folder / "settings.toml").write_text(text)
    write(folder / "output" / "scripts" / "build.sql")
    found = walk.to_empty(settings.load(folder))
    assert found.paths == [folder / "output" / "scripts"]
    assert found.left == [KIT / "data"]


def test_the_paperwork_folder_is_never_listed(tmp_path: Path) -> None:
    folder = started(tmp_path)
    write(folder / "trial" / "files" / "a.csv")
    assert walk.to_empty(settings.load(folder)).paths == []


def test_provenance_from_a_workbook_take_in_leaves_the_codex_draft_page_left_out(
    tmp_path: Path,
) -> None:
    folder = fitted(started(tmp_path))
    write(folder / "trial" / "data" / "provenance" / "actual-location.json", "{}")
    found = walked_to(folder)
    assert [s.task for s, _ in found.left_out][0] == "Record Drafts"


def test_the_fill_step_names_the_docs_folder_the_settings_file_gives(tmp_path: Path) -> None:
    folder = started(tmp_path, fill=False)
    with (folder / settings.FILE).open("a") as file:
        file.write('\n[manual]\ndocs-folder = "/kit/docs"\n')
    step, _ = next_of(folder)
    assert step.command == "cmdb manual /kit/docs"
