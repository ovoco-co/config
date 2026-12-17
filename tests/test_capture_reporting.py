"""The reporting capture keeps what the loader reads and replaces what's private."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from fakes.ado_server import FakeAdo, demo, serving

from cmkit import ado

TOP = Path(__file__).resolve().parents[1]


def _tool() -> ModuleType:
    found = importlib.util.spec_from_file_location(
        "capture_reporting", TOP / "tools/capture_reporting.py"
    )
    assert found and found.loader
    module = importlib.util.module_from_spec(found)
    found.loader.exec_module(module)
    return module


TOOL = _tool()
SERVER = "https://tfs.corp.example:8443/tfs/DefaultCollection"
GUID = "6f1c2a3b-0d4e-4f5a-9b8c-7d6e5f4a3b2c"


def _revision(person: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": 101,
        "rev": 3,
        "fields": {
            "System.Id": 101,
            "System.Rev": 3,
            "System.State": "Approved",
            "System.WorkItemType": "Feature",
            "System.ChangedDate": "2026-01-05T10:00:00Z",
            "System.Title": "Secret program name",
            "System.AreaPath": "Apollo\\Ground\\Radar",
            "System.ChangedBy": person,
            "System.CreatedBy": "Alex Kim <CORP\\akim>",
        },
        "url": f"{SERVER}/{GUID}/_apis/wit/workItems/101/revisions/3",
    }


def test_the_loader_s_fields_are_kept() -> None:
    person = {"displayName": "Alex Kim", "uniqueName": "CORP\\akim", "id": GUID}
    fields = TOOL.Redactor(SERVER, "Apollo").value(_revision(person))["fields"]
    assert fields["System.Id"] == 101
    assert fields["System.State"] == "Approved"
    assert fields["System.WorkItemType"] == "Feature"
    assert fields["System.ChangedDate"] == "2026-01-05T10:00:00Z"


def test_people_text_paths_and_the_server_are_replaced() -> None:
    person = {"displayName": "Alex Kim", "uniqueName": "CORP\\akim", "id": GUID, "imageUrl": "x"}
    out = TOOL.Redactor(SERVER, "Apollo").value(_revision(person))
    said = json.dumps(out)
    for private in ("Alex", "akim", "CORP", "Secret", "Apollo", "Radar", "tfs.corp", GUID):
        assert private not in said, private
    assert out["fields"]["System.ChangedBy"]["displayName"] == "Person 1"
    assert out["fields"]["System.Title"] == "<text, 19 chars>"
    assert out["fields"]["System.AreaPath"] == "<path, 3 levels>"
    assert out["fields"]["System.CreatedBy"] == "<person as text, 20 chars>"
    assert out["url"].startswith("https://ado.example/collection/00000000-")


def test_the_same_person_and_guid_are_replaced_the_same_way() -> None:
    redactor = TOOL.Redactor(SERVER, "Apollo")
    first = redactor.value({"displayName": "Alex Kim", "uniqueName": "CORP\\akim", "id": GUID})
    other = redactor.value({"displayName": "Sam Lee", "uniqueName": "CORP\\slee"})
    again = redactor.value({"displayName": "Alex Kim", "uniqueName": "corp\\AKIM", "id": GUID})
    assert first == again
    assert other["displayName"] == "Person 2"


def test_the_lists_are_asked_as_the_loader_would() -> None:
    asked = TOOL.asked(SERVER, "Apollo", 50)
    revisions = asked["workitemrevisions"]
    assert revisions.startswith(f"{SERVER}/Apollo/_apis/wit/reporting/workitemrevisions?")
    assert "System.ChangedDate" in revisions and "includeIdentityRef=true" in revisions
    assert "%24maxPageSize=50" in revisions
    assert asked["workitemlinks"].endswith("/_apis/wit/reporting/workitemlinks?api-version=7.0")


class _Client:
    def __init__(self, pages: dict[str, Any]) -> None:
        self.pages = pages

    def first_page(self, url: str) -> tuple[dict[str, Any], bool]:
        for name, page in self.pages.items():
            if f"/{name}?" in url:
                if isinstance(page, Exception):
                    raise page
                return page, True
        raise AssertionError(url)


def test_a_refused_list_is_recorded_and_the_other_kept() -> None:
    client = _Client(
        {
            "workitemrevisions": {"values": [], "isLastBatch": True},
            "workitemlinks": ado.ServerError(f"{SERVER} said 404 for workitemlinks"),
        }
    )
    pages = TOOL.capture(client, TOOL.asked(SERVER, "Apollo", 5), TOOL.Redactor(SERVER, "Apollo"))
    assert pages["workitemrevisions"]["answer"] == {"values": [], "isLastBatch": True}
    assert pages["workitemrevisions"]["more"] is True
    assert pages["workitemlinks"] == {
        "refused": "https://ado.example/collection said 404 for workitemlinks"
    }


def test_a_run_writes_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("CM_TOKEN", "a-token-the-fake-server-takes")
    out = tmp_path / "capture.json"
    with serving(demo(FakeAdo())) as collection:
        assert TOOL.main([collection, "Demo", str(out)]) == 0
    written = json.loads(out.read_text(encoding="utf-8"))
    assert set(written) == {"workitemrevisions", "workitemlinks"}
    assert "Wrote" in capsys.readouterr().out


def test_no_token_is_refused(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("CM_TOKEN", raising=False)
    assert TOOL.main(["https://ado.example/c", "P", str(tmp_path / "c.json")]) == 1
