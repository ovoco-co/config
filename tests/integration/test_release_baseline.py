"""Confirms a release's baseline and declares its problems on a copy of the test project's store."""

import os
import shutil
from datetime import datetime
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.governance import approvals, confirmation, findings
from cmkit.release import baseline, shipping
from cmkit.store import store

pytestmark = pytest.mark.integration


@pytest.fixture
def copied(tmp_path: Path) -> tuple[settings_module.Settings, str]:
    """Copy the test workspace's settings file and store, and return its latest tag."""
    source = Path(os.environ["CM_TEST_WORKSPACE"])
    for name in ("settings.toml", "record.db"):
        shutil.copy(source / name, tmp_path / name)
    settings = settings_module.load(tmp_path)
    store.create(tmp_path)
    with store.connect(tmp_path) as db:
        found = db.execute("SELECT name FROM tag ORDER BY tagged_at DESC LIMIT 1").fetchone()
        # The copy starts with no confirmation or declaration, whatever a walk recorded.
        for table in ("release_decision", "problem_declaration", "declared_problem"):
            db.execute(f"DELETE FROM {table}")
        db.commit()
    if not found:
        pytest.skip("The test workspace's store has no tag")
    return settings, str(found[0])


def test_a_release_is_confirmed_once_it_may_ship_then_promoted_and_listed(
    copied: tuple[settings_module.Settings, str],
) -> None:
    settings, tag = copied
    folder = settings.folder
    report = findings.rows(settings, folder, tag, None)
    if not report.may_ship:
        with pytest.raises(baseline.Refused, match="may not ship"):
            confirmation.confirm(
                settings, folder, tag, "Lead", "Audit", "2026-10-28T20:00:00Z", False
            )
        for row in report.rows:
            findings.accept(
                settings, folder, tag, None, str(row["Commit"]), "Lead", "Seen", "T", False
            )
    with pytest.raises(baseline.Refused, match="not confirmed"):
        baseline.require_confirmed(folder, tag)
    confirmation.confirm(settings, folder, tag, "Lead", "Audit", "2026-10-28T20:00:00Z", False)
    baseline.require_confirmed(folder, tag)
    shipping.decide(
        settings, folder, tag, "promotion", "Owner", "Go", "2026-10-28T21:00:00Z", False
    )
    rows = {r["Check"]: r["State"] for r in shipping.status(settings, folder, tag)}
    assert (rows["Baseline"], rows["Promotion"]) == ("confirmed", "decided")
    kinds = {r["Kind"] for r in approvals.rows(settings, folder, None) if r["Item"] == tag}
    assert "baseline confirmed" in kinds


def test_the_declaration_lists_the_open_problems_on_the_day_and_stays_after_one_closes(
    copied: tuple[settings_module.Settings, str],
) -> None:
    settings, tag = copied
    folder = settings.folder
    made = baseline.declare(settings, folder, tag, "2026-10-28T20:00:00Z", False)
    day = made.day
    dr_types = {k for k, v in settings.categories.items() if v == "DR"}
    defects = {t.casefold() for t in settings.defect_types}
    expected = []
    with store.connect(folder) as db:
        latest: dict[int, tuple[object, ...]] = {}
        for row in db.execute(
            "SELECT id, rev, type, state_category, changed, change_type, duplicate_of"
            " FROM work_item ORDER BY id, rev"
        ):
            if (
                row[4]
                and datetime.fromisoformat(str(row[4]).replace("Z", "+00:00")).date().isoformat()
                <= day
            ):
                latest[int(row[0])] = row
    for number, row in sorted(latest.items()):
        kind, category, change_type, duplicate = row[2], row[3], row[5], row[6]
        is_problem = str(kind).casefold() in defects or change_type in dr_types
        if is_problem and category not in ("Completed", "Removed") and duplicate is None:
            expected.append(number)
    assert [p.number for p in made.problems] == expected
    if not made.problems:
        return
    closing = made.problems[0]
    with store.connect(folder) as db:
        rev = db.execute(
            "SELECT MAX(rev) FROM work_item WHERE id = ?", (closing.number,)
        ).fetchone()[0]
        db.execute(
            "INSERT INTO work_item (id, rev, type, title, state, state_category, changed)"
            " VALUES (?, ?, ?, ?, 'Closed', 'Completed', '2099-01-01T00:00:00Z')",
            (closing.number, int(rev) + 1, closing.kind, closing.title),
        )
        db.commit()
    again = baseline.declare(settings, folder, tag, "2026-10-29T20:00:00Z", False)
    assert not again.recorded and [p.number for p in again.problems] == expected
    assert again.now[closing.number] == "Closed" and again.problems[0].state == closing.state
