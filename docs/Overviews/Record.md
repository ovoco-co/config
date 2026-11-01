# Record

Record keeps the store and loads it from the server. The configuration management lead or an analyst runs it. The other modules read what Record loads, so its loads run first. The store is the database where the kit keeps what it has read from the server. [Records](../Reference/Records.md) lists the record types and their fields.

## Behavior

Record keeps no configuration item number. A configuration item's number is CMDB-kit's, an alias of kind `CI Number` on the item's record, which CMDB-kit's data files and its workbooks show.

### Start Command

The start command writes the settings file from your values and makes the store, and a second start with the same values leaves the folder as it was.

### Resume Command

The resume command reads the workspace folder against the order of [Tasks](../Tasks.md), lists the pages it shows done, and names the next page with its command.

### Restart Command

The restart command empties the store's rows and the output folder in place, keeping the settings file, so the pages start again from the top.

### Create Command

The create command makes the store, or adds the table of a record type the store lacks, as Store gives.

### Status Command

The status command prints the row count of the record types.

### Load Command

The load command reads the server and writes what it records, as Loads gives.

### Model Command

The model command writes the kit's modules and record types as files a modeling tool imports.

### Manual Command

The manual command writes a copy of this manual with your values beside each command.

### Types Command

The types command prints the record types with their fields.

## Workspace Folder

The kit runs from one folder, the workspace folder. You make it with `cm record start`, which writes the settings file, `settings.toml`, in it. The kit writes its files under that folder and in no other place.

| In the workspace folder | Written by |
| --- | --- |
| `settings.toml` | You, with `cm record start`. You add the sections a later page gives. The kit reads it and leaves it unchanged |
| `record.db` | The kit. This file is the store |
| `output/reports` | Each load you run that wrote to the store. The load keeps its report here as a JSON file named for the loader and the time, such as `code-<time>.json`, where `<time>` is when the load ran. The file has the figures of the lines the load printed, in the form the load prints with `--json`. `cm pipeline collect` keeps its report here the same way, as `collect-<time>.json`. The scans load is the exception and keeps none, and the loads the gate runs put their reports in the gate's evidence file. A command whose page says it writes a CSV file writes the file here |
| `output/transfers` | The transfer request. One manifest file for a transfer |
| `output/cameo` | `cm record model`. The model files for a modeling tool |
| `output/manual` | `cm record manual`. A copy of this manual with your values |
| `output/bundles` | `cm document bundle`. One Git bundle for a release tag |
| `output/decisions` | `cm governance decisions`. The file a build reads the governance decisions from, and for each further repository a folder of its name with that repository's file |
| `output/evidence` | The gate, the release audit, and `cm status evidence`. Each writes one file for a run |

## Store

The store is one file, `record.db`. It is a SQLite database with one table for a record type. You can open it with any SQLite tool and query it.

`cm record start` and `cm record create` make the store. Running the command again adds the table of a record type the store lacks and leaves the other tables unchanged.

### One Store For A Network

A network has one store, and it is the store in the workspace folder a command runs in. A command run in another workspace folder writes to that folder's store, and the first store does not have the record.

So the people who run commands on one network work in the same workspace folder. That includes the records owner who registers a revision and the data transfer agent who approves a transfer. Put the folder where each of them can open it, and give each of them the kit.

### Store Lock

The kit lets one command write to the store at a time. A command that starts while another is writing waits up to thirty seconds for it to finish, then goes on. A short command, such as a sheet load, finishes within that wait, so short commands run together finish with the store whole. A load that reads the server can take longer, and a command that waits on it stops with `record.db is in use by another run`. Run that command again once the load has finished.

### Store Backup

Copy `record.db` to a safe place on a schedule. The loads from the server can be run again, and the sheets can be loaded again. The decisions people recorded with a command are in the store alone, apart from the control day and the accepted commits once the decisions file is in the repository, and so is the checksum taken when a revision was first registered. An acceptance of a finding or a transfer's approval that is lost with the store cannot be loaded again. [Back Up The Store](../Tasks/Back-Up-The-Store.md) gives the steps.

### Shared Folder

The workspace folder can be on the computer's own disk, or reached through a Windows share on that same computer. Over the share, commands from Windows and from Linux can write and read the store at once, and the store stays whole.

## Loads

A load reads the server and writes what the server records, once. A second load of an unchanged server adds no row but the one in the load run record that counts the load, so a load is safe to repeat. A load prints a report.

The work item load writes a row for a revision of a work item, and a row when a work item changes state, with the person who changed it and the time. The approval of a change is one of those state changes. When a work item changes on the server, the next load adds a row for its new revision, and the rows of its earlier revisions stay.

The code load reads the commits on each repository's integration branch and the pull requests into it. A commit on two repositories' branches is kept once for each. For a pull request it reads the linked work items, the reviewers' votes, and the commits the pull request brought. The tag load reads each repository's tags and the commits each reaches, which Release reads. The files load reads the files each commit on the `code` section's integration branch changed, which Excerpt reads.

### Record Update

A report reads the store, so it describes the server as the loads found it when they last ran. Its `As of` line gives the oldest of those runs. To bring the whole record up to date, run the commands in the order of the table. The configuration management lead or an analyst does this before a report, and [Run The Checks On A Schedule](../Tasks/Run-The-Checks-On-A-Schedule.md) has the computer do it.

| Command | Reads | Needs |
| --- | --- | --- |
| `cm record load work-items` | The project's work items with the history of their states, and the fields the settings file names | A token with the scope Work Items (Read) |
| `cm record load code` | The commits on each repository's integration branch, and the pull requests into it with their work item links and their votes | A token with the scope Code (Read), and the `code` section of the settings file |
| `cm record load tags` | Each repository's tags, and the commits each tag reaches | The same as the code load |
| `cm record load files` | The files each commit on the `code` section's integration branch changed. The model excerpt, `cm change show`, and `cm release contents --files` read them | The same as the code load, and the code load before it |
| `cm pipeline collect` | The run records under ATC's evidence store, and the evidence of each run. It is where you run ATC | The `atc` section of the settings file. It reads no server and needs no token |

Put the token in the `CM_TOKEN` environment variable first, or in the variable the settings file's `token_variable` line names, as [Load The Work Items](../Tasks/Load-The-Work-Items.md) shows. Run the commands in the workspace folder.

PowerShell:

```powershell
cm record load work-items
cm record load code
cm record load tags
cm record load files
cm pipeline collect
```

Bash:

```bash
cm record load work-items
cm record load code
cm record load tags
cm record load files
cm pipeline collect
```

Each command prints its report. [Reports](../Reference/Reports.md) explains the lines. A workspace without ATC leaves out the collect.

A load exits 1 when its report names an item for a person to look at, such as a work item deleted on the server or a tag that moved. The record is loaded all the same. A load that exits 2 did not run, and its message says why.

Each load has a page that walks it with its failures.

| Load | Page |
| --- | --- |
| Work items | [Load The Work Items](../Tasks/Load-The-Work-Items.md) |
| Commits and pull requests | [Check A Branch Before Integration Testing](../Tasks/Check-A-Branch-Before-Integration-Testing.md) |
| Tags | [Load And Audit A Release](../Tasks/Load-And-Audit-A-Release.md) |
| Files | [Produce A Model Excerpt](../Tasks/Produce-A-Model-Excerpt.md) |
| ATC's runs | [Use ATC With The Kit](../Tasks/Use-ATC-With-The-Kit.md) |

The sheets you keep are no part of this sequence. Load a sheet when it changes, with its own command, as Sheets gives.

## Sheets

Some records come from a sheet you keep, such as the sheet of what the sites should run. A command loads the sheet from a CSV file. The table says what a second load of each sheet does.

| Sheet | Command | A second load |
| --- | --- | --- |
| Expected sheet | `cm install expect` | Makes the store equal to the sheet |
| Submissions sheet | `cm document submissions` | Makes the store equal to the sheet |
| Map sheet | `cm excerpt map` | Makes the store equal to the sheet |
| Interfaces sheet | `cm excerpt interfaces` | Makes the store equal to the sheet |
| Services sheet | `cm service register` | Makes the store equal to the sheet |
| Scans sheet, or a scanner's SARIF file | `cm release scans` | Makes the store's scans of that release equal to the sheet or the file |
| Revisions sheet | `cm document register` | Writes the revisions the store lacks, and leaves the others, apart from the path of a file that moved unchanged |
| Reviews sheet | `cm document reviews` | Writes the reviews the store lacks. For a review it has, it replaces the counts that differ |
| Install table | `cm install report` | Writes the installs the store lacks. For an install it has, it replaces the cells that differ |

Where a load makes the store equal to the sheet, a row you delete from the sheet leaves the store. A sheet of that kind is not loaded at all when it has a skipped row or no rows. The kit names the row, prints `Nothing written: correct the skipped rows and load the sheet again`, and leaves the store as it was.

Where a load writes the rows the store lacks, the store keeps a row after the sheet drops it. A sheet of that kind with a skipped row still has its other rows written, and the load exits 1.

## Corrections

How you correct a wrong record depends on where it came from.

| Record | Correction |
| --- | --- |
| A work item, a pull request, its links, or its votes | Fix it on the server and run the load again. The load replaces a pull request's links and votes with the server's |
| A commit or a commit's files | These stay as loaded. A commit does not change on the server |
| A row of a sheet whose load makes the store equal to the sheet | Fix the sheet and load it again |
| An install | Fix its row in the table and load the table again. The kit knows an install by its site, system, date, and release, and replaces the other cells. To correct one of those four, ask for the install to be reported again |
| A registered revision | The stored row stays, apart from the path of the revision's file, which follows a file that moved unchanged. Register the corrected document as the next revision |
| A loaded review | Correct the counts in its row and load the sheet again, and the kit replaces them. To correct the reviewer or the day, add a row, since those two name the review |
| A scan exception, a promotion decision, or the control day | Record it again. The later record takes the place of the earlier one |
| The owner or the acceptance of a finding | Assign it again, or withdraw the acceptance |
| The acceptance of a commit on the branch | Record it again, or withdraw it. Then write the decisions file again and bring it to the branch, so the builds follow |
| A transfer's approval or a receipt | These stay as recorded. Record a new transfer or a new receipt, and note the mistake where you keep such notes |
| A release's recorded media, a component mark, or a delivery bundle | Record the media, mark the component, or build the bundle again. The later one takes the place of the earlier |

A decision a person records with a command, such as the acceptance of a finding or the approval of a transfer, keeps the name of the person who decided and the time. [Change](Change.md) lists those decisions under Recorded Decisions.

## Commands

| Command | Result |
| --- | --- |
| `cm record start` | Writes the settings file and makes the store |
| `cm record resume` | Lists the pages done and names the next |
| `cm record restart` | Empties the store's rows and the output folder |
| `cm record create` | Makes the store, or adds the table of a record type the store lacks |
| `cm record status` | Prints the row count of the record types |
| `cm record load work-items` | Loads the work items and their state history |
| `cm record load code` | Loads the commits and pull requests of each repository's integration branch |
| `cm record load tags` | Loads each repository's tags and the commits each reaches |
| `cm record load files` | Loads the files each commit on the `code` section's integration branch changed |
| `cm record model` | Writes the kit's modules and record types for a modeling tool |
| `cm record manual <docs-folder>` | Writes a copy of the manual with your values beside each command |
| `cm record types` | Prints the record types with their fields |

The steps are on [Set Up The Settings File](../Tasks/Set-Up-The-Settings-File.md), [Find The Next Step](../Tasks/Find-The-Next-Step.md), [Begin Again In The Same Folder](../Tasks/Begin-Again-In-The-Same-Folder.md), [Load The Work Items](../Tasks/Load-The-Work-Items.md), [Apply A Model Change](../Tasks/Apply-A-Model-Change.md), [Export The Model To Cameo](../Tasks/Export-The-Model-To-Cameo.md), and [Fill The Manual With Your Values](../Tasks/Fill-The-Manual-With-Your-Values.md).

## Records

A record type has one owner, which is the module that writes it, and the other modules read it. Record owns the records it loads from the server, and each other module owns what its own commands write. The load run record is the exception, since each loader writes a row of it.

| Record | Contents |
| --- | --- |
| Work item | One revision of a work item |
| Work item state | One change of a work item's state, with who made it and when |
| Commit | One commit on a repository's integration branch |
| Pull request | One pull request into a repository's integration branch |
| Pull request work item | One link from a pull request to a work item |
| Pull request vote | One reviewer's vote on a pull request |
| Pull request commit | One commit a pull request brought |
| Tag | One tag the tag load read from a repository, with the commit it marks |
| Tag commit | One commit a tag reaches |
| Commit file | One file a commit changed |
| Commit scan | One commit whose files have been read |
| Work item field | The current value of a field the settings file has the work item load read |
| Load run | One run of a loader |

[Records](../Reference/Records.md) lists the fields and names the owner of each record type. [Exchanges](../Reference/Exchanges.md) says who produces what Record loads and who reads it.
