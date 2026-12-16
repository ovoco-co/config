"""Every command of the manual's tutorials and how-to guides, run against SQL Server.

Each page's `bash` blocks run in order (`tools/manual.py` checks their PowerShell twins say the
same), in an empty folder, with a database of its own and a fake Azure DevOps server
(`tests/fakes/ado_server.py`) holding a small release's history. A page doesn't name the
reader's servers or secrets: it asks the reader to set variables, which this test sets for the
test servers, so the page's commands run as written:

- `SQL_SERVER` and `SQL_PORT`, the SQL Server; `SQL_USER`, its login;
- `SQL_DATABASE`, the CM database's name; `CM_DATABASE_PASSWORD`, the login's password;
- `ADO_COLLECTION`, `ADO_PROJECT` and `ADO_REPOSITORY`, the Azure DevOps collection, a project
  and a repository in it; `CM_TOKEN`, the personal access token.

A command that exits other than 0 fails the page, naming the command (Phase 6, step 6.2); so
does a line of the output a page shows after a `**Check:**` paragraph that the command before
it didn't print, read with the page's example values as the test's.
"""

import importlib.util
import os
from pathlib import Path
from types import ModuleType

import pytest
from fakes.ado_server import FakeAdo, demo, serving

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
    page: Path,
    database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    blocks = MANUAL.blocks_of(page.read_text(encoding="utf-8"))
    if not any(b.language == "bash" for b in blocks):
        pytest.skip(f"{page.name} gives no cm command to run: its commands are another tool's")
    host, _, port = os.environ.get("CM_TEST_SQLSERVER", "").partition(":")
    fake = demo(FakeAdo())
    monkeypatch.chdir(tmp_path)
    with serving(fake) as collection:
        held = {
            "SQL_SERVER": host,
            "SQL_PORT": port or "1433",
            "SQL_USER": "sa",
            "SQL_DATABASE": database,
            "CM_DATABASE_PASSWORD": os.environ.get("CM_TEST_SQL_PASSWORD", ""),
            "ADO_COLLECTION": collection,
            "ADO_PROJECT": "Demo",
            "ADO_REPOSITORY": "app",
            "CM_TOKEN": "a-token-the-fake-server-takes",
        }

        printed: list[str] = []

        def run(argv: list[str]) -> int:
            for name, value in held.items():
                monkeypatch.setenv(name, value)
            code = cli.main(argv)
            out, err = capsys.readouterr()
            printed.append(out + err)
            return code

        ran = MANUAL.run_page(page, held, run)
    failed = [
        (command, said) for (command, code), said in zip(ran, printed, strict=True) if code != 0
    ]
    assert ran, f"{page.name} runs no command"
    if failed:
        command, said = failed[0]
        pytest.fail(f"{page.name}: {command} exited other than 0, saying:\n{said}")
    assert not fake.unanswered, f"{page.name} asked the fake server for {fake.unanswered}"
    unshown = MANUAL.unshown(page, printed, held)
    if unshown:
        shown = "\n".join(f"--- command {n}:\n{said}" for n, said in enumerate(printed, 1))
        missing = "\n".join(unshown)
        pytest.fail(f"{page.name} shows output its commands didn't print:\n{missing}\n{shown}")
