"""The governance controls on the test project: a run accepted, a period, and a close."""

import json
import os
from datetime import date, timedelta
from pathlib import Path

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from cmkit.ado import Client
from cmkit.change import listing
from cmkit.governance import acceptance, close, findings, settle
from cmkit.pipeline import gate
from cmkit.record import store

pytestmark = pytest.mark.integration

FIELDS = acceptance.Fields(
    classification="minor",
    justification="The rehearsal commits came before the team linked its pull requests",
    cause="Pull requests completed before the rule was in use",
    action="Link each pull request before completing it",
    owner="Dana Lead",
    due=(date.today() + timedelta(days=30)).isoformat(),
)
RELEASE = "Release-1.0"


def cm(folder: Path, *args: str) -> int:
    return cli.main(["--workspace", str(folder), *args])


@pytest.fixture(scope="module")
def lead(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("lead")
    source = Path(os.environ["CM_TEST_WORKSPACE"]) / "settings.toml"
    (folder / "settings.toml").write_text(source.read_text())
    assert cm(folder, "record", "create") == 0
    assert cm(folder, "record", "load", "work-items") in (0, 1)
    assert cm(folder, "record", "load", "code") == 0
    assert cm(folder, "record", "load", "tags") in (0, 1)
    return folder


def client(s: settings_module.Settings) -> Client:
    collection, _ = s.require_work_tracking()
    return Client(collection, os.environ[s.token_variable])


def build_of(lead: Path, tmp_path: Path, s: settings_module.Settings) -> Path:
    """Make a build's folder with the lead's settings file and the decisions file it writes."""
    (tmp_path / "settings.toml").write_text((lead / "settings.toml").read_text())
    (tmp_path / "cm-decisions.json").write_text(settle.export(s, lead, "T").read_text())
    return tmp_path


def tip(s: settings_module.Settings, reader: Client) -> str:
    _, project = s.require_work_tracking()
    repository_id, _ = reader.repository(project, s.require_repository())
    return str(reader.commits(project, repository_id, s.integration_branch)[0]["commitId"])


def test_a_run_of_flagged_commits_accepted_as_one_lets_the_build_of_the_branch_pass(
    lead: Path, tmp_path: Path
) -> None:
    s = settings_module.load(lead)
    reader = client(s)
    flagged = [r["Commit"] for r in listing.rows(s, lead) if r["Status"] not in listing.PASSING]
    assert len(flagged) > 1
    with store.connect(lead) as db:
        wholes = [settle.matching(db, s.require_repository(), s.integration_branch, c)[0]
                  for c in (flagged[-1], flagged[0])]  # fmt: skip
    _, project = s.require_work_tracking()
    repository_id, _ = reader.repository(project, s.require_repository())
    run = acceptance.run(reader, project, repository_id, wholes[0], wholes[1])
    proposal = acceptance.propose(s, lead, run, FIELDS, "Dana Lead", "2026-10-31T00:00:00Z", False)
    assert sorted(r["Commit"] for r in proposal.rows) == sorted(flagged)
    assert len(run) > len(flagged)
    acceptance.decide(s, lead, proposal.id, "approved", "Chief Engineer", "", "T", False)
    build = build_of(lead, tmp_path, s)
    result = gate.run(settings_module.load(build), reader, build, tip(s, reader), True)
    assert (result.exit, result.flagged) == (0, [])
    assert f"  Acceptances: {proposal.id}" in result.decisions
    acceptance.withdraw(s, lead, proposal.id, "Dana Lead", "T", False)


def test_a_report_period_lets_the_build_pass_and_stop_stops_it(lead: Path, tmp_path: Path) -> None:
    s = settings_module.load(lead)
    reader = client(s)
    until = (date.today() + timedelta(days=1)).isoformat()
    proposal = acceptance.propose(s, lead, [], FIELDS, "Dana Lead", "T", False, until)
    acceptance.decide(s, lead, proposal.id, "approved", "Chief Engineer", "", "T", False)
    build = build_of(lead, tmp_path, s)
    built = tip(s, reader)
    result = gate.run(settings_module.load(build), reader, build, built, True)
    assert result.exit == 0 and result.reported == f"{proposal.id} until {until}"
    assert json.loads(result.evidence.read_text())["mode"] == "report"
    assert gate.run(settings_module.load(build), reader, build, built, True, stop=True).exit == 1
    acceptance.withdraw(s, lead, proposal.id, "Dana Lead", "T", False)


def test_a_closed_release_passes_its_commits_and_a_tag_that_moved_stops_the_build(
    lead: Path, tmp_path: Path
) -> None:
    s = settings_module.load(lead)
    reader = client(s)
    for row in findings.rows(s, lead, RELEASE, None).rows:
        findings.accept(
            s, lead, RELEASE, None, str(row["Commit"]), "Chief", "Rehearsal", "T", False
        )
    closed = close.close(s, lead, RELEASE, "Chief Engineer", "Audited", "minor", "T", False)
    assert closed.acceptance
    assert cm(lead, "record", "load", "code") == 0
    with store.connect(lead) as db:
        assert db.execute("SELECT COUNT(*) FROM closed_commit").fetchone()[0] > 6
    passes = tmp_path / "passes"
    passes.mkdir()
    build = build_of(lead, passes, s)
    result = gate.run(settings_module.load(build), reader, build, closed.commit, True)
    assert result.exit == 0 and result.closed_fault == ""
    with store.connect(lead) as db:
        db.execute(
            "UPDATE closed_release SET commit_id = ? WHERE tag = ?", (tip(s, reader), RELEASE)
        )
    moved = tmp_path / "moved"
    moved.mkdir()
    build_of(lead, moved, s)
    result = gate.run(settings_module.load(moved), reader, moved, closed.commit, True)
    assert result.exit == 1
    assert result.closed_fault.startswith(f"Closed release {RELEASE}: its tag marks")
