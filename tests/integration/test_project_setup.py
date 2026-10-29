"""The setup on the test project's process: a state and a field read absent, added, and dropped."""

import json
import os
import time
import urllib.error
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit import settings as settings_module
from tests.integration.test_unit_test_audit import API, call

pytestmark = pytest.mark.integration


class Process:
    """The test project's process, with the calls that drop what the test adds to it."""

    def __init__(self, found: settings_module.Settings, token: str) -> None:
        self.found, self.token = found, token
        project = call(
            "GET",
            f"{found.collection}/_apis/projects/{found.project}?includeCapabilities=true&{API}",
            token,
        )
        self.id = project["capabilities"]["processTemplate"]["templateTypeId"]
        self.base = f"{found.collection}/_apis/work/processes/{self.id}/workitemtypes"
        self.groups_before = {k: self.group_ids(k) for k in self.types().values()}

    def types(self) -> dict[str, str]:
        found = call("GET", f"{self.base}?{API}", self.token)["value"]
        return {t["name"]: t["referenceName"] for t in found if t["name"] in ("Feature", "Bug")}

    def group_ids(self, kind: str) -> set[str]:
        layout = call("GET", f"{self.base}/{kind}/layout?{API}", self.token)
        return {
            g["id"]
            for page in layout["pages"]
            for section in page.get("sections") or []
            for g in section.get("groups") or []
        }

    def drop(self, state: str, field: str) -> None:
        """Take the state and the field off Feature and Bug, then the field off the collection."""
        for kind in self.types().values():
            for found in call("GET", f"{self.base}/{kind}/states?{API}", self.token)["value"]:
                if found["name"] == state:
                    call("DELETE", f"{self.base}/{kind}/states/{found['id']}?{API}", self.token)
            fields = call("GET", f"{self.base}/{kind}/fields?{API}", self.token)["value"]
            if any(f["referenceName"] == field for f in fields):
                call("DELETE", f"{self.base}/{kind}/fields/{field}?{API}", self.token)
            self.drop_new_groups(kind)
        for _ in range(20):
            try:
                call(
                    "DELETE", f"{self.found.collection}/_apis/wit/fields/{field}?{API}", self.token
                )
                return
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    return
                # the server keeps the field linked to a type for a short while (VS402806)
                time.sleep(3)

    def drop_new_groups(self, kind: str) -> None:
        layout = call("GET", f"{self.base}/{kind}/layout?{API}", self.token)
        for page in layout["pages"]:
            for section in page.get("sections") or []:
                for group in section.get("groups") or []:
                    if group["id"] not in self.groups_before.get(kind, set()):
                        call(
                            "DELETE",
                            f"{self.base}/{kind}/layout/pages/{page['id']}/sections/"
                            f"{section['id']}/groups/{group['id']}?{API}",
                            self.token,
                        )


@pytest.fixture
def server(tmp_path: Path) -> Iterator[tuple[Path, Process, str, str]]:
    found = settings_module.load(Path(os.environ["CM_TEST_WORKSPACE"]))
    token = os.environ[found.token_variable]
    stamp = time.strftime("%Y%m%d%H%M%S")
    state, field = f"Withdrawn{stamp}", f"Custom.CmkitSetup{stamp}"
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "Setup"\nnetwork = "office"\n'
        f'[work_tracking]\ncollection = "{found.collection}"\nproject = "{found.project}"\n'
        f'token_variable = "{found.token_variable}"\nwithdrawn_states = ["{state}"]\n'
        f'design_document_field = "{field}"\napprover_group = "No Such Group {stamp}"\n'
    )
    process = Process(found, token)
    yield tmp_path, process, state, field
    process.drop(state, field)


def rows(folder: Path, capsys: pytest.CaptureFixture[str], *more: str) -> list[dict[str, Any]]:
    cli.main(["--workspace", str(folder), "--json", "project", "setup", *more])
    found: list[dict[str, Any]] = json.loads(capsys.readouterr().out)["rows"]
    return found


def result(found: list[dict[str, Any]], kind: str, item: str) -> str:
    return str(next(r["Result"] for r in found if r["Type"] == kind and r["Item"] == item))


def test_the_setup_reads_adds_and_then_reads_present_a_state_and_a_field(
    server: tuple[Path, Process, str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    folder, process, state, field = server
    before = rows(folder, capsys)
    assert result(before, "Feature", f"State {state}") == "absent"
    assert result(before, "Bug", f"State {state}") == "absent"
    assert result(before, "Feature", f"Field {field}") == "absent"
    assert rows(folder, capsys) == before
    written = rows(folder, capsys, "--write")
    assert result(written, "Feature", f"State {state}") == "added"
    assert result(written, "Bug", f"State {state}") == "added"
    assert result(written, "Feature", f"Field {field}") == "added"
    assert result(written, "Feature", "Rule on Approved") != "added"
    again = rows(folder, capsys, "--write")
    assert "added" not in {r["Result"] for r in again}
    assert result(again, "Feature", f"State {state}") == "present"
    assert result(again, "Feature", f"Field {field}") == "present"
    feature = process.types()["Feature"]
    layout = call("GET", f"{process.base}/{feature}/layout?{API}", process.token)
    controls = [
        c.get("id")
        for page in layout["pages"]
        for section in page.get("sections") or []
        for g in section.get("groups") or []
        for c in g.get("controls") or []
    ]
    assert field in controls
