# Software List

Read the platform team's software list into the CM database. The configuration management lead does the work, and the platform team answers the questions it raises. The software list is the program's COTS-GOTS list, a workbook that names each piece of software and the releases of the fielded System it is in. The kit reads it into decision files, and the CMDB module enters them.

## Before You Begin

- cm-kit and cm-kit-platform installed. See Platform Module on [Kits](../../Installation/Kits.md).
- The Platform Section in the app's settings file, with `fielded_system` naming the System the list is for, by the Name its records in the CM database have. The kit names each release from that line, such as `<fielded-system> 8.1.0.0`. A name that differs from the records', such as one written while setting up, gives each release a Name the CM database lacks, so the add enters each as a new record. Change the line by a Configuration Change before the first reading. See [Platform](../../Configuration/Platform.md), and Configuration Change on [Workspaces](../../Installation/Workspaces.md).
- The CMDB module set up in the workspace. See Commands, in the CMDB module's Reference.
- The software list's workbook, as the platform team sent it, and its date from its filename or its cover.

## List Reading

Read the list into an empty folder. `<workbook>` is the list's file, `<date>` is its date as YYYY-MM-DD, and `<folder>` is a folder with no file in it.

PowerShell:

```powershell
cm platform read software-list <workbook> --dated <date> --out <folder>
```

Git Bash:

```bash
cm platform read software-list <workbook> --dated <date> --out <folder>
```

The kit shows how many records of each type it read, then each question, then the line `Wrote <n> decision files and <n> questions to <folder>`.

The kit finds the sheet whose name ends `COTS-GOTS List` and the row that starts `Line #`. It finds each column by its heading, so the columns can move between editions of the list. A column whose heading is a release number, such as `8.0.0.0`, is a release. A heading such as `7.0.3.0, A, B` is the releases `7.0.3.0`, `7.0.3.0.A`, and `7.0.3.0.B`.

The kit writes a record for the System and one for each major release line, such as `<fielded-system> 8.x`. Each release gets a Version of the System, which follows the release before it, and a draft Baseline of the software in it. Each line of the list gives a Software, a Version of it, and the vendor. A note such as `(7.0.3.2 for B)` gives that version to that release alone.

The row above the headings names the site types, each over its machine roles, such as a planning client or a web server. Each site type and each machine role gets a System, and a Resource Role makes the machine role part of its site type. The kit states `configurationItem` true on the System whose software the list gives, and leaves it blank on the Systems of the site types and machine roles, so they get no CI number. A mark in a machine role's column puts the line's software on that role. A vendor gets its CAGE code where the list gives it one.

## Decision Entry

Back up the records, check what the add would do, enter the records, and bring them into the CM tables. Before the cutover the add writes the data files, and the load takes them to the CM tables. After the cutover the add writes the CM database, and checks for a backup of it first, so you skip steps 1 and 4.

1. Before the cutover, copy the data folder to a backup folder. The data folder is `data` in the model folder, `<workspace-folder>\cmdb\model\data`, or the folder the `cmdb` section's `data` line names. Make the backup folder first. See Backup Folder on [Backups](../../Maintenance/Backups.md).

   PowerShell:

   ```powershell
   Copy-Item -Recurse <workspace-folder>\cmdb\model\data <backup-folder>\cmdb-data
   Test-Path <backup-folder>\cmdb-data
   ```

   Git Bash:

   ```bash
   cp -r <workspace-folder>/cmdb/model/data <backup-folder>/cmdb-data
   ls <backup-folder>/cmdb-data
   ```

   PowerShell shows `True`. Bash lists the data files, one for each record type.

2. Check what the add would do.

   PowerShell:

   ```powershell
   cm cmdb records add --from <folder> --dry-run
   ```

   Git Bash:

   ```bash
   cm cmdb records add --from <folder> --dry-run
   ```

   The dry run shows a line for each file, `added`, `unchanged`, or `refused` with the reason, then the totals. A record on file with the same values reads `unchanged`. A record on file with other values, such as a release whose software changed in a later edition of the list, reads `refused`. Change that record with a working set. See Amendment on Round Trip, in the CMDB module's User Guide.

3. Enter the records.

   PowerShell:

   ```powershell
   cm cmdb records add --from <folder>
   ```

   Git Bash:

   ```bash
   cm cmdb records add --from <folder>
   ```

   The kit shows the same lines, then the totals.

4. Before the cutover, check what the load would change, then load the records into the CM tables. See Load on Records, in the CMDB module's User Guide.

   PowerShell:

   ```powershell
   cm cmdb records load --dry-run
   cm cmdb records load
   ```

   Git Bash:

   ```bash
   cm cmdb records load --dry-run
   cm cmdb records load
   ```

   The dry run shows, under `Would change`, a line for each table with the records it would add and change. The load shows the same lines, then the totals.

## Questions

Send `questions.csv` from the folder to the platform team. It has the columns of a team workbook's Questions sheet, so the team answers in the Answer column. The kit asks a question for each of these.

- A line whose version the kit cannot find.
- A note that names no release of its column, such as a site or a hardware model.
- A vendor cell that names several companies, a person, or a question.
- A vendor the list gives more than one CAGE code.
- A release that a note gives one version of a software, where another line gives it another version.

The kit still writes each record it can. Enter an answer by a working set, or by the next edition of the list.

## Examples

On the development computer on Nov 30, 2026, the list of May 20, 2026 read into 145 Software, 380 Versions of software, and 20 releases from 4.4.0.0 to 8.1.0.0. Among the questions, the kit asked which version of one database the lettered releases of 7.0.3.0 have. The kit shows its own count of questions on each run. With those records taken out of a copy of the data, the dry run of the add read `added` for each file.
