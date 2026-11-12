"""The pipeline definition that runs the link step and the gate."""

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
      $(CM_ENV)/bin/pip install --no-index --find-links <wheel-folder> cm-kit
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
"""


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
      $(CM_ENV)/bin/pip install --no-index --find-links <wheel-folder> cm-kit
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
"""


WINDOWS = (
    ("python3 -m venv", "py -m venv"),
    ("$(Agent.TempDirectory)/cm-env", "$(Agent.TempDirectory)\\cm-env"),
    ("$(CM_ENV)/bin/", "$(CM_ENV)\\Scripts\\"),
)


def render(agent: str = "linux", media: bool = False) -> str:
    """Return the YAML pipeline definition for a Linux or a Windows agent.

    Outcomes: the media build's definition, started by a release tag, with media.
    """
    text = MEDIA if media else TEMPLATE
    if agent == "windows":
        for linux, windows in WINDOWS:
            text = text.replace(linux, windows)
    return text
