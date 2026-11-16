import pytest
from kitcore.formats import BadFormat, Formats, LaterFormat

KIT = Formats("demo-kit", "2.4.0", {"settings": 2, "local": 1})


def test_a_file_with_no_format_line_reads_none() -> None:
    assert KIT.take({"a": {}}, "f.toml", "settings") is None


def test_a_table_that_is_no_table_reads_none() -> None:
    assert KIT.take("format 1", "f.json", "settings") is None


def test_a_stated_format_is_returned_and_its_line_removed() -> None:
    data = {"format": 2, "a": {}}
    assert KIT.take(data, "f.toml", "settings") == 2
    assert data == {"a": {}}


@pytest.mark.parametrize("value", [0, -1, "2", 1.5, True])
def test_a_format_that_is_not_a_whole_number_of_1_or_more_is_bad(value: object) -> None:
    with pytest.raises(BadFormat, match="f.toml format has to be a whole number, 1 or more"):
        KIT.take({"format": value}, "f.toml", "settings")


def test_a_later_format_names_the_kit_and_its_range() -> None:
    with pytest.raises(
        LaterFormat,
        match=(
            r"f.toml is format 3; demo-kit 2.4.0 reads formats 1 to 2 of it\."
            " Install the demo-kit release that wrote it"
        ),
    ):
        KIT.take({"format": 3}, "f.toml", "settings")


def test_a_later_format_of_a_kind_with_one_format_names_that_format() -> None:
    with pytest.raises(LaterFormat, match="demo-kit 2.4.0 reads format 1 of it"):
        KIT.take({"format": 2}, "l.toml", "local")


def test_the_latest_format_of_a_kind_is_given() -> None:
    assert KIT.latest("settings") == 2
