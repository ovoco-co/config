import re
from pathlib import Path

import pytest
from toml_text import toml_string

from cmdbkit import settings

GOOD = """
[workspace]
name = "local"
network = "unclassified"

[database]
server = "sql-host"
port = 1500
name = "CM"
authentication = "sql"
user = "cmdbkit"
password_variable = "CMDB_PASSWORD"

[model]
folder = "model"
"""


def folder_with(tmp_path: Path, text: str) -> Path:
    (tmp_path / "settings.toml").write_text(text)
    (tmp_path / "model").mkdir(exist_ok=True)
    return tmp_path


def test_the_settings_file_s_database_server_sign_in_and_model_are_read(tmp_path: Path) -> None:
    found = settings.load(folder_with(tmp_path, GOOD))
    assert (found.name, found.network) == ("local", "unclassified")
    assert (found.server, found.port, found.database) == ("sql-host", 1500, "CM")
    assert (found.authentication, found.user) == ("sql", "cmdbkit")
    assert found.model_folder == tmp_path / "model"
    assert found.folder == tmp_path


def test_the_port_defaults_to_1433_and_the_sign_in_to_sql(tmp_path: Path) -> None:
    text = GOOD.replace("port = 1500\n", "").replace('authentication = "sql"\n', "")
    found = settings.load(folder_with(tmp_path, text))
    assert (found.port, found.authentication) == (1433, "sql")


def test_a_warehouse_section_is_refused_as_a_section_the_kit_does_not_know(tmp_path: Path) -> None:
    with pytest.raises(settings.Refused, match="warehouse"):
        settings.load(folder_with(tmp_path, GOOD + '\n[warehouse]\ndatabase = "WH"\n'))


@pytest.mark.parametrize(
    ("text", "named"),
    [
        (GOOD + "\n[extra]\nline = 1\n", "extra"),
        (
            GOOD.replace('name = "CM"', 'name = "CM"\ncolour = "red"'),
            "database.colour",
        ),
    ],
)
def test_an_unknown_section_or_line_is_refused_by_name(
    tmp_path: Path, text: str, named: str
) -> None:
    with pytest.raises(settings.Refused, match=named):
        settings.load(folder_with(tmp_path, text))


def test_a_value_of_the_wrong_kind_is_refused_by_name(tmp_path: Path) -> None:
    with pytest.raises(settings.Refused, match="database.port"):
        settings.load(folder_with(tmp_path, GOOD.replace("port = 1500", 'port = "1500"')))


def test_a_sign_in_the_kit_does_not_know_is_refused(tmp_path: Path) -> None:
    with pytest.raises(settings.Refused, match="database.authentication"):
        settings.load(folder_with(tmp_path, GOOD.replace('"sql"', '"kerberos"', 1)))


def test_an_ntlm_sign_in_is_refused_as_a_sign_in_the_kit_does_not_know(tmp_path: Path) -> None:
    with pytest.raises(settings.Refused, match="must be sql or windows, not ntlm"):
        settings.load(folder_with(tmp_path, GOOD.replace('"sql"', '"ntlm"', 1)))


def test_a_domain_line_is_refused_as_a_line_the_kit_does_not_know(tmp_path: Path) -> None:
    text = GOOD.replace('authentication = "sql"\n', 'authentication = "sql"\ndomain = "EXAMPLE"\n')
    with pytest.raises(settings.Refused, match="database.domain: not a line the kit knows"):
        settings.load(folder_with(tmp_path, text))


def test_the_password_comes_from_the_variable_the_file_names(tmp_path: Path) -> None:
    found = settings.load(folder_with(tmp_path, GOOD))
    assert settings.password(found, {"CMDB_PASSWORD": "secret"}) == "secret"
    with pytest.raises(settings.Refused, match="CMDB_PASSWORD is not set"):
        settings.password(found, {})


def test_the_workspace_folder_is_the_option_then_the_variable_then_the_current_folder(
    tmp_path: Path,
) -> None:
    here, there = tmp_path / "here", tmp_path / "there"
    assert settings.workspace_folder(str(there), {"CMDB_WORKSPACE": "x"}, here) == there
    assert settings.workspace_folder(None, {"CMDB_WORKSPACE": str(there)}, here) == there
    assert settings.workspace_folder(None, {}, here) == here


def test_a_missing_settings_file_is_refused_with_its_path(tmp_path: Path) -> None:
    with pytest.raises(settings.Refused, match=re.escape(str(tmp_path / "settings.toml"))):
        settings.load(tmp_path)


def test_a_missing_model_folder_is_refused_with_its_path(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(GOOD)
    with pytest.raises(settings.Refused, match="No model folder"):
        settings.load(tmp_path)


def test_rebuildable_is_true_or_false_false_when_left_out_and_the_backup_folder_is_read(
    tmp_path: Path,
) -> None:
    assert settings.load(folder_with(tmp_path, GOOD)).rebuildable is False
    marked = GOOD.replace(
        'name = "CM"',
        'name = "CM"\nrebuildable = true\nbackup_folder = "/backups"',
    )
    found = settings.load(folder_with(tmp_path, marked))
    assert (found.rebuildable, found.backup_folder) == (True, "/backups")
    with pytest.raises(settings.Refused, match="database.rebuildable"):
        settings.load(
            folder_with(
                tmp_path,
                GOOD.replace('name = "CM"', 'name = "CM"\nrebuildable = "yes"'),
            )
        )
    with pytest.raises(settings.Refused, match="database.port"):
        settings.load(folder_with(tmp_path, GOOD.replace("port = 1500", "port = true")))


def test_a_relative_workspace_folder_finds_the_data_folder_under_its_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "p" / "model").mkdir(parents=True)
    (tmp_path / "p" / settings.FILE).write_text(
        '[workspace]\nname = "T"\nnetwork = "n"\n[database]\nserver = "s"\nname = "d"\n'
        '[model]\nfolder = "model"\n'
    )
    monkeypatch.chdir(tmp_path)
    assert settings.load(Path("p")).data_folder == Path("p") / "model" / "data"


def test_the_manual_lines_and_their_bash_lines_are_read(tmp_path: Path) -> None:
    text = GOOD + '\n[manual]\nkit-folder = "C:\\\\cm\\\\kit"\n'
    text += '\n[manual.bash]\nkit-folder = "/c/kit"\n'
    found = settings.load(folder_with(tmp_path, text))
    assert found.manual == {"kit-folder": "C:\\cm\\kit"}
    assert found.manual_bash == {"kit-folder": "/c/kit"}


def test_a_manual_line_that_is_not_text_is_refused(tmp_path: Path) -> None:
    with pytest.raises(settings.Refused, match="manual.kit-folder: must be text"):
        settings.load(folder_with(tmp_path, GOOD + "\n[manual]\nkit-folder = 3\n"))
    with pytest.raises(settings.Refused, match="manual.bash.kit-folder: must be text"):
        settings.load(folder_with(tmp_path, GOOD + "\n[manual.bash]\nkit-folder = true\n"))


def test_the_rebuild_login_and_its_password_variable_are_read_and_rebuilding_signs_in_as_it(
    tmp_path: Path,
) -> None:
    everyday = settings.load(folder_with(tmp_path, GOOD))
    assert settings.rebuilding(everyday) == everyday
    stated = GOOD.replace(
        'password_variable = "CMDB_PASSWORD"',
        'password_variable = "CMDB_PASSWORD"\nrebuild_user = "rebuilder"',
    )
    found = settings.load(folder_with(tmp_path, stated))
    assert (found.user, found.password_variable) == ("cmdbkit", "CMDB_PASSWORD")
    rebuild = settings.rebuilding(found)
    assert (rebuild.user, rebuild.password_variable) == ("rebuilder", "CMDB_REBUILD_PASSWORD")
    named = stated.replace(
        'rebuild_user = "rebuilder"',
        'rebuild_user = "rebuilder"\nrebuild_password_variable = "REBUILD_SECRET"',
    )
    rebuild = settings.rebuilding(settings.load(folder_with(tmp_path, named)))
    assert (rebuild.user, rebuild.password_variable) == ("rebuilder", "REBUILD_SECRET")


def test_the_familiar_model_folder_is_read_relative_to_the_workspace_folder(tmp_path: Path) -> None:
    assert settings.load(folder_with(tmp_path, GOOD)).familiar_folder is None
    stated = GOOD.replace('folder = "model"', 'folder = "model"\nfamiliar = "earlier"')
    assert settings.load(folder_with(tmp_path, stated)).familiar_folder == tmp_path / "earlier"
    familiar = toml_string(tmp_path / "x")
    whole = GOOD.replace('folder = "model"', f'folder = "model"\nfamiliar = {familiar}')
    assert settings.load(folder_with(tmp_path, whole)).familiar_folder == tmp_path / "x"


def test_the_library_section_names_the_folder_of_the_definitive_media_library(
    tmp_path: Path,
) -> None:
    from cmdbkit import settings

    model = tmp_path / "model"
    model.mkdir()
    (tmp_path / "settings.toml").write_text(
        '[workspace]\nname = "local"\nnetwork = "south"\n\n'
        '[database]\nserver = "s"\nname = "CM"\n\n'
        f'[model]\nfolder = {toml_string(model)}\n\n[library]\nfolder = "D:/dml"\n'
    )
    assert settings.load(tmp_path).library_folder == "D:/dml"
