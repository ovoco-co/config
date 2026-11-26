import hashlib
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from cmkit import cli, settings
from cmkit.record import start
from cmkit.store import store, types

SIX = [
    "--name",
    "Demo",
    "--network",
    "east",
    "--collection",
    "http://server/DefaultCollection",
    "--project",
    "Demo-Project",
    "--repository",
    "Demo-Repo",
    "--integration-branch",
    "DevMaster",
]


def run(
    folder: Path, extra: list[str], capsys: pytest.CaptureFixture[str], *before: str
) -> tuple[int, str, str]:
    code = cli.main(["--workspace", str(folder), *before, "record", "start", *extra])
    out, err = capsys.readouterr()
    return code, out, err


def hashes(folder: Path) -> dict[str, str]:
    return {
        str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.rglob("*"))
        if path.is_file() and path.name != "cm.lock"
    }


def tables(folder: Path) -> set[str]:
    with sqlite3.connect(folder / "record.db") as db:
        return {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


# Acceptance: User Story 1


def test_start_in_an_empty_folder_writes_the_settings_file_and_the_store(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "workspace"
    code, out, err = run(folder, SIX, capsys)
    assert code == 0, err
    found = settings.load(folder)
    assert (found.name, found.network, found.project) == ("Demo", "east", "Demo-Project")
    assert (found.repository, found.integration_branch) == ("Demo-Repo", "DevMaster")
    assert tables(folder) >= {t.name for t in types.RECORD_TYPES}
    assert f"Made {folder}" in out
    assert "Wrote settings.toml" in out
    assert f"Created record.db with {len(types.RECORD_TYPES)} record types" in out
    assert "Run cm record resume to see the next step" in out
    assert out.rstrip().splitlines()[-1].startswith("Fill the manual: cm record manual ")


def test_a_second_start_with_the_same_values_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, SIX, capsys)
    before = hashes(tmp_path)
    code, out, _ = run(tmp_path, SIX, capsys)
    assert code == 0
    assert out.strip() == f"{tmp_path} is already started; nothing changed"
    assert hashes(tmp_path) == before


def test_start_with_another_network_names_the_line_and_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, SIX, capsys)
    before = hashes(tmp_path)
    other = [*SIX[:3], "south", *SIX[4:]]
    code, _, err = run(tmp_path, other, capsys)
    assert code == 2
    assert "settings.toml differs from the values given; nothing changed" in err
    assert "workspace.network: the file has east, start was given south" in err
    assert hashes(tmp_path) == before


def test_start_on_a_started_folder_whose_store_was_removed_creates_the_store(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, SIX, capsys)
    file_before = (tmp_path / "settings.toml").read_bytes()
    (tmp_path / "record.db").unlink()
    code, out, _ = run(tmp_path, SIX, capsys)
    assert code == 0
    assert "Created record.db" in out and "settings.toml kept" in out
    assert (tmp_path / "settings.toml").read_bytes() == file_before
    assert tables(tmp_path) >= {t.name for t in types.RECORD_TYPES}


def test_start_with_a_network_holding_a_slash_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "workspace"
    code, _, err = run(folder, [*SIX[:3], "east/one", *SIX[4:]], capsys)
    assert code == 2
    assert "workspace.network has a character a filename cannot have" in err
    assert not folder.exists()


def test_start_on_a_folder_whose_file_has_an_added_section_reads_started(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, SIX, capsys)
    with (tmp_path / "settings.toml").open("a") as handle:
        handle.write('\n[intake]\nexport_type = "Change Request (CR)"\n')
    before = hashes(tmp_path)
    code, out, _ = run(tmp_path, SIX, capsys)
    assert code == 0
    assert "is already started" in out
    assert hashes(tmp_path) == before


# The start values


def given(**values: str | None) -> dict[str, str | None]:
    return {option: values.get(option) for option in start.OPTIONS}


def test_a_collection_without_a_project_and_the_reverse_are_refused() -> None:
    with pytest.raises(start.Refused, match="--collection and --project"):
        start.values(given(name="Demo", network="east", collection="http://server/c"))
    with pytest.raises(start.Refused, match="--collection and --project"):
        start.values(given(name="Demo", network="east", project="P"))


def test_a_repository_without_an_integration_branch_and_the_reverse_are_refused() -> None:
    base = {"name": "Demo", "network": "east", "collection": "http://server/c", "project": "P"}
    with pytest.raises(start.Refused, match="--repository and --integration-branch"):
        start.values(given(**base, repository="R"))
    with pytest.raises(start.Refused, match="--repository and --integration-branch"):
        start.values(given(**base, integration_branch="DevMaster"))


def test_a_repository_without_a_collection_is_refused() -> None:
    with pytest.raises(start.Refused, match="--repository needs --collection"):
        start.values(given(name="Demo", network="east", repository="R", integration_branch="D"))


def test_a_token_variable_without_a_collection_is_refused() -> None:
    with pytest.raises(start.Refused, match="--token-variable needs --collection"):
        start.values(given(name="Demo", network="east", token_variable="ADO_PAT"))


def test_a_value_with_a_placeholder_is_refused_with_the_settings_message(tmp_path: Path) -> None:
    with pytest.raises(start.Refused, match="workspace.name still has its angle brackets"):
        start.plan(tmp_path, start.values(given(name="<workspace-name>", network="east")), False)


def test_a_network_with_a_slash_is_refused_with_the_settings_message(tmp_path: Path) -> None:
    with pytest.raises(start.Refused, match="workspace.network has a character"):
        start.plan(tmp_path, start.values(given(name="Demo", network="a/b")), False)


def test_a_collection_that_is_not_a_web_address_is_refused(tmp_path: Path) -> None:
    chosen = start.values(given(name="Demo", network="east", collection="server", project="P"))
    with pytest.raises(start.Refused, match="work_tracking.collection has to be a web address"):
        start.plan(tmp_path, chosen, False)


# The differences with the file


def read(tmp_path: Path, text: str) -> settings.Settings:
    return settings.parse(text, tmp_path / "settings.toml")


FILE = (
    '[workspace]\nname = "Demo"\nnetwork = "east"\n'
    '[work_tracking]\ncollection = "http://server/c"\nproject = "P"\n'
)


def test_no_difference_where_each_given_line_matches(tmp_path: Path) -> None:
    chosen = {"name": "Demo", "network": "east", "collection": "http://server/c", "project": "P"}
    assert start.differences(chosen, read(tmp_path, FILE)) == []


def test_a_line_with_another_value_names_the_line_and_both_values(tmp_path: Path) -> None:
    found = start.differences({"name": "Demo", "network": "south"}, read(tmp_path, FILE))
    assert [str(d) for d in found] == [
        "workspace.network: the file has east, start was given south"
    ]


def test_a_given_line_the_file_lacks_reads_the_file_has_no_line(tmp_path: Path) -> None:
    chosen = {"name": "Demo", "network": "east", "repository": "R", "integration_branch": "D"}
    found = start.differences(chosen, read(tmp_path, FILE))
    assert [str(d) for d in found] == [
        "code.repository: the file has no line, start was given R",
        "code.integration_branch: the file has no line, start was given D",
    ]


def test_cm_token_matches_a_file_with_no_token_variable_and_another_does_not(
    tmp_path: Path,
) -> None:
    base = {"name": "Demo", "network": "east", "collection": "http://server/c", "project": "P"}
    assert start.differences({**base, "token_variable": "CM_TOKEN"}, read(tmp_path, FILE)) == []
    found = start.differences({**base, "token_variable": "ADO_PAT"}, read(tmp_path, FILE))
    assert [str(d) for d in found] == [
        "work_tracking.token_variable: the file has no line, start was given ADO_PAT"
    ]


def test_a_section_start_was_not_given_is_not_compared(tmp_path: Path) -> None:
    assert start.differences({"name": "Demo", "network": "east"}, read(tmp_path, FILE)) == []


# The parts to make

PAIR = {"name": "Demo", "network": "east"}


def test_an_empty_folder_gets_both_parts_and_a_missing_folder_is_made(tmp_path: Path) -> None:
    folder = tmp_path / "new"
    planned = start.plan(folder, PAIR, False)
    assert planned.made == ["folder", "settings.toml", "record.db"]
    start.make(folder, planned)
    assert (folder / "settings.toml").is_file() and (folder / "record.db").is_file()


def test_the_store_alone_is_made_where_the_file_matches(tmp_path: Path) -> None:
    settings.write_start(tmp_path, settings.start_text(PAIR))
    planned = start.plan(tmp_path, PAIR, False)
    assert (planned.made, planned.kept) == (["record.db"], ["settings.toml"])


def test_the_store_is_made_where_it_lacks_a_table(tmp_path: Path) -> None:
    settings.write_start(tmp_path, settings.start_text(PAIR))
    store.create(tmp_path)
    with sqlite3.connect(tmp_path / "record.db") as db:
        db.execute("DROP TABLE tag")
    planned = start.plan(tmp_path, PAIR, False)
    assert planned.made == ["record.db"]
    start.make(tmp_path, planned)
    assert "tag" in tables(tmp_path)


def test_the_file_alone_is_made_where_a_store_is_there(tmp_path: Path) -> None:
    store.create(tmp_path)
    planned = start.plan(tmp_path, PAIR, False)
    assert (planned.made, planned.kept) == (["settings.toml"], ["record.db"])


def test_nothing_is_made_where_both_parts_are_there(tmp_path: Path) -> None:
    settings.write_start(tmp_path, settings.start_text(PAIR))
    store.create(tmp_path)
    planned = start.plan(tmp_path, PAIR, False)
    assert planned.made == [] and planned.already


def test_a_parent_folder_that_does_not_exist_is_refused_naming_it(tmp_path: Path) -> None:
    with pytest.raises(start.Refused, match=f"No folder {re.escape(str(tmp_path / 'gone'))}"):
        start.plan(tmp_path / "gone" / "workspace", PAIR, False)


def test_a_store_that_is_a_folder_or_no_store_is_refused_before_any_write(tmp_path: Path) -> None:
    (tmp_path / "record.db").mkdir()
    with pytest.raises(start.Refused, match="is a folder"):
        start.plan(tmp_path, PAIR, False)
    (tmp_path / "record.db").rmdir()
    (tmp_path / "record.db").write_text("not a store")
    with pytest.raises(start.Refused, match="is not a record store"):
        start.plan(tmp_path, PAIR, False)
    assert not (tmp_path / "settings.toml").exists()


def test_a_store_in_use_is_refused_before_any_write(tmp_path: Path) -> None:
    store.create(tmp_path)
    holder = sqlite3.connect(tmp_path / "record.db")
    holder.execute("BEGIN IMMEDIATE")
    try:
        with pytest.raises(start.Refused, match="in use by another run"):
            start.plan(tmp_path, PAIR, False)
    finally:
        holder.rollback()
        holder.close()
    assert not (tmp_path / "settings.toml").exists()


def test_a_store_creation_that_fails_leaves_no_settings_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    planned = start.plan(tmp_path, PAIR, False)

    def fail(folder: Path) -> store.Created:
        raise OSError("disk full")

    monkeypatch.setattr(store, "create", fail)
    with pytest.raises(start.Refused, match="disk full"):
        start.make(tmp_path, planned)
    assert not (tmp_path / "settings.toml").exists()


def test_a_dry_run_makes_nothing_and_its_lines_start_would(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "workspace"
    code, out, _ = run(folder, [*SIX, "--dry-run"], capsys)
    assert code == 0
    assert not folder.exists()
    lines = out.strip().splitlines()
    assert all(line.startswith(("Would", "  ")) for line in lines[:-1])
    assert lines[-1] == "Dry run: nothing written"


# The text and the verb


def test_the_json_gives_made_kept_and_dry_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(tmp_path, SIX, capsys, "--json")
    assert code == 0
    body = json.loads(out)
    assert body == {
        "folder": str(tmp_path),
        "made": ["settings.toml", "record.db"],
        "kept": [],
        "dry_run": False,
    }


def test_start_honors_cm_workspace_and_needs_no_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CM_WORKSPACE", str(tmp_path))
    code = cli.main(["record", "start", "--name", "Demo", "--network", "east"])
    assert code == 0
    assert settings.load(tmp_path).name == "Demo"


def test_start_on_an_unreadable_settings_file_gives_its_message_and_keeps_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text("[workspace\n")
    code, _, err = run(tmp_path, SIX, capsys)
    assert code == 2
    assert "is not valid TOML" in err
    assert (tmp_path / "settings.toml").read_text() == "[workspace\n"


def test_the_record_start_row_is_in_the_commands_list() -> None:
    from cmkit.record import commands

    assert any(name.startswith("record start") for name, _ in commands.COMMANDS)


# Acceptance: the short start


SERVER = "http://server/DefaultCollection/Demo-Project/_git/Demo-Repo"


def git(folder: Path, *words: str) -> str:
    done = subprocess.run(["git", *words], cwd=folder, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def clone_of(tmp_path: Path, remote: str = SERVER, branch: str = "DevMaster") -> Path:
    """Return a clone whose origin is the remote given and whose default branch is the branch."""
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "-b", branch)
    git(
        origin,
        "-c",
        "user.email=t@invalid",
        "-c",
        "user.name=t",
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "a",
    )
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    git(clone, "remote", "set-url", "origin", remote)
    return clone


def test_start_with_no_values_names_the_workspace_by_its_folder_on_the_local_network(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "cm-workspace"
    code, out, err = run(folder, [], capsys)
    assert code == 0, err
    found = settings.load(folder)
    assert (found.name, found.network) == ("cm-workspace", "local")
    assert "name: cm-workspace, the folder's name" in out
    assert "network: local, the default" in out


def test_a_second_start_with_no_values_on_a_started_folder_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "workspace"
    assert run(folder, SIX, capsys)[0] == 0
    before = hashes(folder)
    code, out, _ = run(folder, [], capsys)
    assert code == 0
    assert "is already started" in out
    assert hashes(folder) == before


def test_start_with_a_clone_reads_the_server_values_from_its_remote_and_default_branch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    clone = clone_of(tmp_path)
    folder = tmp_path / "workspace"
    code, out, err = run(folder, ["--clone", str(clone)], capsys)
    assert code == 0, err
    found = settings.load(folder)
    assert found.collection == "http://server/DefaultCollection"
    assert (found.project, found.repository) == ("Demo-Project", "Demo-Repo")
    assert found.integration_branch == "DevMaster"
    assert "project: Demo-Project, the clone's remote" in out
    assert "integration_branch: DevMaster, the clone's default branch" in out


def test_a_given_option_wins_over_the_clone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    clone = clone_of(tmp_path)
    folder = tmp_path / "workspace"
    argv = ["--clone", str(clone), "--integration-branch", "Integration"]
    assert run(folder, argv, capsys)[0] == 0
    assert settings.load(folder).integration_branch == "Integration"


def test_a_clone_whose_remote_is_no_server_repository_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    clone = clone_of(tmp_path, remote="git@example.invalid:team/repo.git")
    code, _, err = run(tmp_path / "workspace", ["--clone", str(clone)], capsys)
    assert code != 0
    assert "is no Azure DevOps Server repository address" in err
    assert not (tmp_path / "workspace").exists()


def test_a_folder_that_is_no_clone_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(tmp_path / "workspace", ["--clone", str(tmp_path)], capsys)
    assert code != 0
    assert f"{tmp_path} is no clone with an origin" in err


@pytest.mark.parametrize(
    ("remote", "found"),
    [
        (SERVER, ("http://server/DefaultCollection", "Demo-Project", "Demo-Repo")),
        (
            "https://someone@dev.example/org/My%20Project/_git/Repo",
            ("https://dev.example/org", "My Project", "Repo"),
        ),
    ],
)
def test_a_server_address_gives_its_collection_project_and_repository(
    remote: str, found: tuple[str, str, str]
) -> None:
    assert start.from_remote(remote) == found


def test_the_new_settings_file_names_the_kits_environment_and_the_clone_for_the_manual(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    clone = clone_of(tmp_path)
    folder = tmp_path / "workspace"
    code, out, _ = run(folder, ["--clone", str(clone)], capsys)
    assert code == 0
    manual = settings.load(folder).manual
    assert manual["kit-env"] == sys.prefix
    assert manual["clone-folder"] == str(clone.resolve())
    assert out.rstrip().splitlines()[-1].startswith("Fill the manual: cm record manual ")
