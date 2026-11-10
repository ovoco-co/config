# Record The Software Bill Of Materials

Record the software bill of materials a release's media build kept, then compare it with the media, the earlier release, and the CMDB. A software bill of materials lists the packages a release is built from and the files it delivers, each file with its SHA-256 hash. The media build writes it in the SPDX form, a published format for a bill of materials. The configuration management lead records it for each release whose media build passed.

## Prerequisites

- The media build, with the bill of materials steps. See [Media Build](../Administration/Media-Build.md).
- A media build of the release's tag that passed, with the artifacts `media`, `sbom`, and `cm-evidence`. See First Release on [Media Build](../Administration/Media-Build.md).
- A terminal set up for the kits, with the tags loaded. See [Workspaces](../Administration/Workspaces.md).
- A personal access token with the scope Build (Read), in the variable the settings file's `token_variable` line names, `CM_TOKEN` by default. The kit reads the build's files with it. See [Tokens](../Administration/Tokens.md).

## Steps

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

Download the run's `media` artifact from the run's page, under Related, then the artifacts, and extract it. The download has a folder named `media` with the media's files in it, and that folder is `<media-folder>`. Record the media from it, then compare the bill of materials' files with the media. See [Record And Verify Media](Record-And-Verify-Media.md).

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

`<earlier-tag>` is the tag of the release before. Its bill of materials has to be recorded first, from its build or from a file. See Record The Bill Of Materials.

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

Load the release values sheet CMDB-kit's exchange wrote, then check the packages against it. See [Write The Software Version Description](Write-The-Software-Version-Description.md). The sheet has rows for the tag only where the CMDB's release record names the tag on its `releaseTags` line. Where the check says no release values are loaded for the tag, ask the CMDB's owner to add the tag to the release record and write the exchange again. The sheet's `component` rows name the components of the release's baseline, and its `supplied` rows the products supplied for the release's product version. [Release Files](../Reference/Release-Files.md) gives the sheet's layout.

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

`cm release status <tag>` has the row `Bill of materials`, `recorded`, with its source, its SHA-256, and the counts of its packages and advisories. When you write the release's Software Version Description, its section 3.1 lists the bill of materials, with its file's name, its format, and its SHA-256. See [Write The Software Version Description](Write-The-Software-Version-Description.md). [Deliverable Evidence](../Reference/Deliverable-Evidence.md) gives these as the evidence for the software bill of materials.

## Untested

- The security advisories of a bill of materials written with `fetchSecurityAdvisories` on an agent that reaches GitHub. The kit reads them from a file of the form the task writes. A build on such an agent, then `cm release sbom <tag>`, would prove it.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `The file is a CycloneDX file; the kit reads SPDX 2.2 or 2.3 in JSON`, or another form after `The file is` | The file is not the bill of materials the task writes | Give the `manifest.spdx.json` file the task wrote |
| `No build of <tag> in <project>` | The tag started no build in the settings file's project | Check that the media build's `trigger` has the tag's form, and that the tag is on the server |
| `No completed build of <tag> kept _manifest/spdx_2.2/manifest.spdx.json`, then the builds read | The release check stopped the build before the task, or the build has no step that publishes the task's folder | Settle the release and queue the media build again on the tag, or add the publish step. See First Release and Add The Bill Of Materials Steps on [Media Build](../Administration/Media-Build.md). |
| `Environment variable CM_TOKEN is not set`, or the variable the settings file names | The terminal has no token | Set the token. See Prerequisites. |
| `No bill of materials is recorded for <tag>; run cm release sbom <tag>` | The comparison reads a recorded bill of materials | Record it first |
| `No release values are loaded for <tag>; run cm release values` | The check reads the release values sheet | Load the sheet CMDB-kit's exchange wrote |
| `No media is recorded for <tag>; run cm release media` | The media comparison reads the media record | Record the media first |
| `Give a file to record, or one of --compare, --check, and --media` | The command was given a file and a comparison, or two comparisons | Run each on its own |
