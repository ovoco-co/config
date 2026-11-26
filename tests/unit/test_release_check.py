import json
import shutil
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.errors import Failure
from cmkit.governance import confirmation, findings, settle
from cmkit.pipeline import release_check, template
from cmkit.release import baseline
from tests.unit.status_store import ER, FR, loaded, set_moment


@pytest.fixture
def ready(tmp_path: Path) -> settings_module.Settings:
    s = loaded(tmp_path, tags=True)
    for loader in ("work-items", "code", "tags"):
        set_moment(tmp_path, loader, "2026-10-11T08:00:00Z")
    return s


def settled(settings: settings_module.Settings, folder: Path) -> None:
    """Accept each of the release's findings and confirm its baseline."""
    for row in findings.rows(settings, folder, FR, None).rows:
        findings.accept(settings, folder, FR, None, str(row["Commit"]), "Jem", "Seen", "T", False)
    confirmation.confirm(settings, folder, FR, "Lee", "Settled", "2026-10-12T09:00:00Z", False)


# T001: the decisions file carries the releases' decisions


def test_the_decisions_file_carries_each_releases_findings_and_confirmation(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    settled(ready, tmp_path)
    body = json.loads(settle.export(ready, tmp_path, "T2").read_text())
    [release] = body["releases"]
    assert release["tag"] == FR and len(release["findings"]) == 5
    assert {f["accepted_by"] for f in release["findings"]} == {"Jem"}
    assert release["confirmation"]["by"] == "Lee"
    build = tmp_path / "build"
    build.mkdir()
    shutil.copy(tmp_path / "settings.toml", build / "settings.toml")
    built = loaded(build, tags=True)
    (build / settle.IN_A_BUILD).write_text(json.dumps(body))
    applied = settle.apply(built, build)
    assert applied is not None and applied.releases == 1
    assert findings.rows(built, build, FR, None).may_ship
    assert baseline.confirmation(build, FR).state == "confirmed"
    del body["releases"]
    (build / settle.IN_A_BUILD).write_text(json.dumps(body))
    assert settle.apply(built, build) is not None


# T002: the check


def test_the_tag_comes_from_the_option_or_the_builds_source_branch() -> None:
    assert release_check.tag_of(FR, {}) == FR
    assert release_check.tag_of(None, {"BUILD_SOURCEBRANCH": f"refs/tags/{FR}"}) == FR
    with pytest.raises(Failure, match="The build has no tag"):
        release_check.tag_of(None, {"BUILD_SOURCEBRANCH": "refs/heads/DevMaster"})


def test_the_check_stops_a_release_that_may_not_ship_or_is_not_confirmed(
    ready: settings_module.Settings, tmp_path: Path
) -> None:
    stopped = release_check.run(ready, None, tmp_path, FR, load=False)
    assert stopped.exit == 1 and stopped.verdict == "The release may not ship: 5 open or overdue"
    body = json.loads(stopped.evidence.read_text())
    assert (body["tag"], body["exit"], len(body["findings"])) == (FR, 1, 5)
    for row in findings.rows(ready, tmp_path, FR, None).rows:
        findings.accept(ready, tmp_path, FR, None, str(row["Commit"]), "Jem", "Seen", "T", False)
    unconfirmed = release_check.run(ready, None, tmp_path, FR, load=False)
    assert unconfirmed.exit == 1
    assert unconfirmed.verdict == "The baseline is not confirmed; the release may not ship"
    confirmation.confirm(ready, tmp_path, FR, "Lee", "Settled", "2026-10-12T09:00:00Z", False)
    shipped = release_check.run(ready, None, tmp_path, FR, load=False)
    assert (shipped.exit, shipped.verdict) == (0, "The release may ship")
    clean = release_check.run(ready, None, tmp_path, ER, load=False)
    assert clean.exit == 1 and "not confirmed" in clean.verdict


# T003: the command and the template


def test_the_command_prints_the_findings_the_confirmation_and_the_verdict(
    ready: settings_module.Settings, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from cmkit import cli

    argv = ["--workspace", str(tmp_path), "pipeline", "release-check", "--tag", FR, "--no-load"]
    assert cli.main(argv) == 1
    out = capsys.readouterr().out
    assert "The release may not ship: 5 open or overdue" in out and "Evidence: " in out
    assert "Baseline: not confirmed" in out
    settled(ready, tmp_path)
    assert cli.main(argv) == 0
    out = capsys.readouterr().out
    assert "Baseline: confirmed by Lee at 2026-10-12T09:00:00Z" in out
    assert cli.main([*argv[:4], "--tag", "v9", "--no-load"]) == 2
    assert "Tag v9 is not in the store" in capsys.readouterr().err


def test_the_media_template_checks_the_release_before_any_media_step() -> None:
    text = template.render("linux", media=True)
    assert "cm pipeline release-check" in text
    assert text.index("release-check") < text.index("<media-steps>")
    assert "tags:" in text and "include:" in text
    assert text.index("git show FETCH_HEAD:cm-decisions.json") < text.index("release-check")
    windows = template.render("windows", media=True)
    assert "$(CM_ENV)\\Scripts\\cm pipeline release-check" in windows
    assert template.render("linux") == template.render()
