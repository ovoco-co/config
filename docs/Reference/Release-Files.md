# Release Files

The scans sheet, which `cm release scans` reads, has the layout below, and the kit also reads a scanner's own file and a media folder. The release values sheet, which `cm release values` reads, and the section files of a Software Version Description follow. The last section says which parts of a software bill of materials `cm release sbom <tag> [<sbom-file>]` reads. Scans And Promotion on [Releases](../User-Guide/cm-kit/Releases.md), Media on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md), Software Bill Of Materials on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md), and Software Version Description on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md) give the steps.

## Scans Sheet

The sheet is a CSV file, which a spreadsheet program saves with Save As. In Excel, choose the type `CSV (Comma delimited)` or `CSV UTF-8`. The columns need commas between them. The first row has the column names, in any order. The sheet has one row for a scan tool and a category of finding.

```text
Tool,Category,Findings,Scanned On
Static scan,I,0,2026-10-10
Static scan,II,2,2026-10-10
```

| Column | Contents |
| --- | --- |
| `Tool` | The scan tool's name |
| `Category` | The category of finding, as the tool or you name it |
| `Findings` | The count of findings the tool reported in that category, as a whole number. Write 0 for a category the tool found clean |
| `Scanned On` | The day of the scan, written as year, month, and day with hyphens |

The kit skips a row with a blank cell, a count with a fraction or a letter in it, a date written another way, and a row that repeats a tool and category from a row above it. A sheet with a skipped row is not loaded. The kit names the row, shows `Nothing written: correct the skipped rows and load the sheet again`, and leaves the store as it was. A dry run shows `A real run would write nothing: correct the skipped rows first` in its place.

## Scanner File

`cm release scans` also reads a file in the SARIF format, version 2.1.0, which is a JSON file that many scan tools can write. Give the command that file in place of a sheet, and the kit counts the findings itself. The kit tells a SARIF file from a sheet by the file's first character, which is `{` in a SARIF file. One load replaces the release's scan results, so where more than one tool wrote a file, give the command each file's path. One load takes one sheet at most, with any number of SARIF files. Where one tool wrote a SARIF file and another gave you counts, write the counts in a sheet and give the command both paths.

A SARIF file has one or more runs, and a run names its tool and lists its results. The kit makes the same rows a sheet has, from these parts of the file.

| Row | Taken from |
| --- | --- |
| `Tool` | The name of the run's tool, at `tool.driver.name`. The counts of runs with the same tool name are added up, across the files given |
| `Category` | The level of a result, which is `error`, `warning`, `note`, or `none`. A result whose `level` is missing takes its rule's default level, or `warning` |
| `Findings` | The count of results at that level. The kit writes a row for each of `error`, `warning`, and `note`, with 0 for a level the run's results lack. It writes a row for `none` only when a result has that level |
| `Scanned On` | The day in the latest `endTimeUtc` of the run's `invocations`. Give the day with `--scanned-on <day>` for a run whose invocations lack `endTimeUtc`. The day goes for each such run |

The kit leaves out a result whose `kind` is other than `fail`, such as `pass`. It also leaves out a result the file marks as suppressed, unless the suppression is `underReview` or `rejected`.

The kit refuses a file it cannot count, and keeps the release's stored scan results as they were. That covers a file in another format, a run whose tool's name is missing, and a run whose `results` list is missing, which the format writes for a scan that stopped before its end.

The kit read a SARIF file that the tool Ruff wrote, alone and in one load with a sheet. A file written by your own scan tools is still to be tried.

## Blocking Categories

The `blocking_categories` line of the settings file names the categories of the sheet that stop a release. The kit compares a row's `Category` with that line, ignoring capital letters. A finding in any category of the sheet stops a release when the settings file leaves the line out. [Settings File](Settings-File.md) describes the line.

The `blocking_levels` line names the levels of a SARIF file's results that stop a release, such as `["error"]`. A result at any level stops a release when the settings file leaves the line out. The kit judges a sheet's rows by `blocking_categories` alone and a SARIF file's rows by `blocking_levels` alone.

| Lines in the `release` section | A sheet's finding in `II` | A SARIF file's result at `error` |
| --- | --- | --- |
| Neither line | Stops the release | Stops the release |
| `blocking_categories = ["I", "II"]` and `blocking_levels = ["error"]` | Stops the release | Stops the release |
| `blocking_categories = ["I"]` and `blocking_levels = ["warning"]` | Does not stop it | Does not stop it |

## Media Folder

`cm release media` and `cm release verify` each read a folder. The kit reads each file under the folder, in its subfolders too, and names a file by its path under the folder with forward slashes. Keep the media's files alone in the folder, since the kit records each file it finds there.

## Release Values Sheet

`cm release values` reads this sheet. CMDB-kit's exchange writes it from the CMDB's release records, as `release-values.csv`, with rows for each release whose record names its tag. It gives the values of each release's Software Version Description that the CMDB keeps. Load the sheet as the exchange wrote it, since a value edited by hand differs from the record it names.

```text
Tag,Part,Name,Value,Detail,Record
Release-1.0,field,DocNumber,EXT0000599,,Information.documentNumber
Release-1.0,field,DiskDate,2026-10-28,,Release.diskDate
Release-1.0,component,Mission Planner,,,Baseline.components
Release-1.0,supplied,SQL Server,16.0,COTS,Version.inVersion
Release-1.0,document,SRS-1,A,SRS,Information.revision
```

| Column | Contents |
| --- | --- |
| `Tag` | The release's tag |
| `Part` | `field` for a value of the title page and of section 1.1, `component` for a component of the release's baseline, which section 3.1 lists, and `document` for a document of the baseline, which section 3.5 lists. `supplied` is a product another organization made or supplied for the release's product version, which `cm release sbom --check` compares with the bill of materials |
| `Name` | The value's name, such as `DocNumber`, for a field. The component's name, the supplied product's name, or the document's number, for the other parts |
| `Value` | The value, for a field. The supplied product's version, for a supplied part. The document's revision, for a document |
| `Detail` | The document's type and title, for a document. The supplied product's origin, such as `COTS`, `GOTS`, `Co-Contractor`, or `Transitive`, for a supplied part. Blank for the other parts |
| `Record` | The record and attribute the value came from in the CMDB, such as `Information.documentNumber`. The command shows it beside each value |

The kit skips a row whose `Tag`, `Part`, or `Name` cell is blank, and a row whose `Part` is another word. A sheet with a skipped row is not loaded. The kit names the row, shows `Nothing written: correct the skipped rows and load the sheet again`, and leaves the store as it was. A dry run shows `A real run would write nothing: correct the skipped rows first` in its place.

## Software Bill Of Materials File

`cm release sbom` reads a software bill of materials in SPDX 2.2 or 2.3, as JSON. The SBOM Tool's task writes it as `manifest.spdx.json`, under `_manifest/spdx_2.2` in the folder its `manifestOutputPath` input names. The task writes SPDX 2.3 where it adds security advisories, under the same folder name. The kit keeps the file as it is and records these parts of it.

| Part of the file | What the kit records |
| --- | --- |
| `spdxVersion` | The format's version, `SPDX-2.2` or `SPDX-2.3`. Another value, or a file that is not SPDX in JSON, is refused |
| `creationInfo` | Its `created` time and its `creators`, such as the organization and the tool |
| `packages` | A row for each package, with the package's `name` and `versionInfo`. The supplier is the `supplier` value with its `Organization:` or `Person:` opening taken off. The license is `licenseConcluded`, or `licenseDeclared` where the first reads `NOASSERTION` or `NONE`. The package URL, which names the package in its package manager, is the reference whose category is `PACKAGE-MANAGER` and type `purl` |
| `documentDescribes`, or a `DESCRIBES` relationship from the document | The package the document describes, which is the release itself. The comparisons leave it out |
| A package's reference of category `SECURITY` and type `advisory` | A security advisory. Its identifier is the last part of the reference's address, and its severity the word in brackets that opens the reference's comment, such as `[HIGH]` |
| `files` | Each file's `fileName`, with the `./` it opens with taken off, and its `SHA256` checksum |

## Section Files

`cm release svd` reads the text of each section the records do not hold from a Markdown file in the folder the settings file's `svd.sections_folder` line names. A file is named for its section's number and title, and the folder has one for each of these sections. A file has the section's text alone, since the kit writes each section's heading. Markdown paragraphs, lists, and tables go into the document as written.

| File | What its text gives |
| --- | --- |
| `1.2 System Overview.md` | The system's purpose and nature, its history, and the documents it is described in |
| `1.3 Document Overview.md` | The document's purpose and contents, and any security or privacy points in its use |
| `2 Referenced Documents.md` | Each document the description refers to, by number, title, revision, and date |
| `3.4 Adaptation Data.md` | The data the release installs that a site sets for itself, and what changed in it since the release before it |
| `3.6 Installation Instructions.md` | How to install the release, with the steps to take before and after, and how to tell that it worked |
| `4 Notes.md` | The terms and abbreviations the description uses, and other notes the reader needs |

For a section listed on the settings file's `svd.tailored_out` line, the kit writes `This paragraph has been tailored out.` under the section's heading, and the folder can leave out that section's file.
