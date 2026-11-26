import subprocess
from pathlib import Path

import pytest

from cmkit import ado, api, settings
from tests.unit.test_settings_join import APP, DATA_VIEWER, LOCAL

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Tester",
    "GIT_AUTHOR_EMAIL": "tester@example.invalid",
    "GIT_COMMITTER_NAME": "Tester",
    "GIT_COMMITTER_EMAIL": "tester@example.invalid",
    "PATH": "/usr/bin:/bin",
}


def _git(folder: Path, *words: str) -> None:
    subprocess.run(["git", *words], cwd=folder, env=GIT_ENV, check=True, capture_output=True)


def _clone(tmp_path: Path, name: str, branch: str, text: str | None) -> Path:
    """Make a remote and a clone whose origin/<branch> has the repository file, or none."""
    remote = tmp_path / f"{name}.git"
    _git(tmp_path, "init", "-q", "--bare", str(remote))
    clone = tmp_path / name
    _git(tmp_path, "clone", "-q", str(remote), str(clone))
    _git(clone, "checkout", "-q", "-b", branch)
    (clone / "README.md").write_text("A repository.\n")
    if text is not None:
        (clone / settings.REPOSITORY_FILE).write_text(text)
    _git(clone, "add", "-A")
    _git(clone, "commit", "-q", "-m", "First")
    _git(clone, "push", "-q", "origin", branch)
    return clone


def _unreached(project: str, repository: str, branch: str) -> str | None:
    raise settings.ServerUnreached("Could not reach http://server/collection")


def _workspace(tmp_path: Path, clones: dict[str, Path]) -> Path:
    folder = tmp_path / "workspace"
    folder.mkdir()
    (folder / "settings.toml").write_text(APP)
    listed = "".join(f'"{n}" = "{p.as_posix()}"\n' for n, p in clones.items())
    local = LOCAL.replace('"Data-Viewer" = "C:/cm/projects/Data-Viewer"\n', listed)
    (folder / "cm-local.toml").write_text(local)
    return folder


def test_a_server_not_reached_reads_each_repository_file_from_its_clone(tmp_path: Path) -> None:
    viewer = _clone(tmp_path, "Data-Viewer", "Data-Viewer-Dev", DATA_VIEWER)
    planner = _clone(tmp_path, "Route-Planner", "Route-Planner-Dev", None)
    folder = _workspace(tmp_path, {"Data-Viewer": viewer, "Route-Planner": planner})
    notes: list[str] = []
    found = settings.load_joined(folder, _unreached, None, notes)
    assert found.layout == "joined"
    assert found.atc_requirements == "requirements"
    assert any("Data-Viewer" in n and "last fetch" in n for n in notes)
    assert all("Could not reach http://server/collection" in n for n in notes)


def test_the_clone_gives_its_integration_branch_as_fetched_not_its_working_files(
    tmp_path: Path,
) -> None:
    viewer = _clone(tmp_path, "Data-Viewer", "Data-Viewer-Dev", DATA_VIEWER)
    planner = _clone(tmp_path, "Route-Planner", "Route-Planner-Dev", None)
    (viewer / settings.REPOSITORY_FILE).write_text("not toml at all [")
    folder = _workspace(tmp_path, {"Data-Viewer": viewer, "Route-Planner": planner})
    found = settings.load_joined(folder, _unreached, None, [])
    assert found.atc_requirements == "requirements"


def test_a_server_not_reached_with_no_clone_listed_is_refused_naming_the_clones_section(
    tmp_path: Path,
) -> None:
    viewer = _clone(tmp_path, "Data-Viewer", "Data-Viewer-Dev", DATA_VIEWER)
    folder = _workspace(tmp_path, {"Data-Viewer": viewer})
    with pytest.raises(settings.BadSettingsFile) as refused:
        settings.load_joined(folder, _unreached, None, [])
    message = str(refused.value)
    assert "Route-Planner" in message
    assert "Could not reach" in message
    assert "clones" in message


def test_a_clone_without_the_integration_branch_is_refused_naming_the_branch(
    tmp_path: Path,
) -> None:
    viewer = _clone(tmp_path, "Data-Viewer", "main", DATA_VIEWER)
    planner = _clone(tmp_path, "Route-Planner", "Route-Planner-Dev", None)
    folder = _workspace(tmp_path, {"Data-Viewer": viewer, "Route-Planner": planner})
    with pytest.raises(settings.BadSettingsFile) as refused:
        settings.load_joined(folder, _unreached, None, [])
    assert "origin/Data-Viewer-Dev" in str(refused.value)


def test_a_server_that_answers_with_a_refusal_is_not_read_from_the_clone(tmp_path: Path) -> None:
    viewer = _clone(tmp_path, "Data-Viewer", "Data-Viewer-Dev", DATA_VIEWER)
    planner = _clone(tmp_path, "Route-Planner", "Route-Planner-Dev", None)
    folder = _workspace(tmp_path, {"Data-Viewer": viewer, "Route-Planner": planner})

    def refusing(project: str, repository: str, branch: str) -> str | None:
        raise RuntimeError("401 Unauthorized")

    with pytest.raises(settings.BadSettingsFile) as refused:
        settings.load_joined(folder, refusing, None, [])
    assert "401 Unauthorized" in str(refused.value)


def test_a_command_with_the_server_not_reached_shows_the_note_and_goes_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    viewer = _clone(tmp_path, "Data-Viewer", "Data-Viewer-Dev", DATA_VIEWER)
    planner = _clone(tmp_path, "Route-Planner", "Route-Planner-Dev", None)
    folder = _workspace(tmp_path, {"Data-Viewer": viewer, "Route-Planner": planner})

    class Offline:
        def __init__(self, collection: str, token: str) -> None:
            self.collection = collection

        def file_text(self, project: str, repository: str, path: str, branch: str) -> str | None:
            raise ado.Unreachable(f"Could not reach {self.collection}: no route")

    monkeypatch.setattr(api, "SettingsClient", Offline)
    monkeypatch.setenv("CM_TOKEN", "a-token")
    monkeypatch.delenv("TF_BUILD", raising=False)
    found = api.joined_settings(folder, None)
    assert found.atc_requirements == "requirements"
    err = capsys.readouterr().err
    assert "not reached" in err
    assert "Data-Viewer" in err
