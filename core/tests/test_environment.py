import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from kitcore import environment
from kitcore.environment import BuildFailed


def test_an_environment_is_named_by_its_kit_and_version(tmp_path: Path) -> None:
    assert environment.folder(tmp_path, "cm-kit", "0.12.0") == tmp_path / "cm-kit-0.12.0"


def test_a_command_path_on_each_system(tmp_path: Path) -> None:
    assert environment.command(tmp_path, "cm", windows=True) == tmp_path / "Scripts" / "cm.exe"
    assert environment.command(tmp_path, "cm", windows=False) == tmp_path / "bin" / "cm"


def test_an_environment_built_from_the_folder_runs_its_command(
    tmp_path: Path, make_wheel: Callable[..., Path]
) -> None:
    wheels = tmp_path / "wheels"
    make_wheel(wheels, "demo-kit", "1.0.0", script="demo")
    make_wheel(wheels, "demo-kit", "2.0.0", script="demo")
    env = tmp_path / "envs" / "demo-kit-1.0.0"
    environment.build(env, wheels, "demo-kit==1.0.0")
    assert environment.run(environment.command(env, "demo"), ["7"], {}) == 7
    shown = subprocess.run(
        [
            str(environment.command(env, "python")),
            "-c",
            "import importlib.metadata as m;print(m.version('demo-kit'))",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert shown.stdout.strip() == "1.0.0"


def test_a_build_with_no_matching_wheel_leaves_no_folder(
    tmp_path: Path, make_wheel: Callable[..., Path]
) -> None:
    wheels = tmp_path / "wheels"
    make_wheel(wheels, "demo-kit", "1.0.0")
    env = tmp_path / "envs" / "demo-kit-9.0.0"
    with pytest.raises(BuildFailed, match="demo-kit==9.0.0 could not be installed from"):
        environment.build(env, wheels, "demo-kit==9.0.0")
    assert not env.exists()


def test_a_build_that_cannot_start_leaves_no_folder(tmp_path: Path) -> None:
    env = tmp_path / "envs" / "demo-kit-1.0.0"
    with pytest.raises(BuildFailed, match="could not be made"):
        environment.build(env, tmp_path, "demo-kit", python=str(tmp_path / "no-python"))
    assert not env.exists()


def test_a_build_that_cannot_start_names_the_program_by_its_path_as_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError(2, "No such file or directory", r"C:\py\python.exe")

    monkeypatch.setattr(subprocess, "run", missing)
    with pytest.raises(BuildFailed) as raised:
        environment.build(tmp_path / "env", tmp_path, "demo-kit")
    assert str(raised.value).endswith(
        r"could not be made: No such file or directory: C:\py\python.exe"
    )


def test_run_passes_the_variables_given(tmp_path: Path) -> None:
    script = tmp_path / "show.py"
    script.write_text("import os, sys\nsys.exit(int(os.environ['KIT_TEST_CODE']))\n")
    code = environment.run(Path(sys.executable), [str(script)], {"KIT_TEST_CODE": "5"})
    assert code == 5


def test_the_site_packages_folders_of_an_environment(tmp_path: Path) -> None:
    windows = tmp_path / "w" / "Lib" / "site-packages"
    linux = tmp_path / "l" / "lib" / "python3.14" / "site-packages"
    for folder in (windows, linux):
        folder.mkdir(parents=True)
    assert environment.site_packages(tmp_path / "w") == [windows]
    assert environment.site_packages(tmp_path / "l") == [linux]
    assert environment.installed(tmp_path / "l") == []


def test_a_built_environment_lists_what_it_installed(
    tmp_path: Path, make_wheel: Callable[..., Path]
) -> None:
    wheels = tmp_path / "wheels"
    make_wheel(wheels, "demo-kit", "1.0.0")
    env = tmp_path / "env"
    environment.build(env, wheels, "demo-kit")
    names = {d.metadata["Name"] for d in environment.installed(env)}
    assert "demo-kit" in names


def test_an_environment_installs_each_requirement_given(
    tmp_path: Path, make_wheel: Callable[..., Path]
) -> None:
    wheels = tmp_path / "wheels"
    make_wheel(wheels, "demo-kit", "1.0.0")
    make_wheel(wheels, "demo-module", "2.0.0")
    env = tmp_path / "env"
    environment.build(env, wheels, ["demo-kit==1.0.0", "demo-module"])
    names = {d.metadata["Name"] for d in environment.installed(env)}
    assert {"demo-kit", "demo-module"} <= names
