"""The pipeline definition that runs the link step and the gate."""

from collections.abc import Sequence

TRIGGER = """trigger:
  - <integration-branch>
"""

TEMPLATE = """trigger:
  - <integration-branch>

pool:
  name: <agent-pool>

variables:
  CM_WORKSPACE: $(Build.SourcesDirectory)
  CM_ENV: $(Agent.TempDirectory)/cm-env

steps:
  - checkout: self
    clean: true

  - script: |
      python3 -m venv $(CM_ENV)
      python3 -c "<pin-script>" > $(Agent.TempDirectory)/cm-kit.txt || exit 1
      $(CM_ENV)/bin/pip install --no-index --find-links <wheel-folder> -r $(Agent.TempDirectory)/cm-kit.txt
    displayName: Install the kit from the wheel folder

  - script: $(CM_ENV)/bin/cm pipeline link --pull-request $(System.PullRequest.PullRequestId)
    displayName: Link the pull request to its change
    condition: and(succeeded(), ne(variables['System.PullRequest.PullRequestId'], ''))
    env:
      CM_TOKEN: $(cm-token)

  - script: $(CM_ENV)/bin/cm pipeline gate --commit $(Build.SourceVersion)
    displayName: Stop the build when the change is not approved
    condition: and(succeeded(), eq(variables['System.PullRequest.PullRequestId'], ''))
    env:
      CM_TOKEN: $(cm-token)

  - task: PublishBuildArtifacts@1
    displayName: Keep the gate's evidence with the build
    condition: and(always(), ne(variables['cmGateEvidence'], ''))
    inputs:
      PathtoPublish: $(Build.SourcesDirectory)/output/evidence
      ArtifactName: cm-evidence
"""  # noqa: E501


MEDIA = """trigger:
  branches:
    exclude:
      - '*'
  tags:
    include:
      - <release-tag-pattern>

pool:
  name: <agent-pool>

variables:
  CM_WORKSPACE: $(Build.SourcesDirectory)
  CM_ENV: $(Agent.TempDirectory)/cm-env

steps:
  - checkout: self
    clean: true
    persistCredentials: true

  - script: |
      git fetch origin <integration-branch>
      git show FETCH_HEAD:cm-decisions.json > cm-decisions.json
    displayName: Take the decisions file from the integration branch

  - script: |
      python3 -m venv $(CM_ENV)
      python3 -c "<pin-script>" > $(Agent.TempDirectory)/cm-kit.txt || exit 1
      $(CM_ENV)/bin/pip install --no-index --find-links <wheel-folder> -r $(Agent.TempDirectory)/cm-kit.txt
    displayName: Install the kit from the wheel folder

  - script: $(CM_ENV)/bin/cm pipeline release-check
    displayName: Stop the build when the release may not ship
    env:
      CM_TOKEN: $(cm-token)

  # <media-steps>: the steps that build and write the media go here, after the check.

  - task: PublishBuildArtifacts@1
    displayName: Keep the release check's evidence with the build
    condition: always()
    inputs:
      PathtoPublish: $(Build.SourcesDirectory)/output/evidence
      ArtifactName: cm-evidence
"""  # noqa: E501


# The line that names the kit to install: cm-kit at the version workspace.toml pins, else the
# newest in the wheel folder. {pin} is the path of workspace.toml.
REQUIREMENT_SCRIPT = (
    "import pathlib,tomllib;p=pathlib.Path(r'{pin}');"
    "d=tomllib.loads(p.read_text(encoding='utf-8-sig')) if p.is_file() else None;"
    "line=chr(10).join(['cm-kit=='+d['kit']['version']]"
    "+[n+'=='+v for n,v in sorted(d.get('modules',{}).items())]) if d is not None else 'cm-kit';"
    "print(line)"
)
TEMPLATE = TEMPLATE.replace(
    "<pin-script>", REQUIREMENT_SCRIPT.replace("{pin}", "$(CM_WORKSPACE)/workspace.toml")
)
MEDIA = MEDIA.replace(
    "<pin-script>", REQUIREMENT_SCRIPT.replace("{pin}", "$(CM_WORKSPACE)/workspace.toml")
)

WINDOWS = (
    ("python3 -m venv", "py -m venv"),
    ("python3 -c", "py -c"),
    ("$(Agent.TempDirectory)/cm-kit.txt", "$(Agent.TempDirectory)\\cm-kit.txt"),
    ("$(CM_WORKSPACE)/workspace.toml", "$(CM_WORKSPACE)\\workspace.toml"),
    ("$(Agent.TempDirectory)/cm-env", "$(Agent.TempDirectory)\\cm-env"),
    ("$(CM_ENV)/bin/", "$(CM_ENV)\\Scripts\\"),
)


def trigger(branches: Sequence[str]) -> str:
    """Return the trigger of the pull request pipeline's definition.

    Outcomes: the integration branch alone, with no branch given; else the integration branch
    and each branch item given, in the form that takes an item that ends in a star.
    """
    if not branches:
        return TRIGGER
    listed = "".join(f"      - {item}\n" for item in ("<integration-branch>", *branches))
    return f"trigger:\n  branches:\n    include:\n{listed}"


COMPLIANCE = """# The compliance stage, which each repository's pipeline extends at a tag of the
# settings repository. A team's own build and test steps come in as the steps
# parameter, and run inside ATC's steps, before the trace metrics and the gates.
# The stage then links the pull request to its change, runs the gate, and keeps
# the evidence. A team cannot leave these steps out.

parameters:
  - name: pool
    type: string
  - name: wheelFolder
    type: string
  - name: atcWheels
    type: string
    default: ''
  - name: changeRequestExport
    type: string
    default: ''
  - name: atcAdditions
    type: string
    default: '<additions>'
  - name: atcVenv
    type: string
    default: $(Agent.HomeDirectory)\\atcv1-ci-venv
  - name: fetchLfs
    type: boolean
    default: false
  - name: evidenceRoot
    type: string
    default: <evidence-root>
  - name: runsAtc
    type: boolean
    default: true
  - name: steps
    type: stepList
    default: []

stages:
  - stage: build
    displayName: Build and the compliance checks
    jobs:
      - job: build
        pool:
          name: ${{ parameters.pool }}
        variables:
          CM_WORKSPACE: $(Agent.BuildDirectory)\\cm-settings
          CM_ENV: $(Agent.TempDirectory)\\cm-env
          CM_COMPLIANCE_STAGE: 'true'
          atcWheels: ${{ parameters.atcWheels }}
          atcAdditions: ${{ parameters.atcAdditions }}
          atcVenv: ${{ parameters.atcVenv }}
          atcConfiguration: atc_config.yaml
          atcOutput: atc_output
          evidenceRoot: ${{ parameters.evidenceRoot }}
          fetchLfs: ${{ parameters.fetchLfs }}
          changeRequestExport: ${{ parameters.changeRequestExport }}
          PYTHONPATH: $(Build.SourcesDirectory)
          PYTHONUTF8: 1
        steps:
          - checkout: self
            clean: true
            fetchDepth: 0
            lfs: ${{ parameters.fetchLfs }}
            path: s

          - checkout: settings
            path: cm-settings

          - ${{ if eq(parameters.runsAtc, true) }}:
              - template: ../steps/atc-windows.yml
                parameters:
                  testSteps: ${{ parameters.steps }}

          - ${{ if ne(parameters.runsAtc, true) }}:
              - ${{ each step in parameters.steps }}:
                  - ${{ step }}

          - script: |
              py -m venv $(CM_ENV) || exit /b 1
              py -c "<pin-script-windows>" > $(Agent.TempDirectory)\\cm-kit.txt || exit /b 1
              $(CM_ENV)\\Scripts\\pip install --no-index --find-links ${{ parameters.wheelFolder }} -r $(Agent.TempDirectory)\\cm-kit.txt
            displayName: Install the kit from the wheel folder

          - script: $(CM_ENV)\\Scripts\\cm pipeline link --pull-request $(System.PullRequest.PullRequestId)
            displayName: Link the pull request to its change
            condition: and(succeeded(), ne(variables['System.PullRequest.PullRequestId'], ''))
            env:
              CM_TOKEN: $(cm-token)
              SYSTEM_ACCESSTOKEN: $(System.AccessToken)

          - script: $(CM_ENV)\\Scripts\\cm pipeline decisions
            displayName: Take the decisions file from the integration branch
            condition: and(succeeded(), eq(variables['System.PullRequest.PullRequestId'], ''))
            env:
              CM_TOKEN: $(cm-token)

          - script: $(CM_ENV)\\Scripts\\cm pipeline gate --commit $(Build.SourceVersion)
            displayName: Stop the build when the change is not approved
            condition: and(succeeded(), eq(variables['System.PullRequest.PullRequestId'], ''))
            env:
              CM_TOKEN: $(cm-token)

          - task: PublishBuildArtifacts@1
            displayName: Keep the gate's evidence with the build
            condition: and(always(), ne(variables['cmGateEvidence'], ''))
            inputs:
              PathtoPublish: $(CM_WORKSPACE)/output/evidence
              ArtifactName: cm-evidence
"""  # noqa: E501
COMPLIANCE = COMPLIANCE.replace(
    "<pin-script-windows>", REQUIREMENT_SCRIPT.replace("{pin}", "$(CM_WORKSPACE)\\workspace.toml")
)


def compliance(evidence_root: str = "", additions: str = "") -> str:
    """Return the compliance stage's template, with the evidence store's folder where given.

    Outcomes: the folder given, with backslashes; else the additions' default folder under the
    agent's home folder. The additions version given is the stage's default for atcAdditions;
    empty, a build installs the highest additions in the wheel folder.
    """
    root = evidence_root.replace("/", "\\") or "$(Agent.HomeDirectory)\\atcv1-evidence"
    return COMPLIANCE.replace("<evidence-root>", root).replace("<additions>", additions)


def extending(
    branches: Sequence[str],
    settings_repository: str,
    project: str,
    runs_atc: bool,
    settings_branch: str = "main",
) -> str:
    """Return a repository's pipeline file, which extends the compliance stage on its branch.

    Outcomes: the trigger of the integration branch and each branch item given, the settings
    repository on its branch, and the stage's parameters, with the team's steps empty.
    """
    return (
        trigger(branches)
        + "\nresources:\n  repositories:\n    - repository: settings\n      type: git\n"
        f"      name: {project}/{settings_repository}\n      ref: refs/heads/{settings_branch}\n\n"
        "extends:\n  template: compliance/pipeline.yml@settings\n  parameters:\n"
        "    pool: <agent-pool>\n    wheelFolder: <wheel-folder>\n"
        "    atcWheels: <atc-wheel-folder>\n"
        "    # The repository's change request export folder, such as requirements/cr-exports.\n"
        "    # Empty, the stage converts no export.\n"
        "    changeRequestExport: ''\n"
        f"    runsAtc: {'true' if runs_atc else 'false'}\n"
        "    # The team's own build and test steps, which run before the compliance checks.\n"
        "    steps: []\n"
    )


def render(
    agent: str = "linux",
    media: bool = False,
    branches: Sequence[str] = (),
    settings_repository: str | None = None,
    project: str | None = None,
    runs_atc: bool = True,
    settings_branch: str = "main",
) -> str:
    """Return the YAML pipeline definition for a Linux or a Windows agent.

    Outcomes: the media build's definition, started by a release tag, with media; with a
    settings repository, the file that extends its compliance stage on its branch; else the
    definition started by the integration branch and by each release and protected branch
    item given.
    """
    if settings_repository and not media:
        return extending(
            branches, settings_repository, project or "<project>", runs_atc, settings_branch
        )
    text = MEDIA if media else TEMPLATE.replace(TRIGGER, trigger(branches), 1)
    if agent == "windows":
        for linux, windows in WINDOWS:
            text = text.replace(linux, windows)
    return text
