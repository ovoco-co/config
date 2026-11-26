"""The layer rule: no unit imports a unit of a higher layer, and no two units import each other."""

from pathlib import Path

import cmkit
from cmkit import layers
from cmkit.layers import Import

PACKAGE = Path(cmkit.__file__).parent


def test_an_import_into_a_higher_layer_is_upward() -> None:
    walk = Import("record/walk.py", 12, "record", "status")
    assert layers.upward([walk], {"record": 1, "status": 6}) == [walk]


def test_an_import_into_a_lower_layer_is_not_upward() -> None:
    command = Import("status/command.py", 3, "status", "record")
    assert layers.upward([command], {"record": 1, "status": 6}) == []


def test_an_upward_import_is_described_with_its_file_line_and_units() -> None:
    walk = Import("record/walk.py", 12, "record", "status")
    assert layers.describe(walk, {"record": 1, "status": 6}) == (
        "record/walk.py:12: record (layer 1) imports status (layer 6)"
    )


def test_two_units_of_one_layer_importing_each_other_are_a_problem() -> None:
    found = layers.problems(
        [
            Import("pipeline/audit.py", 5, "pipeline", "governance"),
            Import("governance/findings.py", 9, "governance", "pipeline"),
        ],
        {"pipeline": 4, "governance": 4},
    )
    assert found == ["governance and pipeline import each other in layer 4"]


def test_a_unit_missing_from_the_table_is_a_problem() -> None:
    found = layers.problems([Import("newthing/core.py", 1, "newthing", "errors")], {"errors": 0})
    assert found == ["newthing has no layer in cmkit/layers.py"]


def test_the_imports_of_a_file_are_read_with_their_lines(tmp_path: Path) -> None:
    folder = tmp_path / "cmkit" / "release"
    folder.mkdir(parents=True)
    (tmp_path / "cmkit" / "settings.py").write_text("", encoding="utf-8")
    (folder / "audit.py").write_text(
        "import os\nfrom cmkit import settings\nfrom cmkit.status import moment\n", encoding="utf-8"
    )
    assert layers.imports_of(tmp_path / "cmkit") == [
        Import("release/audit.py", 2, "release", "settings"),
        Import("release/audit.py", 3, "release", "status"),
    ]


def test_a_name_from_the_package_that_is_no_module_is_no_import(tmp_path: Path) -> None:
    package = tmp_path / "cmkit"
    package.mkdir()
    (package / "__init__.py").write_text("__version__ = '1'\n", encoding="utf-8")
    (package / "settings.py").write_text("", encoding="utf-8")
    (package / "cli.py").write_text("from cmkit import __version__, settings\n", encoding="utf-8")
    assert layers.imports_of(package) == [Import("cli.py", 1, "cli", "settings")]


def test_the_code_has_no_layer_problem() -> None:
    assert layers.problems(layers.imports_of(PACKAGE), layers.LAYERS) == []


def test_the_code_has_no_upward_import() -> None:
    found = layers.upward(layers.imports_of(PACKAGE), layers.LAYERS)
    assert [layers.describe(one, layers.LAYERS) for one in found] == []


def test_the_store_is_a_unit_of_the_core_that_imports_nothing_above_it() -> None:
    from_store = [i for i in layers.imports_of(PACKAGE) if i.unit == "store"]
    assert layers.LAYERS["store"] == 0
    assert from_store, "the store unit imports nothing at all, so it was not found"
    assert all(layers.LAYERS.get(i.imported, 99) == 0 for i in from_store)


def test_the_atc_facts_are_a_unit_of_layer_one_that_imports_nothing_above_it() -> None:
    from_atc = [i for i in layers.imports_of(PACKAGE) if i.unit == "atc"]
    assert layers.LAYERS["atc"] == 1
    assert from_atc, "the atc unit imports nothing at all, so it was not found"
    assert all(layers.LAYERS.get(i.imported, 99) <= 1 for i in from_atc)


def test_the_gate_readings_are_a_unit_of_layer_one_that_imports_nothing_above_it() -> None:
    from_gates = [i for i in layers.imports_of(PACKAGE) if i.unit == "gates"]
    assert layers.LAYERS["gates"] == 1
    assert from_gates, "the gates unit imports nothing at all, so it was not found"
    assert all(layers.LAYERS.get(i.imported, 99) <= 1 for i in from_gates)
