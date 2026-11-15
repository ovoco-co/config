from cmkit.pipeline import template


def test_template_prints_the_definition_with_its_steps_and_placeholders() -> None:
    text = template.render()
    assert "cm pipeline link --pull-request $(System.PullRequest.PullRequestId)" in text
    assert "cm pipeline gate --commit $(Build.SourceVersion)" in text
    assert "pip install --no-index --find-links <wheel-folder> cm-kit" in text
    assert "name: <agent-pool>" in text
    assert "CM_TOKEN: $(cm-token)" in text


def test_template_installs_with_python3_which_a_linux_agent_has() -> None:
    assert "python3 -m venv" in template.render()


def test_template_reads_the_settings_file_from_the_checked_out_repository() -> None:
    text = template.render()
    assert "CM_WORKSPACE: $(Build.SourcesDirectory)" in text
    assert "<workspace-folder>" not in text


def test_template_links_only_in_a_pull_request_build_and_gates_only_outside_one() -> None:
    text = template.render()
    link = text.split("pipeline link")[1].split("- ")[0]
    gate = text.split("pipeline gate")[1].split("- ")[0]
    assert "and(succeeded(), ne(variables['System.PullRequest.PullRequestId'], ''))" in link
    assert "and(succeeded(), eq(variables['System.PullRequest.PullRequestId'], ''))" in gate


def test_template_publishes_the_evidence_folder_with_the_build_artifact_task() -> None:
    text = template.render()
    assert text.index("pipeline gate") < text.index("task: PublishBuildArtifacts@1")
    assert "PathtoPublish: $(Build.SourcesDirectory)/output/evidence" in text
    assert "ArtifactName: cm-evidence" in text
    assert "publish:" not in text
    # The gate names its evidence folder to the build; a gate that wrote none leaves none.
    publish = text.split("task: PublishBuildArtifacts@1")[1]
    assert "condition: and(always(), ne(variables['cmGateEvidence'], ''))" in publish


def test_the_windows_form_calls_py_and_the_scripts_folder_and_keeps_the_same_steps() -> None:
    text = template.render("windows")
    assert "py -m venv $(CM_ENV)" in text and "python3" not in text
    assert "$(CM_ENV)\\Scripts\\pip install --no-index --find-links <wheel-folder> cm-kit" in text
    assert (
        "$(CM_ENV)\\Scripts\\cm pipeline link --pull-request $(System.PullRequest.PullRequestId)"
        in text
    )
    assert "$(CM_ENV)\\Scripts\\cm pipeline gate --commit $(Build.SourceVersion)" in text
    assert "CM_ENV: $(Agent.TempDirectory)\\cm-env" in text
    assert "/bin/" not in text and "name: <agent-pool>" in text
    linux = template.render()
    assert linux == template.render("linux") and "python3 -m venv" in linux
    assert text.count("condition:") == linux.count("condition:") == 3
    assert "task: PublishBuildArtifacts@1" in text


def test_the_command_takes_the_agents_system(capsys: object) -> None:
    from cmkit import cli

    assert cli.main(["pipeline", "template", "--agent", "windows"]) == 0
    assert "Scripts\\cm pipeline gate" in capsys.readouterr().out  # type: ignore[attr-defined]
    assert cli.main(["pipeline", "template"]) == 0
    assert "/bin/cm pipeline gate" in capsys.readouterr().out  # type: ignore[attr-defined]


def test_template_builds_the_integration_branch_after_a_merge_so_the_gate_judges_it() -> None:
    text = template.render()
    assert text.startswith("trigger:\n  - <integration-branch>\n")
    assert "trigger: none" not in text
    assert template.render(agent="windows").startswith("trigger:\n  - <integration-branch>\n")


def test_the_joined_definition_checks_out_the_settings_repository_at_its_tag() -> None:
    text = template.render(settings_repository="CM-Settings", project="CM-System")
    assert "resources:\n  repositories:\n    - repository: settings\n" in text
    assert "      name: CM-System/CM-Settings\n" in text
    assert "      ref: refs/tags/<settings-tag>\n" in text
    assert "  - checkout: self\n" in text
    assert "  - checkout: settings\n" in text


def test_the_joined_definition_reads_the_workspace_from_the_settings_checkout() -> None:
    text = template.render(settings_repository="CM-Settings", project="CM-System")
    assert "CM_WORKSPACE: $(Build.SourcesDirectory)/CM-Settings" in text
    assert "PathtoPublish: $(CM_WORKSPACE)/output/evidence" in text


def test_the_joined_definition_copies_the_repositorys_decisions_file_into_the_workspace() -> None:
    text = template.render(settings_repository="CM-Settings", project="CM-System")
    assert "$(Build.SourcesDirectory)/$(Build.Repository.Name)/cm-decisions.json" in text
    windows = template.render("windows", settings_repository="CM-Settings", project="CM-System")
    assert "if exist" in windows
    assert "$(Build.SourcesDirectory)\\$(Build.Repository.Name)\\cm-decisions.json" in windows


def test_the_single_file_definition_is_unchanged_without_a_settings_repository() -> None:
    assert template.render() == template.render(settings_repository=None)
    assert "resources:" not in template.render()


def test_the_windows_joined_definition_names_the_workspace_with_a_backslash() -> None:
    text = template.render("windows", settings_repository="CM-Settings", project="CM-System")
    assert "CM_WORKSPACE: $(Build.SourcesDirectory)\\CM-Settings" in text
