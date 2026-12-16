"""Every command of the manual's tutorials and how-to guides, run against SQL Server.

Each page's `bash` blocks run in order (`tools/manual.py` checks their PowerShell twins say the
same), in an empty folder, with a database of its own. A page doesn't set the server or its
password, which are the reader's own: it asks the reader to set three variables, which this
test sets for the test server, so the page's commands run as written:

- `SQL_SERVER`, the server, as host or host:port;
- `SQL_DATABASE`, the CM database's name;
- `CM_DATABASE_PASSWORD`, the SQL login's password (the login here is `sa`).

A command that exits other than 0 fails the page, naming the command (Phase 6, step 6.2).
"""

import importlib.util
import os
from pathlib import Path
from types import ModuleType

import pytest

from cmkit import cli

TOP = Path(__file__).resolve().parents[2]


def _tool() -> ModuleType:
    found = importlib.util.spec_from_file_location("manual", TOP / "tools/manual.py")
    assert found and found.loader
    module = importlib.util.module_from_spec(found)
    found.loader.exec_module(module)
    return module


MANUAL = _tool()


@pytest.mark.parametrize("page", MANUAL.pages(), ids=lambda p: p.stem)
def test_the_page_s_commands_run(
    page: Path, database: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    given = {
        "SQL_SERVER": os.environ.get("CM_TEST_SQLSERVER", ""),
        "SQL_DATABASE": database,
        "CM_DATABASE_PASSWORD": os.environ.get("CM_TEST_SQL_PASSWORD", ""),
    }
    for name, value in given.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(tmp_path)

    def run(argv: list[str]) -> int:
        for name, value in held.items():
            monkeypatch.setenv(name, value)
        return cli.main(argv)

    held = dict(given)
    ran = MANUAL.run_page(page, held, run)
    failed = [command for command, code in ran if code != 0]
    assert not failed, f"{page.name}: {failed[0]} exited other than 0"
