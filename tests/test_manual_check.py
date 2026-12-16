"""The manual's checker: runnable blocks with their PowerShell twins, links, and the runner."""

import importlib.util
from pathlib import Path
from types import ModuleType

TOP = Path(__file__).resolve().parents[1]


def _tool() -> ModuleType:
    found = importlib.util.spec_from_file_location("manual", TOP / "tools/manual.py")
    assert found and found.loader
    module = importlib.util.module_from_spec(found)
    found.loader.exec_module(module)
    return module


TWINNED = """# Start

```bash
export CM_SERVER=localhost
cm database status
```

```powershell
$env:CM_SERVER = "localhost"
cm database status
```
"""


def _page(tmp_path: Path, text: str) -> Path:
    page = tmp_path / "page.md"
    page.write_text(text, encoding="utf-8")
    return page


def test_a_bash_block_and_its_powershell_twin_say_the_same(tmp_path: Path) -> None:
    tool = _tool()
    page = _page(tmp_path, TWINNED)
    try:
        assert tool.block_faults(page) == []
        page.write_text(TWINNED.replace("cm database status\n```\n\n```bash", ""), "utf-8")
        page.write_text(TWINNED.replace('"localhost"', '"elsewhere"'), encoding="utf-8")
        assert tool.block_faults(page) == [
            f"{page.as_posix()}:3: the powershell block says otherwise"
        ]
    finally:
        page.unlink()


def test_a_line_the_test_cannot_run_is_a_fault() -> None:
    tool = _tool()
    assert tool.statement("bash", "mkdir work") is None
    assert tool.statement("bash", "cm record start \\") is None
    assert tool.statement("powershell", "cm cmdb tables plan") == ("cm", "cm cmdb tables plan")
    assert tool.statement("powershell", "cm x --server $env:CM_SERVER") == (
        "cm",
        "cm x --server $CM_SERVER",
    )
    assert tool.statement("bash", "# a comment") == ()


def test_a_link_to_no_file_or_no_heading_is_a_fault(tmp_path: Path) -> None:
    tool = _tool()
    page = _page(tmp_path, "# Here\n\n[ok](#here) [gone](missing.md) [no](#there)\n")
    try:
        assert [f.split(": ", 1)[1] for f in tool.link_faults(page)] == [
            "missing.md leads to no file",
            "#there leads to no heading",
        ]
    finally:
        page.unlink()


def test_the_runner_sets_variables_and_runs_each_cm_command_in_order(tmp_path: Path) -> None:
    tool = _tool()
    page = _page(
        tmp_path, TWINNED.replace("cm database status", 'cm database status --server "$CM_SERVER"')
    )
    words: list[list[str]] = []
    try:
        ran = tool.run_page(page, {}, lambda argv: words.append(argv) or 0)
    finally:
        page.unlink()
    assert words == [["database", "status", "--server", "localhost"]]
    assert [code for _, code in ran] == [0]


def test_the_manual_as_it_stands_passes() -> None:
    assert _tool().main() == 0


def test_the_first_tutorial_names_the_kit_s_latest_migration() -> None:
    from cmkit.database import schema

    latest = schema.MIGRATIONS[-1]
    page = (TOP / "docs/manual/tutorials/first-workspace.md").read_text(encoding="utf-8")
    assert f"Ran migration {latest.number}, {latest.name}" in page
    assert f"records is at migration {latest.number}; cm-kit knows {latest.number}" in page


def test_a_page_states_the_exit_a_command_means_to_have(tmp_path: Path) -> None:
    tool = _tool()
    assert tool.statement("bash", "# exits 1: the audit fails") == ("exits", "1")
    page = _page(tmp_path, TWINNED.replace("cm database status", "# exits 1\ncm database status"))
    assert tool.block_faults(page) == []
    assert [code for _, code in tool.run_page(page, {}, lambda _: 1)] == [0]
    assert [code for _, code in tool.run_page(page, {}, lambda _: 0)] == [1]
