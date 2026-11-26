import json
from pathlib import Path

import pytest
from kitcore import manual as kitmanual

from cmkit import cli
from cmkit import settings as settings_module
from cmkit.record import manual

WORKSPACE = (
    '[workspace]\nname = "Demo"\nnetwork = "office"\n'
    '[work_tracking]\ncollection = "https://server.example/DefaultCollection"\nproject = "Proj"\n'
    '[code]\nrepository = "Repo"\nintegration_branch = "Main"\n'
)
PAGE = (
    "# Page\n\nIntro with `<project>`.\n\n"
    "1. Go.\n\n"
    "   PowerShell:\n\n   ```powershell\n   cd <kit-env>\\Scripts; cm change show <change-id>\n   ```\n\n"  # noqa: E501
    "   Git Bash:\n\n   ```bash\n   cd <kit-env>/bin && cm change show <change-id>\n   ```\n\n"
    '```toml\nproject = "<project>"\n```\n\n'
    "```text\nPull request <id> linked\n```\n\n"
    "```bash\ncm record status\n```\n"
)


def workspace(folder: Path, extra: str = "") -> settings_module.Settings:
    (folder / "settings.toml").write_text(WORKSPACE + extra)
    return settings_module.load(folder)


def docs(folder: Path) -> Path:
    root = folder / "docs"
    (root / "Tasks").mkdir(parents=True)
    (folder / "core" / "docs").mkdir(parents=True, exist_ok=True)
    (root / "Manual.md").write_text("# Manual\n\nHome.\n")
    (root / "Tasks" / "Page.md").write_text(PAGE)
    (root / "Tasks" / ".order").write_text("Page\n")
    return root


def test_the_values_come_from_the_settings_file_and_its_manual_section(tmp_path: Path) -> None:
    s = workspace(tmp_path, '[manual]\nkit-env = "C:\\\\kit"\n[manual.bash]\nkit-env = "/c/kit"\n')
    common, bash = manual.values(s)
    assert common["collection"] == "https://server.example/DefaultCollection"
    assert common["server"] == "server.example" and common["project"] == "Proj"
    assert common["repository"] == "Repo" and common["integration-branch"] == "Main"
    assert common["workspace-name"] == "Demo" and common["network"] == "office"
    assert common["workspace-folder"] == str(tmp_path)
    assert common["kit-env"] == "C:\\kit" and bash["kit-env"] == "/c/kit"


def test_the_approved_state_comes_from_the_work_tracking_section(tmp_path: Path) -> None:
    stated = WORKSPACE.replace('project = "Proj"\n', 'project = "Proj"\napproved_state = "Ready"\n')
    (tmp_path / "settings.toml").write_text(stated)
    common, _ = manual.values(settings_module.load(tmp_path))
    assert common["approved-state"] == "Ready"


def test_the_approved_state_is_the_default_when_the_settings_file_has_no_line(
    tmp_path: Path,
) -> None:
    common, _ = manual.values(workspace(tmp_path))
    assert common["approved-state"] == "Approved"


def test_a_manual_line_for_the_approved_state_wins_over_the_work_tracking_line(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path, '[manual]\napproved-state = "Signed Off"\n')
    common, _ = manual.values(s)
    assert common["approved-state"] == "Signed Off"


def test_the_build_fills_the_approved_state_in_a_settings_file_block(tmp_path: Path) -> None:
    root = docs(tmp_path)
    (root / "Tasks" / "Page.md").write_text(
        '# Page\n\nIntro.\n\n```toml\napproved_state = "<approved-state>"\n```\n'
    )
    report = manual.build(workspace(tmp_path), root)
    filled = (tmp_path / "output" / "manual" / "Tasks" / "Page.md").read_text()
    assert 'With your values:\n\n```toml\napproved_state = "Approved"\n```' in filled
    assert report.left == [] and report.unused == []


def test_a_token_line_is_refused(tmp_path: Path) -> None:
    s = workspace(tmp_path, '[manual]\ntoken = "secret"\n')
    with pytest.raises(manual.Refused, match="token"):
        manual.values(s)


def test_a_block_with_a_known_placeholder_is_followed_by_the_filled_block() -> None:
    filled, used, left = manual.page(
        PAGE, {"kit-env": "C:\\kit", "project": "Proj"}, {"kit-env": "/c/kit"}
    )
    assert (
        "   PowerShell, with your values:\n\n   ```powershell\n   cd C:\\kit\\Scripts; cm change show <change-id>\n   ```"  # noqa: E501
        in filled
    )
    assert (
        "   Git Bash, with your values:\n\n   ```bash\n   cd /c/kit/bin && cm change show <change-id>\n   ```"  # noqa: E501
        in filled
    )
    assert 'With your values:\n\n```toml\nproject = "Proj"\n```' in filled
    assert used == {"kit-env", "project"} and left == {"change-id"}


def test_the_generic_block_stays_and_comes_first() -> None:
    filled, _, _ = manual.page(PAGE, {"kit-env": "C:\\kit"}, {})
    assert filled.index("cd <kit-env>\\Scripts") < filled.index("cd C:\\kit\\Scripts")


def test_a_block_with_no_known_placeholder_and_a_text_block_are_left_alone() -> None:
    filled, _, _ = manual.page(PAGE, {"id": "7", "kit-env": "x"}, {})
    assert filled.count("cm record status") == 1
    assert filled.count("Pull request <id> linked") == 1 and "Pull request 7" not in filled


def test_a_page_with_no_known_value_is_copied_as_it_is() -> None:
    assert manual.page(PAGE, {}, {})[0] == PAGE


def test_the_build_writes_the_copy_and_reports_unused_values(tmp_path: Path) -> None:
    s = workspace(tmp_path, '[manual]\nkit-env = "C:\\\\kit"\nkit-evn = "typo"\n')
    report = manual.build(s, docs(tmp_path))
    out = tmp_path / "output" / "manual"
    assert (out / "Manual.md").read_text() == "# Manual\n\nHome.\n"
    assert "C:\\kit\\Scripts" in (out / "Tasks" / "Page.md").read_text()
    assert (out / "Tasks" / ".order").read_text() == "Page\n"
    assert report.pages == 2 and report.filled == 3
    assert report.unused == ["kit-evn"] and report.left == ["change-id"]
    assert report.flagged()


def test_a_second_build_replaces_the_first(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    root = docs(tmp_path)
    manual.build(s, root)
    (root / "Tasks" / "Page.md").unlink()
    (root / "Tasks" / ".order").write_text("")
    manual.build(s, root)
    assert not (tmp_path / "output" / "manual" / "Tasks" / "Page.md").exists()


def test_a_folder_that_is_no_manual_is_refused(tmp_path: Path) -> None:
    s = workspace(tmp_path)
    with pytest.raises(manual.Refused, match="Manual.md"):
        manual.build(s, tmp_path / "nowhere")


def test_a_value_with_a_space_is_put_in_quotation_marks_in_a_command() -> None:
    filled, _, _ = manual.page(PAGE, {"kit-env": "C:\\My Work", "project": "My Proj"}, {})
    assert 'cd "C:\\My Work\\Scripts"; cm change show' in filled
    assert 'project = "My Proj"' in filled


def test_a_windows_path_with_no_bash_value_is_written_the_git_bash_way(tmp_path: Path) -> None:
    s = workspace(
        tmp_path,
        "[manual]\n"
        "kit-env = 'C:\\east\\kit-env'\n"
        "wheel-folder = '$HOME\\projects\\wheels'\n"
        "clone-folder = 'D:\\work\\clone'\n"
        '[manual.bash]\nclone-folder = "/d/clone"\n',
    )
    common, bash = manual.values(s)
    assert common["kit-env"] == "C:\\east\\kit-env"
    assert bash["kit-env"] == "/c/east/kit-env"
    assert bash["wheel-folder"] == "$HOME/projects/wheels"
    assert bash["clone-folder"] == "/d/clone"
    assert "project" not in bash


def test_a_windows_path_goes_into_a_settings_file_block_with_forward_slashes() -> None:
    text = (
        '```toml\nevidence_store = "<evidence-store>"\n```\n\n'
        "```yaml\n- script: pip install --find-links <wheel-folder> cm-kit\n```\n"
    )
    common = {"evidence-store": "C:\\agent\\evidence", "wheel-folder": "C:\\east\\wheels"}
    filled, used, _ = manual.page(text, common, {})
    assert 'evidence_store = "C:/agent/evidence"' in filled
    assert "C:\\east\\wheels" not in filled and used == {"evidence-store"}


FULL = (
    WORKSPACE.replace(
        'project = "Proj"\n', 'project = "Proj"\ntoken_variable = "ADO_PAT"\n'
    ).replace(
        'integration_branch = "Main"\n',
        'integration_branch = "Main"\nclone = "C:\\\\clones\\\\Repo"\n',
    )
    + '[code.repositories]\nOther = "Trunk"\n'
    '[intake]\nexport_type = "Change Request"\nnumber_field = "Formal Number"\n'
    'reference_field = "Requirement Reference"\ncategory_field = "CR Type"\n'
    '[intake.fields]\n"Formal Number" = "Custom.Number"\n"CR Type" = "Custom.Type"\n'
    '[policies]\nbuild = "Repo pull request build"\n'
    '[[policies.required_reviewers]]\ngroup = "DBA"\nfilename_patterns = ["/db/*"]\n'
    '[atc]\nevidence_store = "C:\\\\agent\\\\atc-evidence"\nrequirements = "requirements"\n'
    'requirement_field = "Custom.Requirements"\nsources_folders = ["/agent/_work/1/s"]\n'
    '[tracked_files]\nfolders = ["src"]\ngenerated = ["*.designer.cs"]\n'
    '[tracked_files.languages]\ncsharp = [".cs"]\n'
    '[warehouse]\nserver = "db-host"\nport = 1434\nuser = "reader"\n'
    'password_variable = "CM_WH"\ncm_database = "CM"\ndatabase = "CM"\nschema = "wh"\n'
    '[designs.Planner]\nserver = "db-host"\nport = 1434\nuser = "reader"\n'
    'designed = "Planner_Design"\ndelivered = "Planner"\nfolders = ["db"]\n'
)


def test_every_settings_section_fills_the_placeholders_its_lines_give(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(FULL)
    common, _ = manual.values(settings_module.load(tmp_path))
    assert common["token-variable"] == "ADO_PAT"
    assert common["clone-folder"] == "C:\\clones\\Repo"
    assert common["category-field"] == "CR Type"
    assert common["pipeline"] == "Repo pull request build" and common["group"] == "DBA"
    assert common["evidence-store"] == "C:\\agent\\atc-evidence"
    assert common["requirements-folder"] == "requirements"
    assert common["requirement-field"] == "Custom.Requirements"
    assert common["sources-folder"] == "/agent/_work/1/s"
    assert common["source-folder"] == "src" and common["generated-pattern"] == "*.designer.cs"
    assert common["extension"] == ".cs"
    assert common["sql-server"] == "db-host" and common["sql-port"] == "1434"
    assert common["sql-user"] == "reader" and common["password-variable"] == "CM_WH"
    assert common["cm-database"] == "CM" and common["warehouse-database"] == "CM"
    assert common["database"] == "Planner" and common["design-server"] == "db-host"
    assert common["design-database"] == "Planner_Design"
    assert common["delivered-database"] == "Planner" and common["scripts-folder"] == "db"


def test_a_list_with_several_entries_leaves_its_placeholder_and_the_report_names_them(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(
        FULL.replace('sources_folders = ["/agent/_work/1/s"]', 'sources_folders = ["/a", "/b"]')
    )
    root = docs(tmp_path)
    (root / "Tasks" / "Page.md").write_text(
        "# Page\n\nIntro.\n\n```bash\ncm pipeline collect --from <sources-folder>\n```\n"
    )
    report = manual.build(settings_module.load(tmp_path), root)
    filled = (tmp_path / "output" / "manual" / "Tasks" / "Page.md").read_text()
    assert "with your values" not in filled
    assert report.several == {"sources-folder": "atc.sources_folders, which has /a and /b"}
    assert report.fillable == {} and not report.flagged()
    assert "Lines with several entries: atc.sources_folders, which has /a and /b" in manual.text(
        report
    )


def test_the_report_splits_what_is_left_into_a_settings_line_and_the_readers(
    tmp_path: Path,
) -> None:
    root = docs(tmp_path)
    (root / "Tasks" / "Page.md").write_text(
        "# Page\n\nIntro.\n\n```bash\ncm release status <tag> --store <evidence-store>\n```\n"
    )
    report = manual.build(workspace(tmp_path), root)
    assert report.fillable == {"evidence-store": "atc.evidence_store"}
    assert report.left == ["tag"] and not report.flagged()
    lines = manual.text(report).split("\n")
    assert "A settings line would fill: evidence-store (atc.evidence_store)" in lines
    assert "The reader's: tag" in lines
    report = manual.build(workspace(tmp_path, '[atc]\nevidence_store = "/srv/atc"\n'), root)
    assert report.fillable == {}
    assert "A settings line would fill: none" in manual.text(report).split("\n")


def test_a_powershell_block_takes_manual_powershell_first_and_leaves_a_linux_path(
    tmp_path: Path,
) -> None:
    root = docs(tmp_path)
    s = workspace(tmp_path, '[manual]\nkit-env = "/srv/kit"\n')
    report = manual.build(s, root)
    filled = (tmp_path / "output" / "manual" / "Tasks" / "Page.md").read_text()
    assert "Git Bash, with your values:\n\n   ```bash\n   cd /srv/kit/bin" in filled
    assert "PowerShell, with your values" not in filled
    assert report.powershell_left == {"kit-env": "manual.powershell.kit-env"}
    assert not report.flagged()
    assert "For the PowerShell blocks: kit-env (manual.powershell.kit-env)" in manual.text(report)
    s = workspace(
        tmp_path, '[manual]\nkit-env = "/srv/kit"\n[manual.powershell]\nkit-env = "C:\\\\kit"\n'
    )
    report = manual.build(s, root)
    filled = (tmp_path / "output" / "manual" / "Tasks" / "Page.md").read_text()
    assert "PowerShell, with your values:\n\n   ```powershell\n   cd C:\\kit\\Scripts" in filled
    assert report.powershell_left == {}


def test_the_decision_group_is_the_reviewer_of_the_decisions_file(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text(
        FULL.replace(
            "[atc]\n",
            '[[policies.required_reviewers]]\ngroup = "Chief Engineers"\n'
            'filename_patterns = ["/cm-decisions.json"]\n[atc]\n',
        )
    )
    common, _ = manual.values(settings_module.load(tmp_path))
    assert common["decision-group"] == "Chief Engineers"


def test_the_decision_group_is_left_where_no_reviewer_names_the_decisions_file(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(FULL)
    common, _ = manual.values(settings_module.load(tmp_path))
    assert "decision-group" not in common


def test_a_folder_placeholder_with_no_manual_line_fills_from_the_default_layout(
    tmp_path: Path,
) -> None:
    common, bash = manual.values(workspace(tmp_path))
    assert common["projects-folder"] == "C:\\cm\\projects"
    assert common["kit-env"] == "C:\\cm\\env\\kit-env"
    assert common["docs-folder"] == "C:\\cm\\kits\\cm-kit\\docs"
    assert bash["projects-folder"] == "/c/cm/projects"
    assert "evidence-store" not in common


def test_a_manual_line_wins_over_the_default_layout(tmp_path: Path) -> None:
    common, _ = manual.values(workspace(tmp_path, '[manual]\nprojects-folder = "D:\\\\work"\n'))
    assert common["projects-folder"] == "D:\\work"


def test_the_count_line_names_one_page_and_one_block_in_the_singular(tmp_path: Path) -> None:
    lines = manual.text(manual.Report(tmp_path, pages=1, filled=1)).split("\n")
    assert lines[0] == "Manual filled: 1 page, 1 block with your values"
    lines = manual.text(manual.Report(tmp_path, pages=2, filled=3)).split("\n")
    assert lines[0] == "Manual filled: 2 pages, 3 blocks with your values"


def test_the_dml_folder_fills_from_the_default_layout(tmp_path: Path) -> None:
    common, bash = manual.values(workspace(tmp_path))
    assert common["dml-folder"] == "C:\\cm\\dml"
    assert bash["dml-folder"] == "/c/cm/dml"


def test_each_default_folder_matches_the_folder_layout_table() -> None:
    page = Path(__file__).parents[2] / "core" / "docs" / "Installation" / "Computer.md"
    rows = {}
    for line in page.read_text().splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) == 3 and cells[2].startswith("`<"):
            rows[cells[2].split("`")[1].strip("<>")] = cells[0].strip("`")
    for name in ("kit-env", "atc-env", "wheel-folder"):
        assert rows[name] == manual.LAYOUT[name]
    # the CMDB module has no environment, wheel folder, or clone of its own
    own = {"cmdb-env", "cmdb-wheel-folder", "cmdb-kit-folder"}
    assert not own & set(rows) and not own & set(manual.LAYOUT)
    for name, folder in rows.items():
        if name in manual.LAYOUT:
            assert folder == manual.LAYOUT[name], name


def test_a_folder_with_no_settings_file_states_its_folder_and_the_lines_given(
    tmp_path: Path,
) -> None:
    s = settings_module.unstarted(tmp_path / "new", {"kit-env": "C:\\kit"})
    common, _ = manual.values(s)
    assert common["workspace-folder"] == str(tmp_path / "new")
    assert common["kit-env"] == "C:\\kit"
    assert common["kit-repository"] == manual.LAYOUT["kit-repository"]
    assert "project" not in common and "token-variable" not in common


def test_the_build_with_no_settings_file_makes_the_folder_and_fills_from_the_layout(
    tmp_path: Path,
) -> None:
    root = docs(tmp_path)
    s = settings_module.unstarted(tmp_path / "new", {})
    report = manual.build(s, root)
    filled = (tmp_path / "new" / "output" / "manual" / "Tasks" / "Page.md").read_text()
    assert "C:\\cm\\env\\kit-env\\Scripts" in filled
    assert 'project = "<project>"\n```\n\n```text' in filled
    assert report.folder == tmp_path / "new" / "output" / "manual"
    assert "project" in report.fillable and not report.flagged()


def test_the_report_of_a_fill_with_no_settings_file_opens_by_saying_so(tmp_path: Path) -> None:
    report = manual.Report(tmp_path / "output" / "manual", unstarted=tmp_path)
    assert manual.text(report).splitlines()[0] == (
        f"No settings file in {tmp_path}; filled from the default folder layout"
    )


def test_the_report_of_a_fill_from_a_settings_file_opens_with_the_count(tmp_path: Path) -> None:
    report = manual.Report(tmp_path / "output" / "manual", pages=2, filled=3)
    assert (
        manual.text(report).splitlines()[0] == "Manual filled: 2 pages, 3 blocks with your values"
    )


def test_a_settings_file_in_the_earlier_form_fills_its_default_repository_alone(
    tmp_path: Path,
) -> None:
    (tmp_path / "settings.toml").write_text(FULL)
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "core" / "docs").mkdir(parents=True)
    (docs / "Manual.md").write_text("# Manual\n\n```bash\ngit switch <integration-branch>\n```\n")
    report = manual.build(settings_module.load(tmp_path), docs)
    filled = (report.folder / "Manual.md").read_text()
    assert "git switch Main" in filled and "git switch Trunk" not in filled
    assert not (report.folder / "repositories").exists()


def test_record_manual_fills_a_folder_that_has_no_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "core" / "docs").mkdir(parents=True)
    (docs / "Manual.md").write_text("# Manual\n\n```bash\ncd <workspace-folder>\n```\n")
    folder = tmp_path / "new"
    code = cli.main(["--workspace", str(folder), "record", "manual", str(docs)])
    out = capsys.readouterr().out
    assert code == 0
    assert out.splitlines()[0] == (
        f"No settings file in {folder}; filled from the default folder layout"
    )
    filled = (folder / "output" / "manual" / "Manual.md").read_text()
    assert f"cd {kitmanual.posix(str(folder))}" in filled
    assert not (folder / "settings.toml").exists()


def test_record_manual_states_in_json_that_the_folder_has_no_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "core" / "docs").mkdir(parents=True)
    (docs / "Manual.md").write_text("# Manual\n")
    code = cli.main(["--workspace", str(tmp_path / "new"), "--json", "record", "manual", str(docs)])
    assert code == 0 and json.loads(capsys.readouterr().out)["settings_file"] is False


def test_record_manual_states_in_json_that_it_read_the_settings_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "north"\n')
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "core" / "docs").mkdir(parents=True)
    (docs / "Manual.md").write_text("# Manual\n")
    code = cli.main(["--workspace", str(tmp_path), "--json", "record", "manual", str(docs)])
    assert code == 0 and json.loads(capsys.readouterr().out)["settings_file"] is True


def test_record_manual_refuses_a_settings_file_it_cannot_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "settings.toml").write_text("[workspace\n")
    docs = tmp_path / "docs"
    docs.mkdir()
    (tmp_path / "core" / "docs").mkdir(parents=True)
    (docs / "Manual.md").write_text("# Manual\n")
    code = cli.main(["--workspace", str(tmp_path), "record", "manual", str(docs)])
    assert code == 2 and "is not valid TOML" in capsys.readouterr().err
    assert not (tmp_path / "output").exists()


def test_the_agent_folder_fills_from_the_default_layout(tmp_path: Path) -> None:
    (tmp_path / "settings.toml").write_text('[workspace]\nname = "Demo"\nnetwork = "north"\n')
    common, _ = manual.values(settings_module.load(tmp_path))
    assert common["agent-folder"] == "C:\\cm\\agent"


def test_the_pages_of_kit_core_beside_the_docs_folder_are_filled_too(tmp_path: Path) -> None:
    repository = tmp_path / "repository"
    root = docs(repository)
    core = repository / "core" / "docs" / "Maintenance"
    core.mkdir()
    (core / "Upgrades.md").write_text("# Upgrades\n\nUpgrade the kit.\n")
    (repository / "core" / "docs" / "Outline.md").write_text("# Manual Outline\n")
    report = manual.build(workspace(tmp_path), root)
    out = report.folder
    assert (out / "Maintenance" / "Upgrades.md").read_text().startswith("# Upgrades")
    assert not (out / "Outline.md").exists()


def test_the_pages_of_the_platform_module_beside_the_docs_folder_are_filled_too(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "repository"
    root = docs(repository)
    platform = repository / "platform" / "docs" / "Configuration"
    platform.mkdir(parents=True)
    (platform / "Platform.md").write_text("# Platform\n\nThe platform section.\n")
    report = manual.build(workspace(tmp_path), root)
    assert (report.folder / "Configuration" / "Platform.md").read_text().startswith("# Platform")


def test_a_folder_given_with_the_other_kits_pages_is_filled_too(tmp_path: Path) -> None:
    root = docs(tmp_path / "docs")
    other = tmp_path / "cmdb-kit-docs" / "User-Guide" / "CMDB-kit"
    other.mkdir(parents=True)
    (other / "Records.md").write_text("# Records\n")
    report = manual.build(workspace(tmp_path), root, [tmp_path / "cmdb-kit-docs"])
    assert (report.folder / "User-Guide" / "CMDB-kit" / "Records.md").is_file()


def test_a_folder_given_with_the_other_kits_pages_that_is_not_there_is_refused(
    tmp_path: Path,
) -> None:
    root = docs(tmp_path / "docs")
    with pytest.raises(manual.Refused, match="No folder .*missing-docs; give the other kit's docs"):
        manual.build(workspace(tmp_path), root, [tmp_path / "missing-docs"])


def test_one_page_path_in_two_folders_is_refused(tmp_path: Path) -> None:
    repository = tmp_path / "repository"
    root = docs(repository)
    core = repository / "core" / "docs"
    (core / manual.HOME).write_text("# Manual\n")
    with pytest.raises(manual.Refused, match="Manual.md is in both"):
        manual.build(workspace(tmp_path), root)


def test_the_command_takes_the_other_kits_folders(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace(tmp_path)
    root = docs(tmp_path / "docs")
    other = tmp_path / "atcv1-docs" / "User-Guide" / "ATC"
    other.mkdir(parents=True)
    (other / "Defects.md").write_text("# Defects\n")
    code = cli.main(
        [
            "--workspace",
            str(tmp_path),
            "record",
            "manual",
            str(root),
            "--with",
            str(other.parents[1]),
        ]
    )
    assert code in (0, 1)
    assert (tmp_path / "output" / "manual" / "User-Guide" / "ATC" / "Defects.md").is_file()


def test_a_docs_folder_without_kit_cores_pages_beside_it_is_refused(tmp_path: Path) -> None:
    root = tmp_path / "copy" / "docs"
    root.mkdir(parents=True)
    (root / manual.HOME).write_text("# Manual\n")
    with pytest.raises(manual.Refused, match="kit-core's pages would be left out"):
        manual.build(workspace(tmp_path), root)
    assert not (tmp_path / "output" / "manual").exists()


def test_an_account_name_is_no_path_and_keeps_its_backslash_in_a_bash_block(
    tmp_path: Path,
) -> None:
    s = workspace(tmp_path, '[manual]\nservice-account = "NOS\\\\cm-svc"\nkit-env = "C:\\\\kit"\n')
    common, bash = manual.values(s)
    assert "service-account" not in bash
    assert bash["kit-env"] == "/c/kit"
    lines, _, _ = kitmanual.fill(
        ["./config.cmd --windowsLogonAccount <service-account>"], {**common, **bash}, "bash"
    )
    assert lines == ['./config.cmd --windowsLogonAccount "NOS\\cm-svc"']


def test_a_share_path_still_becomes_the_git_bash_form(tmp_path: Path) -> None:
    s = workspace(tmp_path, '[manual]\nwheel-folder = "\\\\\\\\blue\\\\E\\\\wheels"\n')
    _, bash = manual.values(s)
    assert bash["wheel-folder"] == "//blue/E/wheels"


def test_the_manual_takes_the_cmdb_s_pages_under_cmdb_with_no_other_folder_given(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "repository"
    root = docs(repository)
    cmdb = repository / "cmdb" / "docs"
    (cmdb / "Reference").mkdir(parents=True)
    (cmdb / "Manual.md").write_text("# Manual\n\nThe CMDB's home.\n")
    (cmdb / "Reference" / "Record-Types.md").write_text("# Record Types\n")
    manual.build(workspace(tmp_path), root)
    out = tmp_path / "output" / "manual"
    assert (out / "Manual.md").read_text() == "# Manual\n\nHome.\n"
    assert (out / "CMDB" / "Manual.md").read_text() == "# Manual\n\nThe CMDB's home.\n"
    assert (out / "CMDB" / "Reference" / "Record-Types.md").is_file()


def test_the_manual_s_folders_are_each_module_s_with_its_place(tmp_path: Path) -> None:
    root = docs(tmp_path)
    (tmp_path / "cmdb" / "docs").mkdir(parents=True)
    assert manual.folders(root) == [
        (root, ""),
        (tmp_path / "core" / "docs", ""),
        (tmp_path / "cmdb" / "docs", "CMDB"),
    ]


def test_a_line_of_the_cmdb_s_own_install_is_not_named_unused_and_a_mistyped_one_is(
    tmp_path: Path,
) -> None:
    # the CMDB module has no environment, wheel folder, or clone of its own since 0.18.0
    lines = (
        '[manual]\ncmdb-env = "/env"\ncmdb-wheel-folder = "/wheels"\ncmdb-kit-folder = "/kit"\n'
        'kit-evn = "/typo"\n'
    )
    report = manual.build(workspace(tmp_path, lines), docs(tmp_path / "repository"))
    assert report.unused == ["kit-evn"]
