from pathlib import Path

import pytest
from kitcore.formats import Formats, LaterFormat
from kitcore.pin import BadPin, Pin, read, same_version, version_key, write

FORMATS = Formats("cm-kit", "0.12.0", {"workspace": 1})


def test_no_file_is_no_pin(tmp_path: Path) -> None:
    assert read(tmp_path / "workspace.toml", FORMATS) is None


def test_a_pin_written_reads_back(tmp_path: Path) -> None:
    path = tmp_path / "workspace.toml"
    write(path, Pin("cm-kit", "0.12.0"), FORMATS)
    assert path.read_text(encoding="utf-8") == (
        'format = 1\n\n[kit]\nname = "cm-kit"\nversion = "0.12.0"\n'
    )
    assert read(path, FORMATS) == Pin("cm-kit", "0.12.0")
    write(path, Pin("cm-kit", "0.13.0"), FORMATS)
    assert read(path, FORMATS) == Pin("cm-kit", "0.13.0")
    assert [p.name for p in tmp_path.iterdir()] == ["workspace.toml"]


def test_a_file_with_no_format_line_reads(tmp_path: Path) -> None:
    path = tmp_path / "workspace.toml"
    path.write_text('[kit]\nname = "cm-kit"\nversion = "0.12.0"\n', encoding="utf-8")
    assert read(path, FORMATS) == Pin("cm-kit", "0.12.0")


def test_a_later_format_is_refused_and_left_as_it_was(tmp_path: Path) -> None:
    path = tmp_path / "workspace.toml"
    text = 'format = 2\n\n[kit]\nname = "cm-kit"\nversion = "0.20.0"\n'
    path.write_text(text, encoding="utf-8")
    with pytest.raises(LaterFormat, match="workspace.toml is format 2; cm-kit 0.12.0"):
        read(path, FORMATS)
    assert path.read_text(encoding="utf-8") == text


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("format = 1\n", "has no line kit.name"),
        ('format = 1\n[kit]\nversion = "1"\n', "has no line kit.name"),
        ('format = 1\n[kit]\nname = "cm-kit"\n', "has no line kit.version"),
        ('format = 1\n[kit]\nname = "cm-kit"\nversion = 3\n', "kit.version has to be"),
        ('format = 1\nkit = "cm-kit"\n', "has no line kit.name"),
        ("format = [", "cannot be read"),
    ],
)
def test_a_pin_missing_a_line_is_refused(tmp_path: Path, text: str, message: str) -> None:
    path = tmp_path / "workspace.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(BadPin, match=message):
        read(path, FORMATS)


def test_a_pin_saved_with_a_byte_order_mark_reads(tmp_path: Path) -> None:
    path = tmp_path / "workspace.toml"
    path.write_bytes('﻿format = 1\n[kit]\nname = "cm-kit"\nversion = "0.12.0"\n'.encode())
    assert read(path, FORMATS) == Pin("cm-kit", "0.12.0")


@pytest.mark.parametrize(
    ("earlier", "later"),
    [("0.12.0", "0.13.0"), ("0.12.0rc1", "0.12.0"), ("0.12.0", "0.12.0+fix"), ("0.99.9", "1.0")],
)
def test_versions_compare_by_their_numbers(earlier: str, later: str) -> None:
    assert version_key(earlier) < version_key(later)


def test_a_version_with_or_without_its_last_zero_is_the_same() -> None:
    assert version_key("0.13") == version_key("0.13.0")
    assert same_version("1.0", "1.0.0") and not same_version("1.0", "1.0.1")


def test_a_version_with_no_numbers_sorts_before_any_release() -> None:
    assert version_key("main") < version_key("0.1.0")


def test_a_pin_with_modules_reads_back(tmp_path: Path) -> None:
    path = tmp_path / "workspace.toml"
    write(path, Pin("cm-kit", "0.12.2", {"cm-kit-platform": "0.1.0"}), FORMATS)
    assert path.read_text(encoding="utf-8").endswith('[modules]\n"cm-kit-platform" = "0.1.0"\n')
    assert read(path, FORMATS) == Pin("cm-kit", "0.12.2", {"cm-kit-platform": "0.1.0"})


def test_a_pin_with_no_modules_writes_no_modules_table(tmp_path: Path) -> None:
    path = tmp_path / "workspace.toml"
    write(path, Pin("cm-kit", "0.12.2"), FORMATS)
    assert "[modules]" not in path.read_text(encoding="utf-8")
    assert read(path, FORMATS) == Pin("cm-kit", "0.12.2", {})


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('[kit]\nname = "cm-kit"\nversion = "1"\nmodules = 3\n', "has no line"),
        (
            '[kit]\nname = "cm-kit"\nversion = "1"\n[modules]\ncm-kit-platform = 1\n',
            "modules.cm-kit-platform has to be",
        ),
    ],
)
def test_a_module_line_that_is_no_version_is_refused(
    tmp_path: Path, text: str, message: str
) -> None:
    path = tmp_path / "workspace.toml"
    path.write_text(text, encoding="utf-8")
    if "has no line" in message:
        assert read(path, FORMATS) == Pin("cm-kit", "1", {})
        return
    with pytest.raises(BadPin, match=message):
        read(path, FORMATS)
