"""The plan of one repository's release, a declaration made again, and a refused exception."""

import json
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from cmkit.record import store
from tests.unit.status_store import ER, loaded

INCREMENT = "Example-Project\\Increment 2"
PLANNER = "Example-Project\\Planner"
START = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
)
NO_AREA = START + '[code.repositories."Example-Project"]\nintegration_branch = "DevMaster"\n'
WITH_AREA = NO_AREA + "area = 'Example-Project\\Planner'\n"


def planned(folder: Path, areas: dict[int, str]) -> None:
    """Put the work items named in the increment, each in its area, with no change request."""
    with store.connect(folder) as db:
        db.execute("DELETE FROM change_request")
        db.execute("UPDATE work_item SET iteration_path = 'Other'")
        for item, area in areas.items():
            db.execute(
                "UPDATE work_item SET iteration_path = ?, area_path = ? WHERE id = ?",
                (INCREMENT, area, item),
            )
        db.commit()


def run(
    folder: Path, capsys: pytest.CaptureFixture[str], *argv: str, as_json: bool = False
) -> tuple[int, str, str]:
    """Run cm in the folder and return its exit code and what it showed."""
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), *(["--json"] if as_json else []), *argv])
    out, err = capsys.readouterr()
    return code, out, err


AREAS: dict[str, Any] = {
    "name": "Example-Project",
    "structureType": "area",
    "path": "\\Example-Project\\Area",
    "children": [
        {
            "name": "Planner",
            "path": "\\Example-Project\\Area\\Planner",
            "children": [{"name": "Routes", "path": "\\Example-Project\\Area\\Planner\\Routes"}],
        },
        {"name": "Viewer", "path": "\\Example-Project\\Area\\Viewer"},
    ],
}


class Areas:
    """Stands in for the server where a command reads the project's area tree."""

    asked: list[str] = []

    def __init__(self, collection: str, token: str) -> None:
        self.token = token

    def areas(self, project: str) -> dict[str, Any]:
        Areas.asked.append(project)
        return AREAS


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> type[Areas]:
    from cmkit.release import command

    Areas.asked = []
    monkeypatch.setattr(command, "Client", Areas)
    monkeypatch.setenv("CM_TOKEN", "t")
    return Areas


def test_a_repository_table_gives_its_area_and_a_table_with_none_gives_a_blank(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(
        WITH_AREA + '[code.repositories."Viewer"]\nintegration_branch = "main"\n'
        '[code]\ndefault = "Example-Project"\n'
    )
    found = settings_module.load(tmp_path)
    assert found.area_of("example-project") == PLANNER
    assert (found.area_of("Viewer"), found.area_of("Absent")) == ("", "")


def test_an_area_line_that_is_not_text_is_refused(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(NO_AREA + "area = 4\n")
    with pytest.raises(settings_module.BadSettingsFile, match=r"Example-Project\.area has to be"):
        settings_module.load(tmp_path)


def test_the_audit_holds_a_release_to_the_planned_changes_of_its_repositorys_area(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=WITH_AREA)
    planned(
        tmp_path,
        {216: "Example-Project\\Viewer", 222: PLANNER, 223: PLANNER + "\\Routes"},
    )
    code, out, _ = run(tmp_path, capsys, "release", "audit", ER, "--iteration", INCREMENT)
    assert code == 0 and "Plan:" not in out
    scope = f"Plan scope: iteration {INCREMENT}; planned, not delivered for area {PLANNER} alone"
    assert scope in out.splitlines()
    code, out, _ = run(
        tmp_path, capsys, "release", "audit", ER, "--iteration", INCREMENT, as_json=True
    )
    data = json.loads(out)
    assert (code, data["plan"], data["area"]) == (0, [], PLANNER)
    assert json.loads(Path(data["evidence"]).read_text())["area"] == PLANNER


def test_a_planned_change_of_the_repositorys_area_that_no_release_has_reads_planned_not_delivered(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=WITH_AREA)
    planned(tmp_path, {216: PLANNER, 222: PLANNER, 223: PLANNER})
    code, out, _ = run(
        tmp_path, capsys, "release", "audit", ER, "--iteration", INCREMENT, as_json=True
    )
    assert code == 1 and json.loads(out)["plan"] == ["planned, not delivered: 216"]


def test_a_change_the_release_delivers_that_the_iteration_plans_in_another_area_reads_planned(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=WITH_AREA)
    planned(tmp_path, {222: PLANNER, 223: "Example-Project\\Viewer"})
    code, out, _ = run(
        tmp_path, capsys, "release", "audit", ER, "--iteration", INCREMENT, as_json=True
    )
    assert code == 0 and json.loads(out)["plan"] == []


def test_a_change_the_release_delivers_from_another_iteration_reads_delivered_not_planned(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=WITH_AREA)
    planned(tmp_path, {222: PLANNER})
    code, out, _ = run(
        tmp_path, capsys, "release", "audit", ER, "--iteration", INCREMENT, as_json=True
    )
    assert code == 1 and json.loads(out)["plan"] == ["delivered, not planned: 223"]


def test_the_audit_of_a_repository_with_no_area_line_says_the_plan_is_the_whole_iterations(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    planned(tmp_path, {216: "Example-Project\\Viewer", 222: PLANNER, 223: PLANNER})
    code, out, _ = run(tmp_path, capsys, "release", "audit", ER, "--iteration", INCREMENT)
    lines = out.splitlines()
    assert code == 1 and "Plan: planned, not delivered: 216" in lines
    scope = f"Plan scope: the whole iteration {INCREMENT}; Example-Project has no area line"
    assert scope in lines
    code, out, _ = run(
        tmp_path, capsys, "release", "audit", ER, "--iteration", INCREMENT, as_json=True
    )
    assert json.loads(out)["area"] is None


def test_the_audit_with_no_iteration_shows_no_plan_scope(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=WITH_AREA)
    _, out, _ = run(tmp_path, capsys, "release", "audit", ER)
    assert "Plan scope" not in out


def test_release_problems_declares_the_problems_of_its_repositorys_area_where_none_is_given(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], server: type[Areas]
) -> None:
    loaded(tmp_path, tags=True, workspace=WITH_AREA)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE work_item SET area_path = 'Example-Project\\Viewer'")
        db.execute("UPDATE work_item SET area_path = ? WHERE id = 221", (PLANNER,))
        db.commit()
    code, out, _ = run(tmp_path, capsys, "release", "problems", ER, "--dry-run", as_json=True)
    data = json.loads(out)
    assert code == 0 and data["area"] == PLANNER
    assert [p["Work item"] for p in data["problems"]] == [221]
    code, out, _ = run(tmp_path, capsys, "release", "problems", ER, "--dry-run")
    assert f"Problems of {ER} to declare, area {PLANNER}, as open on" in out


def test_release_problems_of_a_repository_with_no_area_line_declares_each_areas_problems(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    code, out, _ = run(tmp_path, capsys, "release", "problems", ER, "--dry-run", as_json=True)
    data = json.loads(out)
    assert code == 0 and "area" not in data and len(data["problems"]) > 1


def test_the_area_paths_of_a_tree_are_the_projects_name_then_each_level() -> None:
    from cmkit.release import baseline

    assert baseline.area_paths(AREAS) == [
        "Example-Project",
        "Example-Project\\Planner",
        "Example-Project\\Planner\\Routes",
        "Example-Project\\Viewer",
    ]


def test_an_area_the_tree_has_is_known_whatever_its_capitals_and_another_is_not() -> None:
    from cmkit.release import baseline

    paths = baseline.area_paths(AREAS)
    assert baseline.known_area(paths, "example-project\\planner\\routes\\")
    assert not baseline.known_area(paths, "Planner")
    assert not baseline.known_area(paths, "Example-Project\\Plan")


def test_release_problems_refuses_an_area_the_project_does_not_have_and_declares_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], server: type[Areas]
) -> None:
    from cmkit.release import baseline

    loaded(tmp_path, tags=True, workspace=NO_AREA)
    for dry in ([], ["--dry-run"]):
        code, out, err = run(
            tmp_path, capsys, "release", "problems", ER, "--area", "Example-Project\\Nowhere", *dry
        )
        assert (code, out) == (2, "")
        assert err.startswith("The project Example-Project has no area Example-Project\\Nowhere;")
    assert baseline.declaration(tmp_path, ER) is None and server.asked == ["Example-Project"] * 2


def test_release_problems_refuses_the_settings_files_area_where_the_project_has_none_such(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], server: type[Areas]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA + "area = 'Example-Project\\Gone'\n")
    code, _, err = run(tmp_path, capsys, "release", "problems", ER)
    assert code == 2 and "has no area Example-Project\\Gone" in err


def test_release_problems_with_an_area_the_project_has_declares(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], server: type[Areas]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    code, out, _ = run(tmp_path, capsys, "release", "problems", ER, "--area", "example-project")
    assert code == 0 and f"Problems of {ER} declared, area example-project, as open on" in out


def test_release_problems_with_an_area_and_no_token_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    loaded(tmp_path, tags=True, workspace=WITH_AREA)
    monkeypatch.delenv("CM_TOKEN", raising=False)
    code, _, err = run(tmp_path, capsys, "release", "problems", ER)
    assert code == 2 and err.startswith("Environment variable CM_TOKEN is not set")


def test_release_problems_with_no_area_asks_the_server_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], server: type[Areas]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    code, _, _ = run(tmp_path, capsys, "release", "problems", ER)
    assert code == 0 and server.asked == []


def test_reading_a_declaration_back_asks_the_server_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], server: type[Areas]
) -> None:
    loaded(tmp_path, tags=True, workspace=WITH_AREA)
    run(tmp_path, capsys, "release", "problems", ER)
    server.asked.clear()
    code, out, _ = run(tmp_path, capsys, "release", "problems", ER)
    assert code == 0 and server.asked == []
    assert out.startswith(f"{ER} declared its problems of area {PLANNER} on ")


def test_a_declaration_made_again_takes_the_place_of_the_earlier_which_stays_withdrawn(
    tmp_path: Path,
) -> None:
    from cmkit.release import baseline

    settings = loaded(tmp_path, tags=True, workspace=NO_AREA)
    first = baseline.declare(settings, tmp_path, ER, "2026-10-12T10:00:00Z", False)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE work_item SET area_path = ? WHERE id = 221", (PLANNER,))
        db.commit()
    again = baseline.Again("Jem", "The first one listed the viewer's problems")
    dry = baseline.declare(settings, tmp_path, ER, "2026-10-13T10:00:00Z", True, PLANNER, again)
    assert dry.recorded and baseline.declaration(tmp_path, ER).number == 1  # type: ignore[union-attr]
    made = baseline.declare(settings, tmp_path, ER, "2026-10-13T10:00:00Z", False, PLANNER, again)
    assert (made.recorded, made.number, made.area) == (True, 2, PLANNER)
    assert [p.number for p in made.problems] == [221] and len(first.problems) > 1
    standing = baseline.declaration(tmp_path, ER)
    assert standing is not None and (standing.number, standing.area) == (2, PLANNER)
    assert [p.number for p in standing.problems] == [221]
    assert standing.withdrawn == [
        baseline.Withdrawn(
            1,
            first.day,
            len(first.problems),
            "Jem",
            "2026-10-13T10:00:00Z",
            "The first one listed the viewer's problems",
        )
    ]
    with store.connect(tmp_path) as db:
        kept = db.execute(
            "SELECT COUNT(*) FROM declared_problem WHERE tag = ? AND declaration = 1", (ER,)
        ).fetchone()[0]
    assert kept == len(first.problems)


def test_a_release_with_no_declaration_cannot_declare_again(tmp_path: Path) -> None:
    from cmkit.release import baseline

    settings = loaded(tmp_path, tags=True, workspace=NO_AREA)
    with pytest.raises(baseline.NoDeclaration, match=f"{ER} has no declaration to make again"):
        baseline.declare(
            settings, tmp_path, ER, "2026-10-13T10:00:00Z", False, None, baseline.Again("J", "r")
        )


def test_a_store_with_a_declaration_of_an_earlier_kit_keeps_it_as_the_first(
    tmp_path: Path,
) -> None:
    import sqlite3

    from cmkit.release import baseline

    settings = loaded(tmp_path, tags=True, workspace=NO_AREA)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("DROP TABLE problem_declaration")
        db.execute("DROP TABLE declared_problem")
        db.execute(
            "CREATE TABLE problem_declaration (tag TEXT, declared_on TEXT, source TEXT,"
            " recorded_at TEXT, problems INTEGER, PRIMARY KEY (tag))"
        )
        db.execute(
            "CREATE TABLE declared_problem (tag TEXT, work_item_id INTEGER, type TEXT,"
            " title TEXT, state TEXT, category TEXT, PRIMARY KEY (tag, work_item_id))"
        )
        db.execute(
            "INSERT INTO problem_declaration VALUES (?, '2026-10-11', 'tagged', 'T', 1)", (ER,)
        )
        db.execute("INSERT INTO declared_problem VALUES (?, 221, 'Bug', 'Old', 'New', '')", (ER,))
        db.execute("DROP TABLE kit_migration")
        db.execute("PRAGMA user_version = 1")
    store.upgrade(tmp_path, dry_run=False)
    held = baseline.declaration(tmp_path, ER)
    assert held is not None and (held.number, [p.number for p in held.problems]) == (1, [221])
    made = baseline.declare(
        settings, tmp_path, ER, "2026-10-13T10:00:00Z", False, None, baseline.Again("Jem", "r")
    )
    assert made.number == 2 and [w.number for w in made.withdrawn] == [1]


def test_release_problems_again_needs_who_and_why(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    run(tmp_path, capsys, "release", "problems", ER)
    code, _, err = run(tmp_path, capsys, "release", "problems", ER, "--again")
    assert code == 2 and err.startswith("Give --by and --reason with --again")
    code, _, err = run(tmp_path, capsys, "release", "problems", ER, "--by", "Jem")
    assert code == 2 and err.startswith("--by and --reason go with --again")


def test_release_problems_again_declares_anew_and_the_read_back_names_the_earlier(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    run(tmp_path, capsys, "release", "problems", ER)
    again = ["release", "problems", ER, "--again", "--by", "Jem", "--reason", "Wrong day"]
    code, out, _ = run(tmp_path, capsys, *again, "--dry-run")
    assert code == 0 and out.splitlines()[0].startswith(f"Problems of {ER} to declare again,")
    assert out.splitlines()[-1] == "Dry run: nothing written"
    code, out, _ = run(tmp_path, capsys, *again)
    lines = out.splitlines()
    assert code == 0 and lines[0].startswith(f"Problems of {ER} declared again, as open on ")
    assert any(
        line.startswith("Declaration 1 of ") and line.endswith("withdrawn by Jem: Wrong day")
        for line in lines
    )
    code, out, _ = run(tmp_path, capsys, "release", "problems", ER, as_json=True)
    data = json.loads(out)
    assert (data["declaration"], data["recorded"]) == (2, False)
    assert [(w["number"], w["withdrawn_by"]) for w in data["withdrawn"]] == [(1, "Jem")]
    code, out, _ = run(tmp_path, capsys, "release", "problems", ER)
    assert any(line.startswith("Declaration 1 of ") for line in out.splitlines())


SCANS = "Tool,Category,Findings,Scanned On\nStatic scan,I,{count},2026-10-10\n"
EXCEPTION = ("release", "exception", ER, "--by", "Jem", "--reference", "Report 14")


def scans(folder: Path, capsys: pytest.CaptureFixture[str], count: int) -> None:
    """Load a scans sheet with the count of findings in category I for the release."""
    (folder / "scans.csv").write_text(SCANS.format(count=count))
    run(folder, capsys, "release", "scans", ER, str(folder / "scans.csv"))


def excepted(folder: Path) -> int:
    """Return the count of scan exceptions the store has for the release."""
    with store.connect(folder) as db:
        found = db.execute(
            "SELECT COUNT(*) FROM release_decision WHERE tag = ? AND kind = 'scan exception'",
            (ER,),
        ).fetchone()
    return int(found[0])


def test_an_exception_for_a_release_whose_scans_are_not_loaded_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    for dry in ([], ["--dry-run"]):
        code, out, err = run(tmp_path, capsys, *EXCEPTION, *dry)
        assert (code, out) == (2, "")
        assert err.startswith(f"The Scans row of {ER} reads not loaded;")
        assert "an exception is for a release whose scans read blocked" in err
    assert excepted(tmp_path) == 0


def test_an_exception_for_a_release_whose_scans_read_clear_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    scans(tmp_path, capsys, 0)
    code, _, err = run(tmp_path, capsys, *EXCEPTION)
    assert code == 2 and err.startswith(f"The Scans row of {ER} reads clear;")
    assert excepted(tmp_path) == 0


def test_an_exception_for_a_release_whose_scans_read_blocked_is_recorded(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    scans(tmp_path, capsys, 2)
    code, out, _ = run(tmp_path, capsys, *EXCEPTION, "--dry-run")
    assert code == 0 and excepted(tmp_path) == 0 and "Dry run: nothing written" in out
    code, out, _ = run(tmp_path, capsys, *EXCEPTION)
    assert (code, out.strip()) == (0, f"Scan exception for {ER} recorded, by Jem")
    assert excepted(tmp_path) == 1


def test_a_second_exception_takes_the_place_of_the_first_while_the_findings_still_block(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    scans(tmp_path, capsys, 2)
    run(tmp_path, capsys, *EXCEPTION)
    code, _, _ = run(tmp_path, capsys, *EXCEPTION[:-1], "Report 15")
    with store.connect(tmp_path) as db:
        kept = db.execute(
            "SELECT text FROM release_decision WHERE tag = ? AND kind = 'scan exception'", (ER,)
        ).fetchall()
    assert code == 0 and kept == [("Report 15",)]


def test_an_exception_whose_findings_a_later_load_cleared_cannot_be_recorded_again(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loaded(tmp_path, tags=True, workspace=NO_AREA)
    scans(tmp_path, capsys, 2)
    run(tmp_path, capsys, *EXCEPTION)
    scans(tmp_path, capsys, 0)
    code, _, err = run(tmp_path, capsys, *EXCEPTION)
    assert code == 2 and err.startswith(f"The Scans row of {ER} reads clear;")


def test_the_refusal_of_an_exception_says_what_to_do_for_each_reading_of_the_scans() -> None:
    from cmkit.release import shipping

    assert shipping.refusal("T", "blocked") == shipping.refusal("T", "exception") == ""
    assert shipping.refusal("T", "not loaded").endswith("load the scans with cm release scans")
    assert shipping.refusal("T", "clear").endswith("no finding of T blocks it")
