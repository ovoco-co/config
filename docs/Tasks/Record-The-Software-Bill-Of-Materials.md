# Record The Software Bill Of Materials

Have the media build write a software bill of materials for each release, then record it with the release and compare it with the earlier release, the CMDB, and the media. A software bill of materials lists the packages a release is built from and the files it delivers, each file with its SHA-256 hash. The media build writes it with the SBOM Tool extension's task, `sbom-tool@1`, in the SPDX form, a published format for a bill of materials. The pipeline engineer adds the task to the media build once. The configuration management lead records the bill of materials of each release whose media build passed. [Add The Release Check To A Media Build](Add-The-Release-Check-To-A-Media-Build.md) sets the media build up, and [Record And Verify Media](Record-And-Verify-Media.md) records the media.

## Prerequisites

- The media build, with the release check, as [Add The Release Check To A Media Build](Add-The-Release-Check-To-A-Media-Build.md) gives. The build engineers' media steps write the media's files into the folder `$(Build.ArtifactStagingDirectory)`, which the agent makes for each build.
- The SBOM Tool extension, whose publisher is `rhyskoedijk`, installed in the collection. A collection administrator installs it under Collection settings, then Extensions. Where the server does not reach the Marketplace, the administrator gets the extension's `.vsix` file on a computer that does, then selects Browse local extensions, then Manage extensions, then Upload extension, on the server.
- A build agent at version 3.232.1 or later, since the task needs it. Agent pools, the pool, the agent, then Capabilities, shows the version on the line `Agent.Version`.
- The workspace folder with its settings file and store, and the terminal in that folder, with the tags loaded. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs.
- A personal access token with the scope Build (Read), in the variable the settings file's `token_variable` line names, `CM_TOKEN` by default. Recording from the build reads the build's files with it. [Make A Personal Access Token](Make-A-Personal-Access-Token.md) gives the steps.

## Steps

### Place The SBOM Tool On The Agent

The task runs Microsoft's `sbom-tool` program. It uses the one on the agent's path, or the one in the agent's tools folder, and downloads one from GitHub only where neither has it. Where the agent does not reach GitHub, place the program in the tools folder yourself. The tools folder is `_work\_tool` in the agent's folder, `<agent-folder>`, on Windows, and `_work/_tool` on Linux. Get the program from the releases of the sbom-tool project on GitHub, on a computer that reaches it: `sbom-tool-win-x64.exe` for a Windows agent, and `sbom-tool-linux-x64` for a Linux one. `<downloaded-tool>` is the path of the file you got. Copy it to the agent's computer, and name it `sbom-tool.exe` on Windows or `sbom-tool` on Linux.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <agent-folder>\_work\_tool
Copy-Item <downloaded-tool> <agent-folder>\_work\_tool\sbom-tool.exe
```

Bash:

```bash
mkdir -p <agent-folder>/_work/_tool
cp <downloaded-tool> <agent-folder>/_work/_tool/sbom-tool && chmod +x <agent-folder>/_work/_tool/sbom-tool
```

PowerShell prints the folder it made, and Bash prints no line. The task's log then has no line `SBOM Tool install was not found`.

### Make A Feature And A Branch

Make a Feature for this work and a branch named by its id, as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives. Come back here with the terminal in the clone's folder, on the branch `<id>`.

### Add The Task To The Media Build

Open `cm-media.yml`, at the top of the clone, in a text editor. Put these steps after the build engineers' media steps and before the step that publishes the release check's evidence, `Keep the release check's evidence with the build`. They take the place of the media build's publish step for the media where it has one. `<product-name>` is the name of the product the release is a version of, and `<supplier>` the name of the organization that supplies it. The task takes the version from the tag, since `$(Build.SourceBranchName)` is the tag's name in a build that a tag starts.

The first step makes the folder the task writes into, since the task stops where the folder is absent. On a Windows agent it is this step.

```yaml
  - powershell: New-Item -ItemType Directory -Force "$(Agent.TempDirectory)/sbom"
    displayName: Make the folder for the software bill of materials
```

On a Linux agent it is this step.

```yaml
  - bash: mkdir -p "$(Agent.TempDirectory)/sbom"
    displayName: Make the folder for the software bill of materials
```

The task and the publish steps follow it.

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

The task writes the bill of materials as `_manifest/spdx_2.2/manifest.spdx.json` under `manifestOutputPath`, outside the media's folder, so the media artifact keeps the media's files alone. `enablePackageMetadataParsing` reads each package's license and supplier from the package's own files where the build restored them, such as a `node_modules` folder, and needs no network. Where the build restores no package, the bill of materials lists each package with its version and no supplier or license.

Leave out the task's inputs that reach the internet where the agent does not reach it.

| Input | What it reaches |
| --- | --- |
| `fetchLicenseInformation` | ClearlyDefined, a public service of license data, for the license of each package |
| `fetchSecurityAdvisories`, with `gitHubConnection` or `gitHubAccessToken` | The GitHub Advisory Database, for the known security advisories of each package. The task then writes the bill of materials in SPDX 2.3, and gives each advisory beside its package |

Save the file.

### Bring The File In By A Pull Request

Bring `cm-media.yml` in by a pull request, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives in its step that saves the file and sends the branch to the server, and its step that opens the pull request, with `cm-media.yml` as `<pipeline-file>`. Write the commit message as `Write the software bill of materials in the media build (<id>)`, with the Feature's id.

### Let The Media Build Pass

Tag the release on a commit that has the task, as [Tag A Release](Tag-A-Release.md) gives. The tag starts the media build. A build of a tag runs `cm-media.yml` as the tagged commit has it, so a change to the file after the tag reaches only a later tag.

The build writes the bill of materials only when its release check passes. The first build of a release stops at the check while the release's baseline is not confirmed. Settle the release and confirm its baseline, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) gives, and bring the decisions to the builds, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives. Then queue the media build again on the tag, as [Add The Release Check To A Media Build](Add-The-Release-Check-To-A-Media-Build.md) gives in its Check.

The run that passes has the artifacts `media`, `sbom`, and `cm-evidence`. The step `Write the software bill of materials` ends with no warning. A warning on it means the task wrote no file, and its log gives the reason.

### Record The Bill Of Materials

Record the bill of materials the tag's media build kept. `<tag>` is the release's tag.

PowerShell:

```powershell
cm release sbom <tag> --dry-run
cm release sbom <tag>
```

Bash:

```bash
cm release sbom <tag> --dry-run
cm release sbom <tag>
```

The kit reads the newest completed build of the tag that kept the file, and prints `Bill of materials of`, the tag, and `recorded`, or `to record` with `Dry run: nothing written` on a dry run. Then it prints `Source:` with the build's number and id, the artifact, and the file's path. Then come `SHA-256:`, `Format:` with `SPDX 2.2` or `SPDX 2.3`, `Created:`, `Creators:`, and `Packages:` with the count and a table of the packages. `Files:` gives the count of files, and `Advisories:` the count of advisories, with a table of them where the file has any. The package the document describes, `yes` in the `Described` column, is the release itself.

Where you have the file and not the build, such as one a build engineer sent you, give its path as `<sbom-file>`. The kit records it the same way, with the path as its source.

PowerShell:

```powershell
cm release sbom <tag> <sbom-file>
```

Bash:

```bash
cm release sbom <tag> <sbom-file>
```

### Compare The Files With The Media

Download the run's `media` artifact from the run's page, under Related, then the artifacts, and extract it. The download has a folder named `media` with the media's files in it, and that folder is `<media-folder>`. Record the media from it, as [Record And Verify Media](Record-And-Verify-Media.md) gives, then compare the bill of materials' files with the media.

PowerShell:

```powershell
cm release media <tag> <media-folder>
cm release sbom <tag> --media
```

Bash:

```bash
cm release media <tag> <media-folder>
cm release sbom <tag> --media
```

The comparison prints `Bill of materials of`, the tag, and `against the media`, then `No difference` and `Result: matches the media`, and exits 0. A file on one side alone, or with another hash, is a row of the table, and the result reads `Result: differs from the media`, with exit 1.

### Compare With The Earlier Release

`<earlier-tag>` is the tag of the release before. Its bill of materials has to be recorded first, from its build or from a file, as Record The Bill Of Materials gives.

PowerShell:

```powershell
cm release sbom <tag> --compare <earlier-tag>
```

Bash:

```bash
cm release sbom <tag> --compare <earlier-tag>
```

The kit prints `Bill of materials of`, the tag, `against`, and the earlier tag, then a row for each package added, removed, or changed in version, or `No difference`. It leaves out the package the document describes, which is the release itself, and exits 0.

### Check The Packages Against The CMDB

Load the release values sheet CMDB-kit's exchange wrote, as [Write The Software Version Description](Write-The-Software-Version-Description.md) gives, then check the packages against it. The sheet has rows for the tag only where the CMDB's release record names the tag on its `releaseTags` line. Where the check says no release values are loaded for the tag, ask the CMDB's owner to add the tag to the release record and write the exchange again. The sheet's `component` rows name the components of the release's baseline, and its `supplied` rows the products supplied for the release's product version. [Release Files](../Reference/Release-Files.md) gives the sheet's layout.

PowerShell:

```powershell
cm release values <release-values-file>
cm release sbom <tag> --check
```

Bash:

```bash
cm release values <release-values-file>
cm release sbom <tag> --check
```

The check prints `Bill of materials of`, the tag, and `against the CMDB`, then a row for each difference, or `No difference`, and the result.

| Finding | Meaning |
| --- | --- |
| `not in the CMDB` | A package of the bill of materials that no component and no supplied product of the CMDB names |
| `not in the bill of materials` | A COTS or GOTS product the CMDB records for the product version that no package names |
| `version differs` | A supplied product whose version in the CMDB is not the package's |

The check exits 1 for a row, and the result reads `Result: differs from the CMDB`. Record the package in the CMDB, or take the product out of the release, then load the sheet and check again.

## Check

`cm release status <tag>` has the row `Bill of materials`, `recorded`, with its source, its SHA-256, and the counts of its packages and advisories. When you write the release's Software Version Description, as [Write The Software Version Description](Write-The-Software-Version-Description.md) gives, its section 3.1 lists the bill of materials, with its file's name, its format, and its SHA-256. [Deliverable Evidence](../Reference/Deliverable-Evidence.md) gives these as the evidence for the software bill of materials.

## Untested

These steps have yet to be run end to end.

- The security advisories of a bill of materials written with `fetchSecurityAdvisories` on an agent that reaches GitHub. The kit reads them from a file of the form the task writes. A build on such an agent, then `cm release sbom <tag>`, would prove it.
- The task on a Linux agent.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `The file is a CycloneDX file; the kit reads SPDX 2.2 or 2.3 in JSON`, or another form after `The file is` | The file is not the bill of materials the task writes | Give the `manifest.spdx.json` file the task wrote |
| `No build of <tag> in <project>` | The tag started no build in the settings file's project | Check that the media build's `trigger` has the tag's form, and that the tag is on the server |
| `No completed build of <tag> kept _manifest/spdx_2.2/manifest.spdx.json`, then the builds read | The release check stopped the build before the task, or the build has no step that publishes the task's folder | Settle the release and queue the media build again on the tag, as [Add The Release Check To A Media Build](Add-The-Release-Check-To-A-Media-Build.md) gives, or add the publish step this page gives |
| `Environment variable CM_TOKEN is not set`, or the variable the settings file names | The terminal has no token | Set the token, as Prerequisites gives |
| `No bill of materials is recorded for <tag>; run cm release sbom <tag>` | The comparison reads a recorded bill of materials | Record it first |
| `No release values are loaded for <tag>; run cm release values` | The check reads the release values sheet | Load the sheet CMDB-kit's exchange wrote |
| `No media is recorded for <tag>; run cm release media` | The media comparison reads the media record | Record the media first |
| `Give a file to record, or one of --compare, --check, and --media` | The command was given a file and a comparison, or two comparisons | Run each on its own |
| The step `Write the software bill of materials` ends with a warning, and its log has `ManifestDirPath directory not found` | The folder `manifestOutputPath` names is absent | Add the step that makes the folder before the task, as Add The Task To The Media Build gives |
| The task's log has `SBOM Tool install was not found, attempting to install now`, then a download that fails | The program is neither on the agent's path nor in its tools folder, and the agent does not reach GitHub | Place the program, as Place The SBOM Tool On The Agent gives |
