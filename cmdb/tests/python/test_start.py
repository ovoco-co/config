import json
import shutil
import sys
from pathlib import Path

import pytest
from toml_text import toml_string

from cmdbkit import cli, model, settings, start
from cmdbkit.records import files
from cmdbkit.workbooks import teams

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "schema" / "uaf"


def test_the_kept_types_are_the_list_types_and_no_other() -> None:
    found = model.load(KIT)
    kept = start.kept(found, teams.load(found))
    assert {"Version Status", "Document Type", "Verification Method"} <= set(kept)
    assert not {"System", "Actual Organization", "Version", "Information"} & set(kept)


def test_a_list_type_that_names_a_record_outside_the_lists_is_not_kept() -> None:
    found = model.load(KIT)
    kept = start.kept(found, teams.load(found))
    assert not {"Country Tag", "Classification Domain"} & set(kept)


def test_the_settings_file_a_start_writes_is_one_the_settings_load(tmp_path: Path) -> None:
    (tmp_path / "model").mkdir()
    (tmp_path / settings.FILE).write_text(
        start.settings_text("local", "unclassified", "sql-dev-01", "CM")
    )
    found = settings.load(tmp_path)
    assert (found.name, found.network, found.server, found.database) == (
        "local",
        "unclassified",
        "sql-dev-01",
        "CM",
    )
    assert found.model_folder == tmp_path / "model"


def test_the_settings_file_states_the_port_and_the_login_when_given(tmp_path: Path) -> None:
    (tmp_path / "model").mkdir()
    (tmp_path / settings.FILE).write_text(
        start.settings_text("T", "n", "s", "d", port=14335, user="cmdbkit")
    )
    found = settings.load(tmp_path)
    assert (found.port, found.user, found.authentication) == (14335, "cmdbkit", "sql")


def test_a_start_copies_the_model_and_the_list_records_and_no_other_record(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "workspace"
    made = start.start(KIT, folder, "local", "unclassified", "sql-dev-01", "CM")
    copied = model.load(folder / "model")
    assert copied.attributes == model.load(KIT).attributes
    assert (folder / "model" / teams.FILE).is_file()
    records = files.read(copied, folder / "model" / "data").records
    assert records["Version Status"] and not records["System"]
    assert not records["Actual Organization"]
    assert made.kept["Version Status"] == len(records["Version Status"])
    assert made.empty == len(copied.types()) - len(made.kept)


def test_a_start_writes_each_list_file_as_the_kit_has_it(tmp_path: Path) -> None:
    folder = tmp_path / "workspace"
    start.start(KIT, folder, "local", "unclassified", "sql-dev-01", "CM")
    name = files.file_of("Version Status")
    assert json.loads((folder / "model" / "data" / name).read_text()) == json.loads(
        (KIT / "data" / name).read_text()
    )


VALUES = ("local", "unclassified", "sql-dev-01", "CM")


def started(tmp_path: Path) -> Path:
    folder = tmp_path / "workspace"
    start.start(KIT, folder, *VALUES)
    return folder


def snapshot(folder: Path) -> dict[str, bytes]:
    return {str(p): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def test_a_second_start_with_the_same_values_is_already_started_and_changes_nothing(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    before = snapshot(folder)
    made = start.start(KIT, folder, *VALUES)
    assert made.already and made.made == []
    assert snapshot(folder) == before
    assert start.lines_of(made) == [f"{folder} is already started; the folder is left as it was"]


def test_a_start_with_other_values_names_each_differing_line_and_writes_nothing(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    (folder / start.AGENTS).unlink()
    before = snapshot(folder)
    with pytest.raises(settings.Refused) as refused:
        start.start(KIT, folder, "local", "classified", "sql-dev-02", "CM", port=14335)
    message = str(refused.value)
    assert "the folder is left as it was" in message
    assert 'workspace.network: "unclassified" in the folder, "classified" given' in message
    assert 'database.server: "sql-dev-01" in the folder, "sql-dev-02" given' in message
    assert "database.port: 1433 in the folder, 14335 given" in message
    assert "database.name" not in message
    assert snapshot(folder) == before


def test_lines_the_cm_lead_adds_by_hand_are_not_compared(tmp_path: Path) -> None:
    folder = started(tmp_path)
    path = folder / settings.FILE
    text = path.read_text().replace(
        "[model]", 'password_variable = "MSSQL_PASSWORD"\nauthentication = "sql"\n\n[model]'
    )
    path.write_text(text + '\n[manual]\nkit-folder = "C:\\\\work\\\\cmdb-kit"\n')
    assert start.start(KIT, folder, *VALUES).already


def test_a_port_of_1433_and_a_blank_login_match_a_file_that_states_neither(
    tmp_path: Path,
) -> None:
    folder = started(tmp_path)
    assert start.start(KIT, folder, *VALUES, port=1433, user="").already
    with pytest.raises(settings.Refused, match='database.user: "" in the folder, "cmdbkit"'):
        start.start(KIT, folder, *VALUES, user="cmdbkit")


def test_a_missing_agents_file_is_made_alone(tmp_path: Path) -> None:
    folder = started(tmp_path)
    (folder / start.AGENTS).unlink()
    (folder / "model" / "data" / "organization.json").write_text("[]")
    before = snapshot(folder)
    made = start.start(KIT, folder, *VALUES)
    assert made.made == [start.AGENTS] and not made.already
    after = snapshot(folder)
    assert after.pop(str(folder / start.AGENTS)) == start.agents_text().encode()
    assert after == before
    assert start.lines_of(made) == [
        f"Started {folder}",
        "Made AGENTS.md; left settings.toml and model as they were",
    ]


def test_a_missing_model_is_made_alone_with_its_lists(tmp_path: Path) -> None:
    folder = started(tmp_path)
    shutil.rmtree(folder / "model")
    (folder / start.AGENTS).write_text("the CM Lead's rules")
    made = start.start(KIT, folder, *VALUES)
    assert made.made == ["model"] and made.kept["Version Status"]
    assert (folder / start.AGENTS).read_text() == "the CM Lead's rules"
    assert start.lines_of(made)[-1] == "Made model; left settings.toml and AGENTS.md as they were"


def test_a_missing_settings_file_is_written_alone(tmp_path: Path) -> None:
    folder = started(tmp_path)
    (folder / settings.FILE).unlink()
    made = start.start(KIT, folder, *VALUES)
    assert made.made == [settings.FILE]
    assert settings.load(folder).server == "sql-dev-01"


def test_a_settings_file_that_is_not_toml_is_refused_and_nothing_is_written(
    tmp_path: Path,
) -> None:
    (tmp_path / settings.FILE).write_text("[workspace\n")
    with pytest.raises(settings.Refused, match="Settings file"):
        start.start(KIT, tmp_path, *VALUES)
    assert sorted(p.name for p in tmp_path.iterdir()) == [settings.FILE]


def test_a_model_folder_with_no_model_is_refused(tmp_path: Path) -> None:
    with pytest.raises(settings.Refused, match="No model in"):
        start.start(tmp_path, tmp_path / "p", "local", "unclassified", "s", "d")


def test_the_agent_rules_state_each_rule_the_commands_and_the_instructions() -> None:
    text = start.agents_text()
    for words in (
        "Change no source file",
        "only under trial",
        "file and the lines each record",
        "Leave out a value",
        "no program or script",
        "only when the CM Lead decides",
        "cmdb model describe",
        "cmdb records check --from trial",
        "cmdb trial gaps",
        "cmdb model check",
        "docs/User-Guide/Record-Collection.md",
        "under Schema Fit",
        "trial\\findings.md",
    ):
        assert words in text, words


def test_the_agent_rules_are_written_into_a_folder_and_refused_where_a_file_is_there(
    tmp_path: Path,
) -> None:
    path = start.write_agents(tmp_path)
    assert path == tmp_path / start.AGENTS and path.read_text() == start.agents_text()
    with pytest.raises(settings.Refused, match="AGENTS.md is there already"):
        start.write_agents(tmp_path)


def test_a_start_writes_the_agent_rules(tmp_path: Path) -> None:
    folder = tmp_path / "workspace"
    start.start(KIT, folder, "local", "unclassified", "sql-dev-01", "CM")
    assert (folder / start.AGENTS).is_file()


def test_the_agent_rules_leave_restart_to_the_cm_lead() -> None:
    text = start.agents_text()
    not_run = text.split("## Commands You Do Not Run")[1].split("## Instructions")[0]
    assert "`cmdb restart`" in not_run


def test_a_model_folder_line_changed_by_hand_is_not_compared(tmp_path: Path) -> None:
    folder = started(tmp_path)
    path = folder / settings.FILE
    path.write_text(path.read_text().replace('folder = "model"', f"folder = {toml_string(KIT)}"))
    (folder / start.AGENTS).unlink()
    made = start.start(KIT, folder, *VALUES)
    assert made.made == [start.AGENTS]


def start_folder(folder: Path, capsys: pytest.CaptureFixture[str], *extra: str) -> tuple[int, str]:
    code = cli.main(["start", str(folder), *extra])
    return code, capsys.readouterr().out


def test_a_start_with_the_folder_alone_takes_the_kits_model_and_the_defaults(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "cmdb-workspace"
    code, out = start_folder(folder, capsys)
    assert code == 0
    found = settings.load(folder)
    assert (found.name, found.network) == ("cmdb-workspace", "local")
    assert (found.server, found.database, found.port) == ("localhost", "CM", 1433)
    assert "server: localhost, the default" in out
    assert "name: cmdb-workspace, the folder's name" in out
    assert out.rstrip().splitlines()[-1] == f"Fill the manual: cmdb manual {ROOT / 'docs'}"


def test_a_second_start_with_the_folder_alone_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "cmdb-workspace"
    assert start_folder(folder, capsys, "--name", "CM System", "--server", "sql-dev")[0] == 0
    before = (folder / settings.FILE).read_text()
    code, out = start_folder(folder, capsys)
    assert code == 0
    assert "is already started" in out
    assert (folder / settings.FILE).read_text() == before


def test_a_given_value_wins_over_its_default(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "cmdb-workspace"
    code, out = start_folder(folder, capsys, "--server", "sql-dev", "--user", "cmdbkit")
    assert code == 0
    assert settings.load(folder).server == "sql-dev"
    assert "server: sql-dev, given" in out


def test_the_new_settings_file_names_the_kits_folder_for_the_manual(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "cmdb-workspace"
    assert start_folder(folder, capsys)[0] == 0
    manual = settings.load(folder).manual
    assert manual["kit-folder"] == str(ROOT)
    assert manual["docs-folder"] == str(ROOT / "docs")


def test_the_kit_s_folder_is_the_first_place_that_has_the_model(tmp_path: Path) -> None:
    installed = tmp_path / "site-packages"
    clone = tmp_path / "cmdb-kit"
    (clone / "schema" / "uaf").mkdir(parents=True)
    (clone / "schema" / "uaf" / "schema-structure.json").write_text("{}")
    installed.mkdir()
    assert start.kit_folder([installed, clone]) == clone
    assert start.kit_folder([installed]) is None


def test_the_kit_looks_for_its_model_in_the_environments_share_folder() -> None:
    places = start.kit_places()
    assert Path(sys.prefix).resolve() / "share" / "cmdb-kit" in places


def test_a_model_installed_under_share_is_the_kits_model(tmp_path: Path) -> None:
    share = tmp_path / "share" / "cmdb-kit"
    (share / "schema" / "uaf").mkdir(parents=True)
    (share / "schema" / "uaf" / start.MODEL_FILES[0]).write_text("{}")
    assert start.kit_folder([tmp_path / "elsewhere", share]) == share


def test_the_kit_s_model_is_found_under_the_environment_s_share_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    environment = tmp_path / "cmdb-env"
    shared = environment / "share" / "cmdb-kit"
    (shared / "schema" / "uaf").mkdir(parents=True)
    (shared / "schema" / "uaf" / start.MODEL_FILES[0]).write_text("[]", encoding="utf-8")
    monkeypatch.setattr("sys.prefix", str(environment))
    places = start.kit_places()
    assert places[-1] == shared.resolve()
    assert start.kit_folder([tmp_path, tmp_path / "kits", places[-1]]) == shared.resolve()
    assert start.kit_folder([tmp_path]) is None


@pytest.mark.parametrize(
    "name",
    [
        "Lab \U0001f600",
        "Site \U00020000 \u00e9 \u4e2d",
        "Tab\there \x7f \x01",
        'A "quoted" \\ name',
    ],
)
def test_a_start_s_settings_file_reads_back_with_the_name_given(tmp_path: Path, name: str) -> None:
    folder = tmp_path / "workspace"
    words = ["start", str(folder), "--model", str(KIT), "--name", name]
    assert cli.main([*words, "--network", "n", "--server", "s", "--database", "CM"]) == 0
    assert (folder / settings.FILE).read_bytes().isascii()
    assert settings.load(folder).name == name
    assert cli.main([*words, "--network", "n", "--server", "s", "--database", "CM"]) == 0


def test_a_value_with_half_of_a_character_pair_is_refused_and_no_file_is_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "workspace"
    words = ["start", str(folder), "--model", str(KIT), "--name", "Lab \udc80"]
    assert cli.main([*words, "--network", "n", "--server", "s", "--database", "CM"]) == 2
    assert "has a character no settings file can keep" in capsys.readouterr().err
    assert not (folder / settings.FILE).exists()
