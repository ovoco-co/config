"""Acceptances: a commit or a run proposed with its fields, decided, withdrawn, and listed."""

import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.governance import acceptance, approvals, command, settle
from cmkit.governance.acceptance import Fields
from cmkit.pipeline import gate
from cmkit.store import store
from tests.fakes import FakeReader
from tests.unit.status_store import loaded

DIRECT = "6bc31dc5"
UNLINKED = "abfdd37c"
UNAPPROVED = "16861101"
AUTHORIZED = "5efa8722"
FIELDS = Fields(
    classification="minor",
    justification="The pull requests were merged before the team linked them",
    cause="The team did not yet link pull requests",
    action="Link each pull request before completing it",
    owner="Dana Lead",
    due="2026-11-30",
)


def status(folder: Path, settings: settings_module.Settings, short: str) -> str:
    return str(next(r["Status"] for r in listing.rows(settings, folder) if r["Commit"] == short))


def whole(short: str) -> str:
    return next(str(c["commitId"]) for c in FakeReader().code_commits if c["commitId"][:8] == short)


def test_a_proposed_acceptance_records_the_flagged_commits_and_changes_no_status(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    proposal = acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    assert proposal.id == "A-1"
    assert [r["Commit"] for r in proposal.rows] == [DIRECT]
    assert status(tmp_path, s, DIRECT) == "unauthorized"
    listed = json.loads(proposal.evidence.read_text())
    assert listed["acceptance"] == "A-1" and listed["commits"][0]["Status"] == "unauthorized"
    second = acceptance.propose(s, tmp_path, [whole(UNLINKED)], FIELDS, "Dana Lead", "T2", False)
    assert second.id == "A-2"


def test_a_run_keeps_its_flagged_commits_and_leaves_out_the_ones_that_pass(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    reader = FakeReader()
    run = acceptance.run(reader, "Demo-Project", "repo-id", whole("d4208c47"), whole(UNAPPROVED))
    assert [c[:8] for c in run] == [UNAPPROVED, AUTHORIZED, "8657b71b", "d4208c47"]
    proposal = acceptance.propose(s, tmp_path, run, FIELDS, "Dana Lead", "T1", False)
    assert [r["Commit"] for r in proposal.rows] == [UNAPPROVED, "d4208c47"]


def test_a_run_whose_from_commit_the_through_commit_does_not_reach_is_refused() -> None:
    with pytest.raises(settle.Refused, match="does not reach"):
        acceptance.run(FakeReader(), "P", "repo-id", whole(DIRECT), whole("d4208c47"))


def test_a_proposal_of_commits_that_all_pass_is_refused(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    with pytest.raises(settle.Refused, match="No commit of these needs an acceptance"):
        acceptance.propose(s, tmp_path, [whole(AUTHORIZED)], FIELDS, "Dana Lead", "T1", False)


def test_an_approved_acceptance_makes_its_commits_read_accepted(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief Engineer", "", "T2", False)
    assert status(tmp_path, s, DIRECT) == "accepted"
    acceptance.decide(s, tmp_path, "A-1", "closed", "Chief Engineer", "Action done", "T3", False)
    assert status(tmp_path, s, DIRECT) == "accepted"


def test_a_deferred_or_disapproved_acceptance_leaves_its_commits_flagged(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, tmp_path, "A-1", "deferred", "Chief Engineer", "", "T2", False)
    assert status(tmp_path, s, DIRECT) == "unauthorized"
    acceptance.decide(s, tmp_path, "A-1", "disapproved", "Chief Engineer", "No", "T3", False)
    assert status(tmp_path, s, DIRECT) == "unauthorized"
    with pytest.raises(settle.Refused, match="A-1 is disapproved"):
        acceptance.decide(s, tmp_path, "A-1", "approved", "Chief Engineer", "", "T4", False)
    again = acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T5", False)
    assert again.id == "A-2"


def test_the_approval_refuses_a_list_that_changed_since_the_proposal(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    acceptance.propose(s, tmp_path, [whole(UNAPPROVED)], FIELDS, "Dana Lead", "T1", False)
    with store.connect(tmp_path) as db:
        db.execute("UPDATE commit_acceptance SET status = 'unlinked'")
    with pytest.raises(settle.Refused, match=f"{UNAPPROVED} reads unapproved, proposed unlinked"):
        acceptance.decide(s, tmp_path, "A-1", "approved", "Chief Engineer", "", "T2", False)


def test_a_commit_an_approved_acceptance_covers_is_refused_naming_it(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief Engineer", "", "T2", False)
    with pytest.raises(settle.Refused, match=f"{DIRECT} is covered by A-1"):
        acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T3", False)


def test_a_withdrawal_keeps_the_record_and_the_commits_read_flagged_again(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief Engineer", "", "T2", False)
    acceptance.withdraw(s, tmp_path, "A-1", "Dana Lead", "T3", False)
    assert status(tmp_path, s, DIRECT) == "unauthorized"
    listed = acceptance.rows(s, tmp_path, "2026-11-01")
    assert (listed[0]["Acceptance"], listed[0]["Withdrawn by"]) == ("A-1", "Dana Lead")
    with pytest.raises(settle.Refused, match="A-1 is withdrawn"):
        acceptance.decide(s, tmp_path, "A-1", "approved", "Chief Engineer", "", "T4", False)


def test_an_open_action_past_its_due_day_reads_overdue_and_a_new_due_day_clears_it(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief Engineer", "", "T2", False)
    assert acceptance.rows(s, tmp_path, "2026-12-01")[0]["Action"] == "overdue"
    acceptance.reschedule(s, tmp_path, "A-1", "2026-12-15", "Chief Engineer", "T3", False)
    assert acceptance.rows(s, tmp_path, "2026-12-01")[0]["Action"] == "open"
    acceptance.decide(s, tmp_path, "A-1", "closed", "Chief Engineer", "Done", "T4", False)
    assert acceptance.rows(s, tmp_path, "2026-12-31")[0]["Action"] == "closed"


def test_the_listed_acceptance_gives_its_fields(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    assert acceptance.rows(s, tmp_path, "2026-11-01") == [
        {
            "Acceptance": "A-1",
            "Class": "minor",
            "Disposition": "proposed",
            "Covers": "1 commits",
            "Owner": "Dana Lead",
            "Due": "2026-11-30",
            "Action": "open",
            "Withdrawn by": "",
        }
    ]


def test_a_dry_run_writes_nothing(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    proposal = acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", True)
    assert proposal.id == "A-1" and acceptance.rows(s, tmp_path, "2026-11-01") == []


def test_a_commit_cm_kit_0_1_0_accepted_stays_accepted_and_is_withdrawn_kept(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    with store.connect(tmp_path) as db:
        db.execute(
            "INSERT INTO commit_acceptance (repository, branch, commit_id, accepted_by, reason,"
            " accepted_at)"
            " VALUES ('Example-Project', 'DevMaster', ?, 'Jem', 'seen', 'T0')",
            (whole(DIRECT),),
        )
    assert status(tmp_path, s, DIRECT) == "accepted"
    assert "Commits cm-kit 0.1.0 accepted on their own:" in command.settled(s, False)[1]
    acceptance.withdraw(s, tmp_path, DIRECT, "Dana Lead", "T1", False)
    assert status(tmp_path, s, DIRECT) == "unauthorized"
    with store.connect(tmp_path) as db:
        assert db.execute("SELECT withdrawn_by FROM commit_acceptance").fetchone()[0] == "Dana Lead"


def test_the_decisions_file_lists_the_approved_commits_with_their_acceptance(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    acceptance.propose(s, tmp_path, [whole(UNLINKED)], FIELDS, "Dana Lead", "T2", False)
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief Engineer", "", "T3", False)
    body = json.loads(settle.export(s, tmp_path, "T4").read_text())
    assert [(a["commit"][:8], a["acceptance"], a["by"]) for a in body["accepted"]] == [
        (DIRECT, "A-1", "Chief Engineer")
    ]
    assert [(a["id"], a["disposition"]) for a in body["acceptances"]] == [
        ("A-1", "approved"),
        ("A-2", "proposed"),
    ]
    assert body["acceptances"][0]["commits"] == [whole(DIRECT)]


def test_a_build_reads_the_acceptances_and_passes_the_approved_commits(tmp_path: Path) -> None:
    lead, build = tmp_path / "lead", tmp_path / "build"
    lead.mkdir()
    build.mkdir()
    s = loaded(lead)
    flagged = [
        whole(r["Commit"]) for r in listing.rows(s, lead) if r["Status"] not in listing.PASSING
    ]
    acceptance.propose(s, lead, flagged, FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, lead, "A-1", "approved", "Chief Engineer", "", "T2", False)
    (build / "settings.toml").write_text((lead / "settings.toml").read_text())
    (build / "cm-decisions.json").write_text(settle.export(s, lead, "T3").read_text())
    reader = FakeReader()
    result = gate.run(settings_module.load(build), reader, build, whole(DIRECT), load=True)
    assert result.exit == 0 and result.row["Status"] == "accepted"
    assert (
        acceptance.rows(settings_module.load(build), build, "2026-11-01")[0]["Acceptance"] == "A-1"
    )


def test_a_build_stops_on_an_accepted_commit_whose_acceptance_is_not_approved(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path)
    acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief Engineer", "", "T2", False)
    body = json.loads(settle.export(s, tmp_path, "T3").read_text())
    body["acceptances"][0]["disposition"] = "proposed"
    (tmp_path / "cm-decisions.json").write_text(json.dumps(body))
    with pytest.raises(settle.Refused, match="under acceptance A-1, which is proposed"):
        gate.run(settings_module.load(tmp_path), FakeReader(), tmp_path, AUTHORIZED, load=False)
    body["acceptances"] = []
    (tmp_path / "cm-decisions.json").write_text(json.dumps(body))
    with pytest.raises(settle.Refused, match="under acceptance A-1, which the file does not give"):
        gate.run(settings_module.load(tmp_path), FakeReader(), tmp_path, AUTHORIZED, load=False)


def test_the_approvals_list_names_an_acceptance_by_its_identifier(tmp_path: Path) -> None:
    s = loaded(tmp_path)
    acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    assert approvals.rows(s, tmp_path, "acceptance") == []
    acceptance.decide(
        s, tmp_path, "A-1", "approved", "Chief Engineer", "", "2026-11-02T00:00Z", False
    )
    assert approvals.rows(s, tmp_path, "acceptance") == [
        {
            "Kind": "acceptance",
            "Item": "DevMaster A-1, 1 commits",
            "Approved by": "Chief Engineer",
            "Approved at": "2026-11-02T00:00Z",
        }
    ]


def test_the_findings_list_names_each_acceptance_with_its_action_open(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli
    from tests.unit.status_store import FR

    s = loaded(tmp_path, tags=True)
    acceptance.propose(s, tmp_path, [whole(DIRECT)], FIELDS, "Dana Lead", "T1", False)
    acceptance.decide(s, tmp_path, "A-1", "approved", "Chief Engineer", "", "T2", False)
    cli.main(["--workspace", str(tmp_path), "governance", "findings", FR])
    out = capsys.readouterr().out
    assert "Corrective actions open:" in out
    assert any(line.startswith("A-1") and "Dana Lead" in line for line in out.splitlines())
    cli.main(["--workspace", str(tmp_path), "--json", "governance", "findings", FR])
    assert json.loads(capsys.readouterr().out)["actions"][0]["Acceptance"] == "A-1"


def test_the_next_step_hints_name_the_further_repository() -> None:
    from cmkit.governance import command

    line = command.hint("cm governance decisions", "Further")
    assert line == "cm governance decisions --repository Further"
    assert command.hint("cm governance decisions", None) == "cm governance decisions"
