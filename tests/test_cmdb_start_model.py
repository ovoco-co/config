"""cm cmdb start copies the kit's model into a workspace whose cmdb section is kept elsewhere."""

import argparse
from pathlib import Path

import pytest

pytest.importorskip("cmdbkit")
from cmdbkit import cli, start  # noqa: E402

ARGS = argparse.Namespace(
    model=None, server=None, database=None, port=None, user=None, authentication=None
)


def test_a_stated_section_with_no_model_takes_the_kit_s(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text('format = 2\n[workspace]\nname = "t"\n', "utf-8")
    (tmp_path / "cm-local.toml").write_text("[cmdb]\n", encoding="utf-8")
    kit = start.kit_places()[0]
    chosen, _ = cli.start_values(ARGS, tmp_path, kit)
    assert Path(chosen["model"]) == kit / "schema" / "uaf"


def test_a_stated_section_with_its_own_model_keeps_it(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text('format = 2\n[workspace]\nname = "t"\n', "utf-8")
    (tmp_path / "cm-local.toml").write_text("[cmdb]\n", encoding="utf-8")
    kept = tmp_path / "cmdb" / start.MODEL
    kept.mkdir(parents=True)
    (kept / start.MODEL_FILES[0]).write_text("{}", encoding="utf-8")
    chosen, _ = cli.start_values(ARGS, tmp_path, start.kit_places()[0])
    assert Path(chosen["model"]) == kept
