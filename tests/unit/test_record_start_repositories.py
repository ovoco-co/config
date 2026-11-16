import hashlib
import subprocess
from pathlib import Path

import pytest

from cmkit import cli, settings

SERVER = "http://server/DefaultCollection/Demo-Project/_git/"


def git(folder: Path, *words: str) -> str:
    done = subprocess.run(["git", *words], cwd=folder, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def clone_of(parent: Path, remote: str, branch: str) -> Path:
    """Return a clone in the parent folder whose origin is the remote and default the branch."""
    parent.mkdir(parents=True, exist_ok=True)
    origin = parent / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "-b", branch)
    git(origin, "-c", "user.email=t@invalid", "-c", "user.name=t", "commit", "-q",
        "--allow-empty", "-m", "a")  # fmt: skip
    clone = parent / "clone"
    git(parent, "clone", "-q", str(origin), str(clone))
    git(clone, "remote", "set-url", "origin", remote)
    return clone


def run(folder: Path, extra: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = cli.main(["--workspace", str(folder), "record", "start", *extra])
    out, err = capsys.readouterr()
    return code, out, err


def hashes(folder: Path) -> dict[str, str]:
    return {
        str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(folder.rglob("*"))
        if p.is_file() and p.name != "cm.lock"
    }


def test_start_with_a_clone_for_each_repository_lists_each_with_the_first_as_default(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = clone_of(tmp_path / "a", SERVER + "App", "develop")
    tools = clone_of(tmp_path / "t", SERVER + "Tools", "trunk")
    docs = clone_of(tmp_path / "d", SERVER + "Docs", "main")
    folder = tmp_path / "workspace"
    argv = ["--clone", str(app), "--clone", str(tools), "--clone", str(docs)]
    code, out, err = run(folder, argv, capsys)
    assert code == 0, err
    found = settings.load(folder)
    assert found.repositories() == [("App", "develop"), ("Tools", "trunk"), ("Docs", "main")]
    assert found.repository == "App"
    assert found.as_code("Tools").code_clone == str(tools.resolve())
    assert found.code_clone == str(app.resolve())
    assert "repository: Tools, integration_branch trunk, from its clone" in out
    assert "repository: Docs, integration_branch main, from its clone" in out


def test_the_settings_file_has_a_table_for_each_repository_and_a_default_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = clone_of(tmp_path / "a", SERVER + "App", "develop")
    tools = clone_of(tmp_path / "t", SERVER + "Tools", "trunk")
    folder = tmp_path / "workspace"
    assert run(folder, ["--clone", str(app), "--clone", str(tools)], capsys)[0] == 0
    text = (folder / "settings.toml").read_text()
    assert '[code]\ndefault = "App"\n' in text
    assert '[code.repositories."Tools"]\nintegration_branch = "trunk"\n' in text
    assert "\nrepository =" not in text


def test_a_second_start_with_the_same_clones_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = clone_of(tmp_path / "a", SERVER + "App", "develop")
    tools = clone_of(tmp_path / "t", SERVER + "Tools", "trunk")
    folder = tmp_path / "workspace"
    argv = ["--clone", str(app), "--clone", str(tools)]
    assert run(folder, argv, capsys)[0] == 0
    before = hashes(folder)
    code, out, _ = run(folder, argv, capsys)
    assert code == 0
    assert "is already started" in out
    assert hashes(folder) == before


def test_a_clone_in_another_project_is_refused_naming_both_projects(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = clone_of(tmp_path / "a", SERVER + "App", "develop")
    other = clone_of(
        tmp_path / "o", "http://server/DefaultCollection/Other-Project/_git/Tools", "trunk"
    )
    folder = tmp_path / "workspace"
    code, _, err = run(folder, ["--clone", str(app), "--clone", str(other)], capsys)
    assert code != 0
    assert (
        f"{other} is a clone of a repository in Other-Project; each clone has to be in"
        " Demo-Project, the first clone's project"
    ) in err
    assert not folder.exists()


def test_two_clones_of_one_repository_are_refused_with_the_settings_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = clone_of(tmp_path / "a", SERVER + "App", "develop")
    second = clone_of(tmp_path / "b", SERVER + "App", "develop")
    folder = tmp_path / "workspace"
    code, _, err = run(folder, ["--clone", str(first), "--clone", str(second)], capsys)
    assert code != 0
    assert f"{second} is a second clone of App; give each repository one clone" in err
    assert not folder.exists()


def test_a_started_folder_lacking_a_clones_repository_names_it_and_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = clone_of(tmp_path / "a", SERVER + "App", "develop")
    tools = clone_of(tmp_path / "t", SERVER + "Tools", "trunk")
    folder = tmp_path / "workspace"
    assert run(folder, ["--clone", str(app)], capsys)[0] == 0
    before = hashes(folder)
    code, _, err = run(folder, ["--clone", str(app), "--clone", str(tools)], capsys)
    assert code != 0
    assert "code.repositories.Tools.integration_branch: the file has no line" in err
    assert hashes(folder) == before


def test_one_clone_writes_its_table_with_its_clone_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = clone_of(tmp_path / "a", SERVER + "App", "develop")
    folder = tmp_path / "workspace"
    assert run(folder, ["--clone", str(app)], capsys)[0] == 0
    text = (folder / "settings.toml").read_text()
    assert "default =" not in text
    assert '[code.repositories."App"]\nintegration_branch = "develop"\nclone = ' in text
    assert settings.load(folder).code_clone == str(app.resolve())


SERVER_VALUES = ["--collection", "http://server/DefaultCollection", "--project", "Demo-Project"]


def test_each_repository_named_with_its_branch_gets_a_table_the_first_the_default(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "workspace"
    named = ["App=develop", "Tools=trunk", "Docs=main", "Data=release/dev"]
    argv = [*SERVER_VALUES, *(w for n in named for w in ("--repository", n))]
    code, out, err = run(folder, argv, capsys)
    assert code == 0, err
    found = settings.load(folder)
    assert found.repositories() == [
        ("App", "develop"),
        ("Tools", "trunk"),
        ("Docs", "main"),
        ("Data", "release/dev"),
    ]
    assert found.code_clone == ""
    assert "repository: Tools, integration_branch trunk, given" in out


def test_a_clone_and_named_repositories_together_list_the_clone_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = clone_of(tmp_path / "a", SERVER + "App", "develop")
    folder = tmp_path / "workspace"
    argv = ["--clone", str(app), "--repository", "Tools=trunk"]
    code, _, err = run(folder, argv, capsys)
    assert code == 0, err
    found = settings.load(folder)
    assert found.repositories() == [("App", "develop"), ("Tools", "trunk")]
    assert found.code_clone == str(app.resolve())


@pytest.mark.parametrize("value", ["Tools", "=trunk", "Tools="])
def test_a_named_repository_without_a_name_and_a_branch_is_refused_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], value: str
) -> None:
    folder = tmp_path / "workspace"
    argv = [*SERVER_VALUES, "--repository", "App=develop", "--repository", value]
    code, _, err = run(folder, argv, capsys)
    assert code != 0
    assert f"--repository {value}: give the repository as <name>=<integration-branch>" in err
    assert not folder.exists()


def test_a_repository_named_twice_is_refused_naming_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "workspace"
    argv = [*SERVER_VALUES, "--repository", "App=develop", "--repository", "app=main"]
    code, _, err = run(folder, argv, capsys)
    assert code != 0
    assert "app is given twice; give each repository once" in err
    assert not folder.exists()


def test_the_named_form_with_integration_branch_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "workspace"
    argv = [*SERVER_VALUES, "--repository", "App=develop", "--integration-branch", "x"]
    code, _, err = run(folder, argv, capsys)
    assert code != 0
    assert (
        "--integration-branch goes with one --repository <name>; give"
        " <name>=<integration-branch> for each repository in its place" in err
    )


def test_a_named_branch_for_a_cloned_repository_is_that_clones_integration_branch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = clone_of(tmp_path / "a", SERVER + "App", "main")
    tools = clone_of(tmp_path / "t", SERVER + "Tools", "trunk")
    git(tools, "remote", "set-head", "origin", "-d")
    folder = tmp_path / "workspace"
    argv = ["--clone", str(app), "--clone", str(tools)]
    argv += ["--repository", "App=DevMaster", "--repository", "tools=Tools-Dev"]
    code, out, err = run(folder, argv, capsys)
    assert code == 0, err
    found = settings.load(folder)
    assert found.repositories() == [("App", "DevMaster"), ("Tools", "Tools-Dev")]
    assert found.as_code("Tools").code_clone == str(tools.resolve())
    assert "integration_branch: DevMaster, given" in out


def test_a_clone_with_no_default_branch_names_the_option_that_gives_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = clone_of(tmp_path / "a", SERVER + "App", "develop")
    tools = clone_of(tmp_path / "t", SERVER + "Tools", "trunk")
    git(tools, "remote", "set-head", "origin", "-d")
    code, _, err = run(tmp_path / "workspace", ["--clone", str(app), "--clone", str(tools)], capsys)
    assert code != 0
    assert f"{tools} records no default branch; give --repository Tools=<integration-branch>" in err


def test_a_named_branch_wins_over_a_later_clones_own_default_branch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    app = clone_of(tmp_path / "a", SERVER + "App", "develop")
    tools = clone_of(tmp_path / "t", SERVER + "Tools", "main")
    folder = tmp_path / "workspace"
    argv = ["--clone", str(app), "--clone", str(tools), "--repository", "Tools=Tools-Dev"]
    code, _, err = run(folder, argv, capsys)
    assert code == 0, err
    assert settings.load(folder).repositories() == [("App", "develop"), ("Tools", "Tools-Dev")]
