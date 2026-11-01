import json
from pathlib import Path

import pytest

from cmkit import settings as settings_module
from cmkit.pipeline import gate
from cmkit.record import store
from tests.fakes import FakeReader, accept_beneath
from tests.unit.status_store import stray_commit

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "north"\n'
    '[work_tracking]\ncollection = "http://server/DefaultCollection"\nproject = "Example-Project"\n'
    '[code]\nrepository = "Example-Project"\nintegration_branch = "DevMaster"\n'
)
AUTHORIZED = "5efa8722"
DIRECT = "6bc31dc5"


def workspace(folder: Path) -> settings_module.Settings:
    (folder / "settings.toml").write_text(WORKSPACE)
    return settings_module.load(folder)


def full(reader: FakeReader, short: str) -> str:
    return str(next(c["commitId"] for c in reader.code_commits if c["commitId"].startswith(short)))


def test_gate_creates_the_store_loads_both_and_judges_an_authorized_commit(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    accept_beneath(tmp_path)
    reader = FakeReader()
    result = gate.run(s, reader, tmp_path, full(reader, AUTHORIZED), load=True)
    assert result.exit == 0 and result.row["Status"] == "authorized"
    assert result.row["Change"] == 217 and result.row["Pull request"] == 34
    assert (tmp_path / "record.db").is_file()
    assert store.status(tmp_path)["commit"] == 14
    assert any(c.startswith("commits") for c in reader.calls)
    assert any(c == "query_ids" for c in reader.calls)


def test_gate_evidence_file_has_the_row_the_loads_and_the_exit(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    result = gate.run(s, reader, tmp_path, full(reader, DIRECT), load=True)
    assert result.exit == 1 and result.row["Status"] == "unauthorized"
    assert result.evidence.parent == tmp_path / "output" / "evidence"
    assert result.evidence.name.startswith(f"gate-{DIRECT}-")
    data = json.loads(result.evidence.read_text())
    assert data["commit"].startswith(DIRECT) and data["exit"] == 1
    assert data["row"]["Status"] == "unauthorized"
    assert set(data["loads"]) == {"work-items", "code"}


def test_gate_run_row_is_written_with_commit_status_pull_request_and_change(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    accept_beneath(tmp_path)
    reader = FakeReader()
    gate.run(s, reader, tmp_path, full(reader, AUTHORIZED), load=True)
    with store.connect(tmp_path) as db:
        row = db.execute(
            "select commit_id, status, pull_request_id, change_id, evidence from gate_run"
        ).fetchone()
    assert (
        row[0].startswith(AUTHORIZED) and row[1] == "authorized" and row[2] == 34 and row[3] == 217
    )
    assert row[4].startswith("output/evidence/gate-")


def test_no_load_reads_the_store_as_it_is_and_an_unknown_commit_raises(tmp_path: Path) -> None:
    from cmkit.change import listing

    s = workspace(tmp_path)
    reader = FakeReader()
    store.create(tmp_path)
    with pytest.raises(listing.NoCommits):
        gate.run(s, reader, tmp_path, "0" * 40, load=False)
    assert reader.calls == []
    gate.run(s, reader, tmp_path, full(reader, AUTHORIZED), load=True)
    calls = len(reader.calls)
    with pytest.raises(gate.NotOnBranch) as caught:
        gate.run(s, reader, tmp_path, "0" * 40, load=False)
    assert "is not on DevMaster in the store" in str(caught.value)
    assert len(reader.calls) == calls


def test_gate_evidence_file_names_the_workspace_and_the_network_it_was_made_on(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    result = gate.run(s, FakeReader(), tmp_path, DIRECT, load=True)
    data = json.loads(result.evidence.read_text())
    assert data["workspace"] == s.name and data["network"] == s.network


def test_a_commit_id_with_more_after_it_is_refused_and_a_short_one_is_kept_whole(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    whole = full(reader, AUTHORIZED)
    with pytest.raises(gate.NotOnBranch):
        gate.run(s, reader, tmp_path, whole[:8] + "ZZZZ", load=True)
    assert gate.run(s, reader, tmp_path, whole[:8], load=False).commit == whole


def test_the_gate_passes_an_authorized_commit_also_stored_under_another_repository(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path)
    accept_beneath(tmp_path)
    reader = FakeReader()
    gate.run(s, reader, tmp_path, full(reader, AUTHORIZED), load=True)
    stray_commit(tmp_path, full(reader, AUTHORIZED), "DevMaster")
    result = gate.run(s, reader, tmp_path, full(reader, AUTHORIZED), load=False)
    assert (result.exit, result.row["Status"]) == (0, "authorized")


def test_the_gate_loads_the_code_sections_repository_alone(tmp_path: Path) -> None:
    from cmkit.ado import ServerError

    (tmp_path / "settings.toml").write_text(
        WORKSPACE + '\n[code.repositories]\n"History" = "line-a"\n'
    )
    s = settings_module.load(tmp_path)
    accept_beneath(tmp_path)
    reader = FakeReader()
    reader.repositories["History"] = {"fault": ServerError("the server answered 500")}
    result = gate.run(s, reader, tmp_path, full(reader, AUTHORIZED), load=True)
    assert (result.exit, [c for c in reader.calls if c == "commits line-a"]) == (0, [])


def test_a_commit_shorter_than_eight_characters_is_asked_for_again(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    gate.run(s, reader, tmp_path, full(reader, AUTHORIZED), load=True)
    with pytest.raises(gate.NotOnBranch, match="Give eight characters or more of the commit"):
        gate.run(s, reader, tmp_path, AUTHORIZED[:7], load=False)


def test_a_prefix_that_matches_more_than_one_commit_says_how_many(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    gate.run(s, reader, tmp_path, full(reader, AUTHORIZED), load=True)
    with store.connect(tmp_path) as db:
        db.execute(
            'UPDATE "commit" SET id = ? WHERE id = ?',
            (AUTHORIZED + "0" * 32, full(reader, DIRECT)),
        )
    with pytest.raises(gate.NotOnBranch, match="matches 2 commits on DevMaster"):
        gate.run(s, reader, tmp_path, AUTHORIZED, load=False)


def test_the_gate_evidence_names_the_project(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    result = gate.run(s, FakeReader(), tmp_path, DIRECT, load=True)
    assert json.loads(result.evidence.read_text())["project"] == "Example-Project"


def test_the_gate_names_its_evidence_folder_to_the_build_and_to_nothing_else(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = workspace(tmp_path)
    accept_beneath(tmp_path)
    gate.run(s, FakeReader(), tmp_path, full(FakeReader(), AUTHORIZED), load=True)
    monkeypatch.delenv("TF_BUILD", raising=False)
    _, out = gate.command(s, AUTHORIZED, load=False, as_json=False)
    assert "##vso" not in out
    monkeypatch.setenv("TF_BUILD", "True")
    _, out = gate.command(s, AUTHORIZED, load=False, as_json=False)
    folder = tmp_path / "output" / "evidence"
    assert out.splitlines()[-1] == f"##vso[task.setvariable variable=cmGateEvidence]{folder}"
    _, body = gate.command(s, AUTHORIZED, load=False, as_json=True)
    assert json.loads(body)["Status"] == "authorized"


def further(folder: Path) -> tuple[settings_module.Settings, FakeReader]:
    from tests.unit.status_store import SECOND

    (folder / "settings.toml").write_text(
        WORKSPACE + '\n[code.repositories]\n"History" = "line-a"\n'
    )
    reader = FakeReader()
    reader.repositories["History"] = {"commits": SECOND, "pull_requests": []}
    return settings_module.load(folder), reader


def test_the_gate_judges_a_further_repository_on_its_own_branch_and_names_it(
    tmp_path: Path,
) -> None:
    s, reader = further(tmp_path)
    result = gate.run(s.as_code("History"), reader, tmp_path, "2" * 40, load=True)
    assert (result.row["Commit"], result.exit) == ("22222222", 1)
    assert "commits line-a" in reader.calls and "commits DevMaster" not in reader.calls
    assert json.loads(result.evidence.read_text())["repository"] == "History"
    with store.connect(tmp_path) as db:
        assert db.execute("select repository from gate_run").fetchone()[0] == "History"


def test_the_gate_command_reads_the_builds_repository_and_refuses_one_unnamed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cmkit.errors import Failure

    s, reader = further(tmp_path)
    gate.run(s.as_code("History"), reader, tmp_path, "2" * 40, load=True)
    monkeypatch.setenv("TF_BUILD", "True")
    monkeypatch.setenv("BUILD_REPOSITORY_NAME", "History")
    code, body = gate.command(s, "22222222", load=False, as_json=True)
    assert (code, json.loads(body)["Commit"]) == (1, "22222222")
    with pytest.raises(Failure, match="^Settings file names no repository Tools;"):
        gate.command(s, "22222222", load=False, as_json=True, repository="Tools")


def test_a_further_repositorys_gate_reads_its_own_decisions_file_and_refuses_the_first_ones(
    tmp_path: Path,
) -> None:
    from cmkit.governance import settle

    s, reader = further(tmp_path)
    store.create(tmp_path)
    settle.export(s, tmp_path, "2026-10-28T10:00:00Z")
    (tmp_path / "output" / "decisions" / "decisions.json").rename(tmp_path / settle.IN_A_BUILD)
    with pytest.raises(settle.Refused, match="is not a decisions file for line-a$"):
        gate.run(s.as_code("History"), reader, tmp_path, "2" * 40, load=True)
    settle.export(s.as_code("History"), tmp_path, "2026-10-28T10:00:00Z", "History")
    (tmp_path / "output" / "decisions" / "History" / "decisions.json").replace(
        tmp_path / settle.IN_A_BUILD
    )
    result = gate.run(s.as_code("History"), reader, tmp_path, "2" * 40, load=True)
    assert result.decisions and result.row["Commit"] == "22222222"


def test_the_gate_reads_the_details_of_completed_pull_requests_alone(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    pr = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 36)
    pr["status"] = "abandoned"
    pr.pop("closedBy", None)
    gate.run(s, reader, tmp_path, full(reader, AUTHORIZED), load=True, in_build=True)
    assert "pull_request 36" not in reader.calls


def test_the_gate_from_a_terminal_reads_every_pull_requests_details(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    reader = FakeReader()
    pr = next(p for p in reader.code_pull_requests if p["pullRequestId"] == 36)
    pr["status"] = "abandoned"
    pr.pop("closedBy", None)
    gate.run(s, reader, tmp_path, full(reader, AUTHORIZED), load=True)
    assert "pull_request 36" in reader.calls


def test_the_gate_command_passes_the_build_to_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = workspace(tmp_path)
    seen: list[bool] = []
    real = gate.run

    def spy(*args: object, **kwargs: object) -> gate.Result:
        seen.append(bool(kwargs.get("in_build")))
        return real(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(gate, "run", spy)
    accept_beneath(tmp_path)
    gate.run(s, FakeReader(), tmp_path, full(FakeReader(), AUTHORIZED), load=True)
    monkeypatch.setenv("TF_BUILD", "True")
    gate.command(s, AUTHORIZED, load=False, as_json=False)
    monkeypatch.delenv("TF_BUILD")
    gate.command(s, AUTHORIZED, load=False, as_json=False)
    assert seen[-2:] == [True, False]
