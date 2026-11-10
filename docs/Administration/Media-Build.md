# Media Build

Set up the build that writes a release's media, so it stops when the release may not ship and writes the release's software bill of materials. The pipeline engineer sets the build up once, after [Pipelines](Pipelines.md). The build engineers push each release's tag, and the configuration management lead records what each build kept. See [Record And Verify Media](../Tasks/Record-And-Verify-Media.md) and [Record The Software Bill Of Materials](../Tasks/Record-The-Software-Bill-Of-Materials.md).

## Each Repository

Each repository whose releases are built into media has a media build of its own, from a `cm-media.yml` in its clone. Do the steps once for each such repository, in its filled copy of this page, which has its values in place. See [Filled Manuals](Filled-Manuals.md).

## Release Check

The media build starts when a release tag is pushed. Before any step that writes media, the release check judges the release the way `cm governance findings` does. It stops the build while a finding is open or overdue, or while the release's baseline is not confirmed. [Run The Baseline Audit](../Tasks/Run-The-Baseline-Audit.md) settles the findings and confirms the baseline.

The check reads the decisions file from the integration branch's latest commit, not from the tag's commit. The findings are settled and the baseline confirmed after the tag is made, so the tag's commit has an older file.

## Bill Of Materials

A software bill of materials lists the packages a release is built from and the files it delivers, each file with its SHA-256 hash. The media build writes it with the SBOM Tool extension's task, `sbom-tool@1`, in the SPDX form, a published format for a bill of materials. The task runs Microsoft's `sbom-tool` program on the agent.

## Prerequisites

- A terminal set up for the kits, with your own token set and the work items, the code, and the tags loaded. See [Workspaces](Workspaces.md).
- The pull request build from [Pipelines](Pipelines.md), with `settings.toml` at the top of the repository. The media build reads that copy of the settings file at the tag's commit.
- The decisions file on the integration branch. See Bring The Decisions To The Builds on [Pipelines](Pipelines.md).
- `Edit build pipeline` on the pipelines, and the Administrator role on the project's agent pool. [Server Requirements](../Reference/Server-Requirements.md) lists them under Permissions.
- The build's token, with the scopes Work Items (Read) and Code (Read). See Two Tokens on [Pipelines](Pipelines.md).
- A build agent at version 3.232.1 or later, which the bill of materials task needs. Agent pools, the pool, the agent, then Capabilities, shows the version on the line `Agent.Version`.
- Microsoft's `sbom-tool` program in the agent's tools folder, since Bravo's agents do not reach GitHub to download it. See Put The SBOM Tool In The Agent's Tools Folder on [Build Agent](Build-Agent.md).
- A collection administrator, to install the SBOM Tool extension.
- The steps that build and write the program's media, from the build engineers.

## Steps

### Try The Check From Your Terminal (B)

Run the check on a release's tag in your workspace folder. `<tag>` is the release's tag. Keep `cm-decisions.json` out of your workspace folder. See Try The Gate From Your Terminal on [Deployment Gate](Deployment-Gate.md).

PowerShell:

```powershell
cm pipeline release-check --tag <tag>
```

Bash:

```bash
cm pipeline release-check --tag <tag>
```

The kit loads the work items, the code, and the tags. It shows `Release check of`, the tag, and the release it compares with. Then come the findings, a `Baseline:` line, the verdict, and the path of the evidence file. The verdict reads `The release may ship`, or says why the release may not ship. The command exits 0 when the release may ship, and 1 when it may not.

### Install The SBOM Tool Extension (B)

Have a collection administrator install the SBOM Tool extension, whose publisher is `rhyskoedijk`, in the collection. Bravo's server cannot reach the Marketplace, so the extension's `.vsix` file comes over with the other files. See [Closed Network Files](Closed-Network-Files.md). It is in `<arrival-folder>\sbom`.

On the server, open Collection settings, then Extensions. Select Browse local extensions, then Manage extensions, then Upload extension. Choose the `.vsix` file, then install the extension in the collection.

### Make A Feature And A Branch (B)

Make a Feature for the media build, such as `Run the release check in the media build`, and a branch named by its id. See Make A Feature And A Branch on [Pipelines](Pipelines.md). Come back here with the terminal in the clone's folder, on the branch `<id>`.

### Write The Pipeline File (B)

Write the media build's pipeline file, `cm-media.yml`, at the top of the clone. Use the form for the operating system of the build agent.

On a Windows agent:

PowerShell:

```powershell
cm pipeline template --media --agent windows | Set-Content -Encoding Ascii cm-media.yml
```

Bash:

```bash
cm pipeline template --media --agent windows > cm-media.yml
```

On a Linux agent:

PowerShell:

```powershell
cm pipeline template --media | Set-Content -Encoding Ascii cm-media.yml
```

Bash:

```bash
cm pipeline template --media > cm-media.yml
```

The command shows no line. The file's steps take the decisions file from the integration branch, install the kit, run the release check, and keep its evidence with the build.

### Replace The Placeholders (B)

Open `cm-media.yml` in a text editor and replace its placeholders.

| Text in the file | Replace it with |
| --- | --- |
| `<release-tag-pattern>` | The form of the release tags that start a media build, with `*` for the parts that change, such as `Release-*` for each release, or `Release-*-FR-*` for final releases alone. `cm release list` lists the repository's tags |
| `<agent-pool>` | The name of the agent pool, as Agent pools under Project settings shows it |
| `<integration-branch>` | The integration branch's name, from the settings file's `code` section |
| `<wheel-folder>` | The path of cm-kit's wheel folder on the agent |
| The line that starts `# <media-steps>` | The build engineers' steps that build and write the media. Keep them after the release check step and before the publish step |
| `CM_TOKEN`, in the `env` block | Leave it, unless the settings file has a `token_variable` line. Then type that line's name in its place |

### Add The Bill Of Materials Steps (B)

Put the bill of materials steps after the media steps and before the step `Keep the release check's evidence with the build`. They take the place of a publish step for the media where the file has one.

The first step makes the folder the task writes in, since the task stops where the folder is absent. On a Windows agent it is this step.

```yaml
  - powershell: New-Item -ItemType Directory -Force "$(Agent.TempDirectory)/sbom"
    displayName: Make the folder for the software bill of materials
```

On a Linux agent it is this step.

```yaml
  - bash: mkdir -p "$(Agent.TempDirectory)/sbom"
    displayName: Make the folder for the software bill of materials
```

The task and the publish steps follow it. `<product-name>` is the product the release is a version of, and `<supplier>` the organization that supplies it. The task takes the version from the tag, since `$(Build.SourceBranchName)` is the tag's name in a build that a tag starts.

```yaml
  - task: sbom-tool@1
    displayName: Write the software bill of materials
    inputs:
      command: generate
      buildSourcePath: $(Build.SourcesDirectory)
      buildArtifactPath: $(Build.ArtifactStagingDirectory)
      manifestOutputPath: $(Agent.TempDirectory)/sbom
      enablePackageMetadataParsing: true
      packageName: <product-name>
      packageVersion: $(Build.SourceBranchName)
      packageSupplier: <supplier>

  - task: PublishBuildArtifacts@1
    displayName: Keep the media
    inputs:
      PathtoPublish: $(Build.ArtifactStagingDirectory)
      ArtifactName: media

  - task: PublishBuildArtifacts@1
    displayName: Keep the software bill of materials
    inputs:
      PathtoPublish: $(Agent.TempDirectory)/sbom
      ArtifactName: sbom
```

Save the file.

#### Task Inputs

The task writes the bill of materials as `_manifest/spdx_2.2/manifest.spdx.json` under `manifestOutputPath`. That folder is outside the media's folder, so the media artifact keeps the media's files alone.

`enablePackageMetadataParsing` reads each package's license and supplier from the package's own files where the build restored them, such as a `node_modules` folder. It needs no network. Where the build restores no package, the bill of materials lists each package with its version and no supplier or license.

Leave out the inputs that reach the internet, since Bravo's agents do not reach it.

| Input | What it reaches |
| --- | --- |
| `fetchLicenseInformation` | ClearlyDefined, a public service of license data, for the license of each package |
| `fetchSecurityAdvisories`, with `gitHubConnection` or `gitHubAccessToken` | The GitHub Advisory Database, for the known security advisories of each package |

### Bring The File In (B)

Commit `cm-media.yml` with the message `Add the media build pipeline (<id>)`, push the branch, and complete its pull request into the integration branch. Use `cm-media.yml` as `<pipeline-file>`. See Send The Branch To The Server and Open And Complete The Pull Request on [Pipelines](Pipelines.md).

### Make The Pipeline (B)

Make the pipeline from the integration branch once the pull request is completed, and give it the agent pool. `<pipeline-name>` is the name the team gives the media build, in quotation marks, such as `"<project> media build"`. Run the command first without `--write` to see the rows, then with it.

PowerShell:

```powershell
cd <workspace-folder>
cm pipeline create --repository <repository> --branch <integration-branch> --file cm-media.yml --name <pipeline-name>
cm pipeline create --repository <repository> --branch <integration-branch> --file cm-media.yml --name <pipeline-name> --write
```

Bash:

```bash
cd <workspace-folder>
cm pipeline create --repository <repository> --branch <integration-branch> --file cm-media.yml --name <pipeline-name>
cm pipeline create --repository <repository> --branch <integration-branch> --file cm-media.yml --name <pipeline-name> --write
```

Each row reads `added`, or `present` where the server had it already. With the pool given, a build the tag starts runs without waiting for a person to permit it. Where the pool row reads `absent` after the write, your account lacks the pool's Administrator role. Ask the person who has it to run the same command. Where you set the media build up again, such as for another agent pool, the pipeline and its trigger read `present` and the new pool reads `added`.

### Give The Pipeline The Token (B)

Give the pipeline the `cm-token` variable with the build's token. See Give The Pipeline The Build's Token on [Pipelines](Pipelines.md). Where the pipeline has the variable already, keep it, unless the build's token changed.

## First Release

For each release, the build engineers push the tag, and the server starts the media build. See [Tag A Release](../Tasks/Tag-A-Release.md). A build of a tag runs `cm-media.yml` as the tagged commit has it, so a change to the file reaches only a tag made after the change.

The first build of a release stops at the release check while the release's baseline is not confirmed. Settle the release's findings and confirm its baseline. See [Run The Baseline Audit](../Tasks/Run-The-Baseline-Audit.md). Then bring the decisions to the builds. See [Bring The Decisions To The Builds](../Tasks/Bring-The-Decisions-To-The-Builds.md).

Queue the media build again on the tag. On the server, open Pipelines, select the media build, then Run pipeline. Under Branch/tag, select the Tags tab and the release's tag, then Run. The build reads the decisions file from the integration branch and runs the release check again.

## Check

Open the media build the tag started. The step `Stop the build when the release may not ship` passes where the release may ship. Its log ends with `The release may ship` and the `Evidence:` line. The media steps run after it.

Where a finding is open or overdue, or the baseline is not confirmed, the step fails with the verdict in its log, and the media steps are skipped. See First Release.

The run that passes has the artifacts `media`, `sbom`, and `cm-evidence`. `cm-evidence` has the file `release-check-<tag>-<time>-<run>.json`. Select the run's published artifacts link, or Artifacts under the three dots at its top right, to see them. The Summary's count of artifacts can read 0 while the build is open.

The step `Write the software bill of materials` ends with no warning. A warning on it means the task wrote no file, and its log gives the reason.

## Untested

- The bill of materials task on a Linux agent. A media build on a Linux agent, then `cm release sbom <tag>`, would prove it.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `The build has no tag: pass --tag, or run the check in a build that a tag starts` | The build was started from a branch, or the check ran outside a build with no `--tag` | Queue the build on the tag, or give `--tag <tag>` |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load did not return the tag | Check the tag on the server, under Repos, then Tags |
| `fatal: path 'cm-decisions.json' does not exist`, in the build step `Take the decisions file from the integration branch` | The integration branch has no decisions file | Bring the decisions to the builds. See Bring The Decisions To The Builds on [Pipelines](Pipelines.md). |
| `The baseline is not confirmed; the release may not ship`, or `is withdrawn` | The baseline was not confirmed, or the decisions file was written before the confirmation | Confirm the baseline and bring the decisions to the builds again |
| `cm-decisions.json is not a decisions file for <integration-branch>` | The file is not one the kit wrote | Write it again with `cm governance decisions` |
| The step `Write the software bill of materials` ends with a warning, and its log has `ManifestDirPath directory not found` | The folder `manifestOutputPath` names is absent | Add the step that makes the folder before the task. See Add The Bill Of Materials Steps. |
| The task's log has `SBOM Tool install was not found, attempting to install now`, then a download that fails | The program is neither on the agent's path nor in its tools folder | Place the program. See Put The SBOM Tool In The Agent's Tools Folder on [Build Agent](Build-Agent.md). |
| `sbom-tool@1` is not a known task when the build starts | The SBOM Tool extension is not installed in the collection | Install it. See Install The SBOM Tool Extension. |
