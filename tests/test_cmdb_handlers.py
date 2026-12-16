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
