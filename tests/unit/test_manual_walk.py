"""Faults a person alone with the manual met."""

from pathlib import Path

import pytest

from cmkit import cli
from cmkit.intake import convert
from cmkit.record import fields, manual
from cmkit.store import store
from tests.fakes import FakeClient
from tests.unit.status_store import WORKSPACE

INTAKE = (
    '[intake]\nexport_type = "Change Request"\nnumber_field = "Number"\n'
    'reference_field = "Requirement"\n'
)
REQUEST = "# A change\n\n| Field | Value |\n| --- | --- |\n| Type | Change Request |\n| Number | T-1 |\n| Requirement | R-1 |\n"  # noqa: E501
OTHER = (
    "# An assessment\n\n| Field | Value |\n| --- | --- |\n| Type | Assessment |\n| Number | T-2 |\n"  # noqa: E501
)
BARE = "# No type\n\n| Field | Value |\n| --- | --- |\n| Number | T-3 |\n"


def test_a_document_of_another_type_is_named_and_does_not_fail_the_convert(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "D"\nnetwork = "n"\n' + INTAKE)
    store.create(tmp_path)
    export = tmp_path / "export"
    export.mkdir()
    (export / "a.md").write_text(REQUEST)
    (export / "b.md").write_text(OTHER)
    assert cli.main(["--workspace", str(tmp_path), "intake", "convert", str(export)]) == 0
    out = capsys.readouterr().out
    assert "Other types: b.md (Assessment)" in out and "Skipped: none" in out
    (export / "c.md").write_text(BARE)
    assert cli.main(["--workspace", str(tmp_path), "intake", "convert", str(export)]) == 1
    assert "Skipped: c.md (type absent)" in capsys.readouterr().out
    assert convert.Report(False).other == []


def test_the_fields_of_a_work_item_type_are_listed_with_their_reference_names(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "settings.toml").write_text(WORKSPACE)
    monkeypatch.setattr(fields, "Client", FakeClient)
    monkeypatch.setenv("DEMO_TOKEN", "t")
    monkeypatch.setenv("CM_TOKEN", "t")
    FakeClient.reset()
    assert cli.main(["--workspace", str(tmp_path), "record", "fields", "Feature"]) == 0
    out = capsys.readouterr().out
    assert out.splitlines()[0].split() == ["Field", "Reference", "name", "Allowed", "values"]
    assert "Change Number  Custom.ChangeNumber" in out and "Title          System.Title" in out
    assert cli.main(["--workspace", str(tmp_path), "record", "fields", "Nothing"]) == 2
    assert "has no work item type Nothing" in capsys.readouterr().err


def test_filling_a_manual_that_is_already_filled_replaces_its_filled_blocks() -> None:
    page = "Text.\n\n   PowerShell:\n\n   ```powershell\n   cd <kit-env>\n   ```\n"
    once, _, _ = manual.page(page, {"kit-env": "C:\\one"}, {})
    twice, used, _ = manual.page(once, {"kit-env": "C:\\two"}, {})
    assert twice.count("PowerShell, with your values:") == 1
    assert "cd C:\\two" in twice and "C:\\one" not in twice and used == {"kit-env"}
    assert manual.page(once, {}, {})[0] == page
