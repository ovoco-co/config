from pathlib import Path

import pytest

from cmkit import cli


def workspace(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / "settings.toml").write_text("", encoding="utf-8")
    return path


def test_variable_prints_its_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "empty"
    folder.mkdir()
    monkeypatch.setenv("CM_WORKSPACE", str(folder))
    monkeypatch.delenv("TF_BUILD", raising=False)
    monkeypatch.chdir(tmp_path)
    cli.main(["record", "status"])
    line = f"workspace: {folder}, from CM_WORKSPACE"
    assert capsys.readouterr().err.splitlines()[0] == line


def test_the_option_settles_it_with_no_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "empty"
    folder.mkdir()
    monkeypatch.setenv("CM_WORKSPACE", str(tmp_path / "other"))
    monkeypatch.delenv("TF_BUILD", raising=False)
    cli.main(["--workspace", str(folder), "record", "status"])
    assert "workspace:" not in capsys.readouterr().err


def test_json_line_goes_to_standard_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "empty"
    folder.mkdir()
    monkeypatch.setenv("CM_WORKSPACE", str(folder))
    monkeypatch.delenv("TF_BUILD", raising=False)
    monkeypatch.chdir(tmp_path)
    cli.main(["--json", "record", "status"])
    captured = capsys.readouterr()
    assert captured.err.splitlines()[0] == f"workspace: {folder}, from CM_WORKSPACE"
    assert "workspace:" not in captured.out


def test_a_refused_choice_exits_2_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    a, b = workspace(tmp_path / "a"), workspace(tmp_path / "b")
    monkeypatch.setenv("CM_WORKSPACE", str(a))
    monkeypatch.delenv("TF_BUILD", raising=False)
    monkeypatch.chdir(b)
    before = sorted(p.name for p in tmp_path.rglob("*"))
    assert cli.main(["record", "status"]) == 2
    err = capsys.readouterr().err
    assert err.startswith(f"CM_WORKSPACE names {a}, and this folder is in the workspace {b}.")
    assert "workspace:" not in err
    assert sorted(p.name for p in tmp_path.rglob("*")) == before


def test_a_refused_choice_stops_before_the_pinned_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    a, b = workspace(tmp_path / "a"), workspace(tmp_path / "b")
    pin = 'format = 1\n\n[kit]\nname = "cm-kit"\nversion = "0.1.0"\n'
    (a / "workspace.toml").write_text(pin, encoding="utf-8")
    monkeypatch.setenv("CM_WORKSPACE", str(a))
    monkeypatch.delenv("TF_BUILD", raising=False)
    monkeypatch.delenv("CM_PINNED_RUN", raising=False)
    monkeypatch.chdir(b)
    assert cli.main(["record", "status"]) == 2
    assert capsys.readouterr().err.startswith(f"CM_WORKSPACE names {a}")
