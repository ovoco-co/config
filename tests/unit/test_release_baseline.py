from datetime import date
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.governance import approvals, commands, confirmation, findings
from cmkit.release import baseline, shipping
from cmkit.store import store
from tests.unit.status_store import ER, FR, loaded, set_moment


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    s = loaded(tmp_path, tags=True)
    for loader in ("work-items", "code", "tags"):
        set_moment(tmp_path, loader, "2026-10-11T08:00:00Z")
    return s


def states(rows: list[dict[str, object]]) -> dict[object, object]:
    return {r["Check"]: r["State"] for r in rows}


# T001 and T002: the confirmation


def test_a_release_that_may_not_ship_is_not_confirmed_and_one_that_may_is(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    with pytest.raises(baseline.Refused, match="may not ship: 5 findings open or overdue"):
        confirmation.confirm(
            ready, tmp_path, FR, "Jem", "Audit clean", "2026-10-12T09:00:00Z", False
        )
    assert states(shipping.status(ready, tmp_path, FR))["Baseline"] == "not confirmed"
    confirmation.confirm(ready, tmp_path, ER, "Jem", "Audit clean", "2026-10-12T09:00:00Z", True)
    assert baseline.confirmation(tmp_path, ER).state == "not confirmed"
    commit = confirmation.confirm(
        ready, tmp_path, ER, "Jem", "Audit clean", "2026-10-12T09:00:00Z", False
    )
    found = baseline.confirmation(tmp_path, ER)
    assert (found.state, found.by, found.at, found.commit) == (
        "confirmed",
        "Jem",
        "2026-10-12T09:00:00Z",
        commit,
    )
    row = next(r for r in shipping.status(ready, tmp_path, ER) if r["Check"] == "Baseline")
    assert row == {
        "Check": "Baseline",
        "State": "confirmed",
        "Detail": "by Jem at 2026-10-12T09:00:00Z: Audit clean",
    }


def test_a_confirmation_reads_withdrawn_once_the_tag_names_another_commit(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    confirmation.confirm(ready, tmp_path, ER, "Jem", "Audit clean", "2026-10-12T09:00:00Z", False)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE tag SET commit_id = ? WHERE name = ?", ("f" * 40, ER))
        db.commit()
    rows = shipping.status(ready, tmp_path, ER)
    assert states(rows)["Baseline"] == "withdrawn"
    assert shipping.blocked(rows)


def test_a_release_not_confirmed_stops_its_status_and_its_promotion(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    assert shipping.blocked(shipping.status(ready, tmp_path, ER))
    with pytest.raises(baseline.Refused, match=f"The baseline of {ER} is not confirmed"):
        baseline.require_confirmed(tmp_path, ER)
    confirmation.confirm(ready, tmp_path, ER, "Jem", "Audit clean", "2026-10-12T09:00:00Z", False)
    baseline.require_confirmed(tmp_path, ER)
    assert not shipping.blocked(shipping.status(ready, tmp_path, ER))


def test_the_approvals_list_each_confirmation(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    confirmation.confirm(ready, tmp_path, ER, "Jem", "Audit clean", "2026-10-12T09:00:00Z", False)
    rows = approvals.rows(ready, tmp_path, "baseline confirmed")
    assert rows == [
        {
            "Kind": "baseline confirmed",
            "Item": ER,
            "Approved by": "Jem",
            "Approved at": "2026-10-12T09:00:00Z",
        }
    ]
    assert "baseline confirmed" in commands.APPROVAL_KINDS
    assert findings.rows(ready, tmp_path, ER, None).may_ship


# T003: the problems open on the release's day


def revision(
    number: int,
    rev: int,
    changed: str,
    kind: str = "Bug",
    state: str = "Active",
    category: str = "InProgress",
    change_type: str | None = None,
    duplicate_of: int | None = None,
) -> baseline.ProblemRevision:
    return baseline.ProblemRevision(
        number, rev, kind, f"Item {number}", state, category, changed, change_type, duplicate_of
    )


def test_the_problems_are_the_open_bugs_and_dr_features_on_the_day_and_duplicates_apart() -> None:
    revisions = [
        revision(1, 1, "2026-10-01T09:00:00Z", state="New", category="Proposed"),
        revision(1, 2, "2026-10-05T09:00:00Z", state="Resolved", category="Resolved"),
        revision(2, 1, "2026-10-01T09:00:00Z"),
        revision(2, 2, "2026-10-09T09:00:00Z", state="Closed", category="Completed"),
        revision(
            3, 1, "2026-10-02T09:00:00Z", "Feature", "Active", "InProgress", "DR Preventative"
        ),
        revision(4, 1, "2026-10-02T09:00:00Z", "Feature", "Active", "InProgress", "ER Perfective"),
        revision(5, 1, "2026-10-02T09:00:00Z", "Feature", "Active", "InProgress"),
        revision(6, 1, "2026-10-03T09:00:00Z", duplicate_of=1),
        revision(7, 1, "2026-10-11T09:00:00Z"),
        revision(2, 3, "2026-10-12T09:00:00Z", state="Active", category="InProgress"),
    ]
    problems, duplicates = baseline.open_problems(
        revisions, date(2026, 10, 10), ["Bug"], {"DR Preventative"}
    )
    assert [(p.number, p.state, p.category) for p in problems] == [
        (1, "Resolved", ""),
        (3, "Active", "DR"),
    ]
    assert duplicates == [6]


# T004: the declaration

CATEGORIES = '[intake]\ncategory_field = "CR Type"\n[intake.categories]\n"DR Preventative" = "DR"\n'


def added(folder: Path, rows: list[tuple[object, ...]]) -> None:
    with store.connect(folder) as db:
        db.executemany(
            "INSERT INTO work_item (id, rev, type, title, state, state_category, changed,"
            " change_type, duplicate_of) VALUES (?,?,?,?,?,?,?,?,?)",
            rows,
        )
        db.commit()


@pytest.fixture
def stocked(tmp_path: Path) -> settings_module.Settings:
    from tests.unit.status_store import WORKSPACE

    s = loaded(tmp_path, tags=True, workspace=WORKSPACE + CATEGORIES)
    for loader in ("work-items", "code", "tags"):
        set_moment(tmp_path, loader, "2026-10-11T08:00:00Z")
    added(
        tmp_path,
        [
            (901, 1, "Bug", "Late fix", "Active", "InProgress", "2026-10-08T09:00:00Z", None, None),
            (
                902,
                1,
                "Feature",
                "DR one",
                "Active",
                "InProgress",
                "2026-10-08T09:00:00Z",
                "DR Preventative",
                None,
            ),
            (
                903,
                1,
                "Feature",
                "ER one",
                "Active",
                "InProgress",
                "2026-10-08T09:00:00Z",
                "ER Perfective",
                None,
            ),
            (904, 1, "Bug", "Again", "New", "Proposed", "2026-10-08T09:00:00Z", None, 221),
            (905, 1, "Bug", "Done", "Closed", "Completed", "2026-10-09T09:00:00Z", None, None),
        ],
    )
    return s


def test_a_confirmed_release_declares_its_open_problems_once_and_reads_each_state_now(
    stocked: settings_module.Settings, tmp_path: Path
) -> None:
    confirmation.confirm(stocked, tmp_path, ER, "Jem", "Audit clean", "2026-10-12T09:00:00Z", False)
    dry = baseline.declare(stocked, tmp_path, ER, "2026-10-12T10:00:00Z", True)
    assert dry.recorded and baseline.declaration(tmp_path, ER) is None
    made = baseline.declare(stocked, tmp_path, ER, "2026-10-12T10:00:00Z", False)
    assert (made.day, made.source) == ("2026-10-12", "baseline confirmed")
    assert [(p.number, p.state, p.category) for p in made.problems] == [
        (221, "New", ""),
        (222, "Approved", ""),
        (901, "Active", ""),
        (902, "Active", "DR"),
    ]
    assert made.duplicates == [904]
    added(
        tmp_path,
        [(901, 2, "Bug", "Late fix", "Closed", "Completed", "2026-10-14T09:00:00Z", None, None)],
    )
    again = baseline.declare(stocked, tmp_path, ER, "2026-10-15T10:00:00Z", False)
    assert not again.recorded and again.day == "2026-10-12"
    assert [p.number for p in again.problems] == [221, 222, 901, 902]
    assert again.now[901] == "Closed" and [p.state for p in again.problems][2] == "Active"
    row = next(r for r in shipping.status(stocked, tmp_path, ER) if r["Check"] == "Problems")
    assert row == {"Check": "Problems", "State": "declared", "Detail": "4 on 2026-10-12"}


def test_a_release_never_confirmed_declares_on_its_tags_day(
    stocked: settings_module.Settings, tmp_path: Path
) -> None:
    made = baseline.declare(stocked, tmp_path, FR, "2026-10-12T10:00:00Z", False)
    assert (made.day, made.source) == ("2026-10-11", "tagged")


# T001, T002, and T004: the commands


def cm(folder: Path, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    from cmkit import cli

    code = cli.main(["--workspace", str(folder), *argv])
    out, err = capsys.readouterr()
    return code, out, err


def test_the_commands_confirm_declare_and_promote_in_order(
    stocked: settings_module.Settings, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = cm(tmp_path, capsys, "release", "confirm", FR, "--by", "Jem", "--reason", "x")
    assert code == 1 and out.startswith(f"{FR} may not ship: 5 findings open or overdue")
    code, out, _ = cm(tmp_path, capsys, "release", "promote", ER, "--by", "Fen", "--decision", "Go")
    assert (code, out.strip()) == (
        1,
        f"The baseline of {ER} is not confirmed; confirm it with cm release confirm first",
    )
    code, out, _ = cm(
        tmp_path, capsys, "release", "confirm", ER, "--by", "Jem", "--reason", "Clean"
    )
    assert code == 0 and out.startswith(f"Baseline of {ER} confirmed, by Jem, at commit ")
    code, out, _ = cm(tmp_path, capsys, "release", "problems", ER)
    lines = out.splitlines()
    assert code == 0 and lines[0].startswith(f"Problems of {ER} declared, as open on ")
    assert lines[1] == "Problems: 4"
    assert "Duplicates left out: 904" in lines
    code, out, _ = cm(tmp_path, capsys, "release", "problems", ER)
    assert code == 0 and out.splitlines()[0].startswith(f"{ER} declared its problems on ")
    assert "State now" in out
    code, out, _ = cm(tmp_path, capsys, "release", "promote", ER, "--by", "Fen", "--decision", "Go")
    assert code == 0
    code, _, err = cm(tmp_path, capsys, "release", "problems", "v9")
    assert code == 2 and "Tag v9 is not in the store" in err


def test_a_store_made_before_the_confirmation_gains_its_column_and_tables(
    stocked: settings_module.Settings, tmp_path: Path
) -> None:
    import sqlite3

    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("DROP TABLE problem_declaration")
        db.execute("DROP TABLE declared_problem")
        db.execute("ALTER TABLE release_decision DROP COLUMN commit_id")
    assert baseline.confirmation(tmp_path, ER).state == "not confirmed"
    assert baseline.declaration(tmp_path, ER) is None
    confirmation.confirm(stocked, tmp_path, ER, "Jem", "Clean", "2026-10-12T09:00:00Z", False)
    assert baseline.declare(stocked, tmp_path, ER, "2026-10-12T10:00:00Z", False).recorded


def test_a_declaration_with_an_area_lists_the_problems_of_that_area_and_under_it(
    stocked: settings_module.Settings, tmp_path: Path
) -> None:
    with store.connect(tmp_path) as db:
        db.execute("UPDATE work_item SET area_path = 'Demo\\Planner' WHERE id = 221")
        db.execute("UPDATE work_item SET area_path = 'Demo\\Planner\\Routes' WHERE id = 901")
        db.execute("UPDATE work_item SET area_path = 'Demo\\Planner2' WHERE id = 902")
        db.execute("UPDATE work_item SET area_path = 'Demo\\Planner' WHERE id = 904")
        db.commit()
    made = baseline.declare(
        stocked, tmp_path, ER, "2026-10-12T10:00:00Z", True, area="demo\\planner"
    )
    assert [p.number for p in made.problems] == [221, 901] and made.duplicates == [904]
    assert [p.number for p in baseline.declare(stocked, tmp_path, ER, "T", True).problems] == [
        221,
        222,
        901,
        902,
    ]


def test_release_problems_takes_an_area_and_names_it(
    stocked: settings_module.Settings,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cmkit import cli
    from cmkit.release import command

    class Server:
        def __init__(self, collection: str, token: str) -> None:
            self.collection = collection

        def areas(self, project: str) -> dict[str, object]:
            return {"name": "Demo", "children": [{"name": "Nowhere"}]}

    monkeypatch.setattr(command, "Client", Server)
    monkeypatch.setenv("CM_TOKEN", "t")

    code = cli.main(
        [
            "--workspace",
            str(tmp_path),
            "release",
            "problems",
            ER,
            "--area",
            "Demo\\Nowhere",
            "--dry-run",
        ]
    )
    out = capsys.readouterr().out
    assert code == 0 and f"Problems of {ER} to declare, area Demo\\Nowhere, as open on" in out
    assert "Problems: none open on" in out
