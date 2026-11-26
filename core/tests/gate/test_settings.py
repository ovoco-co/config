from pathlib import Path

import pytest
from kitcore.gate.settings import BadSettings, find, read

STEPS = """
[tool.kit-gate]
package = "cmkit"

[[tool.kit-gate.steps]]
name = "format"
commands = [["{python}", "-m", "ruff", "format", "--check", "cmkit"]]

[[tool.kit-gate.steps]]
name = "lint"
commands = [["{python}", "-m", "ruff", "check", "cmkit"]]

[[tool.kit-gate.steps]]
name = "unit"
commands = [["{python}", "-m", "pytest"]]
pytest = true
"""


def write(folder: Path, text: str, name: str = "pyproject.toml") -> Path:
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_steps_in_order(tmp_path: Path) -> None:
    settings = read(write(tmp_path, STEPS))
    assert [step.name for step in settings.steps] == ["format", "lint", "unit"]
    assert settings.steps[0].commands == (("{python}", "-m", "ruff", "format", "--check", "cmkit"),)
    assert settings.steps[2].pytest is True
    assert settings.package == "cmkit"


def test_duplicate_step_refused(tmp_path: Path) -> None:
    text = STEPS + '\n[[tool.kit-gate.steps]]\nname = "lint"\ncommands = [["ruff"]]\n'
    with pytest.raises(BadSettings, match="pyproject.toml: the step lint is named twice"):
        read(write(tmp_path, text))


def test_empty_skip_reason_refused(tmp_path: Path) -> None:
    text = STEPS + '\n[tool.kit-gate.allowed-skips]\n"tests/test_a.py::test_link" = " "\n'
    with pytest.raises(
        BadSettings, match="the allowed skip tests/test_a.py::test_link has no reason"
    ):
        read(write(tmp_path, text))


def test_missing_writer_refused(tmp_path: Path) -> None:
    (tmp_path / "cmkit").mkdir()
    (tmp_path / "cmkit" / "load.py").write_text("", encoding="utf-8")
    text = STEPS.replace(
        'package = "cmkit"',
        'package = "cmkit"\ndatabase-writers = ["cmkit/load.py", "cmkit/gone.py"]',
    )
    with pytest.raises(BadSettings, match="the database writer cmkit/gone.py does not exist"):
        read(write(tmp_path, text), tmp_path)


def test_lab_pyproject_read(tmp_path: Path) -> None:
    write(tmp_path, "[project]\nname = 'atcv1'\n")
    lab = write(tmp_path, STEPS, "lab/pyproject.toml")
    assert find(tmp_path) == lab
    assert find(tmp_path / "lab") == lab


def test_missing_table_refused(tmp_path: Path) -> None:
    path = write(tmp_path, "[project]\nname = 'cm-kit'\n")
    with pytest.raises(BadSettings, match=r"pyproject.toml has no \[tool.kit-gate\] table"):
        read(path)
    with pytest.raises(BadSettings, match=r"no \[tool.kit-gate\] in"):
        find(tmp_path)


def test_a_writers_step_names_its_own_package_and_writers(tmp_path: Path) -> None:
    (tmp_path / "cmdb" / "cmdbkit").mkdir(parents=True)
    (tmp_path / "cmdb" / "cmdbkit" / "load.py").write_text("", encoding="utf-8")
    text = STEPS + (
        '\n[[tool.kit-gate.steps]]\nname = "cmdb-writers"\nkind = "writers"\ncommands = []\n'
        'package = "cmdb/cmdbkit"\ndatabase-writers = ["cmdb/cmdbkit/load.py"]\n'
    )
    step = read(write(tmp_path, text), tmp_path).steps[-1]
    assert (step.package, step.writers) == ("cmdb/cmdbkit", ("cmdb/cmdbkit/load.py",))


def test_a_step_s_writer_that_does_not_exist_is_refused(tmp_path: Path) -> None:
    text = STEPS + (
        '\n[[tool.kit-gate.steps]]\nname = "cmdb-writers"\nkind = "writers"\ncommands = []\n'
        'package = "cmdb/cmdbkit"\ndatabase-writers = ["cmdb/cmdbkit/gone.py"]\n'
    )
    with pytest.raises(
        BadSettings, match="the database writer cmdb/cmdbkit/gone.py does not exist"
    ):
        read(write(tmp_path, text), tmp_path)
