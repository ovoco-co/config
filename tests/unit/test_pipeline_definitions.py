from cmkit.pipeline import definitions

DEFINITION = {
    "id": 299,
    "name": "Proto ATC build",
    "repository": {"name": "Proto", "id": "r1", "defaultBranch": "refs/heads/DevMaster"},
    "process": {"type": 2, "yamlFilename": "/azure-pipelines-atc-windows.yml"},
}
FULL = "variables:\n  atcVenv: x\nsteps:\n  - powershell: |\n      & atc-lab version\n"
STAGE = (
    "extends:\n  template: compliance/pipeline.yml@settings\n  parameters:\n"
    "    pool: Windows\n    atcWheels: C:\\cm\\kits\\atc-wheels\n"
)


def test_full_definition_reads_highest() -> None:
    found = definitions.row("Proto", DEFINITION, FULL, "", {"proto"})
    assert found is not None
    assert (found.pin, found.extends_stage, found.listed) == ("highest", False, True)
    assert (found.repository, found.file, found.branch) == (
        "Proto",
        "/azure-pipelines-atc-windows.yml",
        "DevMaster",
    )


def test_a_full_definition_with_its_own_pin_reads_it() -> None:
    found = definitions.row("Proto", DEFINITION, FULL + "  atcAdditions: '0.2.12'\n", "", set())
    assert found is not None and found.pin == "0.2.12"


def test_stage_file_reads_its_pin() -> None:
    found = definitions.row("Proto", DEFINITION, STAGE + "    atcAdditions: 0.2.12\n", "", set())
    assert found is not None and (found.pin, found.extends_stage) == ("0.2.12", True)


def test_stage_file_with_no_pin_takes_the_stage_default() -> None:
    found = definitions.row("Proto", DEFINITION, STAGE, "", set())
    assert found is not None and found.pin == "stage default"


def test_non_atc_file_has_no_row() -> None:
    assert (
        definitions.row("Proto", DEFINITION, "steps:\n  - script: dotnet test\n", "", set()) is None
    )
    assert definitions.row("Proto", DEFINITION, STAGE + "    runsAtc: false\n", "", set()) is None


def test_unreadable_file_row_has_the_reason() -> None:
    found = definitions.row("Proto", DEFINITION, None, "no file on DevMaster", set())
    assert found is not None and (found.note, found.pin) == ("no file on DevMaster", "")


def test_unlisted_repository_is_marked() -> None:
    found = definitions.row("Proto", DEFINITION, FULL, "", {"cm-system"})
    assert found is not None and not found.listed
    assert definitions.shown([found])[0]["Listed"] == "no"


def test_disabled_definition_row_says_so() -> None:
    disabled = {**DEFINITION, "queueStatus": "disabled"}
    found = definitions.row("Mission-Planning", disabled, FULL, "", set())
    assert found is not None and (found.note, found.pin) == ("disabled", "highest")


def test_listed_repository_reads_its_integration_branch() -> None:
    repository = {"name": "Proto", "id": "r1", "defaultBranch": "refs/heads/2041"}
    stale = {**DEFINITION, "repository": repository}
    assert definitions.reading_branch(stale, {"proto": "DevMaster"}) == "DevMaster"
    assert definitions.reading_branch(stale, {}) == "2041"
