"""The governance measures: the flags the kit keeps, and the counts of a release and a trend."""

from pathlib import Path

import pytest

from cmkit.change import listing
from cmkit.governance import acceptance, measures
from cmkit.governance.acceptance import Fields
from cmkit.record import store
from tests.unit.status_store import ER, FR, loaded

LINE = listing.Line("Example-Project", "DevMaster")

FIELDS = Fields("minor", "seen", "not linked", "link them", "Dana Lead", "2026-11-30")
DIRECT = "6bc31dc5"


def test_a_flag_is_kept_from_the_first_judgment_and_settled_when_it_passes(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    rows = listing.rows(s, tmp_path)
    with store.connect(tmp_path) as db:
        measures.note(db, LINE, rows, "2026-10-12T00:00:00Z")
        measures.note(db, LINE, rows, "2026-10-13T00:00:00Z")
        first = db.execute(
            "SELECT first_flagged_at, first_status, settled_at FROM commit_flag"
            " WHERE commit_id LIKE ?",
            (f"{DIRECT}%",),
        ).fetchone()
    assert first == ("2026-10-12T00:00:00Z", "unauthorized", None)
    acceptance.propose(s, tmp_path, [DIRECT], FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief", "", "2026-10-15T00:00:00Z", False)
    with store.connect(tmp_path) as db:
        settled = db.execute(
            "SELECT settled_at, settled_as FROM commit_flag WHERE commit_id LIKE ?",
            (f"{DIRECT}%",),
        ).fetchone()
    assert settled == ("2026-10-15T00:00:00Z", "accepted")


def test_the_measures_of_a_release_count_its_commits_settling_acceptances_and_findings(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        measures.note(
            db,
            LINE,
            listing.rows(s, tmp_path),
            "2026-10-11T00:00:00Z",
        )
    acceptance.propose(s, tmp_path, [DIRECT], FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief", "", "2026-10-13T00:00:00Z", False)
    found = dict((r["Measure"], r["Count"]) for r in measures.release(s, tmp_path, FR))
    assert "accepted 1" in found["Commits"] and "unlinked 2" in found["Commits"]
    assert found["Days to settle"] == "mean 2.0, longest 2.0, 1 settled, 4 not settled"
    assert found["Corrected"] == "0"
    assert found["Acceptances"] == "minor approved 1; corrective actions open 1, closed 0"
    assert found["Findings"] == "open 4, accepted 0, resolved 0"
    assert found["Report days"] == "0"


def test_the_report_days_are_the_period_days_between_the_two_releases(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE tag SET tagged_at = '2026-10-01T00:00:00Z' WHERE name = ?", (ER,))
        db.execute("UPDATE tag SET tagged_at = '2026-10-20T00:00:00Z' WHERE name = ?", (FR,))
    acceptance.propose(
        s, tmp_path, [], FIELDS, "Dana Lead", "2026-10-15T00:00:00Z", False, "2026-10-25",
        "2026-10-15",
    )  # fmt: skip
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief", "", "T2", False)
    found = dict((r["Measure"], r["Count"]) for r in measures.release(s, tmp_path, FR))
    assert found["Report days"] == "6"


def test_the_trend_gives_each_release_with_the_mean_and_spread(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    rows = measures.trend(s, tmp_path)
    assert [(r["Release"], r["Flagged"], r["Findings"]) for r in rows] == [
        ("scratch", "1", "1"),
        (ER, "0", "0"),
        (FR, "5", "5"),
        ("Mean", "2.0", "2.0"),
        ("Standard deviation", "2.6", "2.6"),
    ]


def test_the_command_prints_the_measures_and_the_trend(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    loaded(tmp_path, tags=True)
    base = ["--workspace", str(tmp_path), "governance", "measures"]
    assert cli.main([*base, FR]) == 0
    out = capsys.readouterr().out
    assert out.splitlines()[0] == f"Governance measures of {FR} since {ER}"
    assert "Do commits arrive under approved changes?" in out
    assert cli.main([*base, "--trend"]) == 0
    assert "Standard deviation" in capsys.readouterr().out
    assert cli.main(base) == 2
    assert "Give a tag or --trend" in capsys.readouterr().err
