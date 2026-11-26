import yaml  # type: ignore[import-untyped]

from cmkit.pipeline import template


def test_template_prints_the_definition_with_its_steps_and_placeholders() -> None:
    text = template.render()
    assert "cm pipeline link --pull-request $(System.PullRequest.PullRequestId)" in text
    assert "cm pipeline gate --commit $(Build.SourceVersion)" in text
    assert (
        "pip install --no-index --find-links <wheel-folder> -r $(Agent.TempDirectory)/cm-kit.txt"
        in text
    )
    assert "$(CM_WORKSPACE)/workspace.toml" in text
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
    assert (
        "$(CM_ENV)\\Scripts\\pip install --no-index --find-links <wheel-folder>"
        " -r $(Agent.TempDirectory)\\cm-kit.txt" in text
    )
    assert "$(CM_WORKSPACE)\\workspace.toml" in text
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


def test_the_single_file_definition_is_unchanged_without_a_settings_repository() -> None:
    assert template.render() == template.render(settings_repository=None)
    assert "resources:" not in template.render()


def test_the_compliance_stage_runs_the_kits_steps_after_the_teams_and_atcs() -> None:
    stage = yaml.safe_load(template.compliance())
    names = [p["name"] for p in stage["parameters"]]
    assert names == [
        "pool",
        "wheelFolder",
        "atcWheels",
        "changeRequestExport",
        "atcAdditions",
        "atcVenv",
        "fetchLfs",
        "evidenceRoot",
        "runsAtc",
        "steps",
    ]
    job = stage["stages"][0]["jobs"][0]
    assert job["variables"]["CM_COMPLIANCE_STAGE"] == "true"
    assert job["variables"]["CM_WORKSPACE"] == "$(Agent.BuildDirectory)\\cm-settings"
    steps = job["steps"]
    assert steps[0]["checkout"] == "self" and steps[0]["path"] == "s"
    assert steps[1] == {"checkout": "settings", "path": "cm-settings"}
    text = template.compliance()
    atc = text.index("template: ../steps/atc-windows.yml")
    gate = text.index("cm pipeline gate --commit $(Build.SourceVersion)")
    assert atc < gate
    assert "testSteps: ${{ parameters.steps }}" in text
    assert "${{ if eq(parameters.runsAtc, true) }}" in text
    assert "${{ if ne(parameters.runsAtc, true) }}" in text
    assert text.index("${{ each step in parameters.steps }}") < gate
    assert "--find-links ${{ parameters.wheelFolder }} -r" in text
    assert "$(CM_WORKSPACE)\\workspace.toml" in text


def test_the_extending_pipeline_names_the_stage_on_the_settings_branch() -> None:
    text = template.render(
        "windows", False, ("release/*",), "CM-Settings", "CM-System", True, "main"
    )
    found = yaml.safe_load(text)
    assert found["resources"]["repositories"][0] == {
        "repository": "settings",
        "type": "git",
        "name": "CM-System/CM-Settings",
        "ref": "refs/heads/main",
    }
    assert found["extends"]["template"] == "compliance/pipeline.yml@settings"
    assert found["extends"]["parameters"] == {
        "pool": "<agent-pool>",
        "wheelFolder": "<wheel-folder>",
        "atcWheels": "<atc-wheel-folder>",
        "changeRequestExport": "",
        "runsAtc": True,
        "steps": [],
    }
    assert found["trigger"]["branches"]["include"] == ["<integration-branch>", "release/*"]
    assert "steps:" not in text.split("extends:")[0]


def test_the_stage_converts_the_export_folder_the_repositorys_file_names() -> None:
    stage = yaml.safe_load(template.compliance())
    given = [p for p in stage["parameters"] if p["name"] == "changeRequestExport"]
    assert given == [{"name": "changeRequestExport", "type": "string", "default": ""}]
    job = stage["stages"][0]["jobs"][0]
    assert job["variables"]["changeRequestExport"] == "${{ parameters.changeRequestExport }}"


def test_a_repository_file_written_before_the_export_parameter_still_extends_the_stage() -> None:
    stage = yaml.safe_load(template.compliance())
    needed = [p["name"] for p in stage["parameters"] if "default" not in p]
    assert needed == ["pool", "wheelFolder"]


def test_a_repository_that_runs_no_atc_says_so_to_the_stage() -> None:
    text = template.render("windows", False, (), "CM-Settings", "CM-System", False)
    assert yaml.safe_load(text)["extends"]["parameters"]["runsAtc"] is False


def test_the_compliance_stage_takes_the_decisions_file_and_keeps_the_evidence() -> None:
    text = template.compliance()
    assert "cm pipeline decisions" in text
    assert "PathtoPublish: $(CM_WORKSPACE)/output/evidence" in text


def test_the_compliance_stage_names_the_evidence_store_the_settings_give() -> None:
    given = yaml.safe_load(template.compliance("C:/cm/evidence"))["parameters"]
    assert {p["name"]: p.get("default") for p in given}["evidenceRoot"] == "C:\\cm\\evidence"
    found = yaml.safe_load(template.compliance())["parameters"]
    default = {p["name"]: p.get("default") for p in found}["evidenceRoot"]
    assert default == "$(Agent.HomeDirectory)\\atcv1-evidence"


def test_the_stages_link_step_gets_the_builds_identity_for_its_comments() -> None:
    link_step = template.compliance().split("cm pipeline link")[1].split("- script:")[0]
    assert "SYSTEM_ACCESSTOKEN: $(System.AccessToken)" in link_step


def _stage(text: str) -> tuple[dict[str, dict[str, object]], dict[str, object], list[object]]:
    stage = yaml.safe_load(text)
    parameters = {p["name"]: p for p in stage["parameters"]}
    job = stage["stages"][0]["jobs"][0]
    return parameters, job["variables"], job["steps"]


def test_stage_declares_the_additions_pin() -> None:
    parameters, variables, _ = _stage(template.compliance(additions="0.2.12"))
    assert parameters["atcAdditions"] == {
        "name": "atcAdditions",
        "type": "string",
        "default": "0.2.12",
    }
    assert variables["atcAdditions"] == "${{ parameters.atcAdditions }}"
    assert _stage(template.compliance())[0]["atcAdditions"]["default"] == ""


def test_stage_declares_the_repository_values() -> None:
    parameters, variables, steps = _stage(template.compliance("C:/cm/evidence"))
    assert parameters["atcVenv"]["default"] == "$(Agent.HomeDirectory)\\atcv1-ci-venv"
    assert parameters["fetchLfs"] == {"name": "fetchLfs", "type": "boolean", "default": False}
    assert parameters["evidenceRoot"]["default"] == "C:\\cm\\evidence"
    assert parameters["changeRequestExport"]["default"] == ""
    for name in ("atcVenv", "fetchLfs", "evidenceRoot", "changeRequestExport"):
        assert variables[name] == "${{ parameters." + name + " }}", name
    assert steps[0] == {
        "checkout": "self",
        "clean": True,
        "fetchDepth": 0,
        "lfs": "${{ parameters.fetchLfs }}",
        "path": "s",
    }
