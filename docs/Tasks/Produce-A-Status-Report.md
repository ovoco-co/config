# Produce A Status Report

Print a status report from the store and get it as a file. The configuration management lead or an analyst does this on the reporting schedule, which is the set of days the lead sets for the reports, or when a reader asks for one. An analyst who ran a report gives the lead the file. The lead gives it to its reader, whom [Exchanges](../Reference/Exchanges.md) names on its Status reports row. [Status](../Overviews/Status.md) describes the reports, and [Reports](../Reference/Reports.md) explains their columns.

For the monthly status report, which the project manager reads, take the change status report from this page. Where you deliver documents under a contract, also take the list of deliverables from [Record A Deliverable Submission](Record-A-Deliverable-Submission.md), which `cm document deliveries` prints.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. [Set Up The Settings File](Set-Up-The-Settings-File.md) covers them. The settings file has the `code` section.
- A personal access token with the scopes Work Items (Read) and Code (Read), in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names, for the loads in the first step and in the step that counts lines of code. [Load The Work Items](Load-The-Work-Items.md) shows how to set the variable. The report commands themselves read the store and need no token.

## Steps

### Load The Records

Load the work items, then the commits and the pull requests, so the reports describe the server as it stands. [Load The Work Items](Load-The-Work-Items.md) gives the first load, and [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) gives the second in its step that loads the commits on the integration branch. Where both ran in this session already, the step is done.

### Print The Change Status Report

Print the change status report.

PowerShell:

```powershell
cm status changes
```

Bash:

```bash
cm status changes
```

The first line reads `As of`, then the time of the work item load. Under it is a table with one row for a change. The last line reads `File:`, then the path of the CSV file the kit wrote.

To list one kind of change, add `--type` with `Feature` or `Bug`. To list the changes in one state, add `--state` with the state's name.

PowerShell:

```powershell
cm status changes --type Bug
```

Bash:

```bash
cm status changes --type Bug
```

### Print The Approved Changes Report

Print the approved changes report.

PowerShell:

```powershell
cm status approved
```

Bash:

```bash
cm status approved
```

The table lists the changes that are in the approved state as of the work item load, oldest approval first, with the days since each approval. A change that was approved and has since moved on to a later state, such as `Active`, is off this table. The change status report still shows who approved it and when.

To list the approved changes of one increment, add `--iteration` with the increment's iteration path, as [Placeholders](../Reference/Placeholders.md) gives `<iteration-path>`. The table then has the approved changes whose iteration path is the one given or one below it.

PowerShell:

```powershell
cm status approved --iteration '<iteration-path>'
```

Bash:

```bash
cm status approved --iteration '<iteration-path>'
```

### Print The Peer Review Report

Print the peer review report.

PowerShell:

```powershell
cm status reviews
```

Bash:

```bash
cm status reviews
```

The first line gives the time of the code load. The table has one row for a completed pull request, and its `Review` column reads `reviewed`, `self-approved`, or `no approval`. `reviewed` says that a person other than the one who opened the pull request approved it, and no more. The unit test audit says whether that vote counted for the team lead group or the project lead group, and whether the pull request links a change, so give the team lead the audit beside this report, as [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md) gives it.

### Print The Features That Name No Design Document

Where your Features name their design documents, print the Features that name none. The settings file's `design_document_field` line names the field, as [Settings File](../Reference/Settings-File.md) gives it, and the load under Load The Records reads it.

PowerShell:

```powershell
cm status design-documents
```

Bash:

```bash
cm status design-documents
```

The table has one row for each Feature, not withdrawn, that names no design document, with its title and state. Follow up each one with the Feature's owner. Where each Feature names one, the table reads `(no rows)`.

### Count The Lines Of Code

To count the lines of code a release changed, name a clone of the repository and the product's source files in the settings file. Add the `clone` line to the `code` section and the `tracked_files` section, as [Settings File](../Reference/Settings-File.md) gives them under Code Section and Tracked Files Section. A clone made with `--depth 1` serves, and the load fetches what it needs. Then load each commit's files and line counts. The first run with the clone reads the counts of each commit an earlier files load read.

PowerShell:

```powershell
cm record load files
```

Bash:

```bash
cm record load files
```

The load report's `Counted` line gives the commits whose counts it read, and `Not counted` the commits the clone could not give. Then count the release's lines. `<tag>` is the release's tag.

PowerShell:

```powershell
cm status lines --release <tag>
```

Bash:

```bash
cm status lines --release <tag>
```

The table has a row for each language of the product's source, with the files and the lines added and removed, then the total, then a row for each other class of file. The counts cover the merge commits of pull requests, so a commit made straight to the integration branch is not counted. The table counts only the commits the files load counted, and a line under it names each commit it did not. To count a period in place of a release, give `--period` with the first and the last day, as `--period 2026-10-01:2026-10-31`. The days are those of the server's times, in UTC, so a pull request completed late in the evening in a time zone behind UTC counts on the next day.

### Print The Governance Measures

For each release since the last report, print its governance measures, and the trend across the releases. `<tag>` is the release's tag.

PowerShell:

```powershell
cm governance measures <tag>
cm governance measures --trend
```

Bash:

```bash
cm governance measures <tag>
cm governance measures --trend
```

The first prints `Governance measures of`, the tag, and the release before it, then a row for each measure, by the question it answers. The second prints each release's flagged commits and findings, then their mean and standard deviation. [Reports](../Reference/Reports.md) gives each row under Governance Measures.

## Check

The folder `output/reports` in the workspace folder has a file for each report you ran, named `status-`, then the report's name, then the time of the run. A report run twice in the same second gets `-2` at the end of the second file's name. Open one in a spreadsheet or a reporting tool. Its first row is the column names, and its last column, `As of`, gives the time of the load the report describes.

`cm status reviews` exits 0 when the rows read `reviewed`. It exits 1 when a row reads `self-approved` or `no approval`, so a scheduled job can report it to the team lead. A pull request completed before the kit cannot gain a vote, so its row stays and the command exits 1 on each run. Your note of the later review is the record of it, as [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md) gives under Completed Without Review. `cm status design-documents` exits 0 when each Feature names a design document, and 1 when one names none. `cm status lines` exits 1 when a line names a commit whose counts were not read.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No work-items load has run; run cm record load work-items` | The store has no work items yet | Run the load, as in the steps |
| `No code load has run; run cm record load code` | The peer review report needs the pull requests | Run the load, as in the steps |
| `No work item is in the iteration <iteration-path>; give the path as the server shows it, the project's name then each level after a backslash` | The path after `--iteration` is misspelled, or it lacks the project's name | Copy the path from a work item's Iteration field on the server, and put it in single quotes |
| `Settings file names no work_tracking.design_document_field` | The design documents report needs the line that names the field | Add the line, as [Settings File](../Reference/Settings-File.md) gives it, then run the work item load |
| `The latest work-items load did not read <field>; run cm record load work-items` | The line was added after the latest work item load | Run the work item load, then the report again |
| The work item load stops with a message that names `TF51535` and the field | The collection has no field of the reference name the `design_document_field` line gives | Correct the line to the field's reference name, as [Server Requirements](../Reference/Server-Requirements.md) says under Work Items, then run the load again |
| `Settings file names no tracked_files section` | The lines of code report needs the section | Add it, as [Settings File](../Reference/Settings-File.md) gives it under Tracked Files Section |
| `Settings file code.clone <folder> is not a Git repository` | The `clone` line names a folder that is not a clone | Clone the repository there, or correct the line |
| `No files load has run; run cm record load files` | The lines of code report reads the files load | Run it, as the step shows |
| `Give --release or --period, one of them` | Neither option was given, or both | Give one |
| `--period has to be two days, YYYY-MM-DD:YYYY-MM-DD`, or `--period has to start on or before the day it ends` | The period is written another way, or its days are the wrong way round | Write the first day, a colon, and the last day |
| `Lines not counted for commit`, then a commit, and `; run cm record load files with code.clone set` | The files load has not read that commit's counts, since it ran with no `clone` line, or the clone could not fetch the commit | Run the files load with the `clone` line set, then the report again |
| `No record store` | The store is missing from the workspace folder | Run `cm record create`, then the loads |
| `(no rows)` in place of the table | The `--type` or `--state` you gave matches no change. For the approved changes report, no change is in the approved state as of the load. The design documents report reads it when each Feature names a design document. That is the result you want, and the fix does not apply | Check the spelling against the `Type` and `State` columns of the full report. For the approved changes report, read the change status report |
