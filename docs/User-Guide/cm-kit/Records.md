# Records

Record keeps the store and loads it from the server. The configuration management lead or an analyst runs it. The other modules read what Record loads, so its loads run first. The store is the database where the kit keeps what it has read from the server. [Records](../../Reference/Records.md) lists the record types and their fields.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).

## Record Store

### Behavior

A configuration item's number is CMDB-kit's, an alias of kind `CI Number` on the item's record, which CMDB-kit's data files and its workbooks show.

- The start command writes the settings file from your values and makes the store, and a second start with the same values leaves the folder as it was.
- The resume command reads the workspace folder against the order of [User Guide](../../User-Guide.md), lists the steps it shows done, and names the next step with its command.
- The restart command empties the store's rows and the output folder in place, keeping the settings file, so the steps start again from the first.
- The create command makes the store, or brings a store with a lower format number to the kit's format and adds the tables and columns it lacks. See Store.
- The status command shows the row count of the record types.
- The load command reads the server and writes what it records. See Loads.
- The model command writes the kit's modules and record types as files a modeling tool imports.
- The manual command writes a copy of this manual with your values beside each command.
- The types command shows the record types with their fields.

### Workspace Folder

The kit runs from one folder, the workspace folder. You make it with `cm record start`, which writes the settings file, `settings.toml`, in it. The kit writes its files under that folder alone.

| In the workspace folder | Written by |
| --- | --- |
| `settings.toml` | You, with `cm record start`. You add the sections the pages after this one give. The kit reads it and leaves it unchanged |
| `record.db` | The kit. This file is the store |
| `cm.lock` | The kit. Each command opens it to hold the workspace lock. Its size stays 0 bytes. See Store Lock |
| `workspace.toml` | The kit, when it makes the store and on `cm workspace upgrade`. It names the cm-kit version the workspace runs. See Workspace Pin on [Workspaces](../../Installation/Workspaces.md) |
| `envs` | `cm workspace environment` and `cm workspace upgrade --kit`. A folder for each cm-kit version the workspace ran, such as `envs\cm-kit-0.12.0`, with that version installed |
| `backups` | The kit, before it changes the store's tables. A folder for each copy, named for its time, such as `backups\20261116-093005`, with `record.db`, the settings files, and `workspace.toml`. See Store Format |
| `output/reports` | Each load you run that wrote to the store. The load keeps its report here as a JSON file named for the loader and the time, such as `code-<time>.json`, where `<time>` is when the load ran. The file has the figures of the lines the load showed, in the form the load shows with `--json`. `cm pipeline collect` keeps its report here the same way, as `collect-<time>.json`. The scans load is the exception, and shows its report in the terminal alone, and the loads the gate runs put their reports in the gate's evidence file. A command whose page says it writes a CSV file writes the file here |
| `output/transfers` | The transfer request. One manifest file for a transfer |
| `output/cameo` | `cm record model`. The model files for a modeling tool |
| `output/manual` | `cm record manual`. A copy of this manual with your values |
| `output/bundles` | `cm document bundle`. One Git bundle for a release tag |
| `output/decisions` | `cm governance decisions`, where `cm-local.toml` leaves the repository out of its `clones` section. The file goes into the clone as `cm-decisions.json`, and a pull request brings it to the integration branch, where a build reads it. See Decisions File on [Governance](Governance.md) |
| `output/evidence` | The gate, the release audit, and `cm status evidence`. Each writes one file for a run |

### Store

The store is one file, `record.db`. It is a SQLite database with one table for a record type. You can open it with any SQLite tool and query it.

`cm record start` and `cm record create` make the store. Running `cm record create` again adds the tables and columns the store lacks and leaves the rows unchanged.

#### Store Format

The store has a format number, the number of the last migration it had. A migration is one numbered change to the store's tables, such as one that changes a record type's key. The store lists each migration it had in its table `kit_migration`, with the kit version that ran it and when.

A kit reads a store with a lower format number than its own. Before it changes the store's tables, the kit copies the store into the workspace's `backups` folder. A command adds the tables and columns the store lacks itself. A migration that would change a key the store has waits for `cm workspace upgrade`. Until then a command that writes a record type whose key changes stops and names the upgrade. Those record types are the governance decisions, the gate's flags, and the problem declarations. Commands that write other record types write them as usual. A kit refuses a store whose format number is higher than its own. See Workspace Upgrade on [Upgrades](../../Maintenance/Upgrades.md).

#### One Store For A Network

A network has one store, and it is the store in the workspace folder a command runs in. A command run in another workspace folder writes to that folder's store, and the first store does not have the record.

So the people who run commands on one network work in the same workspace folder. That includes the records owner who registers a revision and the data transfer agent who approves a transfer. Put the folder where each of them can open it, and give each of them the kit.

#### Store Lock

Each command in the workspace folder takes the workspace lock, the file `cm.lock`, while it runs. Commands share the lock and run together. `cm workspace upgrade` takes the lock alone, so it waits for the commands running to finish, and a command started during an upgrade waits for it. Either waits up to thirty seconds, then stops with `cm.lock is in use by another run`.

The kit lets one command write to the store at a time. A command that starts while another is writing waits up to thirty seconds for it to finish, then goes on. A short command, such as a sheet load, finishes within that wait, so short commands run together finish with the store whole. A load that reads the server can take longer, and a command that waits on it stops with `record.db is in use by another run`. Run that command again once the load finished.

#### Store Backup

Copy `record.db` to a safe place on a schedule. The loads from the server can be run again, and the sheets can be loaded again. The decisions people recorded with a command are in the store alone, apart from the control day and the accepted commits once the decisions file is in the repository, and so is the checksum taken when a revision was first registered. An acceptance of a finding or a transfer's approval that is lost with the store cannot be loaded again. [Backups](../../Maintenance/Backups.md) gives the steps.

#### Shared Folder

The workspace folder can be on the computer's own disk, or reached through a Windows share on that same computer. Over the share, commands from more than one computer can write and read the store at once, and the store stays whole.

### Loads

A load reads the server and writes what the server records, once. A second load of an unchanged server adds one row, in the load run record that counts the load, so a load is safe to repeat. A load shows a report.

The work item load writes a row for a revision of a work item, and a row when a work item changes state, with the person who changed it and the time. The approval of a change is one of those state changes. When a work item changes on the server, the next load adds a row for that revision, and the rows of the revisions before it stay.

The code load reads the commits on each repository's integration branch and the pull requests into it. A commit on two repositories' branches is kept once for each. For a pull request it reads the linked work items, the reviewers' votes, and the commits the pull request brought. The tag load reads each repository's tags and the commits each reaches, which Release reads. The files load reads the files each commit on the default repository's integration branch changed, which Excerpt reads.

#### Record Update

A report reads the store, so it describes the server as the loads found it when they last ran. Its `As of` line gives the oldest of those runs. To bring the whole record up to date, run the commands in the order of the table. The configuration management lead or an analyst does this before a report, and [Scheduled Checks](../../Configuration/Scheduled-Checks.md) has the computer do it.

| Command | Reads | Needs |
| --- | --- | --- |
| `cm record load work-items` | The project's work items with the history of their states, and the fields the settings file names | A token with the scope Work Items (Read) |
| `cm record load code` | The commits on each repository's integration branch, and the pull requests into it with their work item links and their votes | A token with the scope Code (Read), and the `code` section of the settings file |
| `cm record load tags` | Each repository's tags, and the commits each tag reaches | The same as the code load |
| `cm record load files` | The files each commit on the default repository's integration branch changed. The model excerpt, `cm change show`, and `cm release contents --files` read them | The same as the code load, and the code load before it |
| `cm pipeline collect` | The run records under ATC's evidence store, and the evidence of each run. It is where you run ATC | The `atc` section of the settings file. It reads the runs from the evidence store. In the app's workspace, it needs a token with Code (Read), to read the repositories' settings |

Put the token in the `CM_TOKEN` environment variable first, or in the variable the settings file's `token_variable` line names. See Work Item Load. Run the commands in the workspace folder.

PowerShell:

```powershell
cm record load work-items
cm record load code
cm record load tags
cm record load files
cm pipeline collect
```

Git Bash:

```bash
cm record load work-items
cm record load code
cm record load tags
cm record load files
cm pipeline collect
```

Each command shows its report. [Reports](../../Reference/Reports.md) explains the lines. Run the collect in a workspace whose settings file has the `atc` section's `evidence_store` line.

A load exits 1 when its report names an item for a person to look at, such as a work item deleted on the server or a tag that moved. The record is loaded all the same. A load that exits 2 did not run, and its message says why.

Each load has a section with its commands and its messages.

| Load | Section |
| --- | --- |
| Work items | Work Item Load |
| Commits and pull requests | Branch List on [Change Control](Change-Control.md) |
| Tags | Release Audit on [Releases](Releases.md) |
| Files | Excerpt on [Model Excerpts](Model-Excerpts.md) |
| ATC's runs | ATC Runs on [Change Control](Change-Control.md) |

The sheets you keep load apart from this sequence. Load a sheet when it changes, with its own command. See Sheets.

### Sheets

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

Where a load makes the store equal to the sheet, a row you delete from the sheet leaves the store. The kit refuses the whole sheet of that kind when it has a skipped row or zero rows. The kit names the row, shows `Nothing written: correct the skipped rows and load the sheet again`, and leaves the store as it was.

Where a load writes the rows the store lacks, the store keeps a row after the sheet drops it. A sheet of that kind with a skipped row still has its other rows written, and the load exits 1.

### Corrections

How you correct a wrong record depends on where it came from.

| Record | Correction |
| --- | --- |
| A work item, a pull request, its links, or its votes | Fix it on the server and run the load again. The load replaces a pull request's links and votes with the server's |
| A commit or a commit's files | These stay as loaded. A commit does not change on the server |
| A row of a sheet whose load makes the store equal to the sheet | Fix the sheet and load it again |
| An install | Fix its row in the table and load the table again. The kit knows an install by its site, system, date, and release, and replaces the other cells. To correct one of those four, ask for the install to be reported again |
| A registered revision | The stored row stays, apart from the path of the revision's file, which follows a file that moved unchanged. Register the corrected document as the next revision |
| A loaded review | Correct the counts in its row and load the sheet again, and the kit replaces them. To correct the reviewer or the day, add a row, since those two name the review |
| A scan exception, a promotion decision, or the control day | Record it again. The second record takes the place of the first |
| The owner or the acceptance of a finding | Assign it again, or withdraw the acceptance |
| The acceptance of a commit on the branch | Record it again, or withdraw it. Then write the decisions file again and bring it to the branch, so the builds follow |
| A transfer's approval or a receipt | These stay as recorded. Record another transfer or receipt, and note the mistake where you keep such notes |
| A release's recorded media, a component mark, or a delivery bundle | Record the media, mark the component, or build the bundle again. The second takes the place of the first |

A decision a person records with a command, such as the acceptance of a finding or the approval of a transfer, keeps the name of the person who decided and the time. Rule on [Change Control](Change-Control.md) lists those decisions under Recorded Decisions.

### Commands

| Command | Result |
| --- | --- |
| `cm record start` | Writes the settings file and makes the store |
| `cm record resume` | Lists the steps done and names the next |
| `cm record restart` | Empties the store's rows and the output folder |
| `cm record create` | Makes the store, or adds the table of a record type the store lacks |
| `cm record status` | Shows the row count of the record types |
| `cm record load work-items` | Loads the work items and their state history |
| `cm record load code` | Loads the commits and pull requests of each repository's integration branch |
| `cm record load tags` | Loads each repository's tags and the commits each reaches |
| `cm record load files` | Loads the files each commit on the default repository's integration branch changed |
| `cm record load people` | Loads the accounts in the project's groups, and names the accounts added, changed, and gone from the project's groups |
| `cm record model` | Writes the kit's modules and record types for a modeling tool |
| `cm record manual <docs-folder>` | Writes a copy of the manual with your values beside each command |
| `cm record types` | Shows the record types with their fields |

The steps are under [Workspaces](../../Installation/Workspaces.md), Next Step, [Rehearsals](../../Maintenance/Rehearsals.md), Work Item Load, [Upgrades](../../Maintenance/Upgrades.md), [People Sync](../../Maintenance/People-Sync.md), Model Export, and [Filled Manuals](../../Installation/Filled-Manuals.md).

### Records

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

[Records](../../Reference/Records.md) lists the fields and names the owner of each record type. [Exchanges](../../Reference/Exchanges.md) says who produces what Record loads and who reads it.

## Work Item Load

Load the project's work items into the store, with the history of their states. Each revision keeps its iteration path, area path, story points, severity, and its state's category, and the store keeps each work item type's states with their categories and the project's iterations with their days, which the warehouse's metrics read. The configuration management lead or an analyst runs this after work items change on the server, and before a branch check. The work tracking server is Azure DevOps Server. Branch List on [Change Control](Change-Control.md) covers the load of commits and pull requests.

This section needs the following.

- A personal access token for the server with the scope Work Items (Read). [Tokens](../../Installation/Tokens.md) gives the steps.

### Token

Put the token in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names. `<token>` is the token's text, which the server shows once when you make the token. The kit reads the token from the variable each time a command runs.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
```

Git Bash:

```bash
export <token-variable>=<token>
```

The next prompt appears when the command ends. The variable lasts until you close the terminal, so set it again in each terminal you open.

### Dry Run

Run the load as a dry run, which reads the server and leaves the store unchanged.

PowerShell:

```powershell
cm record load work-items --dry-run
```

Git Bash:

```bash
cm record load work-items --dry-run
```

The kit shows the load report. Its second line reads `Dry run: nothing written`. The `Read` line counts the work items the server returned, by type, and the project's iterations as `iteration`.

### Load

Run the load.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

The kit shows the load report again, minus its dry run line, and writes a copy under `output/reports`. [Reports](../../Reference/Reports.md) explains the report's lines. One load serves the branch check, the unit test audit, and the status reports you run in the same session.

### Status

Read the status.

PowerShell:

```powershell
cm record status
```

Git Bash:

```bash
cm record status
```

After another load, each count has grown by the count the report's `New` line gave it. After a first load, the `work_item` and `work_item_state` rows show the counts on the report's `New` line. Those counts are larger than the count of work items on the `Read` line, and that is right. The kit keeps a `work_item` row for each revision of a work item, and a `work_item_state` row for each change of its state, so a work item that was edited often has a row for each edit.

### Values A Store Lacks

A store loaded before the kit kept a revision's area path, story points, severity, state category, increment, change request type, Cause, Board Priority, found in release, and Duplicate Of link has those values blank, and so does a store loaded before the settings file named the `planned_increment_field` line or the change request type's field. A load reads the revisions the store lacks, and leaves the ones it has. Read every revision again once, and the load fills each value that differs on a revision the store has.

PowerShell:

```powershell
cm record load work-items --reload
```

Git Bash:

```bash
cm record load work-items --reload
```

The report's `New` line has `filled` with the count of revisions it filled. Run it again, and `filled` reads 0. A reload reads each work item's revisions, so it takes longer than a load.

### Result

Run the load again. The report's `New` line reads `work_item 0, work_item_state 0, iteration 0`, since the kit writes a fact once. The status shows the same counts as the first time, apart from the `load_run` row, which counts the loads.

The load exits 0 when the `Parents absent from the store` line and the `Absent from the server` line both read `none`. It exits 1 when one of them names a work item, which [Reports](../../Reference/Reports.md) explains, and when a line `States the server no longer lists:` names a state.

## Next Step

See which steps of the setup and of the work the workspace folder shows done, and which section of this manual to open next. The configuration management lead does this on coming back to a workspace folder, and after each step done for the first time, from the First Use section of [User Guide](../../User-Guide.md) to the release pages. The command checks the work in the order Installation, Configuration, and the User Guide give it, which this page calls the walk. It reads the workspace folder and the terminal's environment, and it changes files with `--run` alone. [Rehearsals](../../Maintenance/Rehearsals.md) covers emptying the folder to start over.

This section needs the following.

- The kit installed, and its environment active in the terminal. See [Kits](../../Installation/Kits.md). In a folder that is not a workspace yet, the command names cm-kit Workspace as the next step.
- The token set in the terminal, where the next step reads the server. See [Tokens](../../Installation/Tokens.md).

### Workspace Folder

Go to the workspace folder. `<workspace-folder>` is the folder you made under cm-kit Workspace on [Workspaces](../../Installation/Workspaces.md).

PowerShell:

```powershell
cd <workspace-folder>
```

Git Bash:

```bash
cd <workspace-folder>
```

### Steps Done

List the steps done and the next step.

PowerShell:

```powershell
cm record resume
```

Git Bash:

```bash
cm record resume
```

The kit shows a table with a row for each step the folder shows done, in the order Installation, Configuration, and the User Guide give them. A step is a page of Installation or Configuration, or a section of a chapter of the User Guide. The `Step` column names it by the page's or the section's heading, such as `Kits` or `Work Item Load`. The `Shown by` column says what in the folder shows it, such as the time of the latest load. A row whose `State` is `findings` is a step whose check found rows for you to act on, such as a commit that reads `unauthorized`. The walk goes on past it, and the row names the section to read.

Under the table the kit shows these lines for the first step not done. `Next:` has the step's name. `Page:` has the page to open and the section of it, such as `Records, under Work Item Load`, and, where you have made the filled copy of the manual, the page's path in that copy. See [Filled Manuals](../../Installation/Filled-Manuals.md). `Run:` has the step's command where the kit has one. A release step's command has the newest tag in place of `<tag>`.

The walk has the release steps of every kind of release. Where the settings file's `release.leave_out` section names steps for the newest tag's type, the walk shows each of them with the state `left out` and `not taken by <type> releases`, and `Next:` names the step after it. Release Kinds on [Releases](Releases.md) says under Order Of Work which steps each kind usually takes, and [Settings File](../../Reference/Settings-File.md) gives the section under Release Steps Left Out. Until the settings file has the section, `Next:` can name a step the release in hand does not take, such as Scans And Promotion for an engineering release.

A row for one of the pipeline engineer's steps reads `build <number>, read from the evidence store`. The build is the newest pull request build whose ATC run the folder collected, which can be a build from work done before you set up the folder.

Where the settings file states release types, Release Tag reads `findings` for each loaded tag outside those types, and names the tags. See Release Tag on [Releases](Releases.md).

Where the settings file names several repositories, the walk shows each branch step once for each repository, with the repository's name after the step, such as `Control Change (<repository>)`. A repository that lacks its control change shows that step as the next one.

### Step Run

Open the page the `Page:` line names, at the section it names, and do the step. The kit can run the `Run:` line's command for you when the command is complete as the line shows it.

PowerShell:

```powershell
cm record resume --run
```

Git Bash:

```bash
cm record resume --run
```

The kit shows `Running:` and the command, then what that command shows. Where the next step needs a value from you, or is done on the server's web pages or in a repository, the kit shows the page and leaves the command to you.

### Listing After Each Step

Run the listing again after each step, until the next step is one you are not ready for.

PowerShell:

```powershell
cm record resume
```

Git Bash:

```bash
cm record resume
```

The table gains a row for the step you did, and `Next:` names the step after it.

Where the next step reads the server and the token variable is unset in this terminal, the kit adds the line `Set <token-variable> first. See Tokens.`. Set the token, then run the command again.

The command exits 0 when each step it checks is done or left out, and 1 while a step is not done or has findings. The last line reads `Each step of the walk is done` once each step is done, and `Each step of the walk is done, with findings open` where a row reads `findings`.

The line `Not seen from this folder` names steps done on the server or in a build, whose result the folder cannot show, such as the deployment gate. Check those in their own sections.

The line `Other work in the store` comes after the walk. It names the work of [User Guide](../../User-Guide.md) that you take up when you need it, such as transfers, each with the count of records the store has for it. Warehouse is named by itself, once the settings file has its section. The next step is always a step of the walk. The table says what each count covers, and `cm record status` gives the count of each record type.

| Name | Count |
| --- | --- |
| `Site expectations` | The site systems of the expected sheet |
| `Installs` | The installs the sites reported |
| `Documents` | The document revisions, reviews, submissions, and contract deliverables together |
| `Transfers` | The transfers requested |
| `Receipts` | The library receipts recorded |
| `Shared Services` | The services in the register |
| `Map rows` | The rows of the file to component map, which File To Component Map on [Model Excerpts](Model-Excerpts.md) loads. The interfaces are not counted |
| `Component lists` | The component lists produced, and after `marks` the components marked as not affected |

A folder set up with `--name` and `--network` alone, such as the folder of a network that only receives transfers, works from its store alone, and its walk has one step, cm-kit Workspace. The kit shows that row and `This folder has no server; the walk is for a folder with one`, then the other work in its store, and exits 0.

## Model Export

Write the kit's own model as files a modeling tool such as Cameo imports. The configuration management lead does this for the modeler, after the kit gains a module or a record type. The files name the capabilities, the modules that serve them, and the record types each module owns. [Overview](../../Introduction/Overview.md) describes the modules.

This section needs the following.

- The workspace folder with its settings file, and the terminal in that folder. [Workspaces](../../Installation/Workspaces.md) says what another terminal needs. This command reads the settings file, so it runs in a workspace folder before its first load. With a single settings file, it runs whether the token variable is set or unset. In the app's workspace, it needs a token with Code (Read), to read the repositories' settings. See Scopes on [Tokens](../../Installation/Tokens.md).

### Files

Write the files.

PowerShell:

```powershell
cm record model
```

Git Bash:

```bash
cm record model
```

The kit shows the paths of the files it wrote under `output/cameo` in the workspace folder. They are `elements.csv`, `relations.csv`, and `model.xmi`.

### Delivery To The Modeler

Give the files to the modeler. `model.xmi` is the whole model as one UML file in the XMI format, which the modeler opens with the modeling tool's UML XMI import. The CSV files have the same elements and relations as tables, for a tool's CSV import, where the modeler maps the columns in the tool.

`elements.csv` has the columns `Kind`, `Name`, and `View`. A row is a capability, a module, or a record type. For a module, the `View` column names the framework view the module creates. For a record type it reads `Rs-If Resources Information Model`, and for a capability it is blank.

`relations.csv` has the columns `From`, `Relation`, and `To`. A row says which capability a module serves, or which record type a module owns.

`model.xmi` has a package named `Capabilities` and one named `Modules`. A capability is a class, and a module is a component with a note that names the framework view it creates. The package `Record Types` has a class for each record type, with its fields as attributes and a note on each. The package `Relations` has a dependency named `serves` or `owns` from a module to the capability or the record type. The file is plain UML, with the elements of UML alone, so the modeler applies the framework's stereotypes in the tool. The identifiers in the file stay the same from run to run.

Run the command again after an upgrade of the kit. It writes the files again from the kit's own definitions, in place of the files it wrote before.

## Examples

On the development computer, `cm record model` wrote its files under `output\cameo` of the lead's workspace, `C:\cm\projects\cm-workspace`. It ran in PowerShell with the kit installed in `C:\cm\env\kit-env`, then in Bash with the same wheel installed in WSL. The two `model.xmi` files were the same, byte for byte.

```text
PS C:\cm\projects\cm-workspace> cm record model
C:\cm\projects\cm-workspace\output\cameo\elements.csv
C:\cm\projects\cm-workspace\output\cameo\relations.csv
C:\cm\projects\cm-workspace\output\cameo\model.xmi
```

The file's first lines name the UML 2.5 namespace, `http://www.omg.org/spec/UML/20131001`. Eclipse UML2 5.0, the open implementation of UML 2.5 that the Papyrus modeling tool is built on, loaded the file with its UML XMI reader, and reported zero errors and zero warnings. It found the model and its four packages.

```text
Model: Configuration Management Kit
Package Capabilities: classes 12, components 0, dependencies 0, attributes 0
Package Modules: classes 0, components 13, dependencies 0, attributes 0
Package Record Types: classes 70, components 0, dependencies 0, attributes 507
Package Relations: classes 0, components 0, dependencies 83, attributes 0
```

Its check of the model gave one warning: the members of the package `Relations` are not distinguishable within it. The dependencies there share the names `serves` and `owns`. A tool can show the same warning on import. The dependencies stay as they are, each from its module to its capability or record type.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Environment variable CM_TOKEN is not set`, or the same for the variable the `token_variable` line names | That variable is unset in this terminal | Set the variable. See Work Item Load. |
| `<collection> refused the credential (401)` | The token is wrong, expired, or lacks the scope | Make a token with Work Items (Read) and set the variable again |
| `Could not reach <collection>` | The server is down, or the address in the settings file is wrong | Open the address in a browser, and correct the `collection` line |
| `Settings file names no work_tracking.collection` | The settings file lacks the `work_tracking` section | Add the section |
| `No record store` | The store is missing from the workspace folder | Run `cm record create` |
| `record.db is in use by another run` | Another kit command is writing to the store | Wait for it to finish, then run the load again |
| `States the server no longer lists:` and a type and state, such as `Bug: Triaged` | The project's process dropped or renamed a state the store has a category for. The store keeps the category it had, so the revisions already in that state keep counting the same way | Ask the project administrator whether the state was renamed. Where the state is gone, leave it as it is |
| `Settings file <workspace-folder>/settings.toml is not valid TOML` | The settings file has a fault | Correct the line the message names. See Troubleshooting on [Workspaces](../../Installation/Workspaces.md). |
| `is not a record store`, or `is a folder` | The file named `record.db` is not a store the kit made | Move it away, then run `cm record create` |
| `Run: cm record create` on cm-kit Workspace | The folder lacks `record.db`, or the store has a lower format number than the kit and lacks a table or a column | Run `cm record create`. See [Upgrades](../../Maintenance/Upgrades.md). |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
