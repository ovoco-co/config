"""The output a manual page shows after a check is held to what its command printed."""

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


PAGE = """# A page

```text
Bash:
export SQL_DATABASE=cm_tutorial
```

```bash
cm database upgrade
cm database status
```

```powershell
cm database upgrade
cm database status
```

**Check:** the database is at the latest
migration:

```text
cm_tutorial: records is at migration 10
...
```

```text
Not a check: no paragraph names it.
```
"""


def test_a_check_follows_the_last_command_before_it(tmp_path: Path) -> None:
    tool = _tool()
    (check,) = tool.checks_of(PAGE)
    assert check.after == 2
    assert check.lines == ("cm_tutorial: records is at migration 10",)


def test_the_page_s_example_values_are_read_as_the_run_s(tmp_path: Path) -> None:
    tool = _tool()
    page = tmp_path / "page.md"
    page.write_text(PAGE, encoding="utf-8")
    environ = {"SQL_DATABASE": "cm_test_1"}
    assert tool.unshown(page, ["Ran", "cm_test_1: records is at migration 10\n"], environ) == []
    assert tool.unshown(page, ["Ran", "cm_test_1: records is at migration 9\n"], environ) == [
        "command 2 didn't print: cm_test_1: records is at migration 10"
    ]
