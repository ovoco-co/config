import dataclasses
from pathlib import Path

import pytest

from cmdbkit import manual, settings

SETTINGS = """
[workspace]
name = "local"
network = "unclassified"

[database]
server = "sql-host"
port = 1500
name = "CM"
user = "cmdbkit"

[model]
folder = "model"
"""
PAGE = (
    "# Page\n\nIntro with `<database>`.\n\n"
    "1. Go.\n\n"
    "   PowerShell:\n\n   ```powershell\n   cd <kit-folder>; cmdb records load <step>\n   ```\n\n"
    "   Bash:\n\n   ```bash\n   cd <kit-folder> && cmdb records load <step>\n   ```\n\n"
    '```toml\nserver = "<sql-server>"\n```\n\n'
    "```text\nLoaded <database>\n```\n\n"
    "```bash\ncmdb records check\n```\n"
)


def workspace(folder: Path, extra: str = "") -> settings.Settings:
    (folder / "settings.toml").write_text(SETTINGS + extra)
    (folder / "model").mkdir(exist_ok=True)
    return settings.load(folder)


def test_the_values_come_from_the_settings_file_and_its_manual_section(tmp_path: Path) -> None:
    found = workspace(tmp_path, '[manual]\nkit-folder = "C:\\\\kit"\nsql-server = "sql-other"\n')
    common, _ = manual.values(found)
    assert common["workspace-folder"] == str(tmp_path)
    assert (common["workspace-name"], common["network"]) == ("local", "unclassified")
    assert (common["sql-port"], common["sql-user"]) == ("1500", "cmdbkit")
    assert common["database"] == "CM" and "warehouse-database" not in common
    assert common["model-folder"] == str(tmp_path / "model")
    assert common["variable"] == "CMDB_PASSWORD"
    assert common["kit-folder"] == "C:\\kit"
    assert common["sql-server"] == "sql-other"


def test_a_password_or_token_line_and_a_quotation_mark_are_refused(tmp_path: Path) -> None:
    for extra, words in (
        ('[manual]\npassword = "x"\n', "a password does not go in the settings file"),
        ('[manual]\ntoken = "x"\n', "a token does not go in the settings file"),
        ("[manual]\nkit-folder = 'C:\\\"kit\\\"'\n", "leave the quotation marks out"),
    ):
        with pytest.raises(settings.Refused, match=words):
            manual.values(workspace(tmp_path, extra))


def test_a_windows_path_is_written_the_git_bash_way_unless_a_bash_line_gives_it(
    tmp_path: Path,
) -> None:
    assert manual.posix("C:\\cm\\workspace") == "/c/cm/workspace"
    assert manual.posix("$HOME\\kit") == "$HOME/kit"
    found = workspace(
        tmp_path,
        "[manual]\nkit-folder = 'C:\\cm\\kit'\nsite = 'D:\\sites'\n"
        '[manual.bash]\nsite = "/d/web-sites"\n',
    )
    _, bash = manual.values(found)
    assert bash["kit-folder"] == "/c/cm/kit" and bash["site"] == "/d/web-sites"
    assert "database" not in bash


def test_a_block_with_a_known_placeholder_is_followed_by_the_filled_block() -> None:
    filled, used, left = manual.page(
        PAGE, {"kit-folder": "C:\\kit", "sql-server": "sql-host"}, {"kit-folder": "/c/kit"}
    )
    assert (
        "   PowerShell, with your values:\n\n   ```powershell\n"
        "   cd C:\\kit; cmdb records load <step>\n   ```" in filled
    )
    assert (
        "   Git Bash, with your values:\n\n   ```bash\n"
        "   cd /c/kit && cmdb records load <step>\n   ```" in filled
    )
    assert 'With your values:\n\n```toml\nserver = "sql-host"\n```' in filled
    assert filled.index("cd <kit-folder>;") < filled.index("cd C:\\kit;")
    assert used == {"kit-folder", "sql-server"} and left == {"step"}


def test_a_block_with_no_known_placeholder_and_a_text_block_are_left_alone() -> None:
    filled, _, _ = manual.page(PAGE, {"database": "CM", "kit-folder": "x"}, {})
    assert filled.count("cmdb records check") == 1
    assert filled.count("Loaded <database>") == 1 and "Loaded CM" not in filled
    assert manual.page(PAGE, {}, {})[0] == PAGE


def test_a_value_with_a_space_is_quoted_and_a_windows_path_in_a_settings_file_has_slashes() -> None:
    filled, _, _ = manual.page(PAGE, {"kit-folder": "C:\\My Kit", "sql-server": "C:\\x y"}, {})
    assert 'cd "C:\\My Kit"; cmdb records load' in filled
    assert 'server = "C:/x y"' in filled
    started, _, _ = manual.page(
        "```powershell\n<kit-folder>\\run.ps1\n```\n", {"kit-folder": "C:\\My Kit"}, {}
    )
    assert '& "C:\\My Kit\\run.ps1"' in started


def test_a_filled_page_filled_again_is_the_same_page() -> None:
    common, bash = {"kit-folder": "C:\\kit", "sql-server": "sql-host"}, {"kit-folder": "/c/kit"}
    once, _, _ = manual.page(PAGE, common, bash)
    assert manual.page(once, common, bash)[0] == once


def test_the_report_has_cm_kits_lines_in_cm_kits_order() -> None:
    report = manual.Report(
        Path("out"),
        pages=2,
        filled=3,
        unused=["kit-flder"],
        fillable={"sql-user": "database.user"},
        powershell_left={"kit-folder": "manual.powershell.kit-folder"},
        left=["step"],
    )
    assert manual.lines_of(report) == [
        "Manual filled: 2 pages, 3 blocks with your values",
        "Values unused: kit-flder",
        "A settings line would fill: sql-user (database.user)",
        "Lines with several entries: none",
        "For the PowerShell blocks: kit-folder (manual.powershell.kit-folder)",
        "The reader's: step",
        "Folder: out",
    ]
    assert manual.lines_of(manual.Report(Path("out"), pages=1, filled=1))[:2] == [
        "Manual filled: 1 page, 1 block with your values",
        "Values unused: none",
    ]


def test_a_placeholder_a_settings_line_gives_is_named_with_the_line_where_the_file_lacks_it(
    tmp_path: Path,
) -> None:
    found = dataclasses.replace(workspace(tmp_path), user="")
    common, _ = manual.values(found)
    fillable, _, left = manual.left_over(found, common, {"sql-user", "step"}, set())
    assert fillable == {"sql-user": "database.user"}
    assert left == ["step"]


def test_a_powershell_block_takes_manual_powershell_and_leaves_a_linux_path(
    tmp_path: Path,
) -> None:
    found = workspace(tmp_path, '[manual]\nkit-folder = "/srv/cmdb"\n')
    common, _ = manual.values(found)
    assert "kit-folder" not in manual.powershell_values(found, common)
    found = workspace(
        tmp_path,
        '[manual]\nkit-folder = "/srv/cmdb"\n[manual.powershell]\nkit-folder = "C:\\\\cmdb"\n',
    )
    assert manual.powershell_values(found, manual.values(found)[0])["kit-folder"] == "C:\\cmdb"


def test_the_kits_folders_fill_from_the_default_layout_where_no_line_gives_them(
    tmp_path: Path,
) -> None:
    common, bash = manual.values(workspace(tmp_path))
    # the CMDB module is the folder cmdb of cm-kit's clone, and runs in cm-kit's environment
    assert common["kit-folder"] == "C:\\cm\\kits\\cm-kit\\cmdb"
    assert common["docs-folder"] == "C:\\cm\\kits\\cm-kit\\cmdb\\docs"
    assert bash["kit-folder"] == "/c/cm/kits/cm-kit/cmdb"
    assert common["kit-env"] == "C:\\cm\\env\\kit-env"
    assert bash["kit-env"] == "/c/cm/env/kit-env"
    assert not {"cmdb-env", "cmdb-wheel-folder"} & set(common)


def test_a_folder_with_no_settings_file_states_its_folder_its_model_and_the_lines_given(
    tmp_path: Path,
) -> None:
    found = settings.unstarted(tmp_path / "new", {"kit-folder": "/kit"})
    common, _ = manual.values(found)
    assert common["workspace-folder"] == str(tmp_path / "new")
    assert common["model-folder"] == str(tmp_path / "new" / "model")
    assert common["kit-folder"] == "/kit"
    assert common["kit-env"] == manual.LAYOUT["kit-env"]
    assert not {"sql-server", "database", "sql-user", "workspace-name", "network"} & set(common)


def test_the_report_of_a_fill_with_no_settings_file_opens_by_saying_so(tmp_path: Path) -> None:
    report = manual.Report(tmp_path / "output" / "manual", unstarted=str(tmp_path))
    assert manual.lines_of(report)[0] == (
        f"No settings file in {tmp_path}; filled from the default folder layout"
    )


def test_the_report_of_a_fill_from_a_settings_file_opens_with_the_count(tmp_path: Path) -> None:
    report = manual.Report(tmp_path / "output" / "manual", pages=2, filled=1)
    assert manual.lines_of(report)[0] == "Manual filled: 2 pages, 1 block with your values"


def test_no_settings_line_that_fills_a_placeholder_takes_several_entries() -> None:
    # The report's line for several entries reads none while each such line takes one value.
    kinds = [
        settings.KNOWN[line.split(".")[0]][line.split(".")[1]] for line in manual.FILLABLE.values()
    ]
    assert all(kind in (str, int) for kind in kinds)
    assert manual.lines_of(manual.Report(Path("out")))[3] == "Lines with several entries: none"


def test_the_page_fill_is_kit_cores_one_copy() -> None:
    from kitcore import manual as kitmanual

    assert manual.page is kitmanual.page
    assert manual.lines_of is kitmanual.lines_of
    assert manual.Report is kitmanual.Report
