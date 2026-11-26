"""Each refusal the kit expects is a Failure, which the command line prints as one line."""

from importlib import import_module
from pathlib import Path
from typing import Any

import pytest

from cmkit import cli
from cmkit.errors import Failure
from cmkit.record import handlers

REFUSALS = [
    ("cmkit.atc.atc", "Refused"),
    ("cmkit.atc.evidence", "Refused"),
    ("cmkit.change.listing", "NoCommits"),
    ("cmkit.change.listing", "NoWorkItems"),
    ("cmkit.change.listing", "UnknownRepository"),
    ("cmkit.change.paths", "UnknownIteration"),
    ("cmkit.change.show", "NotAChange"),
    ("cmkit.change.show", "NotInStore"),
    ("cmkit.decision.files", "NotAClone"),
    ("cmkit.document.bundle", "Refused"),
    ("cmkit.governance.findings", "Refused"),
    ("cmkit.governance.settle", "Refused"),
    ("cmkit.intake.create", "NoBranch"),
    ("cmkit.intake.create", "NoNumberField"),
    ("cmkit.intake.create", "WrongField"),
    ("cmkit.intake.export", "NoExport"),
    ("cmkit.moment", "NoLoad"),
    ("cmkit.pipeline.gate", "NotOnBranch"),
    ("cmkit.pipeline.policies", "NoBranch"),
    ("cmkit.record.export", "Refused"),
    ("cmkit.record.join", "Refused"),
    ("cmkit.record.kinds", "BadForm"),
    ("cmkit.record.manual", "Refused"),
    ("cmkit.record.numstat", "NotAClone"),
    ("cmkit.record.restart", "Refused"),
    ("cmkit.record.start", "Refused"),
    ("cmkit.release.audit", "UnknownRepository"),
    ("cmkit.release.baseline", "NoArea"),
    ("cmkit.release.baseline", "NoDeclaration"),
    ("cmkit.release.baseline", "Refused"),
    ("cmkit.release.design", "Refused"),
    ("cmkit.release.history", "NoTag"),
    ("cmkit.release.sarif", "Refused"),
    ("cmkit.release.sbom", "Refused"),
    ("cmkit.release.shipping", "Refused"),
    ("cmkit.service.impact", "NoService"),
    ("cmkit.settings", "BadSettingsFile"),
    ("cmkit.settings", "NoSettingsFile"),
    ("cmkit.settings", "SettingMissing"),
    ("cmkit.settings_check", "BadListing"),
    ("cmkit.sheet", "NoColumn"),
    ("cmkit.sheet", "NoFile"),
    ("cmkit.status.design", "NotRead"),
    ("cmkit.status.evidence", "Ambiguous"),
    ("cmkit.status.evidence", "NoDeliverable"),
    ("cmkit.store.store", "NoStore"),
    ("cmkit.store.store", "NotAStore"),
    ("cmkit.store.store", "PinFault"),
    ("cmkit.store.store", "ScopedWrite"),
    ("cmkit.store.store", "StoreBusy"),
    ("cmkit.store.store", "UpgradeNeeded"),
    ("cmkit.transfer.book", "Refused"),
    ("cmkit.transfer.manifest", "NoItems"),
    ("kitcore.formats", "FormatFault"),
    ("kitcore.lock", "LockTimeout"),
    ("kitcore.pin", "BadPin"),
    ("kitcore.sqlserver", "Refused"),
]


@pytest.mark.parametrize(("module", "name"), REFUSALS)
def test_each_expected_refusal_is_a_failure(module: str, name: str) -> None:
    assert issubclass(getattr(import_module(module), name), Failure)


def _raising(error: BaseException) -> Any:
    def handler(args: Any) -> tuple[int, str]:
        raise error

    return handler


def test_a_refusal_from_a_command_prints_one_line_and_exits_two(
    tmp_path: Path, monkeypatch: Any, capsys: Any
) -> None:
    from cmkit.moment import NoLoad

    monkeypatch.setattr(handlers, "status", _raising(NoLoad("No code load has run")))
    code = cli.main(["--workspace", str(tmp_path), "record", "status"])
    assert code == 2
    assert capsys.readouterr().err.strip() == "No code load has run"


def test_an_unexpected_error_from_a_command_is_not_taken_for_a_refusal(
    tmp_path: Path, monkeypatch: Any
) -> None:
    monkeypatch.setattr(handlers, "status", _raising(RuntimeError("broken")))
    with pytest.raises(RuntimeError, match="broken"):
        cli.main(["--workspace", str(tmp_path), "record", "status"])
