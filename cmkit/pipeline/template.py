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


def trigger(branches: Sequence[str]) -> str:
    """Return the trigger of the pull request pipeline's definition.

    Outcomes: the integration branch alone, with no branch given; else the integration branch
    and each branch item given, in the form that takes an item that ends in a star.
    """
    if not branches:
        return TRIGGER
    listed = "".join(f"      - {item}\n" for item in ("<integration-branch>", *branches))
    return f"trigger:\n  branches:\n    include:\n{listed}"


COPY_DECISIONS = {
    "linux": (
        "  - script: |\n"
        "      if [ -f $(Build.SourcesDirectory)/$(Build.Repository.Name)/cm-decisions.json ];"
        " then cp $(Build.SourcesDirectory)/$(Build.Repository.Name)/cm-decisions.json"
        " $(CM_WORKSPACE)/; fi\n"
        "    displayName: Bring the repository's decisions file to the settings\n\n"
    ),
    "windows": (
        "  - script: |\n"
        '      if exist "$(Build.SourcesDirectory)\\$(Build.Repository.Name)\\cm-decisions.json"'
        ' copy /Y "$(Build.SourcesDirectory)\\$(Build.Repository.Name)\\cm-decisions.json"'
        ' "$(CM_WORKSPACE)\\"\n'
        "    displayName: Bring the repository's decisions file to the settings\n\n"
    ),
}


def joined(text: str, agent: str, settings_repository: str, project: str) -> str:
    """Return the definition that checks out the settings repository beside its own.

    Outcomes: the settings repository as a resource at the tag placeholder, a checkout of
    each, the workspace in the settings checkout, the repository's decisions file copied into
    it, and the evidence published from it.
    """
    resource = (
        "resources:\n  repositories:\n    - repository: settings\n      type: git\n"
        f"      name: {project}/{settings_repository}\n      ref: refs/tags/<settings-tag>\n\n"
    )
    text = text.replace("pool:", resource + "pool:", 1)
    text = text.replace(
        "CM_WORKSPACE: $(Build.SourcesDirectory)",
        f"CM_WORKSPACE: $(Build.SourcesDirectory){chr(92) if agent == 'windows' else '/'}"
        f"{settings_repository}",
        1,
    )
    text = text.replace(
        "    clean: true\n\n",
        "    clean: true\n\n  - checkout: settings\n\n" + COPY_DECISIONS[agent],
        1,
    )
    return text.replace(
        "PathtoPublish: $(Build.SourcesDirectory)/output/evidence",
        "PathtoPublish: $(CM_WORKSPACE)/output/evidence",
    )


def render(
    agent: str = "linux",
    media: bool = False,
    branches: Sequence[str] = (),
    settings_repository: str | None = None,
    project: str | None = None,
) -> str:
    """Return the YAML pipeline definition for a Linux or a Windows agent.

    Outcomes: the media build's definition, started by a release tag, with media; else the
    definition started by the integration branch and by each release and protected branch
    item given; with a settings repository, the definition that checks it out at a tag.
    """
    text = MEDIA if media else TEMPLATE.replace(TRIGGER, trigger(branches), 1)
    if settings_repository and not media:
        text = joined(
            text,
            "windows" if agent == "windows" else "linux",
            settings_repository,
            project or "<project>",
        )
    if agent == "windows":
        for linux, windows in WINDOWS:
            text = text.replace(linux, windows)
    return text
