# Record And Verify Media

Record the files of a release's media with a hash of each, put the release in the definitive media library, and check each copy against the record before it ships. The configuration management lead does this when the build engineer names the media folder. A hash is a SHA-256 checksum, a short value worked out from a file's contents. [Release](../Overviews/Release.md) describes the module, [Definitive Media Library](../Overviews/Definitive-Media-Library.md) lays out the folders, and [Build The Delivery Bundle](Build-The-Delivery-Bundle.md) covers the bundle of the source, which goes beside the media and not in it.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. These commands need no token.
- The release's tag in the store. [Load And Audit A Release](Load-And-Audit-A-Release.md) shows the tag load. That load needs a token.
- The media's files, alone in one folder. The media is the files the release installs from. Where the pipeline writes the build's output, the media is that output, written from the tag. Where the build writes no media, the media is the repository's files as of the tag, or the installer the build engineer makes from them by hand. The build engineer puts the files in the folder and names the folder to you. `<media-folder>` is that folder.
- The place of the release's folder in the DML, named for its tag. Put The Media In The DML makes the folder. [Definitive Media Library](../Overviews/Definitive-Media-Library.md) says under Releases In The Tiers which library a release goes in. `<release-folder>` is that folder, such as `<dml-folder>\<product>\scm-master-library\<tag>` for a formal release, where `<dml-folder>` is the folder of the DML and `<product>` the product's short name, which the configuration management lead gives. `<tag>` is the release's tag.
- The release's reports, made for the tag. [Load And Audit A Release](Load-And-Audit-A-Release.md) makes the release contents, and [Produce The Trace Reports Of A Release](Produce-The-Trace-Reports-Of-A-Release.md) the trace reports.

## Steps

### Check The File Names

List the files in `<media-folder>`, and compare each name with the team's naming standard, which the configuration management lead keeps in the configuration management plan. Rename a file whose name does not follow it. The record keeps the names, so a file renamed after the record reads `missing` and `not listed` when a copy is checked.

PowerShell:

```powershell
Get-ChildItem <media-folder>
```

Bash:

```bash
ls -l <media-folder>
```

The command lists the files with their sizes.

### Put The Media In The DML

Make the release's folder and its `build` folder, and copy the media's files into `build`.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <release-folder>\build
Copy-Item -Recurse <media-folder>\* <release-folder>\build
```

Bash:

```bash
mkdir -p <release-folder>/build
cp -r <media-folder>/. <release-folder>/build/
```

PowerShell prints a `Directory:` listing for the new folder. The `build` folder has the media's files alone.

### List The Media's Files

List the files as a dry run.

PowerShell:

```powershell
cm release media <tag> <release-folder>\build --dry-run
```

Bash:

```bash
cm release media <tag> <release-folder>/build --dry-run
```

The kit prints `Media of`, the tag, and `to record`, then the line `Dry run: nothing written`, then a header row, `Item`, `Size`, and `Hash`, and one row for a file with its size and its hash.

### Record The Media

Record the media, with the same command and no `--dry-run`.

PowerShell:

```powershell
cm release media <tag> <release-folder>\build
```

Bash:

```bash
cm release media <tag> <release-folder>/build
```

The first line reads `Media of`, then the tag, then `recorded`, and one row for a file follows, with its size and its hash. Where the tag has a record already, as after a build folder that changed, the first line ends with `in place of the record of` and that record's time, and the new record takes the place of the earlier one. The dry run's first line says the same. The kit records the folder's files and not a zip of them, since the bill of materials lists the files inside the media and `cm release sbom <tag> --media` compares them with this record.

### Have The Media Verified

Tell the system verification test team where `build` is. The team installs the media on the test suite and verifies it. Make no copy until the team reports the verification. The configuration management lead records the release's Library Items in CMDB-kit, as CMDB-kit's page Record The Library gives under Record A Release. They read `Held` until the verification is reported, and the lead then writes what it found in the media item's known issues and sets the items to `Releasable`.

### Copy The Release's Reports

Copy the release's reports into the release's `reports` folder. The release's reports are the release contents and the trace reports you produced for the tag, in `output/reports`, with the tag in their file names. List them first, and copy the newest file of each report, since an earlier run of the same report stays in the folder too. The time in a report's name, in UTC, tells the newest. Copy the reports the tag has, since a tag can have no trace report. A partner release's reports have its own tag, with the country code, in their names, so leave those out of an earlier release's copy.

PowerShell:

```powershell
Get-ChildItem output\reports\*<tag>*
New-Item -ItemType Directory -Force <release-folder>\reports
Copy-Item output\reports\<report-file> <release-folder>\reports
```

Bash:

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

Bash:

```bash
cp output/evidence/<evidence-file> <release-folder>/reports/
```

Where the release is delivered with its source, put its bundle in the release's folder too, beside `build`, as [Build The Delivery Bundle](Build-The-Delivery-Bundle.md) gives, with the archive of its large files where there is one.

### Copy The Release's Documents

Copy each document revision the release delivers into the release's `docs` folder, from the document library. `<document-file>` is the path of a registered revision in a `current` folder of the document library, as [Definitive Media Library](../Overviews/Definitive-Media-Library.md) gives under Document Library.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <release-folder>\docs
Copy-Item <document-file> <release-folder>\docs
```

Bash:

```bash
mkdir -p <release-folder>/docs
cp <document-file> <release-folder>/docs/
```

Run the copy once for each revision. `cm document verify` checks the copy in the document library, and the hash file covers the copies in `docs`.

### Make The Zip

Make the zip of `build` that goes to the receivers, in the release's folder. `<zip-file>` is the zip's name, in the form the team's naming standard gives, ending in `.zip`. The command runs Python's own `zipfile` module, from the kit's environment.

PowerShell:

```powershell
python -m zipfile -c <release-folder>\<zip-file> <release-folder>\build
```

Bash:

```bash
python -m zipfile -c <release-folder>/<zip-file> <release-folder>/build
```

The command makes the zip and prints no line. The zip has the folder `build` with the media's files in it.

### Write The Hash File

Write `SHA256SUMS.txt` in the release's folder, with the hash of each file that goes out with the zip. Those are the zip itself, the bundle and the archive of its large files where there are any, and the files in `reports` and `docs`. The commands go to the release's folder, take the files that are there, and come back to the workspace folder.

PowerShell:

```powershell
Push-Location <release-folder>
Get-ChildItem <zip-file>, *.bundle, *-lfs.tar, reports\*, docs\* -File -ErrorAction SilentlyContinue | Get-FileHash -Algorithm SHA256 | ForEach-Object { $_.Hash.ToLower() + "  " + (Resolve-Path -Relative $_.Path).Substring(2).Replace("\", "/") } | Set-Content SHA256SUMS.txt
Pop-Location
```

Bash:

```bash
(cd <release-folder> && sha256sum <zip-file> $(ls -d *.bundle *-lfs.tar reports/* docs/* 2>/dev/null) > SHA256SUMS.txt)
```

The commands write the file and print no line. `SHA256SUMS.txt` has one line for a file, with the file's hash, two spaces, and its name. A receiver checks the files against it, as Check gives.

### Make The Copies

Make the copies that ship. A copy is the zip with `SHA256SUMS.txt`, the bundle and its large files where there are any, and the `reports` and `docs` folders, which go out together on a CD or by an electronic transfer.

Label a CD with the release's tag and its classification marking. `MIL-HDBK-61B` paragraph 5.6.2.1.3 has the software's identifier marked on the media that contains it. Record the CD in CMDB-kit as a Transfer Media record, with the media type `Optical Disc`, as CMDB-kit's page Record The Library gives under Record A Copy That Goes Out.

### Check Each Copy

Extract the zip from the copy into a folder of its own, and check the media against the record. `<copy-folder>` is the folder or the drive the copy is on, and `<extract-folder>` is a new folder for the check, which the extract command makes. Run the commands in the workspace folder.

PowerShell:

```powershell
python -m zipfile -e <copy-folder>\<zip-file> <extract-folder>
cm release verify <tag> <extract-folder>\build
```

Bash:

```bash
python -m zipfile -e <copy-folder>/<zip-file> <extract-folder>
cm release verify <tag> <extract-folder>/build
```

The extract command prints no line. The kit prints one row for a file, with its recorded hash under `Hash before`, its hash on the copy under `Hash after`, and a result. The last line reads `Result: intact`.

### Gather The Files For A Transfer

Where the release moves to the network it ships from, gather its files in one folder the requester can reach, named for the tag. The folder has the copy that Make The Copies gives. Tell the requester where the folder is. [Request And Record A Transfer](Request-And-Record-A-Transfer.md) moves that folder.

## Check

`cm release verify` exits 0 for `Result: intact` and 1 for `Result: differs`. A copy ships only when it reads intact.

| Result | Meaning |
| --- | --- |
| `intact` | The file on the copy has the recorded hash |
| `altered` | The file's contents differ from the record. Make the copy again |
| `missing` | The record lists the file, and the copy lacks it |
| `not listed` | The copy has a file the record does not list. Remove it, or record the media again if the media changed. A bundle copied into the media folder reads this way, so move it beside the media folder, as [Build The Delivery Bundle](Build-The-Delivery-Bundle.md) gives |

Recording the media of a tag again replaces the earlier record of that tag.

The receiver checks the files against `SHA256SUMS.txt`, in the folder the copy's files are in, `<copy-folder>`. The Bash command prints each file's name, a colon, and `OK`, and the PowerShell command prints the name with `OK` or `FAILED`.

PowerShell:

```powershell
Push-Location <copy-folder>
Get-Content SHA256SUMS.txt | ForEach-Object { $hash, $name = $_ -split "  "; if ((Test-Path -LiteralPath $name) -and (Get-FileHash -Algorithm SHA256 -LiteralPath $name).Hash.ToLower() -eq $hash) { "$name OK" } else { "$name FAILED" } }
Pop-Location
```

Bash:

```bash
(cd <copy-folder> && sha256sum -c SHA256SUMS.txt)
```

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Run the tag load |
| `No folder: <media-folder>`, or `No file in <media-folder>` | The folder path is wrong, or the folder is empty | Correct the path |
| `No media is recorded for <tag>` | The verify command ran before the media was recorded | Record the media |
| `No folder:`, then the path of `build` in `<extract-folder>` | The extract went to another folder, or the zip has no `build` folder | Extract the zip into `<extract-folder>`, and make the zip of `build` again where it has none |
| `FileNotFoundError` from `python -m zipfile -e` | The path of the copy or of the zip is wrong | Correct the path |
| `No settings file:`, then a path in the release's folder | The terminal is in the release's folder | Go back to the workspace folder |
| `FAILED` from the hash check, or `computed checksum did NOT match` | A file of the copy differs from the one the hash file names | Make the copy again |
