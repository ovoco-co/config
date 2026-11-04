import re
from pathlib import Path

from cmkit import cli
from tests.unit.test_docs import _commands

PAGE = Path(__file__).resolve().parents[2] / "docs" / "Reference" / "Deliverable-Evidence.md"


def rows() -> list[list[str]]:
    found = []
    for line in PAGE.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("| ") and cells[0] not in ("Deliverable", "---"):
            found.append(cells)
    return found


def test_each_deliverable_has_its_evidence_the_commands_that_give_it_and_who_produces_it() -> None:
    found = rows()
    assert found
    assert all(len(cells) == 4 and all(cells) for cells in found), found


def test_each_command_the_page_names_is_one_the_kit_has() -> None:
    have = {name for name, _ in _commands(cli._parser())}
    named = set(re.findall(r"`(cm [a-z-]+ [a-z-]+)", PAGE.read_text()))
    assert named and named <= have, named - have


def test_the_page_names_no_workspace_s_deliverable_numbers() -> None:
    assert not re.search(r"\b(?:A0[0-9A-Z]{2}|SUB-\d{3})\b", PAGE.read_text())
