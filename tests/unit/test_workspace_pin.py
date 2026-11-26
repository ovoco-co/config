"""The workspace's pin, its environment, the pinned run, and the wheel check's faults."""

import io
import sqlite3
import stat
import sys
import zipfile
from importlib.resources import files
from pathlib import Path

import pytest
from kitcore import environment as kitenv
from kitcore import pin as kitpin
from kitcore.wheels import CHANGED, MATCHES, MISSING, UNREADABLE, Finding

from cmkit import __version__, cli
from cmkit import pin as pin_module
from cmkit import workspace as workspace_module
from cmkit.pipeline import template
from cmkit.store import store
from tests.unit.status_store import WORKSPACE

pytestmark = pytest.mark.usefixtures("kit_alone")

OTHER = "0.99.0"
EARLIER = "0.1.0"


def run(folder: Path, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    settings = folder / "settings.toml"
    if not settings.exists():
        settings.write_text(WORKSPACE, encoding="utf-8")
    capsys.readouterr()
    code = cli.main(["--workspace", str(folder), *argv])
    seen = capsys.readouterr()
    return code, seen.out, seen.err


def pinned(folder: Path, version: str) -> None:
    kitpin.write(
        workspace_module.workspace_file(folder),
        kitpin.Pin("cm-kit", version),
        workspace_module.FORMATS,
    )


def stand_in(folder: Path, version: str, code: int = 3) -> Path:
    """Make a stand-in environment whose cm writes its arguments and variable, then exits."""
    env = pin_module.environment_of(folder, version)
    program = pin_module.program(env)
    program.parent.mkdir(parents=True)
    seen = env / "seen.txt"
    script = (
        "import os, sys\n"
        f"open({str(seen)!r}, 'w').write(' '.join(sys.argv[1:]) + '|' "
        f"+ os.environ.get('CM_PINNED_RUN', ''))\nsys.exit({code})\n"
    )
    if sys.platform == "win32":
        windows_program(program, script)
    else:
        program.write_text(f"#!{sys.executable}\n{script}")
        program.chmod(program.stat().st_mode | stat.S_IEXEC)
    return seen


def windows_program(program: Path, script: str) -> None:
    """Write a Windows program that runs the script with this Python.

    Windows does not read a #! line, so the program is pip's launcher with the line and the
    script, as a zipped __main__.py, after it.
    """
    launcher = files("pip._vendor.distlib").joinpath("t64.exe").read_bytes()
    body = io.BytesIO()
    with zipfile.ZipFile(body, "w") as archive:
        archive.writestr("__main__.py", script)
    program.write_bytes(launcher + f'#!"{sys.executable}"\n'.encode() + body.getvalue())


def test_the_workspace_module_names_the_pin_and_the_environments(tmp_path: Path) -> None:
    assert workspace_module.workspace_file(tmp_path) == tmp_path / "workspace.toml"
    assert workspace_module.envs(tmp_path) == tmp_path / "envs"
    assert pin_module.environment_of(tmp_path, "0.12.0") == tmp_path / "envs" / "cm-kit-0.12.0"


def test_a_workspace_with_no_pin_or_the_running_version_runs_here(tmp_path: Path) -> None:
    assert pin_module.dispatch(["--workspace", str(tmp_path), "record", "status"]) is None
    pinned(tmp_path, __version__)
    assert pin_module.dispatch(["--workspace", str(tmp_path), "record", "status"]) is None


def test_a_pinned_workspace_runs_in_its_environment(tmp_path: Path) -> None:
    pinned(tmp_path, OTHER)
    seen = stand_in(tmp_path, OTHER, code=3)
    argv = ["--workspace", str(tmp_path), "--json", "record", "status"]
    assert pin_module.dispatch(argv) == 3
    assert seen.read_text() == f"--workspace {tmp_path} --json record status|{OTHER}"


def test_the_workspace_comes_from_the_variable_or_the_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pinned(tmp_path, OTHER)
    seen = stand_in(tmp_path, OTHER, code=0)
    monkeypatch.setenv("CM_WORKSPACE", str(tmp_path))
    assert pin_module.dispatch(["--project", "P", "change", "list"]) == 0
    assert seen.read_text().startswith("--project P change list|")
    monkeypatch.delenv("CM_WORKSPACE")
    monkeypatch.chdir(tmp_path)
    assert pin_module.dispatch([f"--workspace={tmp_path}", "change", "list"]) == 0


def test_main_runs_a_pinned_workspace_in_its_environment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pinned(tmp_path, OTHER)
    seen = stand_in(tmp_path, OTHER, code=4)
    code, _, _ = run(tmp_path, capsys, "a-later-noun", "a-later-verb")
    assert code == 4
    assert seen.read_text().endswith(f"a-later-noun a-later-verb|{OTHER}")


def test_a_pinned_workspace_with_no_environment_stops(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pinned(tmp_path, OTHER)
    code, _, err = run(tmp_path, capsys, "record", "status")
    assert code == 2
    assert f"runs cm-kit {OTHER}, whose environment is not built" in err
    assert "cm workspace environment" in err


def test_a_pinned_run_on_the_wrong_version_stops(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    pinned(tmp_path, OTHER)
    stand_in(tmp_path, OTHER)
    monkeypatch.setenv("CM_PINNED_RUN", OTHER)
    code, _, err = run(tmp_path, capsys, "record", "status")
    assert code == 2
    assert f"is cm-kit {__version__}, not {OTHER}" in err


def test_a_pin_that_cannot_be_read_stops(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace_module.workspace_file(tmp_path).write_text("format = 9\n", encoding="utf-8")
    code, _, err = run(tmp_path, capsys, "record", "status")
    assert code == 2
    assert "workspace.toml is format 9" in err


def test_the_environment_and_the_upgrade_to_a_kit_run_in_the_kit_called(tmp_path: Path) -> None:
    pinned(tmp_path, OTHER)
    folder = ["--workspace", str(tmp_path)]
    assert pin_module.dispatch([*folder, "workspace", "environment"]) is None
    assert pin_module.dispatch([*folder, "workspace", "upgrade", "--kit", "1.0.0"]) is None
    assert pin_module.dispatch([*folder, "workspace", "upgrade", "--kit=1.0.0"]) is None


def test_the_environment_needs_a_pin(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = run(tmp_path, capsys, "workspace", "environment")
    assert code == 2
    assert "has no workspace.toml" in err and "cm workspace upgrade" in err


def test_the_environment_needs_a_wheel_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pinned(tmp_path, OTHER)
    code, _, err = run(tmp_path, capsys, "workspace", "environment")
    assert code == 2
    assert "kit.wheels" in err and "--wheels" in err


def _built(monkeypatch: pytest.MonkeyPatch, calls: list[tuple[Path, Path, object]]) -> None:
    def build(env: Path, wheels: Path, requirement: object) -> None:
        calls.append((env, wheels, requirement))
        pin_module.program(env).parent.mkdir(parents=True)
        pin_module.program(env).write_text("")

    monkeypatch.setattr(kitenv, "build", build)
    monkeypatch.setattr(pin_module, "_findings", lambda wheels, envs: [])
    monkeypatch.setattr(pin_module, "module_packages", lambda: [])


def test_the_environment_is_built_from_the_wheel_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[Path, Path, object]] = []
    _built(monkeypatch, calls)
    pinned(tmp_path, OTHER)
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    code, out, _ = run(tmp_path, capsys, "workspace", "environment", "--wheels", str(wheels))
    assert code == 0
    env = pin_module.environment_of(tmp_path, OTHER)
    assert calls == [(env, wheels, [f"cm-kit=={OTHER}"])]
    assert f"Built {env} with cm-kit {OTHER} from {wheels}" in out
    code, out, _ = run(tmp_path, capsys, "workspace", "environment", "--wheels", str(wheels))
    assert len(calls) == 1
    assert f"{env} is built with cm-kit {OTHER}" in out


def test_the_wheel_folder_comes_from_the_local_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[Path, Path, object]] = []
    _built(monkeypatch, calls)
    pinned(tmp_path, OTHER)
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    (tmp_path / "cm-local.toml").write_text(f"[kit]\nwheels = {str(wheels)!r}\n")
    code, _, _ = run(tmp_path, capsys, "workspace", "environment")
    assert code == 0
    assert calls[0][1] == wheels


def test_a_wheel_folder_that_is_no_folder_stops(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pinned(tmp_path, OTHER)
    code, _, err = run(tmp_path, capsys, "workspace", "environment", "--wheels", "nowhere")
    assert code == 2
    assert "is not a folder" in err


def test_a_built_environment_whose_wheels_differ_is_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    pinned(tmp_path, OTHER)
    stand_in(tmp_path, OTHER)
    monkeypatch.setattr(
        pin_module,
        "_findings",
        lambda wheels, envs: [Finding("cm-kit", OTHER, "w.whl", "ab", CHANGED, ("cmkit/x.py",))],
    )
    code, out, _ = run(tmp_path, capsys, "workspace", "environment", "--wheels", str(tmp_path))
    assert code == 1
    assert "cm-kit " + OTHER + " changed: cmkit/x.py" in out


def test_upgrade_pins_a_workspace_with_a_backup(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store.create(tmp_path)
    workspace_module.workspace_file(tmp_path).unlink()
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade", "--dry-run")
    assert code == 0
    assert f"Would pin cm-kit {__version__} in workspace.toml" in out
    assert not workspace_module.workspace_file(tmp_path).exists()
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade")
    assert code == 0
    assert f"Pinned cm-kit {__version__} in workspace.toml" in out
    assert "Backed up to" in out
    assert pin_module.pin_of(tmp_path) == kitpin.Pin("cm-kit", __version__)
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade")
    assert "nothing to upgrade" in out
    assert len(list((tmp_path / "backups").iterdir())) == 1


def test_upgrade_changes_an_earlier_pin_and_backs_the_old_one_up(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    store.create(tmp_path)
    pinned(tmp_path, EARLIER)
    monkeypatch.setenv("CM_PINNED_RUN", __version__)
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade")
    assert code == 0
    assert f"Pinned cm-kit {__version__} in workspace.toml, from {EARLIER}" in out
    (made,) = (tmp_path / "backups").iterdir()
    assert f'version = "{EARLIER}"' in (made / "workspace.toml").read_text()


def test_upgrade_refuses_a_pin_of_another_kit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store.create(tmp_path)
    kitpin.write(
        workspace_module.workspace_file(tmp_path),
        kitpin.Pin("cmdb-kit", __version__),
        workspace_module.FORMATS,
    )
    code, _, err = run(tmp_path, capsys, "workspace", "upgrade")
    assert code == 2
    assert "runs cmdb-kit, not cm-kit" in err


def test_upgrade_to_a_kit_runs_that_versions_upgrade(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[Path, Path, object]] = []
    store.create(tmp_path)
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    seen = stand_in(tmp_path, OTHER, code=0)
    monkeypatch.setattr(kitenv, "build", lambda *a: calls.append(a))
    code, out, _ = run(
        tmp_path,
        capsys,
        "workspace",
        "upgrade",
        "--kit",
        OTHER,
        "--wheels",
        str(wheels),
        "--dry-run",
    )
    assert code == 0
    assert calls == []
    assert seen.read_text() == f"--workspace {tmp_path} workspace upgrade --dry-run|{OTHER}"


def test_upgrade_to_a_kit_builds_its_environment_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[Path, Path, object]] = []
    _built(monkeypatch, calls)
    store.create(tmp_path)
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    code, out, _ = run(
        tmp_path, capsys, "workspace", "upgrade", "--kit", OTHER, "--wheels", str(wheels)
    )
    assert calls == [(pin_module.environment_of(tmp_path, OTHER), wheels, [f"cm-kit=={OTHER}"])]
    assert f"Built {pin_module.environment_of(tmp_path, OTHER)}" in out


def test_upgrade_to_an_earlier_kit_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store.create(tmp_path)
    code, _, err = run(tmp_path, capsys, "workspace", "upgrade", "--kit", EARLIER)
    assert code == 2
    assert f"{EARLIER} is earlier than the pin, {__version__}" in err
    assert "restore a backup" in err


def test_upgrade_to_the_running_kit_runs_here(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store.create(tmp_path)
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade", "--kit", __version__)
    assert code == 0
    assert "nothing to upgrade" in out
    assert "is not built" in out and "cm workspace environment" in out


def test_a_new_workspace_starts_pinned_and_an_existing_store_does_not(tmp_path: Path) -> None:
    new = tmp_path / "new"
    new.mkdir()
    store.create(new)
    assert pin_module.pin_of(new) == kitpin.Pin("cm-kit", __version__)
    old = tmp_path / "old"
    old.mkdir()
    store.create(old)
    workspace_module.workspace_file(old).unlink()
    store.create(old)
    assert not workspace_module.workspace_file(old).exists()


def test_the_backup_has_the_pin(tmp_path: Path) -> None:
    store.create(tmp_path)
    made = store._backup(tmp_path, store._now())
    assert (made / "workspace.toml").is_file()


@pytest.mark.parametrize("agent", ["linux", "windows"])
def test_the_pipelines_install_the_pinned_version(agent: str) -> None:
    for text in (template.render(agent), template.compliance()):
        assert "workspace.toml" in text
        assert "cm-kit==" in text
    assert "-r " in template.compliance()


def test_the_install_line_reads_the_pin(tmp_path: Path) -> None:
    script = template.REQUIREMENT_SCRIPT
    pinned(tmp_path, "0.12.0")
    path = workspace_module.workspace_file(tmp_path)
    lines = []
    for _ in range(2):
        namespace: dict[str, object] = {}
        exec(compile(script.replace("{pin}", str(path)), "pin", "exec"), namespace)  # noqa: S102
        lines.append(namespace["line"])
        path.unlink(missing_ok=True)
    assert lines == ["cm-kit==0.12.0", "cm-kit"]


def test_the_install_lines_name_the_pinned_modules(tmp_path: Path) -> None:
    path = workspace_module.workspace_file(tmp_path)
    kitpin.write(
        path,
        kitpin.Pin("cm-kit", "0.12.2", {"cm-kit-platform": "0.1.0"}),
        workspace_module.FORMATS,
    )
    namespace: dict[str, object] = {}
    script = template.REQUIREMENT_SCRIPT.replace("{pin}", str(path))
    exec(compile(script, "pin", "exec"), namespace)  # noqa: S102
    assert namespace["line"] == "cm-kit==0.12.2\ncm-kit-platform==0.1.0"


@pytest.mark.parametrize("agent", ["linux", "windows"])
def test_the_install_script_survives_the_shell(agent: str) -> None:
    text = template.render(agent)
    line = next(x for x in text.splitlines() if "cm-kit.txt" in x and " -c " in x)
    script = line.split(' -c "', 1)[1].rsplit('" >', 1)[0]
    assert '"' not in script and "%" not in script and "!" not in script


def test_the_check_reports_wheels_and_pins(tmp_path: Path) -> None:
    here = tmp_path / "cm-workspace"
    other = tmp_path / "proto-workspace"
    bare = tmp_path / "bare"
    for folder in (here, other, bare):
        folder.mkdir()
    pinned(here, __version__)
    pinned(other, OTHER)
    findings = [
        Finding("cm-kit", __version__, "a.whl", "aa", MATCHES),
        Finding("kit-core", "0.3.0", "b.whl", "bb", CHANGED, ("kitcore/pin.py",)),
        Finding("left", "1.0", "", "", MISSING),
    ]
    listed = pin_module.listed(here, {"proto": str(other), "bare": str(bare)})
    stand_in(here, __version__)
    listed = pin_module.listed(here, {"proto": str(other), "bare": str(bare)})
    assert [(w.name, w.version, w.built) for w in listed] == [
        ("cm-workspace", __version__, True),
        ("proto", OTHER, False),
        ("bare", "", False),
    ]
    faults = pin_module.faults(tmp_path / "wheels", findings, listed)
    kinds = [(f.repository, f.kind, f.line) for f in faults]
    assert kinds == [
        ("kit-core", "Changed wheel", "b.whl"),
        ("left", "Not in wheel folder", "left 1.0"),
        ("proto", "No environment", f"cm-kit {OTHER}"),
        ("bare", "No pin", "workspace.toml"),
    ]
    assert pin_module.faults(None, [], listed[:1])[0].kind == "Not checked"
    shown = pin_module.listed_text(listed)
    assert "proto" in shown and OTHER in shown and "not built" in shown


def test_the_local_file_takes_the_wheel_folder_and_the_workspaces(tmp_path: Path) -> None:
    from cmkit import settings

    (tmp_path / "cm-local.toml").write_text(
        '[kit]\nwheels = "C:/cm/kits/cm-wheels"\n\n[workspaces]\nproto = "C:/cm/p"\n'
    )
    assert settings.local_kit(tmp_path) == ("C:/cm/kits/cm-wheels", {"proto": "C:/cm/p"})
    (tmp_path / "cm-local.toml").write_text("[kit]\nwheels = 3\n")
    with pytest.raises(settings.BadSettingsFile, match="kit.wheels has to be"):
        settings.local_kit(tmp_path)
    (tmp_path / "cm-local.toml").write_text("[kit]\nother = 'x'\n")
    with pytest.raises(settings.BadSettingsFile, match="has no line kit.other"):
        settings.local_kit(tmp_path)
    (tmp_path / "cm-local.toml").unlink()
    assert settings.local_kit(tmp_path) == ("", {})


def _site_wheel(env: Path, name: str, version: str, folder: Path) -> None:
    """Write a one-file wheel into a folder and unpack it into a stand-in environment."""
    import base64
    import hashlib
    import zipfile

    package = name.replace("-", "_")
    info = f"{package}-{version}.dist-info"
    files = {
        f"{package}/__init__.py": b"",
        f"{info}/METADATA": f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n".encode(),
    }
    record = [
        f"{item},sha256="
        + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
        + f",{len(data)}"
        for item, data in files.items()
    ]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{package}-{version}-py3-none-any.whl"
    with zipfile.ZipFile(path, "w") as archive:
        for item, data in files.items():
            archive.writestr(item, data)
        archive.writestr(f"{info}/RECORD", "\n".join([*record, f"{info}/RECORD,,"]) + "\n")
    site = env / "lib" / "python3.14" / "site-packages"
    site.mkdir(parents=True)
    with zipfile.ZipFile(path) as archive:
        archive.extractall(site)


def test_the_check_reads_the_wheels_of_each_built_environment(tmp_path: Path) -> None:
    here = tmp_path / "here"
    other = tmp_path / "other"
    wheels = tmp_path / "wheels"
    for folder in (here, other):
        folder.mkdir()
    pinned(here, __version__)
    pinned(other, OTHER)
    env = pin_module.environment_of(other, OTHER)
    _site_wheel(env, "demo-kit", "1.0.0", wheels)
    stand_in_program = pin_module.program(env)
    stand_in_program.parent.mkdir(parents=True)
    stand_in_program.write_text("")
    (here / "cm-local.toml").write_text(
        f"[kit]\nwheels = {str(wheels)!r}\n\n[workspaces]\nother = {str(other)!r}\n"
    )
    found, listed = pin_module.check(here)
    assert [w.built for w in listed] == [False, True]
    assert not [f for f in found if f.repository == "demo-kit"]
    assert [f for f in found if f.kind == "Not in wheel folder"]


def test_the_check_names_a_wheel_folder_that_is_not_there(tmp_path: Path) -> None:
    (tmp_path / "cm-local.toml").write_text("[kit]\nwheels = 'C:/nowhere'\n")
    found, _ = pin_module.check(tmp_path)
    assert found[0].kind == "Not checked"
    assert "C:/nowhere is not a folder" in found[0].detail


def test_the_check_names_a_pin_it_cannot_read(tmp_path: Path) -> None:
    workspace_module.workspace_file(tmp_path).write_text("format = 9\n")
    found, listed = pin_module.check(tmp_path)
    assert [f.kind for f in found] == ["Not checked", "Bad pin"]
    assert "no pin" in pin_module.listed_text(listed)


def test_a_build_that_fails_stops_the_environment_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(env: Path, wheels: Path, requirement: list[str]) -> None:
        named = ", ".join(requirement)
        raise kitenv.BuildFailed(f"{named} could not be installed from {wheels}: none")

    monkeypatch.setattr(kitenv, "build", fail)
    pinned(tmp_path, OTHER)
    code, _, err = run(tmp_path, capsys, "workspace", "environment", "--wheels", str(tmp_path))
    assert code == 2
    assert f"cm-kit=={OTHER} could not be installed" in err


def test_the_environment_command_names_a_pin_it_cannot_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace_module.workspace_file(tmp_path).write_text("[kit]\nname = 'cm-kit'\n")
    code, _, err = run(tmp_path, capsys, "workspace", "environment")
    assert code == 2
    assert "has no line kit.version" in err


def test_upgrade_refuses_a_pin_of_a_later_kit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    store.create(tmp_path)
    pinned(tmp_path, OTHER)
    monkeypatch.setenv("CM_PINNED_RUN", __version__)
    code, _, err = run(tmp_path, capsys, "workspace", "upgrade")
    assert code == 2
    assert f"runs cm-kit {OTHER}, later than this kit" in err


def test_the_wheel_check_of_the_running_environment_lists_its_distributions(
    tmp_path: Path,
) -> None:
    found = pin_module._findings(tmp_path, None)
    assert any(f.name == "cm-kit" for f in found)


def test_a_shortened_option_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        cli.main(["--work", str(tmp_path), "record", "status"])
    assert stopped.value.code == 2
    with pytest.raises(SystemExit):
        cli.main(["--workspace", str(tmp_path), "workspace", "upgrade", "--ki", "1.0.0"])


def test_a_pin_of_another_kit_stops_the_pinned_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    kitpin.write(
        workspace_module.workspace_file(tmp_path),
        kitpin.Pin("cmdb-kit", OTHER),
        workspace_module.FORMATS,
    )
    code, _, err = run(tmp_path, capsys, "record", "status")
    assert code == 2
    assert "runs cmdb-kit, not cm-kit" in err
    code, _, err = run(tmp_path, capsys, "workspace", "environment", "--wheels", str(tmp_path))
    assert code == 2
    assert "runs cmdb-kit, not cm-kit" in err


def test_the_version_and_the_help_run_in_the_kit_called(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pinned(tmp_path, OTHER)
    monkeypatch.chdir(tmp_path)
    assert pin_module.dispatch(["--version"]) is None
    assert pin_module.dispatch(["--help"]) is None
    assert pin_module.dispatch([]) is None


def test_a_pin_without_its_last_zero_is_this_version(tmp_path: Path) -> None:
    short = __version__[: -len(".0")] if __version__.endswith(".0") else __version__
    pinned(tmp_path, short)
    assert pin_module.dispatch(["--workspace", str(tmp_path), "record", "status"]) is None


def test_a_failed_migration_puts_the_pin_back(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    store.create(tmp_path)
    pinned(tmp_path, EARLIER)
    monkeypatch.setenv("CM_PINNED_RUN", __version__)
    monkeypatch.setattr(store, "_has_work", lambda db: True)

    def fail(db: object, at: str, own_transactions: bool = True) -> None:
        assert pin_module.pin_of(tmp_path) == kitpin.Pin("cm-kit", __version__)
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(store, "_bring_forward", fail)
    code, _, _ = run(tmp_path, capsys, "workspace", "upgrade")
    assert code == 2
    assert pin_module.pin_of(tmp_path) == kitpin.Pin("cm-kit", EARLIER)


def test_a_workspace_pinned_to_the_running_kit_needs_its_environment(tmp_path: Path) -> None:
    pinned(tmp_path, __version__)
    (listed,) = pin_module.listed(tmp_path, {})
    assert not listed.built
    assert [f.kind for f in pin_module.faults(tmp_path, [], [listed])] == ["No environment"]


def test_a_wheel_that_cannot_be_read_is_a_fault(tmp_path: Path) -> None:
    finding = Finding("cm-kit", __version__, "a.whl", "", UNREADABLE)
    assert [f.kind for f in pin_module.faults(tmp_path, [finding], [])] == ["Bad wheel"]


@pytest.mark.parametrize("agent", ["linux", "windows"])
def test_the_install_step_stops_when_the_pin_cannot_be_read(agent: str) -> None:
    text = template.render(agent)
    line = next(x for x in text.splitlines() if "cm-kit.txt" in x and " -c " in x)
    assert line.rstrip().endswith("|| exit 1")


def test_the_check_names_a_workspace_of_another_kit(tmp_path: Path) -> None:
    kitpin.write(
        workspace_module.workspace_file(tmp_path),
        kitpin.Pin("cmdb-kit", "1.0.0"),
        workspace_module.FORMATS,
    )
    (listed,) = pin_module.listed(tmp_path, {})
    assert [f.kind for f in pin_module.faults(tmp_path, [], [listed])] == ["Bad pin"]
    assert "runs cmdb-kit, not cm-kit" in listed.problem


def test_the_environment_takes_the_modules_installed_beside_the_kit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[Path, Path, object]] = []

    def build(env: Path, wheels: Path, requirements: object) -> None:
        calls.append((env, wheels, requirements))
        pin_module.program(env).parent.mkdir(parents=True)
        pin_module.program(env).write_text("")

    monkeypatch.setattr(kitenv, "build", build)
    monkeypatch.setattr(pin_module, "_findings", lambda wheels, envs: [])
    monkeypatch.setattr(pin_module, "module_packages", lambda: ["cm-kit-platform"])
    pinned(tmp_path, OTHER)
    code, out, _ = run(tmp_path, capsys, "workspace", "environment", "--wheels", str(tmp_path))
    assert code == 0
    assert calls[0][2] == [f"cm-kit=={OTHER}", "cm-kit-platform"]
    assert "with cm-kit 0.99.0, cm-kit-platform from" in out


def test_the_module_packages_are_those_cm_loads(monkeypatch: pytest.MonkeyPatch) -> None:
    from cmkit import extensions

    module = extensions.Module("platform", "", "cm-kit-platform", "0.1.0", object())
    monkeypatch.setattr(extensions, "load", lambda: [module])
    assert pin_module.module_packages() == ["cm-kit-platform"]


def _modules(monkeypatch: pytest.MonkeyPatch, versions: dict[str, str]) -> None:
    monkeypatch.setattr(pin_module, "module_versions", lambda: dict(versions))


def test_the_module_versions_are_those_cm_loads(monkeypatch: pytest.MonkeyPatch) -> None:
    from cmkit import extensions

    module = extensions.Module("team", "", "team-module", "0.1.0", object())
    monkeypatch.setattr(extensions, "load", lambda: [module])
    assert pin_module.module_versions() == {"team-module": "0.1.0"}


def test_upgrade_pins_the_modules_installed_beside_the_kit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _modules(monkeypatch, {"cm-kit-platform": "0.1.0"})
    store.create(tmp_path)
    workspace_module.workspace_file(tmp_path).unlink()
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade")
    assert code == 0
    assert pin_module.pin_of(tmp_path) == kitpin.Pin(
        "cm-kit", __version__, {"cm-kit-platform": "0.1.0"}
    )


def test_the_environment_installs_the_pinned_module_versions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[Path, Path, object]] = []
    _built(monkeypatch, calls)
    kitpin.write(
        workspace_module.workspace_file(tmp_path),
        kitpin.Pin("cm-kit", OTHER, {"cm-kit-platform": "0.1.0"}),
        workspace_module.FORMATS,
    )
    code, out, _ = run(tmp_path, capsys, "workspace", "environment", "--wheels", str(tmp_path))
    assert code == 0
    assert calls[0][2] == [f"cm-kit=={OTHER}", "cm-kit-platform==0.1.0"]
    assert f"with cm-kit {OTHER}, cm-kit-platform 0.1.0 from" in out


def test_upgrade_to_the_running_kit_builds_its_missing_environment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[Path, Path, object]] = []
    _built(monkeypatch, calls)
    _modules(monkeypatch, {"cm-kit-platform": "0.1.0"})
    store.create(tmp_path)
    pinned(tmp_path, EARLIER)
    code, out, _ = run(
        tmp_path, capsys, "workspace", "upgrade", "--kit", __version__, "--wheels", str(tmp_path)
    )
    assert code == 0
    env = pin_module.environment_of(tmp_path, __version__)
    assert calls == [(env, tmp_path, [f"cm-kit=={__version__}", "cm-kit-platform==0.1.0"])]
    assert f"Pinned cm-kit {__version__}" in out
    code, out, _ = run(
        tmp_path, capsys, "workspace", "upgrade", "--kit", __version__, "--wheels", str(tmp_path)
    )
    assert len(calls) == 1


def test_upgrade_pins_a_module_installed_after_the_kit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    store.create(tmp_path)
    _modules(monkeypatch, {"cm-kit-platform": "0.1.0"})
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade", "--dry-run")
    assert f"Would pin cm-kit {__version__} with cm-kit-platform 0.1.0 in workspace.toml" in out
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade")
    assert code == 0
    assert f"Pinned cm-kit {__version__} with cm-kit-platform 0.1.0 in workspace.toml" in out
    assert pin_module.pin_of(tmp_path) == kitpin.Pin(
        "cm-kit", __version__, {"cm-kit-platform": "0.1.0"}
    )
    code, out, _ = run(tmp_path, capsys, "workspace", "upgrade")
    assert "nothing to upgrade" in out


def test_the_pin_names_each_module_of_the_tool_at_the_release_and_another_at_its_own() -> None:
    from cmkit import extensions

    beside = [
        extensions.Module("cmdb", "the CMDB", "cmdb-kit", "0.6.0", None),
        extensions.Module("platform", "the platform", "cm-kit-platform", "0.2.0", None),
        extensions.Module("team", "a team's module", "team-module", "2.1.0", None),
    ]
    assert pin_module.pinned_versions(beside) == {
        "cmdb-kit": __version__,
        "cm-kit-platform": __version__,
        "team-module": "2.1.0",
    }
