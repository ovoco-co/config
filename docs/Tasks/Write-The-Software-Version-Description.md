# Write The Software Version Description

Write a release's Software Version Description. The description is the document that tells the customer which version a release is and which files it installs. It also lists the changes the release installs and the problems it ships with. The configuration management lead does this after declaring the problems and recording the media, before the chief engineer reviews the description. The kit writes it as a Markdown file in the sections of DI-IPSC-81442A, the data item description the document is prepared to. It fills each section from the records. The values of the title page and the identification come from the CMDB, through the release values sheet. The files and their hashes come from the media record. The changes come from the release's list of changes, and the problems from its declaration with each one's Proposed Fix and Workaround. The text of each section the records do not hold comes from a file you write. Where an input is absent, the kit names what is absent and where it comes from, and writes no document. [Reports](../Reference/Reports.md) explains the lines under Software Version Description.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. On this page, only the work item load needs the token.
- The `svd` section of the settings file, with the folder of the section files, the system's name, the notices of the title page, and any section tailored out. [Settings File](../Reference/Settings-File.md) gives it under SVD Section.
- The Proposed Fix and Workaround fields on the Bug and on each type a change can be. Once the settings file has the `svd` section, give it to the project administrator, who adds both fields with `cm project setup --write`, as [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md) gives. That command changes the project's process, so it needs the administrator's token and rights. The engineer responsible for each problem fills in both fields on the server: the Proposed Fix with the steps being taken to correct the problem, and the Workaround with how to recognize, avoid, or correct it until then.
- The release's problems declared, as [Declare The Problems A Release Ships With](Declare-The-Problems-A-Release-Ships-With.md) gives, and its media recorded, as [Record And Verify Media](Record-And-Verify-Media.md) gives.
- The release's software bill of materials, where it has one, recorded as [Record The Software Bill Of Materials](Record-The-Software-Bill-Of-Materials.md) gives. Section 3.1 then lists it with its SHA-256.
- The release values sheet, `release-values.csv`, which CMDB-kit's exchange writes from the CMDB, with the release's tag on its release record. The CMDB's owner gives you the sheet. [Release Files](../Reference/Release-Files.md) shows its layout under Release Values Sheet.

## Steps

### Write The Section Files

Make the folder the `svd` section's `sections_folder` line names, under the workspace folder. In it, write one Markdown file for each section the records do not hold, named as [Release Files](../Reference/Release-Files.md) gives under Section Files, such as `1.2 System Overview.md`. Write a section's text as the data item description asks for it. A file has the section's text alone, since the kit writes each section's heading. Markdown paragraphs, lists, and tables go into the document as written. A section the program's contract tailors out needs no file once its number is on the `tailored_out` line. The files stay from one release to the next, so change only the text that changed.

### Load The Work Items

Load the work items, as [Load The Work Items](Load-The-Work-Items.md) gives, so the store has each problem's latest Proposed Fix and Workaround.

### Check The Release Values Sheet

Check the release values sheet as a dry run. `<release-values-file>` is the path of the sheet. The store is left as it was.

PowerShell:

```powershell
cm release values <release-values-file> --dry-run
```

Bash:

```bash
cm release values <release-values-file> --dry-run
```

The kit prints `Release values to load from` and the path, `Dry run: nothing written`, the count of rows read, a line for each tag with its count of rows, and `Skipped: none`. A skipped row is named with its line and the reason. Ask the CMDB's owner for a sheet the exchange wrote again, since the kit loads no sheet with a skipped row.

### Load The Release Values Sheet

Load the sheet.

PowerShell:

```powershell
cm release values <release-values-file>
```

Bash:

```bash
cm release values <release-values-file>
```

The first line reads `Release values loaded from` and the path. The rest is the dry run's. The rows of each tag in the sheet replace the rows the store had for that tag.

### Write The Description

Write the description. `<tag>` is the release's tag.

PowerShell:

```powershell
cm release svd <tag>
```

Bash:

```bash
cm release svd <tag>
```

The kit prints `Software Version Description of` and the tag, then a line for each value with the record it came from, such as `DocNumber: EXT0000599, from Information.documentNumber`. The last line reads `Wrote` and the path of the document under `output/reports`. Where an input of the document is absent, a line names each one, the last line reads `No document written`, and the command exits 1. The Failures table says how to supply each one. Supply them all, then run the command again.

### Pass The Description For Review

Read the document through. Give it to the chief engineer, the way your team passes documents for review, with its evidence, as [Deliverable Evidence](../Reference/Deliverable-Evidence.md) lists under Software Version Description. The kit keeps no record of the review, so keep the chief engineer's answer in your own note, as [Role Guide](../Overviews/Role-Guide.md) gives under Chief Engineer. Once the description is approved and in the library, the records owner registers its revision, as [Register A Document Revision](Register-A-Document-Revision.md) gives.

## Check

The folder `output/reports` has a file named `svd-`, then the tag and the time, ending in `.md`. Where the release's tag is the newest, `cm record resume` lists Write The Software Version Description done, shown by that file's name, once the pages before it are done too. The command exits 0 when it writes the document, 1 when an input is absent, and 2 when it cannot run, with the message in the Failures table.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Load the tags, as [Load And Audit A Release](Load-And-Audit-A-Release.md) gives |
| `absent: DocNumber, from Information.documentNumber`, or another value with its record | The sheet has no such value for the tag, because the CMDB's record lacks it or the sheet was written before the tag was on the release record | Ask the CMDB's owner to fill in the attribute the line names and write the exchange again. Load the new sheet, then write the description again |
| `absent: svd.system in the settings file`, or another line of the `svd` section | The settings file's `svd` section lacks the line | Add the line, as [Settings File](../Reference/Settings-File.md) gives under SVD Section |
| `absent: svd.sections_folder in the settings file` | The settings file has no `svd` section, or the section has no `sections_folder` line | Add the section with the line |
| `absent: section 3.6 Installation Instructions, from the file 3.6 Installation Instructions.md`, or another section | The sections folder has no file of that name, or the file is empty | Write the file in the sections folder, or put the section's number on the `tailored_out` line where the contract tailors it out |
| `absent: the media; record it with cm release media` | The release's media is not recorded | Record it, as [Record And Verify Media](Record-And-Verify-Media.md) gives |
| `<tag> has not declared its problems; run cm release problems` | The release has not declared the problems it ships with | Declare them, as [Declare The Problems A Release Ships With](Declare-The-Problems-A-Release-Ships-With.md) gives |
| `absent: the Proposed Fix of problem 1029`, or the Workaround, or another problem | The problem's work item has no value in the field, or the store was loaded before the value was filled in | Have the responsible engineer fill in the field on the server, load the work items again, then write the description again |
| `Part table is not field, component, or document` in the `Skipped` line of the values load | The sheet's `Part` column was edited by hand | Load a sheet the exchange wrote, unedited |
| `No record store: <path>; run cm record create` | The workspace folder has no store | Run `cm record create`, then the loads |
