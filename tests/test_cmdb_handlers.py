"""The CMDB module's nouns in subpackages: cli.py names each one's handler, imported to run."""

import argparse
import importlib
from typing import Any

import pytest
from cmdbkit import cli
from cmdbkit.trial import handlers as trial


def test_every_named_handler_is_there() -> None:
    for noun, named in cli.HANDLERS.items():
        module, name = named.split(":")
        assert callable(getattr(importlib.import_module(module), name)), noun


def test_the_trial_handler_runs_the_verb_named(monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[str] = []

    def told(name: str, code: int) -> Any:
        def run(*_: object) -> int:
            called.append(name)
            return code

        return run

    monkeypatch.setattr(trial.sources, "write_text", told("text", 0))
    monkeypatch.setattr(trial.trial_run, "show_gaps", told("gaps", 1))
    found: Any = None
    assert trial.run(found, argparse.Namespace(verb="text", json=False), {}, None) == 0
    gaps = argparse.Namespace(verb=None, json=False, source="trial", types=[])
    assert trial.run(found, gaps, {}, None) == 1
    assert called == ["text", "gaps"]


def test_the_library_and_batch_handlers_choose_their_verb(monkeypatch: pytest.MonkeyPatch) -> None:
    from cmdbkit.batch import handlers as batch
    from cmdbkit.library import handlers as library

    called: list[str] = []
    monkeypatch.setattr(library.library_run, "media", lambda *_: called.append("media") or 0)
    monkeypatch.setattr(library.library_run, "receipt", lambda *_: called.append("receipt") or 0)
    monkeypatch.setattr(batch.batch_run, "check_sample", lambda *_: called.append("check") or 0)
    found: Any = None
    media = argparse.Namespace(
        verb="media",
        json=False,
        item="i",
        listing="l",
        sums="s",
        zip=None,
        version="1",
        location="x",
        dry_run=True,
    )
    receipt = argparse.Namespace(
        verb="receipt",
        json=False,
        reference="r",
        receipts="r",
        items="i",
        item="i",
        type="t",
        version="1",
        location="x",
        dry_run=True,
    )
    check = argparse.Namespace(verb="record", json=False, workbook="w.xlsx", into=None)
    library.run(found, media, {}, None)
    library.run(found, receipt, {}, None)
    batch.run(found, check, {}, None)
    assert called == ["media", "receipt", "check"]
