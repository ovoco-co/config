import subprocess
from pathlib import Path
from typing import Any

from cmkit import settings
from cmkit.record import handlers


def workspace(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / "settings.toml").write_text("", encoding="utf-8")
    return path


def test_option_wins(tmp_path: Path) -> None:
    a, b = workspace(tmp_path / "a"), workspace(tmp_path / "b")
    found = settings.workspace_choice(str(a), {"CM_WORKSPACE": str(b)}, b)
    assert (found.folder, found.source, found.refusal) == (a, "option", "")


def test_variable_with_no_workspace_here_is_used(tmp_path: Path) -> None:
    a = workspace(tmp_path / "a")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    found = settings.workspace_choice(None, {"CM_WORKSPACE": str(a)}, elsewhere)
    assert (found.folder, found.source, found.refusal) == (a, "variable", "")


def test_variable_equal_to_the_folder_is_chosen(tmp_path: Path) -> None:
    a = workspace(tmp_path / "a")
    found = settings.workspace_choice(None, {"CM_WORKSPACE": str(a)}, a)
    assert (found.folder, found.source, found.refusal) == (a, "variable", "")


def test_differing_variable_is_refused(tmp_path: Path) -> None:
    a, b = workspace(tmp_path / "a"), workspace(tmp_path / "b")
    found = settings.workspace_choice(None, {"CM_WORKSPACE": str(a)}, b)
    assert found.other == b
    assert found.refusal == (
        f"CM_WORKSPACE names {a}, and this folder is in the workspace {b}. Run with"
        f" --workspace {a} or --workspace {b}, or clear CM_WORKSPACE"
    )


def test_build_uses_the_variable_with_no_refusal(tmp_path: Path) -> None:
    a, b = workspace(tmp_path / "a"), workspace(tmp_path / "b")
    found = settings.workspace_choice(None, {"CM_WORKSPACE": str(a), "TF_BUILD": "True"}, b)
    assert (found.folder, found.source, found.refusal) == (a, "variable", "")


def test_subfolder_compares_its_workspace(tmp_path: Path) -> None:
    a = workspace(tmp_path / "a")
    inside = a / "output" / "reports"
    inside.mkdir(parents=True)
    found = settings.workspace_choice(None, {"CM_WORKSPACE": str(a)}, inside)
    assert (found.folder, found.refusal) == (a, "")


def test_no_option_and_no_variable_is_the_current_folder(tmp_path: Path) -> None:
    found = settings.workspace_choice(None, {}, tmp_path)
    assert (found.folder, found.source, found.refusal) == (tmp_path, "folder", "")


def test_build_checkout_of_listed_repository_runs(tmp_path: Path) -> None:
    clone = workspace(tmp_path / "clone")
    found = settings.workspace_choice(
        None,
        {"TF_BUILD": "True"},
        clone,
        origin=lambda folder: "/proj/_git/app",
        listed=lambda folder: {("proj", "app"): "App"},
    )
    assert found.refusal == ""


def test_clone_of_a_listed_repository_is_refused(tmp_path: Path) -> None:
    clone = workspace(tmp_path / "clone")
    found = settings.workspace_choice(
        str(clone),
        {},
        tmp_path,
        origin=lambda folder: "/proj/_git/app",
        listed=lambda folder: {("proj", "app"): "App"},
    )
    assert found.refusal == (
        f"{clone} is a clone of App, which its settings list as a product repository"
    )


def test_a_decisions_clone_is_not_the_workspace_and_is_not_checked(tmp_path: Path) -> None:
    home = workspace(tmp_path / "cm-workspace")
    seen: list[Path] = []

    def origin(folder: Path) -> str:
        seen.append(folder)
        return ""

    found = settings.workspace_choice(str(home), {}, tmp_path, origin=origin, listed=lambda f: {})
    assert found.refusal == "" and seen == [home]


ORIGIN = "https://server.example/collection/Project/_git/App"


def _git(folder: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True)


def _clone(folder: Path, origin: str = ORIGIN) -> Path:
    folder.mkdir(parents=True)
    _git(folder, "init", "-q")
    _git(folder, "remote", "add", "origin", origin)
    return folder


def test_a_clone_gives_the_url_of_its_origin(tmp_path: Path) -> None:
    assert settings.origin_of(_clone(tmp_path / "app")) == ORIGIN


def test_a_folder_inside_a_clone_gives_the_clone_s_origin(tmp_path: Path) -> None:
    inner = _clone(tmp_path / "app") / "docs" / "pages"
    inner.mkdir(parents=True)
    assert settings.origin_of(inner) == ORIGIN


def test_a_worktree_gives_the_origin_of_the_clone_it_belongs_to(tmp_path: Path) -> None:
    clone = _clone(tmp_path / "app")
    _git(
        clone,
        "-c",
        "user.name=T",
        "-c",
        "user.email=t@example",
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "start",
    )
    _git(clone, "worktree", "add", "-q", str(tmp_path / "tree"), "-b", "work")
    assert (tmp_path / "tree" / ".git").is_file()
    assert settings.origin_of(tmp_path / "tree") == ORIGIN


def test_a_folder_in_no_clone_gives_nothing(tmp_path: Path) -> None:
    assert settings.origin_of(tmp_path) == ""


def test_a_clone_with_no_origin_remote_gives_nothing(tmp_path: Path) -> None:
    clone = _clone(tmp_path / "app")
    _git(clone, "remote", "rename", "origin", "upstream")
    assert settings.origin_of(clone) == ""


def test_repeated_keys_and_a_percent_sign_in_the_config_are_read(tmp_path: Path) -> None:
    clone = _clone(tmp_path / "app", "https://server.example/My%20Project/_git/App")
    _git(clone, "config", "--add", "remote.origin.fetch", "+refs/tags/*:refs/tags/*")
    assert settings.origin_of(clone) == "https://server.example/My%20Project/_git/App"


def test_a_config_that_cannot_be_read_gives_nothing(tmp_path: Path) -> None:
    clone = tmp_path / "app"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_bytes(b'[remote "origin"\n\turl\n\xff\xfe')
    assert settings.origin_of(clone) == ""


def test_a_git_file_naming_a_missing_folder_gives_nothing(tmp_path: Path) -> None:
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / ".git").write_text("gitdir: ../gone/.git/worktrees/app\n", encoding="utf-8")
    assert settings.origin_of(tmp_path / "app") == ""


def test_a_command_computes_the_workspace_choice_once(tmp_path: Path, monkeypatch: Any) -> None:
    from cmkit import cli

    made: list[str | None] = []
    choose = settings.workspace_choice

    def counted(option: str | None, *args: Any, **kwargs: Any) -> settings.WorkspaceChoice:
        made.append(option)
        return choose(option, *args, **kwargs)

    monkeypatch.setattr(settings, "workspace_choice", counted)
    monkeypatch.setattr(handlers, "status", lambda args: (0, args.workspace))
    assert cli.main(["--workspace", str(workspace(tmp_path / "ws")), "record", "status"]) == 0
    assert made == [str(tmp_path / "ws")]


def test_a_refused_workspace_is_refused_before_the_command_is_read(
    tmp_path: Path, monkeypatch: Any, capsys: Any
) -> None:
    from cmkit import cli

    here, other = workspace(tmp_path / "here"), workspace(tmp_path / "other")
    monkeypatch.chdir(here)
    monkeypatch.setenv("CM_WORKSPACE", str(other))
    monkeypatch.delenv("TF_BUILD", raising=False)
    assert cli.main(["record", "no-such-verb"]) == 2
    assert "CM_WORKSPACE names" in capsys.readouterr().err


def test_choosing_the_workspace_starts_no_process(tmp_path: Path, monkeypatch: Any) -> None:
    clone = workspace(_clone(tmp_path / "app"))

    def refused(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("a process was started")

    monkeypatch.setattr(subprocess, "run", refused)
    monkeypatch.setattr(subprocess, "Popen", refused)
    found = settings.workspace_choice(str(clone), {}, tmp_path)
    assert (found.folder, found.refusal) == (clone, "")
