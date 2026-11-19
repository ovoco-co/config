import json
from dataclasses import replace
from pathlib import Path

import pytest

from cmkit.errors import Failure
from cmkit.governance import command, settle
from tests.unit.status_store import loaded
from tests.unit.test_branch_acceptance import accept


def _clone(tmp_path: Path) -> Path:
    clone = tmp_path / "clone"
    clone.mkdir()
    return clone


def test_with_a_clone_listed_the_file_goes_to_the_top_of_the_clone(tmp_path: Path) -> None:
    clone = _clone(tmp_path)
    s = replace(loaded(tmp_path), code_clone=str(clone))
    accept(tmp_path, s, ["16861101"])
    code, out = command.decisions(s)
    assert code == 0
    written = clone / settle.IN_A_BUILD
    assert json.loads(written.read_text())["branch"] == "DevMaster"
    assert f"Decisions file: {written}" in out
    assert "pull request into DevMaster" in out
    assert not (tmp_path / "output" / "decisions").exists()


def test_with_no_clone_listed_the_file_goes_to_output_and_the_kit_says_where_it_belongs(
    tmp_path: Path,
) -> None:
    s = replace(loaded(tmp_path), code_clone="")
    code, out = command.decisions(s)
    assert code == 0
    assert (tmp_path / "output" / "decisions" / settle.FILE).is_file()
    assert "top of the repository" in out and settle.IN_A_BUILD in out
    assert "clones" in out and "workspace folder" not in out


def test_a_decision_in_the_clones_file_the_workspace_lacks_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    clone = _clone(tmp_path)
    s = replace(loaded(tmp_path), code_clone=str(clone))
    command.decisions(s)
    old = json.loads((clone / settle.IN_A_BUILD).read_text())
    old["acceptances"].append({"id": "A-77", "disposition": "approved"})
    (clone / settle.IN_A_BUILD).write_text(json.dumps(old))
    before = (clone / settle.IN_A_BUILD).read_bytes()
    with pytest.raises(Failure) as refused:
        command.decisions(s)
    assert "A-77" in str(refused.value)
    assert (clone / settle.IN_A_BUILD).read_bytes() == before
    assert sorted(p.name for p in clone.iterdir()) == [settle.IN_A_BUILD]


def test_replace_writes_over_a_file_with_a_decision_the_workspace_lacks(tmp_path: Path) -> None:
    clone = _clone(tmp_path)
    s = replace(loaded(tmp_path), code_clone=str(clone))
    command.decisions(s)
    old = json.loads((clone / settle.IN_A_BUILD).read_text())
    old["acceptances"].append({"id": "A-77", "disposition": "approved"})
    (clone / settle.IN_A_BUILD).write_text(json.dumps(old))
    code, _ = command.decisions(s, replacing=True)
    assert code == 0
    ids = [a["id"] for a in json.loads((clone / settle.IN_A_BUILD).read_text())["acceptances"]]
    assert "A-77" not in ids


def test_the_comparison_names_each_kind_of_decision_the_new_file_lacks() -> None:
    old = {
        "controlled_from": {"day": "2026-03-08"},
        "accepted": [{"commit": "c5f1b495c8adf9276b64ae59ab36a4df2df181df"}],
        "acceptances": [{"id": "A-1"}],
        "releases": [{"tag": "R-1", "confirmation": {"by": "Jem"}}, {"tag": "R-2"}],
        "closed_releases": [{"tag": "R-0"}],
        "report_until": {"acceptance": "A-8", "until": "2026-12-04"},
    }
    new = {"releases": [{"tag": "R-1", "confirmation": None}]}
    lost = settle.missing(old, new)
    assert lost == [
        "the control day 2026-03-08",
        "the accepted commit c5f1b495",
        "the acceptance A-1",
        "the confirmation of R-1",
        "the release R-2",
        "the closed release R-0",
        "the report period of A-8 until 2026-12-04",
    ]
    assert settle.missing(old, old) == []


def test_the_command_takes_replace(tmp_path: Path) -> None:
    from cmkit import cli

    parsed = cli._parser().parse_args(["governance", "decisions", "--replace"])
    assert parsed.replace is True
