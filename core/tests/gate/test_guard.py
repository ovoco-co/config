import json
from pathlib import Path

import pytest

pytest_plugins = ("pytester",)


def test_skips_written(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    record = tmp_path / "unit-skips.json"
    monkeypatch.setenv("KIT_GATE_SKIPS", str(record))
    pytester.makepyfile(
        test_probe="import pytest\n\n\ndef test_seeded():\n    pytest.skip('seeded')\n\n\n"
        "def test_runs():\n    pass\n"
    )
    pytester.runpytest_subprocess("-p", "kitcore.gate.guard")
    assert json.loads(record.read_text(encoding="utf-8")) == [
        {"node": "test_probe.py::test_seeded", "reason": "seeded"}
    ]


def test_empty_set_errors(pytester: pytest.Pytester) -> None:
    pytester.makeini("[pytest]\nempty_parameter_set_mark = fail_at_collect\n")
    pytester.makepyfile(
        test_probe="import pytest\n\n\n@pytest.mark.parametrize('page', [])\n"
        "def test_none(page):\n    pass\n"
    )
    result = pytester.runpytest_subprocess("-p", "kitcore.gate.guard")
    assert result.ret != 0
    result.stdout.fnmatch_lines(["*Empty parameter set in 'test_none'*"])


def run_guarded(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, folder: Path, test: str
) -> list[dict[str, str]]:
    record = folder.parent / "unit-writes.json"
    monkeypatch.setenv("KIT_GATE_WRITES", str(record))
    pytester.makepyfile(test_probe=test)
    pytester.runpytest_subprocess("-p", "kitcore.gate.guard")
    found: list[dict[str, str]] = json.loads(record.read_text(encoding="utf-8"))
    return found


def test_open_write_caught(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    monkeypatch.setenv("CM_WORKSPACE", str(workspace))
    test = f"def test_writes():\n    open(r'{workspace / 'record.db'}', 'w').close()\n"
    assert run_guarded(pytester, monkeypatch, workspace, test) == [
        {"test": "test_probe.py::test_writes", "path": str(workspace / "record.db")}
    ]


def test_remove_caught(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    workspace = tmp_path / "cmdb-workspace"
    workspace.mkdir()
    (workspace / "settings.toml").write_text("", encoding="utf-8")
    monkeypatch.setenv("CMDB_WORKSPACE", str(workspace))
    test = f"import os\n\n\ndef test_removes():\n    os.remove(r'{workspace / 'settings.toml'}')\n"
    assert run_guarded(pytester, monkeypatch, workspace, test) == [
        {"test": "test_probe.py::test_removes", "path": str(workspace / "settings.toml")}
    ]


def test_outside_passes(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    monkeypatch.setenv("CM_WORKSPACE", str(workspace))
    elsewhere = tmp_path / "elsewhere.txt"
    test = f"def test_writes_elsewhere():\n    open(r'{elsewhere}', 'w').close()\n"
    assert run_guarded(pytester, monkeypatch, workspace, test) == []


def test_listing_change_caught(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    monkeypatch.setenv("CM_WORKSPACE", str(workspace))
    target = (workspace / "output.txt").as_posix()
    test = (
        "import subprocess, sys\n\n\ndef test_child_writes():\n"
        "    subprocess.run(\n"
        f"        [sys.executable, '-c', \"open('{target}', 'w').write('x')\"], check=True\n"
        "    )\n"
    )
    assert run_guarded(pytester, monkeypatch, workspace, test) == [
        {"test": "", "path": str(workspace / "output.txt")}
    ]
