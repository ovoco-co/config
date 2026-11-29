# Release Delivery

This chapter delivers a release once its audit lets it go out. The configuration management lead records the release's media with a hash of each file, records its software bill of materials, writes its Software Version Description from the records, and builds the bundle of its source. The build engineer names the media folder. Release Kinds on [Concepts](Concepts.md) describes the kinds of release and the folders of the definitive media library.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).

## Media

Record the files of a release's media with a hash of each, put the release in the definitive media library, and check each copy against the record before it ships. The configuration management lead does this when the build engineer names the media folder. A hash is a SHA-256 checksum, a short value worked out from a file's contents. Release Kinds on [Concepts](Concepts.md) describes the module, and lays out the folders under Folders. Delivery Bundle covers the bundle of the source, which goes beside the media and not in it.

This section needs the following.

- The release's tag in the store. Release Audit on [Releases](Releases.md) shows the tag load. That load needs a token.
- The media's files, alone in one folder. The media is the files the release installs from. For a pipeline that writes the build's output, the media is that output, written from the tag. For any other build, the media is the repository's files as of the tag, or the installer the build engineer makes from them by hand. The build engineer puts the files in the folder and names the folder to you. `<media-folder>` is that folder.
- The place of the release's folder in the DML, named for its tag. Media In The DML makes the folder. Release Kinds on [Concepts](Concepts.md) says under Releases In The Tiers which library a release goes in. `<release-folder>` is that folder, such as `<dml-folder>\<product>\scm-master-library\<tag>` for a formal release, where `<dml-folder>` is the folder of the DML and `<product>` the product's short name, which the configuration management lead gives. `<tag>` is the release's tag.
- The release's reports, made for the tag. Release Audit on [Releases](Releases.md) makes the release contents, and [Trace Reports](Trace-Reports.md) the trace reports.

### File Names

List the files in `<media-folder>`, and compare each name with the team's naming standard, which the configuration management lead keeps in the configuration management plan. Rename a file whose name does not follow it. The record keeps the names, so a file renamed after the record reads `missing` and `not listed` when a copy is checked.

PowerShell:

```powershell
Get-ChildItem <media-folder>
```

Git Bash:

```bash
ls -l <media-folder>
```

The command lists the files with their sizes.

### Media In The DML

Make the release's folder and its `build` folder, and copy the media's files into `build`.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <release-folder>\build
Copy-Item -Recurse <media-folder>\* <release-folder>\build
```

Git Bash:

```bash
mkdir -p <release-folder>/build
cp -r <media-folder>/. <release-folder>/build/
```

PowerShell shows a `Directory:` listing for `build`. The `build` folder has the media's files alone.

### File List

List the files as a dry run.

PowerShell:

```powershell
cm release media <tag> <release-folder>\build --dry-run
```

Git Bash:

```bash
cm release media <tag> <release-folder>/build --dry-run
```

The kit shows `Media of`, the tag, and `to record`, then the line `Dry run: nothing written`, then a header row, `Item`, `Size`, and `Hash`, and one row for a file with its size and its hash.

### Record

Record the media, with the same command and `--dry-run` left off.

PowerShell:

```powershell
cm release media <tag> <release-folder>\build
```

Git Bash:

```bash
cm release media <tag> <release-folder>/build
```

The first line reads `Media of`, then the tag, then `recorded`, and one row for a file follows, with its size and its hash. For a tag with a record already, as after a build folder that changed, the first line ends with `in place of the record of` and that record's time, and this record replaces it. The dry run's first line says the same. The kit records the folder's files and not a zip of them, since the bill of materials lists the files inside the media and `cm release sbom <tag> --media` compares them with this record.

### Verification

Tell the system verification test team where `build` is. The team installs the media on the test suite and verifies it. Hold every copy until the team reports the verification.

### Reports

Copy the release's reports into the release's `reports` folder. The release's reports are the release contents and the trace reports you produced for the tag, in `output/reports`, with the tag in their file names. List them first, and copy the newest file of each report, since the folder keeps each run of a report. The time in a report's name, in UTC, tells the newest. Copy the reports the tag has, since some tags have the release contents alone. A partner release's reports have its own tag, with the country code, in their names, so leave those out of this release's copy.

PowerShell:

```powershell
Get-ChildItem output\reports\*<tag>*
New-Item -ItemType Directory -Force <release-folder>\reports
Copy-Item output\reports\<report-file> <release-folder>\reports
```

Git Bash:

```bash
ls -l output/reports/*<tag>*
mkdir -p <release-folder>/reports
cp output/reports/<report-file> <release-folder>/reports/
```

`<report-file>` is the name of one report's newest file. Run the copy once for each report, and once for each evidence file of the release's audit, in `output\evidence`, with the tag in its name, as `<evidence-file>`.

PowerShell:

```powershell
Copy-Item output\evidence\<evidence-file> <release-folder>\reports
```

Git Bash:

```bash
cp output/evidence/<evidence-file> <release-folder>/reports/
```

For a release delivered with its source, put its bundle in the release's folder too, beside `build`, with the archive of its large files where there is one. See Delivery Bundle.

### Documents

Copy each document revision the release delivers into the release's `docs` folder, from the document library. `<document-file>` is the path of a registered revision in a `current` folder of the document library. See Document Library under Release Kinds on [Concepts](Concepts.md).

PowerShell:

```powershell
New-Item -ItemType Directory -Force <release-folder>\docs
Copy-Item <document-file> <release-folder>\docs
```

Git Bash:

```bash
mkdir -p <release-folder>/docs
cp <document-file> <release-folder>/docs/
```

Run the copy once for each revision. `cm document verify` checks the copy in the document library, and the hash file covers the copies in `docs`.

### Zip

Do this once the release's bill of materials, its description, and its bundle are done, where the release has them. See Software Bill Of Materials, Software Version Description, and Delivery Bundle.

Make the zip of `build` that goes to the receivers, in the release's folder. `<zip-file>` is the zip's name, in the form the team's naming standard gives, ending in `.zip`. The command runs Python's own `zipfile` module, from the kit's environment.

PowerShell:

```powershell
python -m zipfile -c <release-folder>\<zip-file> <release-folder>\build
```

Git Bash:

```bash
python -m zipfile -c <release-folder>/<zip-file> <release-folder>/build
```

The command makes the zip, and the next prompt appears when it ends. The zip has the folder `build` with the media's files in it.

### Hash File

Write `SHA256SUMS.txt` in the release's folder, with the hash of each file that goes out with the zip. Those are the zip itself, the bundle and the archive of its large files where there are any, and the files in `reports` and `docs`. The commands go to the release's folder, take the files that are there, and come back to the workspace folder.

PowerShell:

```powershell
Push-Location <release-folder>
Get-ChildItem <zip-file>, *.bundle, *-lfs.tar, reports\*, docs\* -File -ErrorAction SilentlyContinue | Get-FileHash -Algorithm SHA256 | ForEach-Object { $_.Hash.ToLower() + "  " + (Resolve-Path -Relative $_.Path).Substring(2).Replace("\", "/") } | Set-Content SHA256SUMS.txt
Pop-Location
```

Git Bash:

```bash
(cd <release-folder> && sha256sum <zip-file> $(ls -d *.bundle *-lfs.tar reports/* docs/* 2>/dev/null) > SHA256SUMS.txt)
```

The commands write the file, and the next prompt appears when they end. `SHA256SUMS.txt` has one line for a file, with the file's hash, two spaces, and its name. A receiver checks the files against it. See Media Check.

### Library Items

Record the release's Library Items in the CMDB module, once the zip and `SHA256SUMS.txt` are written. The CMDB module's command reads both. See the CMDB module's pages, User Guide, Records, Release. The items read `Held` until the system verification test team reports the verification. Then write what the team found in the media item's known issues, and set the items to `Releasable`.

### Copies

Make the copies that ship. A copy is the zip with `SHA256SUMS.txt`, the bundle and its large files where there are any, and the `reports` and `docs` folders, which go out together on a CD or by an electronic transfer.

Label a CD with the release's tag and its classification marking. `MIL-HDBK-61B` paragraph 5.6.2.1.3 has the software's identifier marked on the media that contains it. Record the CD in the CMDB module as a Transfer Media record, with the media type `Optical Disc`. See the CMDB module's pages, User Guide, Records, Outgoing Copy.

Extract the zip from the copy into a folder of its own, and check the media against the record. `<copy-folder>` is the folder or the drive the copy is on, and `<extract-folder>` is a new folder for the check, which the extract command makes. Run the commands in the workspace folder.

PowerShell:

```powershell
python -m zipfile -e <copy-folder>\<zip-file> <extract-folder>
cm release verify <tag> <extract-folder>\build
```

Git Bash:

```bash
python -m zipfile -e <copy-folder>/<zip-file> <extract-folder>
cm release verify <tag> <extract-folder>/build
```

The extract command ends at the next prompt. The kit shows one row for a file, with its recorded hash under `Hash before`, its hash on the copy under `Hash after`, and a result. The last line reads `Result: intact`.

### Media Check

`cm release verify` exits 0 for `Result: intact` and 1 for `Result: differs`. A copy ships only when it reads intact.

| Result | Meaning |
| --- | --- |
| `intact` | The file on the copy has the recorded hash |
| `altered` | The file's contents differ from the record. Make the copy again |
| `missing` | The record lists the file, and the copy lacks it |
| `not listed` | The copy has a file the record does not list. Remove it, or record the media again if the media changed. A bundle copied into the media folder reads this way, so move it beside the media folder. See Delivery Bundle. |

Recording the media of a tag again replaces the tag's record.

The receiver checks the files against `SHA256SUMS.txt`, in the folder the copy's files are in, `<copy-folder>`. The Bash command shows each file's name, a colon, and `OK`, and the PowerShell command shows the name with `OK` or `FAILED`.

PowerShell:

```powershell
Push-Location <copy-folder>
Get-Content SHA256SUMS.txt | ForEach-Object { $hash, $name = $_ -split "  "; if ((Test-Path -LiteralPath $name) -and (Get-FileHash -Algorithm SHA256 -LiteralPath $name).Hash.ToLower() -eq $hash) { "$name OK" } else { "$name FAILED" } }
Pop-Location
```

Git Bash:

```bash
(cd <copy-folder> && sha256sum -c SHA256SUMS.txt)
```

### Files For A Transfer

Gather the release's files in one folder the requester can reach, named for the tag, when the release moves to the network it ships from. The folder has the copy that Copies gives. Tell the requester where the folder is. Transfer on [Transfers](Transfers.md) moves that folder.

## Software Bill Of Materials

Record the software bill of materials a release's media build kept, then compare it with the media, the release before it, and the CMDB. A software bill of materials lists the packages a release is built from and the files it delivers, each file with its SHA-256 hash. The media build writes it in the SPDX form, a published format for a bill of materials. The configuration management lead records it for each release whose media build passed.

This section needs the following.

- The media build, with the bill of materials steps. See [Pipelines](../../Configuration/Pipelines.md).
- A media build of the release's tag that passed, with the artifacts `media`, `sbom`, and `cm-evidence`. See First Release on [Pipelines](../../Configuration/Pipelines.md).
- A terminal set up for the kits, with the tags loaded. See [Workspaces](../../Installation/Workspaces.md).
- A personal access token with the scope Build (Read), kept in Credential Manager as `cm-kit/CM_TOKEN`, or as `cm-kit/` and the name the settings file's `token_variable` line gives. The kit reads the build's files with it. See [Tokens](../../Installation/Tokens.md).

### Record

Record the bill of materials the tag's media build kept. `<tag>` is the release's tag.

PowerShell:

```powershell
cm release sbom <tag> --dry-run
cm release sbom <tag>
```

Git Bash:

```bash
cm release sbom <tag> --dry-run
cm release sbom <tag>
```

The kit reads the newest completed build of the tag that kept the file, and shows `Bill of materials of`, the tag, and `recorded`, or `to record` with `Dry run: nothing written` on a dry run. Then it shows `Source:` with the build's number and id, the artifact, and the file's path. Then come `SHA-256:`, `Format:` with `SPDX 2.2` or `SPDX 2.3`, `Created:`, `Creators:`, and `Packages:` with the count and a table of the packages. `Files:` gives the count of files, and `Advisories:` the count of advisories, with a table of them where the file has any. The package the document describes, `yes` in the `Described` column, is the release itself.

```text
Bill of materials of Release-8.1.0-ER-B10 recorded
Source: build 20261102.10 (1323), artifact sbom, _manifest/spdx_2.2/manifest.spdx.json
SHA-256: f1fbc527e2f28b096f40f4de801d8a9cce3e798929a019c59109c63d82e1bc72
Format: SPDX 2.2
Created: 2026-11-02T13:15:56Z
Creators: Organization: The software team; Tool: Microsoft.SBOMTool-4.1.5
Packages: 1
Package  Version               Supplier           License  Package URL                 Described
Proto    Release-8.1.0-ER-B10  The software team           pkg:swid/The%20software...  yes
Files: 2
Advisories: 0
```

The example's `Package URL` cell is cut short to fit the page.

The tag's first media build stops at its step `Stop the build when the release may not ship` where the baseline's confirmation is not yet in the decisions file on the integration branch. Confirm the baseline, bring the decisions file to the integration branch, and have the build engineer queue the media build on the tag again. See Baseline Audit on [Releases](Releases.md) and Decisions File on [Governance](Governance.md). The kit reads the newest completed build that kept the file, so the stopped build does not count.

The packages come from the files that name them in the repository, such as `requirements.txt`. The task lists each package such a file names, and each package those packages need, at the versions it found in the package index the build agent reaches. So a file that names one package can give a bill of materials with several.

Give the file's path as `<sbom-file>` when you have the file and not the build, such as one a build engineer sent you. The file is `manifest.spdx.json`, under `_manifest\spdx_2.2` in the build's `sbom` artifact. The kit records it the same way, and the `Source:` line has the path as you typed it.

PowerShell:

```powershell
cm release sbom <tag> <sbom-file>
```

Git Bash:

```bash
cm release sbom <tag> <sbom-file>
```

### Comparison With The Media

Download the run's `media` artifact and extract it. On the run's page, under Related, select the link that reads `published` after a count. The Artifacts page lists `cm-evidence`, `media`, and `sbom`, each with its size. Select More actions at the end of the `media` row, then Download artifacts. The browser saves `media.zip`. Extract it. It has a folder named `media` with the media's files in it, and that folder is `<media-folder>`. Record the media from it, then compare the bill of materials' files with the media. See Media. Leave out the first command when the media is recorded already.

PowerShell:

```powershell
cm release media <tag> <media-folder>
cm release sbom <tag> --media
```

Git Bash:

```bash
cm release media <tag> <media-folder>
cm release sbom <tag> --media
```

The comparison shows `Bill of materials of`, the tag, and `against the media`, then `No difference` and `Result: matches the media`, and exits 0. Before the media is recorded, the kit shows `No media is recorded for`, the tag, and `run cm release media`, and exits 2.

The bill of materials and the media artifact come from one build, so a media record made from that build's `media` artifact reads `No difference`. A row shows where the recorded folder is not that build's output, such as a folder with the bundle copied into it, a copy that lacks a file, or a file from another build.

A file on one side alone, or with another hash, is a row of the table. Its `Finding` cell reads `hash differs`, `only in the bill of materials`, or `only in the media`, and the hashes of the two sides follow. The result then reads `Result: differs from the media`, with exit 1.

```text
Bill of materials of Release-8.1.0-ER-B8 against the media
File               Finding                        Bill of materials  Media
README.md          hash differs                   66b94763cc31cd8e   54aaced8be0b1319
RangeRingView.dll  only in the bill of materials  3bf9beacf318fc2b
notes.txt          only in the media                                 65110ea3b8b62b0c
Result: differs from the media
```

The example shows the start of each hash. The kit shows each hash whole.

### Comparison With The Release Before

`<base-tag>` is the tag of the release before. Its bill of materials has to be recorded first, from its build or from a file.

PowerShell:

```powershell
cm release sbom <tag> --compare <base-tag>
```

Git Bash:

```bash
cm release sbom <tag> --compare <base-tag>
```

The kit shows `Bill of materials of`, the tag, `against`, and `<base-tag>`, then a row for each package added, removed, or changed in version, or `No difference`. It leaves out the package the document describes, which is the release itself. The comparison ends with its last row, and exits 0 whatever rows it shows.

```text
Bill of materials of Release-8.1.0-ER-B8 against Release-8.1.0-ER-B7
Package          Change   Version  Earlier version
Newtonsoft.Json  changed  13.0.3   13.0.1
Serilog          added    3.1.1
SQL Server       removed           15.0
```

The kit shows `No bill of materials is recorded for` with `<base-tag>`, and exits 2, when the store lacks the bill of materials of that release.

### Packages Against The CMDB

Load the release values sheet the CMDB module's exchange wrote, then check the packages against it. See Software Version Description. The sheet has rows for the tag once the CMDB's release record names the tag on its `releaseTags` line. When the check says `No release values are loaded for` the tag, ask the CMDB's owner to add the tag to the release record and write the exchange again. The sheet's `component` rows name the components of the release's baseline, and its `supplied` rows the products supplied for the release's product version. [Release Files](../../Reference/Release-Files.md) gives the sheet's layout.

PowerShell:

```powershell
cm release values <release-values-file>
cm release sbom <tag> --check
```

Git Bash:

```bash
cm release values <release-values-file>
cm release sbom <tag> --check
```

The check shows `Bill of materials of`, the tag, and `against the CMDB`, then a row for each difference, or `No difference`, and the result. When the two sides agree, the result reads `Result: matches the CMDB`, and the check exits 0.

```text
Bill of materials of Release-8.1.0-ER-B8 against the CMDB
Name             Finding          Bill of materials  CMDB
Newtonsoft.Json  not in the CMDB  13.0.3
Serilog          not in the CMDB  3.1.1
Result: differs from the CMDB
```

| Finding | Meaning |
| --- | --- |
| `not in the CMDB` | A package of the bill of materials missing from the CMDB's components and supplied products |
| `not in the bill of materials` | A COTS or GOTS product the CMDB records for the product version, missing from the bill of materials' packages |
| `version differs` | A supplied product whose version in the CMDB is not the package's |

The check exits 1 for a row, and the result reads `Result: differs from the CMDB`. Record the package in the CMDB, or take the product out of the release, then load the sheet and check again.

`cm release status <tag>` has the row `Bill of materials`, `recorded`, with its source, its SHA-256, and the counts of its packages and advisories. When you write the release's Software Version Description, its section 3.1 lists the bill of materials, with its file's name, its format, and its SHA-256. See Software Version Description. [Deliverable Evidence](../../Reference/Deliverable-Evidence.md) gives these as the evidence for the software bill of materials.

## Software Version Description

Write a release's Software Version Description. The description is the document that tells the customer which version a release is and which files it installs. It also lists the changes the release installs and the problems it ships with. The configuration management lead does this after declaring the problems and recording the media, before the chief engineer reviews the description. The kit writes it as a Markdown file in the sections of DI-IPSC-81442A, the data item description the document is prepared to. It fills each section from the records. The values of the title page and the identification come from the CMDB, through the release values sheet. The files and their hashes come from the media record. The changes come from the release's list of changes, and the problems from its declaration with each one's Proposed Fix and Workaround. The text of each section the records do not hold comes from a file you write. When an input is absent, the kit names it and where it comes from, ends with `No document written`, and exits 1. [Reports](../../Reference/Reports.md) explains the lines under Software Version Description.

This section needs the following.

- The `svd` section of the settings file, with the folder of the section files, the system's name, the notices of the title page, and any section tailored out. [Settings File](../../Reference/Settings-File.md) gives it under SVD Section.
- The Proposed Fix and Workaround fields on the Bug and on each type a change can be. Once the settings file has the `svd` section, give it to the project administrator, who adds both fields with `cm project setup --write`. See [Server Project](../../Configuration/Server-Project.md). That command changes the project's process, so it needs the administrator's token and rights. The engineer responsible for each problem fills in both fields on the server: the Proposed Fix with the steps being taken to correct the problem, and the Workaround with how to recognize, avoid, or correct it until then.
- The release's problems declared, and its media recorded. See Known Problems on [Releases](Releases.md). See Media.
- The release's software bill of materials, where it has one, recorded. See Software Bill Of Materials. Section 3.1 then lists it with its SHA-256.
- The release values sheet, `release-values.csv`, which the CMDB module's exchange writes from the CMDB, with the release's tag on its release record. The CMDB's owner gives you the sheet. [Release Files](../../Reference/Release-Files.md) shows its layout under Release Values Sheet.

### Section Files

Make the folder the `svd` section's `sections_folder` line names, under the workspace folder. In it, write one Markdown file for each section the records do not hold, named by its number and title, such as `1.2 System Overview.md`. See Section Files on [Release Files](../../Reference/Release-Files.md). Write a section's text as the data item description asks for it. A file has the section's text alone, since the kit writes each section's heading. Markdown paragraphs, lists, and tables go into the document as written. A section the program's contract tailors out is covered by its number on the `tailored_out` line, in place of a file. The files stay from one release to the next, so change only the text that changed.

### Work Item Load

Load the work items, so the store has each problem's Proposed Fix and Workaround as the server has them. See Work Item Load on [Records](Records.md).

### Release Values Sheet

Check the release values sheet as a dry run. `<release-values-file>` is the path of the sheet. The store is left as it was.

PowerShell:

```powershell
cm release values <release-values-file> --dry-run
```

Git Bash:

```bash
cm release values <release-values-file> --dry-run
```

The kit shows `Release values to load from` and the path, `Dry run: nothing written`, the count of rows read, a line for each tag with its count of rows, and `Skipped: none`. A skipped row is named with its line and the reason. Ask the CMDB's owner for a sheet the exchange wrote again, since the kit refuses a sheet with a skipped row.

Load the sheet.

PowerShell:

```powershell
cm release values <release-values-file>
```

Git Bash:

```bash
cm release values <release-values-file>
```

The first line reads `Release values loaded from` and the path. The rest is the dry run's. The rows of each tag in the sheet replace the rows the store had for that tag.

### Description

Write the description. `<tag>` is the release's tag.

PowerShell:

```powershell
cm release svd <tag>
```

Git Bash:

```bash
cm release svd <tag>
```

The kit shows `Software Version Description of` and the tag, then a line for each value with the record it came from, such as `DocNumber: EXT0000599, from Information.documentNumber`. The last line reads `Wrote` and the full path of the document, which is under `output/reports` in the workspace folder.

```text
Software Version Description of Release-8.1.0-ER-B10
CDRL: A00B, from CDRL.cdrlNumber
Contract: N00000-27G0001, from CDRL.contract
DeliveryOrder: 27F0001, from CDRL.deliveryOrder
DiskDate: 2026-11-02, from Release.diskDate
DocDate: 2026-11-02, from Information.publishDate
DocNumber: PROTO-SVD-0007, from Information.documentNumber
SRS Rev: A, from Information.revision
SVD Rev: A, from Information.revision
Version: 8.1.0, from Version.versionNumber
Wrote <workspace-folder>/output/reports/svd-Release-8.1.0-ER-B10-20261113-002200.md
```

When an input of the document is absent, a line names each one, the last line reads `No document written`, and the command exits 1. The lines below are from a run before the last section file was written, with a declared problem whose Proposed Fix and Workaround were blank on the server.

```text
absent: section 4 Notes, from the file 4 Notes.md
absent: the Proposed Fix of problem 252
absent: the Workaround of problem 252
No document written
```

The Troubleshooting table says how to supply each one. Supply them all, then run the command again. Each run that writes the document adds a file, and the folder keeps the files of each run. Review the file with the newest time in its name.

### Review

Read the document through. Give it to the chief engineer, the way your team passes documents for review, with its evidence. The evidence is the output of `cm release problems <tag>`, `cm release contents <tag>`, `cm release audit <tag>`, and `cm governance findings <tag>`, with the contents file and the audit's evidence file each names. See the Software Version Description row on [Deliverable Evidence](../../Reference/Deliverable-Evidence.md). The review's record is the chief engineer's answer, so keep it in your own note. See Chief Engineer on [Roles](../../Introduction/Roles.md). Once the description is approved and in the library, the records owner registers its revision. See Document Revision on [Documents](Documents.md).

The folder `output/reports` has a file named `svd-`, then the tag and the time, ending in `.md`. The command exits 0 when it writes the document, 1 when an input is absent, and 2 when it cannot run, with the message in the Troubleshooting table.

## Delivery Bundle

Build one file with the source and its history as of a release tag, to deliver with the release. The configuration management lead does this after the release's media is recorded, for a release delivered with its source. See Media. The file is a Git bundle, which Git can clone from like a repository. It goes beside the media folder, and `cm document bundles` lists it, and says whether the file still has the checksum the kit recorded. Document Control on [Documents](Documents.md) describes the module.

This section needs the following.

- Git on the computer.
- A clone of the repository on the computer. Make one with `git clone <collection>/<project>/_git/<repository> <clone-folder>`. The first two values are the `collection` and `project` lines of your settings file. The third is the repository's name, which is the `repository` line or the name of its table under `code.repositories`. `<clone-folder>` is a folder that does not exist yet. The branch the clone is on does not matter, since the bundle is made from the tag.
- A personal access token with the scope Code (Read), for the fetch and the clone, on a computer whose Git signs in with a token, such as a Linux computer. Git that signs in with your Windows account needs the account alone. The token is in the variable the settings file's `token_variable` line names, `CM_TOKEN` unless it names another. [Server Connection](../../Troubleshooting/Server-Connection.md) says under Token For Git how Git sends it.

### Tags

Fetch the tags into the clone, so it has the release's tag. `<clone-folder>` is the folder of the clone, and `<token-variable>` is the variable your token is in. The first line turns the token into the header Git sends. Leave out the first line and the `-c` option when Git signs in with your Windows account.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
git -c http.extraHeader="Authorization: Basic $pair" -C <clone-folder> fetch --tags origin
```

Git Bash:

```bash
pair=$(printf ':%s' "$<token-variable>" | base64 -w0)
git -c http.extraHeader="Authorization: Basic $pair" -C <clone-folder> fetch --tags origin
```

Git shows the tags it brought, or ends at the next prompt when the clone had them, and signs in with the header or your Windows account.

### Dry Run

See where the bundle would go. `<tag>` is the release's tag.

PowerShell:

```powershell
cm document bundle <tag> --repository <clone-folder> --dry-run
```

Git Bash:

```bash
cm document bundle <tag> --repository <clone-folder> --dry-run
```

The kit shows `Bundle of`, the tag, and `to build`, then `Dry run: nothing written`, then the path of the file under `output/bundles` in the workspace folder. For a tag with files kept with Git Large File Storage, it shows the `Outside the bundle:` lines as well.

### Bundle

Build the bundle.

PowerShell:

```powershell
cm document bundle <tag> --repository <clone-folder>
```

Git Bash:

```bash
cm document bundle <tag> --repository <clone-folder>
```

The kit has Git write the bundle and verify it. It shows `Bundle of`, the tag, and `built`, then the file's path and its SHA-256 checksum. For a tag with files kept with Git Large File Storage, the kit shows `Outside the bundle:` and their paths. The Large Files section gives the steps for them.

### Delivery

Copy the bundle file to the folder or the disc you hand over. Put it beside the media folder, not inside it. The media record lists the media's files alone, so a copy of the media with the bundle in it reads `not listed` in the check of Media. Give the bundle's checksum, which the build showed, to the person who receives it. That person works out the checksum of the file they received and compares the two. In PowerShell `Get-FileHash <bundle-file>` shows it, and in Bash `sha256sum <bundle-file>` does. Capital and small letters do not matter in the comparison.

### Large Files

A repository can keep some files, such as images, with Git Large File Storage. A bundle has a short pointer for such a file and leaves the file itself out. The bundle command names those files under the line `Outside the bundle:`. Deliver them beside the bundle with these steps. Both computers need Git Large File Storage installed.

#### Pack The Large Files

On your computer, fetch the tag's large files into the clone and pack them into one archive. `<tag>` is the release's tag. `<objects-file>` is the path of the archive, which ends in `.tar`. Put it beside the bundle in the folder you hand over, under a name such as the tag followed by `-lfs.tar`.

PowerShell:

```powershell
git -C <clone-folder> lfs fetch origin <tag>
tar -cf <objects-file> -C <clone-folder>\.git\lfs objects
```

Git Bash:

```bash
git -C <clone-folder> lfs fetch origin <tag>
tar -cf <objects-file> -C <clone-folder>/.git/lfs objects
```

The fetch shows `Fetching reference`, then the tag, and ends. The `tar` command ends at the next prompt.

Stop the fetch with Ctrl+C when it repeats a warning about sign-in and keeps running. Git Large File Storage is missing a sign-in for the server, as happens with a server reached over `http`. Run the fetch again with your token in a header, as the first fetch of this section does. `<token-variable>` is the variable your token is in.

PowerShell:

```powershell
$basic = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":" + $env:<token-variable>))
git -c http.extraHeader="Authorization: Basic $basic" -C <clone-folder> lfs fetch origin <tag>
```

Git Bash:

```bash
basic=$(printf ':%s' "$<token-variable>" | base64 -w0)
git -c http.extraHeader="Authorization: Basic $basic" -C <clone-folder> lfs fetch origin <tag>
```

#### Archive Delivery

Copy the archive to the folder or the disc you hand over, beside the bundle and outside the media folder. The archive stays outside the kit's records, so work out its checksum as Delivery does for the bundle, and give both checksums to the person who receives them. When the files cross between networks, the transfer's manifest lists the archive with its hash. See Transfer on [Transfers](Transfers.md).

#### Large Files In A Clone

On the receiving computer, clone from the bundle with the large files left as pointers, unpack the archive into that clone, and have Git put the files in place.

PowerShell:

```powershell
$env:GIT_LFS_SKIP_SMUDGE = "1"
git clone --branch <tag> <bundle-file> <target-folder>
New-Item -ItemType Directory -Force <target-folder>\.git\lfs
tar -xf <objects-file> -C <target-folder>\.git\lfs
git -C <target-folder> lfs checkout
```

Git Bash:

```bash
export GIT_LFS_SKIP_SMUDGE=1
git clone --branch <tag> <bundle-file> <target-folder>
mkdir -p <target-folder>/.git/lfs
tar -xf <objects-file> -C <target-folder>/.git/lfs
git -C <target-folder> lfs checkout
```

Git shows `Checking out LFS objects`, and each large file in `<target-folder>` has its full contents. `git -C <target-folder> status` then shows `nothing to commit, working tree clean`.

A clone made with these steps left out stops with `smudge filter lfs failed` on a computer that has Git Large File Storage, and leaves pointer files on one that lacks it.

The archive has each large file the clone fetched, which includes the files as of the tag. A version of a file that the clone has not fetched is outside it.

These steps ran with a repository on a server, and the bundle and the archive copied to a folder cut off from that server, in both shells.

### Result

List the bundles.

PowerShell:

```powershell
cm document bundles
```

Git Bash:

```bash
cm document bundles
```

The kit shows one row for a bundle, with the tag, the commit the tag marks, and `intact` in the `Result` column. The command exits 1 when a bundle file reads `altered` or `missing`.

To try the bundle, clone from it into `<target-folder>`. `<bundle-file>` is the path of the bundle, and `<target-folder>` is a folder that does not exist yet. The `--branch` option names the tag, since the bundle has the tag alone.

PowerShell:

```powershell
git clone --branch <tag> <bundle-file> <target-folder>
```

Git Bash:

```bash
git clone --branch <tag> <bundle-file> <target-folder>
```

Git shows `Cloning into`, then a note that the folder is at the tag, in `detached HEAD` state. `<target-folder>` has the source as of the tag.

Building the bundle of a tag again replaces the file and the record. The kit names the file by the tag, with a dash in place of a slash. Where that gives the filename of another tag's bundle, the kit refuses and names the other tag.

## Examples

On the development computer, three releases of the repository `Proto` went through the media build on one day, each after a change to the packages it pins. The lead recorded them afterward in the workspace of `Proto`, `C:\cm\projects\proto-workspace`, in PowerShell with the installed kit, after the loads of the work items, the code, and the tags.

| Tag | `requirements.txt` | Media build |
| --- | --- | --- |
| `Release-8.1.0-ER-B11` | `requests==2.31.0` | 1992 |
| `Release-8.1.0-ER-B12` | `requests==2.32.3` and `packaging==24.1` | 2002 |
| `Release-8.1.0-ER-B13` | `requests==2.32.3` | 2012 |

The build started by each tag's push stopped at the release check, since the baseline was not yet confirmed. The lead confirmed the baseline, brought the decisions file to `DevMaster` by a pull request, and the build engineer queued the media build on the tag again. That build passed and kept its artifacts.

![The Artifacts page of build 2002, with its three artifacts and their sizes](../../../src/setup/examples/screenshots/media-build-artifacts.png)

The bill of materials of B11 listed `requests` and the four packages it needs, at the versions the package index gave.

```text
PS C:\cm\projects\proto-workspace> cm release sbom Release-8.1.0-ER-B11
Bill of materials of Release-8.1.0-ER-B11 recorded
Source: build 20261113.2 (1992), artifact sbom, _manifest/spdx_2.2/manifest.spdx.json
Format: SPDX 2.2
Packages: 6
Package             Version               Supplier           License  Package URL                        Described
idna                3.20                                              pkg:pypi/idna@3.20
requests            2.31.0                                            pkg:pypi/requests@2.31.0
certifi             2026.10.23                                        pkg:pypi/certifi@2026.10.23
urllib3             2.8.0                                             pkg:pypi/urllib3@2.8.0
charset-normalizer  3.5.2                                             pkg:pypi/charset-normalizer@3.5.2
Proto               Release-8.1.0-ER-B11  The software team           pkg:swid/The%20software%20team/...  yes
Files: 2
Advisories: 0
```

Each comparison with the release before read the change of the pins.

```text
Bill of materials of Release-8.1.0-ER-B12 against Release-8.1.0-ER-B11
Package    Change   Version  Earlier version
packaging  added    24.1
requests   changed  2.32.3   2.31.0
Bill of materials of Release-8.1.0-ER-B13 against Release-8.1.0-ER-B12
Package    Change   Version  Earlier version
packaging  removed           24.1
```

The media of B13 was put in the DML from build 2012's `media` artifact. The artifact's `media` folder had `RangeRingView.dll` and `README.md`, which went into the release's `build` folder. The media record listed both, and the comparison read `No difference`.

```text
PS C:\cm\projects\proto-workspace> cm release media Release-8.1.0-ER-B13 C:\cm\dml\proto\scm-baseline-library\releases\Release-8.1.0-ER-B13\build
Media of Release-8.1.0-ER-B13 recorded
Item               Size  Hash
RangeRingView.dll  4096  24706bdf1be94629821e70bd3d92d7c8a3a73a979f957c4755b3d3260853ceaa
README.md          3820  66b94763cc31cd8e07991454db1cae8a244cfcf105d90ac2a8a18c4604d9aa13
PS C:\cm\projects\proto-workspace> cm release sbom Release-8.1.0-ER-B13 --media
Bill of materials of Release-8.1.0-ER-B13 against the media
No difference
Result: matches the media
```

The release values sheet of `Proto` named the releases up to B10, since the CMDB's release records stopped at B10. So `cm release sbom Release-8.1.0-ER-B12 --check` exited 2 with `No release values are loaded for Release-8.1.0-ER-B12; run cm release values`. The description of B12 named each absent input and ended with `No document written`.

```text
PS C:\cm\projects\proto-workspace> cm release svd Release-8.1.0-ER-B12
Software Version Description of Release-8.1.0-ER-B12
absent: DocNumber, from Information.documentNumber
absent: Version, from Version.versionNumber
absent: the media; record it with cm release media
Release-8.1.0-ER-B12 has not declared its problems; run cm release problems
No document written
```

The lines between are shortened here. The sheet's dry run read `Skipped: none`, with a line for each tag and its count of rows. For B10, whose release record the CMDB has, the check against the CMDB read `No difference` and `Result: matches the CMDB`, and the description was written.

```text
PS C:\cm\projects\proto-workspace> cm release svd Release-8.1.0-ER-B10
Software Version Description of Release-8.1.0-ER-B10
DocNumber: PROTO-SVD-0007, from Information.documentNumber
Version: 8.1.0, from Version.versionNumber
Wrote C:\cm\projects\proto-workspace\output\reports\svd-Release-8.1.0-ER-B10-20261114-161114.md
```

The lines between are shortened here too.

The CMDB's owner then added a release record for B12 in the CMDB module's workspace `C:\cm\projects\cmdb-workspace`. It names the tag on its `releaseTags` line, and its product version names two supplied products, `requests` 2.31.0 and `SQL Server 2022` 16.0, each `COTS`. The exchange wrote the tag's rows, and the lead loaded the sheet. The bill of materials of B12 has `requests` 2.32.3 and four packages the CMDB does not name, so the check read each kind of finding.

```text
PS C:\cm\projects\proto-workspace> cm release values <release-values-file>
Release values loaded from <release-values-file>
Read: 18
Release-6.0.0-FR-B1: 15
Release-8.1.0-ER-B12: 3
Skipped: none
PS C:\cm\projects\proto-workspace> cm release sbom Release-8.1.0-ER-B12 --check
Bill of materials of Release-8.1.0-ER-B12 against the CMDB
Name                Finding                       Bill of materials  CMDB
certifi             not in the CMDB               2026.10.23
charset-normalizer  not in the CMDB               3.5.2
idna                not in the CMDB               3.20
packaging           not in the CMDB               24.1
requests            version differs               2.32.3             2.31.0, COTS
SQL Server 2022     not in the bill of materials                     16.0, COTS
urllib3             not in the CMDB               2.8.0
Result: differs from the CMDB
```

The check exited 1. The CMDB's owner then took the release record and the two supplied products out of the CMDB again, and wrote the exchange again.

The chief engineer reviewed B10's description with its evidence. `cm release contents` and `cm release audit` listed the same three changes as section 3.3, each `authorized`. `cm release problems` listed problem 713, as section 3.7 does. `cm governance findings` read `(no rows)` and `The release may ship`. The chief engineer approved the description. Its file was the same as the revision A of `PROTO-SVD-0007` in the library, so revision A stayed the registered one. The records owner loaded a sheet with that revision's row, and the load and `cm document verify` confirmed it.

```text
Load revisions, 2026-11-14T21:35:19Z to 2026-11-14T21:35:19Z
Read: 1
New: 0
Already registered: 1
Changed: none
Moved: none
Skipped: none
Document        Revision  File                                                             Result
PROTO-SVD-0007  A         C:\cm\dml\proto\docs\configuration\current\PROTO-SVD-0007-A.md   intact
```

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `No folder: <media-folder>`, or `No file in <media-folder>` | The folder path is wrong, or the files are still to be copied into it | Correct the path, or copy the files |
| `No media is recorded for <tag>` | The verify command ran before the media was recorded | Record the media |
| `No folder:`, then the path of `build` in `<extract-folder>` | The extract went to another folder, or the zip lacks a `build` folder | Extract the zip into `<extract-folder>`, or make the zip of `build` again |
| `FileNotFoundError` from `python -m zipfile -e` | The path of the copy or of the zip is wrong | Correct the path |
| `No settings file:`, then a path in the release's folder | The terminal is in the release's folder | Go back to the workspace folder |
| `FAILED` from the hash check, or `computed checksum did NOT match` | A file of the copy differs from the one the hash file names | Make the copy again |
| `The file is a CycloneDX file; the kit reads SPDX 2.2 or 2.3 in JSON`, or another form after `The file is` | The file is not the bill of materials the task writes | Give the `manifest.spdx.json` file the task wrote |
| `No build of <tag> in <project>` | The settings file's project lacks a build of the tag | Check that the media build's `trigger` has the tag's form, and that the tag is on the server |
| `No completed build of <tag> kept _manifest/spdx_2.2/manifest.spdx.json`, then the builds read | The release check stopped the build before the task, or the build lacks the step that publishes the task's folder | Settle the release and queue the media build again on the tag, or add the publish step. See First Release and Media Build on [Pipelines](../../Configuration/Pipelines.md). |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN`, or the variable the settings file names | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token on [Tokens](../../Installation/Tokens.md). |
| `No bill of materials is recorded for <tag>; run cm release sbom <tag>` | The comparison reads a recorded bill of materials | Record it first |
| `No release values are loaded for <tag>; run cm release values` | The check reads the release values sheet | Load the sheet the CMDB module's exchange wrote |
| `No media is recorded for <tag>; run cm release media` | The media comparison reads the media record | Record the media first |
| `Give a file to record, or one of --compare, --check, and --media` | The command was given a file and a comparison, or two comparisons | Run each on its own |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Load the tags. See Release Audit on [Releases](Releases.md). |
| `absent: DocNumber, from Information.documentNumber`, or another value with its record | The sheet lacks the value for the tag, because the CMDB's record lacks it or the sheet was written before the tag was on the release record | Ask the CMDB's owner to fill in the attribute the line names and write the exchange again. Load the sheet the exchange writes, then write the description again |
| `absent: svd.system in the settings file`, or another line of the `svd` section | The settings file's `svd` section lacks the line | Add the line. See SVD Section on [Settings File](../../Reference/Settings-File.md). |
| `absent: svd.sections_folder in the settings file` | The settings file lacks the `svd` section, or the section lacks the `sections_folder` line | Add the section with the line |
| `absent: section 3.6 Installation Instructions, from the file 3.6 Installation Instructions.md`, or another section | The sections folder lacks a file of that name, or the file is blank | Write the file in the sections folder, or put the section's number on the `tailored_out` line where the contract tailors it out |
| `absent: the media; record it with cm release media` | The release's media is not recorded | Record it. See Media. |
| `<tag> has not declared its problems; run cm release problems` | The release has not declared the problems it ships with | Declare them. See Known Problems on [Releases](Releases.md). |
| `absent: the Proposed Fix of problem 1029`, or the Workaround, or another problem | The problem's work item has the field blank, or the store was loaded before the value was filled in | Have the responsible engineer fill in the field on the server, load the work items again, then write the description again |
| `Part table is not field, component, document, or supplied` in the `Skipped` line of the values load | The sheet's `Part` column was edited by hand | Load a sheet the exchange wrote, unedited |
| `No record store: <path>; run cm record create` | The workspace folder lacks `record.db` | Run `cm record create`, then the loads |
| `<clone-folder> is not a Git repository` | The path is wrong, or the folder is not a clone | Give the folder of a clone |
| `Tag <tag> is not in the repository at <clone-folder>` | The clone has not fetched the tag, or the tag is misspelled | Fetch the tags into the clone. See Delivery Bundle. |
| `git is not on the path` | Git is missing from the computer, or from this terminal's path | Install Git, or open a terminal that finds it |
| `smudge filter lfs failed`, from the clone | The repository keeps files with Git Large File Storage, and the bundle has only their pointers | Follow the Large Files section |
| `Tag <tag> marks`, then two commits, one `in the record` and one `in the clone` | The tag was moved on the server after the clone fetched it or after the tag load read it | Run the fetch under Delivery Bundle again, then the tag load, and build again |
