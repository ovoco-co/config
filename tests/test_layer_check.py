"""kit-core's layer check, as any package runs it with its own table."""

from pathlib import Path

from kitcore import layers


def _package(root: Path, files: dict[str, str]) -> Path:
    package = root / "demo"
    package.mkdir()
    for name, text in files.items():
        (package / name).write_text(text, encoding="utf-8")
    return package


TABLE = {"__init__": 0, "low": 0, "high": 1}
NAMES = {0: "core", 1: "top"}


def test_an_upward_import_and_a_unit_with_no_layer_are_faults(tmp_path: Path) -> None:
    package = _package(
        tmp_path,
        {
            "__init__.py": "",
            "low.py": "from demo import high\n",
            "high.py": "from demo import low\n",
            "stray.py": "from demo import low\n",
        },
    )
    found = layers.check(package, TABLE, NAMES, "demo/layers.py")
    assert "stray has no layer in demo/layers.py" in found
    assert any(f.startswith("low.py:1: low (layer 0) imports high (layer 1)") for f in found)


def test_an_allowed_pair_passes_and_one_no_longer_imported_is_named(tmp_path: Path) -> None:
    package = _package(
        tmp_path,
        {"__init__.py": "", "low.py": "from demo import high\n", "high.py": ""},
    )
    allowed = frozenset({("low", "high"), ("high", "low")})
    found = layers.check(package, TABLE, NAMES, "demo/layers.py", allowed)
    assert found == [
        "high no longer imports low; take the pair out of the allowed list in demo/layers.py"
    ]


def test_both_packages_of_the_kit_pass() -> None:
    from cmdbkit import layers as cmdb_layers

    from cmkit import layers as cm_layers

    top = Path(__file__).resolve().parents[1]
    assert cm_layers.check(top / "packages/cm/src/cmkit") == []
    assert cmdb_layers.check(top / "packages/cmdb/src/cmdbkit") == []
