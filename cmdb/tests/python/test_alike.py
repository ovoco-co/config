from pathlib import Path

import pytest
from toml_text import toml_string

from cmdbkit import cli
from cmdbkit.sources import alike

ROOT = Path(__file__).resolve().parents[2]


def test_names_alike_but_for_spaces_capitals_or_punctuation_are_likely_one() -> None:
    assert alike.alike("PEO(U&W)", "PEO (U&W)") == 1.0
    assert alike.alike("B9PIND", "B-9PIND") == 1.0
    assert alike.alike("Planning Team", "planning team ") is None


def test_one_slip_in_one_long_word_is_likely_one_and_a_code_or_identifier_is_not() -> None:
    assert alike.alike("Route Office", "Route Ofice") is not None
    assert alike.alike("Route Office", "Route Offcie") is not None
    assert alike.alike("partner_a", "partner_b") is None
    assert alike.alike("Planning main", "Planning test") is None
    assert alike.alike("PLN0625705STP", "PLN0625705STD") is None
    assert alike.alike("Product X 8.0.0", "Product X 8.0.1") is None
    assert alike.alike("Route Office East", "Route Ofice West") is None


def test_the_slips_count_adds_drops_changes_and_swaps() -> None:
    assert alike.typos("office", "ofice") == 1
    assert alike.typos("office", "offcie") == 1
    assert alike.typos("office", "offices") == 1
    assert alike.typos("office", "orifice") == 2


def test_jaro_winkler_scores_a_shared_start_higher() -> None:
    assert alike.jaro_winkler("martha", "marhta") == pytest.approx(0.961, abs=0.001)
    assert alike.jaro_winkler("abc", "abc") == 1.0
    assert alike.jaro_winkler("abc", "xyz") == 0.0


def test_pairs_are_scored_once_and_a_name_in_both_places_is_one_record() -> None:
    named = [
        ("Route Office", "trial\\data"),
        ("Route Office", "the records"),
        ("Route Ofice", "trial\\data"),
        ("North Site", "the records"),
    ]
    assert alike.pairs_of("Actual Organization", named) == [
        alike.Pair(
            "Actual Organization",
            "Route Office",
            "trial\\data",
            "Route Ofice",
            "trial\\data",
            pytest.approx(0.98, abs=0.01),  # type: ignore[arg-type]
        )
    ]


def test_alike_lists_each_pair_with_where_it_is_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text(f"""
[workspace]
name = "local"
network = "unclassified"

[database]
server = "127.0.0.1"
port = 1
name = "CM"
user = "cmdbkit"

[model]
folder = {toml_string(ROOT / "schema" / "uaf")}
""")
    words = ["--workspace", str(tmp_path), "trial", "alike", "--types", "Actual Organization"]
    assert cli.main(words) == 0
    assert "No likely pair" in capsys.readouterr().out
    data = tmp_path / "trial" / "data"
    data.mkdir(parents=True)
    (data / "actual-organization.json").write_text(
        '[{"Name": "Route Office"}, {"Name": "Route  Office "}, {"Name": "Map Office"}]',
        encoding="utf-8",
    )
    assert cli.main(words) == 1
    out = capsys.readouterr().out
    assert (
        "Actual Organization: Route Office (trial\\data) and Route  Office  (trial\\data), 1.00"
        in out
    )
    assert "1 likely pair" in out
