"""A closed release: an internal baseline whose audit is decided, which the gate judges no more."""

import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.change import listing
from cmkit.governance import acceptance, close, findings, settle
from cmkit.pipeline import gate
from cmkit.record import load_code
from cmkit.release import load_tags
from tests.fakes import FakeReader
from tests.unit.status_store import ER, FR, loaded

LINE = listing.Line("Example-Project", "DevMaster")

ER_COMMIT = "3d27766f"


def reader_with_history() -> FakeReader:
    reader = FakeReader()
    ids = [str(c["commitId"]) for c in reader.code_commits]
    for at, commit in enumerate(ids):
        reader.code_history[commit] = ids[at:]
    return reader


def statuses(folder: Path, s: settings_module.Settings) -> dict[str, str]:
    return {str(r["Commit"]): str(r["Status"]) for r in listing.rows(s, folder)}


def test_a_close_is_refused_while_a_finding_is_open(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    with pytest.raises(settle.Refused, match=f"{FR} may not ship: 5 findings open or overdue"):
        close.close(s, tmp_path, FR, "Chief", "Audited", "", "T1", False)


def test_a_close_with_accepted_findings_needs_a_classification_and_makes_an_acceptance(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    for row in findings.rows(s, tmp_path, FR, None).rows:
        findings.accept(s, tmp_path, FR, None, str(row["Commit"]), "Chief", "Known", "T0", False)
    with pytest.raises(settle.Refused, match="Give --classification for the 5 findings"):
        close.close(s, tmp_path, FR, "Chief", "Audited", "", "T1", False)
    closed = close.close(s, tmp_path, FR, "Chief", "Audited", "minor", "T1", False)
    assert (closed.tag, closed.commit[:8], closed.acceptance) == (FR, "6bc31dc5", "A-1")
    made = acceptance.records(tmp_path, LINE)[0]
    assert (made["disposition"], made["decided_by"], len(made["commits"])) == (
        "closed",
        "Chief",
        5,
    )
    assert made["justification"] == "Known"
    assert statuses(tmp_path, s)["6bc31dc5"] == "accepted"


def test_the_commits_the_closed_release_reaches_read_closed_with_later_ones_judged(
    tmp_path: Path,
) -> None:
    s = loaded(tmp_path, tags=True)
    closed = close.close(s, tmp_path, ER, "Chief", "Audited", "", "T1", False)
    assert closed.commit[:8] == ER_COMMIT and closed.acceptance == ""
    load_code.load(s, reader_with_history(), tmp_path, dry_run=False)
    after = statuses(tmp_path, s)
    assert (after["252eb124"], after["0ad769a7"], after[ER_COMMIT]) == (
        "closed",
        "closed",
        "authorized",
    )
    assert after["d4208c47"] == "unlinked"
    close.withdraw(s, tmp_path, ER, "Chief", "T2", False)
    load_code.load(s, reader_with_history(), tmp_path, dry_run=False)
    assert statuses(tmp_path, s)["252eb124"] == "unapproved"


def test_the_branch_list_json_keeps_each_commits_own_status_and_acceptance(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    s = loaded(tmp_path, tags=True)
    close.close(s, tmp_path, ER, "Chief", "Audited", "", "T1", False)
    load_code.load(s, reader_with_history(), tmp_path, dry_run=False)
    cli.main(["--workspace", str(tmp_path), "--json", "change", "list"])
    rows = {r["Commit"]: r for r in json.loads(capsys.readouterr().out)}
    assert (rows["252eb124"]["Status"], rows["252eb124"]["Own status"]) == ("closed", "unapproved")
    assert rows["252eb124"]["Acceptance"] == ""


def build_folder(tmp_path: Path) -> tuple[Path, FakeReader]:
    lead, build = tmp_path / "lead", tmp_path / "build"
    lead.mkdir()
    build.mkdir()
    s = loaded(lead, tags=True)
    close.close(s, lead, ER, "Chief", "Audited", "", "T1", False)
    body = json.loads(settle.export(s, lead, "T2").read_text())
    assert [(c["tag"], c["commit"][:8]) for c in body["closed_releases"]] == [(ER, ER_COMMIT)]
    (build / "settings.toml").write_text((lead / "settings.toml").read_text())
    (build / "cm-decisions.json").write_text(json.dumps(body))
    return build, reader_with_history()


def whole(reader: FakeReader, short: str) -> str:
    return next(str(c["commitId"]) for c in reader.code_commits if c["commitId"][:8] == short)


def test_a_build_passes_on_the_flagged_commits_beneath_a_closed_release(tmp_path: Path) -> None:
    build, reader = build_folder(tmp_path)
    result = gate.run(settings_module.load(build), reader, build, whole(reader, ER_COMMIT), True)
    assert result.exit == 0 and result.flagged == [] and result.closed_fault == ""


def test_a_build_stops_where_the_closed_releases_tag_moved(tmp_path: Path) -> None:
    build, reader = build_folder(tmp_path)
    for ref in reader.code_tags["refs"]:
        if ref["name"].endswith(ER):
            ref["objectId"] = whole(reader, "5efa8722")
            ref.pop("peeledObjectId", None)
    result = gate.run(settings_module.load(build), reader, build, whole(reader, ER_COMMIT), True)
    assert result.exit == 1
    assert result.closed_fault == (
        f"Closed release {ER}: its tag marks 5efa8722 on the server, not {ER_COMMIT}"
    )


def test_a_build_stops_where_the_closed_releases_commit_left_the_branch(tmp_path: Path) -> None:
    build, reader = build_folder(tmp_path)
    reader.code_commits = [c for c in reader.code_commits if c["commitId"][:8] != ER_COMMIT]
    result = gate.run(settings_module.load(build), reader, build, whole(reader, "a7f3467f"), True)
    assert result.exit == 1
    assert result.closed_fault == (
        f"Closed release {ER}: its commit {ER_COMMIT} is not on DevMaster"
    )


def test_the_tag_load_names_a_closed_release_whose_tag_moved(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    close.close(s, tmp_path, ER, "Chief", "Audited", "", "T1", False)
    reader = FakeReader()
    for ref in reader.code_tags["refs"]:
        if ref["name"].endswith(ER):
            ref["objectId"] = whole(reader, "5efa8722")
            ref.pop("peeledObjectId", None)
    reader.code_tags["commits"][ER] = [whole(reader, "5efa8722")]
    report = load_tags.load(s, reader, tmp_path, dry_run=False)
    assert report.closed_moved == [ER] and report.flagged()
    assert f"Closed releases whose tag moved: {ER}" in load_tags.text(report)


def test_a_closed_release_is_refused_for_a_tag_the_store_lacks(tmp_path: Path) -> None:
    s = loaded(tmp_path, tags=True)
    with pytest.raises(settle.Refused, match="No tag Release-9 in the store"):
        close.close(s, tmp_path, "Release-9", "Chief", "Audited", "", "T1", False)


def test_the_commands_close_and_withdraw(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    loaded(tmp_path, tags=True)
    base = ["--workspace", str(tmp_path), "governance", "close", ER]
    assert cli.main(base) == 2 and "Give --by and --reason" in capsys.readouterr().err
    assert cli.main([*base, "--by", "Chief", "--reason", "Audited"]) == 0
    assert f"Release {ER} on DevMaster is closed at commit {ER_COMMIT}" in capsys.readouterr().out
    assert cli.main([*base, "--withdraw", "--by", "Chief"]) == 0
    assert f"The close of {ER} on DevMaster is withdrawn" in capsys.readouterr().out
