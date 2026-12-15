# Concepts

This page explains the ideas that cm-kit's chapters rest on. The store keeps what the kit reads from the server. The change rule ties each commit to an approved change. The decisions are what people record with a command, such as an acceptance. The release kinds say what kind of release a tag marks. Each section also gives the facts its chapters rest on, such as the store's folders, loads, and locks, the change rule's tiers, and the readiness of each kind of release. Each role reads the sections its chapters name, and the configuration management lead reads the whole page. It expects you to know the system's parts from [Overview](../../Introduction/Overview.md) and your own work from [Roles](../../Introduction/Roles.md). Each idea's steps are in its chapter, and its commands and records are in the Reference. After it, you can say whether a commit needs an approved change, and which kind of release a release is.

## Record Store

### Behavior

A configuration item is identified by its Name in the CMDB module's records, and a release of it by its version and build. A part number or a serial number is an alias on the item's record, which the CMDB module's data files and its workbooks show.

- The start command writes the settings file from your values and makes the store, and a second start with the same values leaves the folder as it was.
- The create command makes the store, or brings a store with a lower format number to the kit's format and adds the tables and columns it lacks. See Store.
- The status command shows the row count of the record types.
- The load command reads the server and writes what it records. See Loads.
- The model command writes the kit's modules and record types as files a modeling tool imports.
- The manual command writes a copy of this manual with your values beside each command.
- The types command shows the record types with their fields.

### One Workspace For The System

cm-kit keeps one workspace for the whole system on a network. The system is what the configuration management group controls, the app in the settings files. Its workspace's settings list each repository the kit reads, in any project on the server, and its store, `record.db`, keeps the records of all of them together. So a status report, a release audit, or a trace report reads one record of the whole system, whichever project a change was made in.

A project is where the server keeps work items and repositories, and it is not a unit of the kit. A repository in another project joins the system by its `project` line. With a single settings file, the line is in the repository's table, and `cm record start` writes it. With the split layout, the line is in the app's list, changed through the settings repository by a pull request the configuration management group approves. See Other Project's Clone and Several Projects on [Workspaces](../../Installation/Workspaces.md). Settings Layouts, below, says what the two layouts are.

Each network has a workspace of its own, since its records stay on that network. Alpha has one, and Bravo has another. A transfer moves files between them.

A second workspace folder on one network is one made before the system's settings listed its project's repositories. `cm record join` copies its records into the system's store, and its loads then run from the system's workspace. See Other Project's Store on [Workspaces](../../Installation/Workspaces.md). Until it is joined, `cm-local.toml` names it under `workspaces`, so `cm settings check` reports its pin, and Workspace Upgrade on [Upgrades](../../Maintenance/Upgrades.md) has you upgrade it too.

### Settings Layouts

The kit reads its settings in one of two layouts. A command reads the same lines from either. The names say where the settings are kept, and not how many repositories you have. Either layout lists as many repositories as you have.

#### Single Settings File

One file has each line of the settings. It is `settings.toml`, in the workspace folder. `cm record start` writes it, with the line `format = 1` at its top. Each repository has a table under `code.repositories`. You change the file in a text editor, and the next command reads the change. `cm settings show --repository <repository>` names this layout `single file`.

#### Split Layout

The lines are in files of these kinds, and each kind has its own owner.

- The app's `settings.toml` is at the top of the settings repository. The configuration management group owns it.
- A repository's `cm-repository.toml` is on its integration branch. The repository's team owns it.
- `cm-local.toml` is in your workspace folder. It has the lines true on your computer alone, such as the folder of a clone.

The app's file has the line `format = 2` at its top. It lists each repository under `repositories`, and its `settings` section names the settings repository. A change to the app's file or to a repository's file goes through a pull request. A build reads both files from the server. `cm settings show --repository <repository>` names this layout `joined`.

#### Layout In Use

Open `settings.toml` in your workspace folder, and find the table of one repository.

- A table named `code.repositories`, then the repository's name, is a single settings file. The file's format line reads `format = 1`.
- A table named `repositories`, then the repository's name, is the split layout. The file's format line reads `format = 2`.

A file written by an earlier release of the kit can lack the format line, so go by the table's name.

The kit says it too. Run `cm settings show --repository <repository>`, with a repository's name. Its second line reads `Layout: single file` or `Layout: joined`.

#### Layout Choice

A workspace starts with a single settings file.

Stay with a single settings file in these cases.

- One person runs the loads and the reports from one computer.
- You are still working the settings out, such as on a copy of a production repository in another project.

A change is then an edit in a text editor, and the next command reads it.

Move to the split layout when one of these is true.

- More than one person changes the settings. The app's file is then in a repository on the server, and a change to it goes through a pull request that a second person approves.
- The builds gate on the settings, and a change to a line the gate reads has to be reviewed. Each build then reads the one app's file on the server.
- Each repository's team is to own its own lines. A repository's pipeline, release branch, and approvers are then in a file on its own branch, and its team changes them by a pull request.

The split layout needs a settings repository on the server. It also needs a second member of the configuration management group, to approve a change to the app's file. See Settings Repository on [Workspaces](../../Installation/Workspaces.md).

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

Put the token kept in Credential Manager as `cm-kit/CM_TOKEN`, or as `cm-kit/` and the name the settings file's `token_variable` line gives. See Work Item Load on [Records](Records.md). Run the commands in the workspace folder.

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
| Work items | Work Item Load on [Records](Records.md) |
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

A decision a person records with a command, such as the acceptance of a finding or the approval of a transfer, keeps the name of the person who decided and the time. Change Rule lists those decisions under Recorded Decisions.

### Commands

| Command | Result |
| --- | --- |
| `cm record start` | Writes the settings file and makes the store |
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

The steps are under [Workspaces](../../Installation/Workspaces.md), Work Item Load on [Records](Records.md), [Upgrades](../../Maintenance/Upgrades.md), [People Sync](../../Maintenance/People-Sync.md), Model Export on [Records](Records.md), and [Filled Manuals](../../Installation/Filled-Manuals.md).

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

## Change Rule

### Behavior

Change reads what Record loaded and applies one rule. The rule starts at a commit and finds the completed pull request that brought it to the integration branch. See Commit. From the work items that pull request links it finds the change, and reads whether that change is approved. See Unit Of Change. See Change Approval.

The rule reads links and states, which the server records. It leaves out commit messages, pull request titles, and branch names, since a person types those freely.

- The list command shows one row for a commit. The row shows the pull request, the change, the change's state, the approver, the time of the approval, and a status. [Reports](../../Reference/Reports.md) explains the statuses under Branch List, and says which of them pass. The command exits 1 when a row has a status that does not pass, so a script can stop on it.
- The show command shows one change with the pull requests tied to it, their votes, and their commits.

### Unit Of Change

A change is the unit of work the product owner approves and a commit is made for. On the server a change is a Feature, or a Bug whose Parent field is blank. A User Story, a Task, or a Bug under a Feature is work on that Feature, and the Feature is the change.

The kit finds the change of a work item by reading its parent, then that parent's parent, until it reaches a Feature or a Bug whose Parent field is blank. A project whose changes are another type of work item, such as Change Request, names it in the settings file's `change_types` line, and the kit stops at that type as it stops at a Feature.

A customer change request becomes a change when Intake creates its Feature. A problem the team finds itself is filed as a Bug. Filed on its own, outside a Feature, that Bug is the change.

### Change Approval

The product owner approves a change by moving its Feature or Bug into the approved state on the server. The settings file names that state on its `approved_state` line, and its default is `Approved`. The server records who moved the work item and when, and Record's work item load writes the move as a work item state row. Intake's list shows it beside the change request, and the rule and the gate read it.

This approval is the team's decision that the change is ready to work, usually once the team refined it in its backlog. It is not the customer's approval. The customer's board approves a change request before the customer's tracker exports it, so a change request that reaches Intake is approved already, and the product owner's approval comes after it. For a change the team makes itself, such as a Bug or a database change, the product owner's approval is the only one.

A change is approved from the time the product owner moves it into the approved state. The approval stands, with the name and the time of the approval, while the change moves on to the states that follow, such as one that says work started or one that says it is closed. It ends when the change is sent back to the state it started in, or moved to a state the `withdrawn_states` line of the settings file names. A change approved again after that takes the second approval.

The kit reports the person who made the move. To have it check the person too, list the people who may approve on the `approvers` line of the settings file. A move by another person then does not count, and the change's commits read `unapproved`.

### Pull Request Votes

A reviewer approves a pull request by voting on it. Record's code load writes a pull request vote row for a reviewer, with the vote and whether the reviewer was required. `cm change show` shows the votes of the pull requests tied to a change, so a person can read who reviewed the work.

The team lead group and the project lead group are required reviewers on a pull request into the integration branch, and their approval is the unit test audit. With the reviewer policy that [Server Requirements](../../Reference/Server-Requirements.md) gives, a push to the pull request's source branch, a merge from the integration branch included, resets their votes, and they approve again. With the policy left out, the votes stay in place.

The server's branch policies decide whether a pull request has the approvals it needs to complete. The kit leaves that decision to the server and reads its outcome. A person with the permission can complete a pull request with the policies bypassed. Its commits read `authorized` when an approved change is behind such a pull request, and `bypassed` otherwise, and the branch check, the gate, and the release audit stop on them. The change's approval comes from the product owner alone, so a bypass of the branch policies leaves the change unapproved.

### Commit

A commit belongs to a change through its pull request. A developer opens a pull request and links it to the work item the work was done under. The developer who created the pull request completes it into the integration branch as a squash, which puts one squash commit on the branch. The kit asks the server which commits the completion put on the branch, and ties each of them to that pull request.

The link is the one thing a developer has to get right. The pull request build adds it for a pull request whose source branch is named by the change's id. Pull Request on [Development](Development.md) gives the developer's steps.

A commit pushed straight to the integration branch skips the pull request, so it reaches the branch outside each change. The branch check and the gate report it as `unauthorized`.

### Control Point

A branch comes under the rule at a control point the chief engineer decides, and commits made before it pass. The control point is a day. Governance records the control point, and the record names the part of the program's configuration management plan that sets the milestone. Control Change on [Governance](Governance.md) gives the steps.

#### Control Day

The control day is the day the first pull request's commits reached the branch. Commits made before that day, such as the one that started the repository, come before the rule. Once the day is recorded, the kit reports those commits as `before control` and lets them pass, and judges the first pull request's commits and each commit after them by the rule.

### Accepted Commit

A flagged commit stays in the branch's history, and keeps its status through each pull request after it. The chief engineer can accept such a commit as it is. The configuration management lead records the acceptance with the engineer's name and reason, and the kit then reports the commit as `accepted` and lets it pass. Acceptance on [Governance](Governance.md) gives the steps.

### Recorded Decisions

An approval is a decision with a named person behind it. Besides the approval of a change, the kit keeps the decisions in this table, which other modules record. A person records each with the name of the person who decided, and the kit keeps the name and the time, so a person can read in the record who allowed a thing.

| Decision | Made by | Recorded with |
| --- | --- | --- |
| Approval of a transfer | The data transfer agent | `cm transfer approve` |
| Approval of a document revision | The document's owner | The `Approved By` column of the revisions sheet |
| Approval of a service change | A member of the change board | The approved state of the work item, on the server |
| Acceptance of a finding | The chief engineer | `cm governance accept` |
| Acceptance of a commit on the branch | The chief engineer | `cm governance settle` |
| Exception to a scan finding | The security manager | `cm release exception` |
| Confirmation of a release's baseline | The configuration management lead | `cm release confirm` |
| Promotion of a release | The customer | `cm release promote` |
| Control day | The chief engineer | `cm governance control` |
| Safety and security relevance | The responsible engineers | The safety and security lines of the requirement file ATC keeps |

`cm governance approvals` lists the approvals of changes, service changes, transfers, and document revisions, the acceptances of findings and of commits on the branch, and the baselines confirmed, newest first, with who made the latest move of each approved change into the approved state. `cm release status` shows a release's scan exception, its baseline confirmation, and its promotion decision.

### Commands

| Command | Result |
| --- | --- |
| `cm change list` | Shows the integration branch's commits with the status of each. With `--repository <repository>`, shows the named repository's integration branch |
| `cm change show <change-id>` | Shows one change with its pull requests, votes, and commits |

The steps are under Branch List on [Change Control](Change-Control.md).

### Records

Change reads Record's work items, states, commits, and pull requests, and shows its result. A Change command reads the store and leaves it as it was. [Exchanges](../../Reference/Exchanges.md) says who takes the branch check.

## Decisions

### Behavior

Some of the commands record a decision in the store, and the others show what the store has or write it to a file.

- The findings command lists a release's findings, each with its disposition, and the line after the list says whether the release may ship. Findings says what a finding is and how it ends.
- The assign command records a finding's owner and due date. See Due Date.
- The accept command records a named person's acceptance of a finding. See Accepted Finding.
- The control command records the control point from which the rule governs the integration branch. See Control Point under Change Rule. Run as `cm governance control` alone, it shows the branch's policy in effect, a line for each part. See Control Day on [Reports](../../Reference/Reports.md).
- The settle command records an acceptance of flagged commits on the integration branch, and a report period. See Commit Acceptance. See Report Period on [Governance](Governance.md).
- The settled command lists the acceptances, with the disposition of each.
- The close command closes a release whose audit is decided. See Closed Release.
- The measures command counts how a release's commits arrived, how quickly flagged commits were settled, and whether the same departures recur. See Governance Measures on [Reports](../../Reference/Reports.md). With `--trend` it counts the flagged commits and findings across releases. The kit keeps when it first judged each commit flagged, and when it first read it passing after that.
- The decisions command writes the branch's decisions and each release's findings to a file, whose entries [Reports](../../Reference/Reports.md) gives under Decisions File. A build makes a store of its own, so the gate in a build reads those decisions from that file, committed at the top of the repository as `cm-decisions.json`. The gate fails closed. It stops on a file it refuses, and on an accepted commit whose acceptance the file does not give as approved or closed. It stops on a report period that is not approved, and on a closed release whose commit left the branch or whose tag moved.
- The approvals command lists the approvals the store has from the other modules, newest first. It shows who approved a change or a service change. It shows who approved a transfer or a document revision, who accepted a finding, and who approved each acceptance, by its identifier. It shows who confirmed a release's baseline.

#### Repositories Read

The control and settle commands write records for the default repository's integration branch, or for the repository `--repository` names. The close command writes for the repository its tag is in. With several repositories, `cm governance settled` and `cm governance control` alone list each repository under its name, until `--repository` names one. The measures and decisions commands read the default repository's branch, or the one `--repository` names. The findings, assign, and accept commands work out a release's commit findings from the release audit, which judges the release on the integration branch of the repository its tag is in. [Settings File](../../Reference/Settings-File.md) says under Code Repositories Section how the kit judges another repository's commits and how the chief engineer accepts them, and lists the repositories each command reads.

### Baseline

A baseline is a set of approved items at a known point, and an audit checks a baseline against the record. The kit's baseline is a release. A release is marked by a tag, and the tag fixes the commits the release contains. What the baseline should contain is the approved changes, and the release audit compares the two.

The customer's baselines are outside the kit. They change only through the customer's change process, and neither a closed release nor an acceptance the kit records stands in for any part of it. A release audit prepares a release for the customer's audits.

#### Closed Release

A closed release is the team's internal baseline of its development line. The configuration management lead closes a release whose audit is decided, on the chief engineer's decision. See Baseline Audit on [Releases](Releases.md). The findings accepted at its audit become one acceptance.

A closed release is tied to the commit its tag marks. The commits that commit reaches read `closed` where their own status does not pass, so from then on the gate judges only the commits after it. A release audit reads the same after the close as before it.

### Findings

A finding is a commit that a release audit flags, or a difference that the database design audit or design check of the release found. The kit works out the commit findings from the audit each time. It reads the design findings that the last design audit and design check of each database kept for the release. It stores the owner, the due date, and the acceptance of each finding.

The findings stop a release while one is open. `cm governance findings` says so on the line after its table and in its exit code. Where an approved acceptance has an open corrective action, the line `Corrective actions open:` and a table follow that line.

#### Due Date

A finding gets an owner and a due date, which the chief engineer names. A finding that is open after its due date reads `overdue`. The kit counts the days up to the audit's `As of` time, which is the time of the oldest among the latest loads the audit reads, so run the loads to bring that time up to today.

#### Resolved Finding

A finding ends when its cause is fixed. The audit stops flagging the commit, or the next design audit or design check does not find the difference. The next list then shows the finding as `resolved` where it has an owner or an acceptance on record. A fixed finding with neither is off the list, and the record then does not show it was a finding. So record the owner first. See Baseline Audit on [Releases](Releases.md).

#### Accepted Finding

A finding also ends when the chief engineer accepts it for the release, and the lead records the engineer's name and reason. An accepted finding does not stop that release. A flagged commit can instead be accepted on the branch, and the audit of that release and of each later one passes it. See Commit Acceptance.

### Commit Acceptance

An acceptance covers one flagged commit, or the flagged commits of a run. The configuration management lead proposes it, and the chief engineer's disposition approves, defers, disapproves, or closes it.

An acceptance has an identifier and a classification. It gives the justification and the cause. It names a corrective action, with the owner of the action and its due day.

While an approved or closed acceptance covers a commit, the commit reads `accepted`. It passes the branch check, the gate, and each release audit, so each release after it passes it as well. A withdrawal keeps the record. Each release's findings list names the acceptances whose corrective action is open, so each is reviewed once a release.

#### Report Period

A report period is an acceptance whose effectivity is a period ending on a day. Through that day, the gate reports a flagged commit and the build goes on. After it, the gate stops on the commit again. The deployment gate stops in any period. Report Period on [Governance](Governance.md) gives the steps.

### Build Terms

The build pages use these words. This part says what each one is, and why it is there.

#### Build

A build is the server making your program from the code. The server runs it on a computer named a build agent. The steps of a build are in a file in your repository, the pipeline file. A build starts when a developer opens a pull request. Another starts when a reviewer completes it. A build ends as passed or failed.

#### Gate

The gate is one step of a build. It can stop the build.

Your team has a rule. The product owner approves a change before it goes into the program. Most changes follow the rule. A developer opens a pull request, and the pull request names a Feature the product owner approved.

A person can also push a commit straight to the branch and skip the pull request. That commit is unapproved. The build's other steps pass, and the commit is in the program you ship.

The gate stops the build on that commit. It reads the commit the build started from, and the commits under it on the branch. It checks that an approved change is behind every one.

When the check passes for every commit, the gate passes and the build goes on. When it fails for one commit, the gate fails and the build stops. The gate shows the commit it stopped on.

```text
fc265764  L. Park  2026-12-15T03:47:38Z  unauthorized
```

The line says commit `fc265764` is unapproved. A person then decides what to do with that commit. See Deployment Gate on [Pipelines](../../Configuration/Pipelines.md).

#### Evidence File

An evidence file is the gate's written record of one run. It names the commit the build started from, and gives the time of the run. It lists the commits the gate read, with the result for every one. The gate writes one file for one run. The build keeps the file with its other results.

The file is there for an audit. An auditor asks how you know a build was checked. You show the file of that build.

#### Decisions File

A build reads your decisions from the decisions file. Its name is `cm-decisions.json`, and it is at the top of the repository.

You record some decisions in your workspace. One is the control day, the first day the rule applies to a branch. Another is an acceptance, with which the chief engineer passes a commit.

A build runs on the build agent, with a store of its own, apart from your workspace. So a build reads your decisions from this file alone. With the file on the branch, the gate reads a settled commit as settled. Until the file is there, the gate stops on that commit. See Decisions File on [Governance](Governance.md).

#### Release Check

The release check is a step like the gate, in the build of a release. It decides whether the release may ship.

It runs before the build writes a file that ships. It stops the build in two cases. In the first, the release has an open finding. A finding is an unapproved commit in the release. In the second, the release's baseline is still unconfirmed.

So the files you deliver come from a release that is ready.

#### Confirmed Baseline

A baseline is a release at one known point. It has a tag, the commits under the tag, and the approved changes behind them. A confirmed baseline is one a person checked, with every finding settled.

The configuration management lead confirms a baseline with `cm release confirm`. The kit records the confirmation once the findings are settled. The release check reads the confirmation, and the build goes on once it is there. See Baseline Audit on [Releases](Releases.md).

#### Media Build

The media is the set of files you deliver for a release, such as an installer. The media build is the build that writes those files.

It starts when a build engineer pushes a release's tag. It runs the release check first, and writes the media after the check passes. Its steps are in a file of its own, `cm-media.yml`. See Media Build on [Pipelines](../../Configuration/Pipelines.md).

#### Bill Of Materials

A bill of materials is a list of what a release is made of. It names the packages the release is built from, and the files the release delivers. Beside a file is its hash, a short code worked out from the file's contents. A file that changes by one letter gets another hash.

The media build writes the list. A person can then compare a copy of the media with the list, file by file. A changed file shows in that comparison. The short name for the list is SBOM, for software bill of materials.

#### Definition Of Done

The definition of done is a short list of what a change needs before review. The tests pass. The change names its Feature. The developer updated the documents.

The list is in a template file in the repository. When a developer opens a pull request, the server puts the list in the pull request's description. The developer checks the items. The team lead reads them before approving. `cm pipeline audit` reads the checked items and the open items for an audit. See Pull Request Templates on [Pipelines](../../Configuration/Pipelines.md).

### Trace Terms

A team that runs ATC writes these. This part says what each one is, and why the team writes it.

#### Trace

A trace is a written link from one thing to another. A requirement names the requirement above it. The code names the requirement it delivers. A test case names the requirement it tests.

ATC reads the links and checks that the chain is whole. The chain runs from a requirement, to the code, to a test, to the test's result.

The chain is there for an audit. An auditor picks a requirement and asks two questions. Which code delivers it? Which test shows that it works? With the links written, ATC answers both from the files.

#### Requirement

A requirement is one sentence that says what the program shall do. The requirements developer writes it in a requirement file, which is a Markdown file in the repository.

A requirement has a level. ATC has three: system requirement, high level requirement, and low level requirement. A requirement names the one above it as its parent.

A requirement's heading gives its level and its identifier. Its `Trace Parent` line names the requirement one level above.

```markdown
### Low Level Requirement (CR1001-LLR-1)

- `Name` Threat level comparison
- `Relations`
  - `Trace Parent` CR1001-HLR-1
- `Body` The route filter shall drop a route whose threat level exceeds the selected level.
```

This one is `CR1001-LLR-1`. Its parent is `CR1001-HLR-1`. See Requirements on [ATC Artifacts](../../Reference/ATC-Artifacts.md), which gives the other lines.

#### Derived Requirement

Most requirements have a parent. A derived requirement is the top of its own chain.

A team writes one for a need that comes from outside the requirements above it. In the example, a change request states the need. The team writes the requirement from the change request, and says so in the rationale.

A derived requirement has two marks. Its heading starts with the word `Derived`. It has a `Derived Rationale` line, which says why the requirement is there. That line stands in place of the parent.

```markdown
### Derived High Level Requirement (CR1001-HLR-1)

- `Name` Route filter
- `Derived Rationale` Stated by the change request.
- `Body` The planner shall filter routes by the selected threat level.
```

The requirements developer decides which requirements are derived. A trace report lists a requirement with the words `states no parent`. The requirements developer then adds the parent, or marks the requirement as derived and writes its rationale. ATC stops on a derived requirement that lacks the rationale line, with `Missing Derived Rationale`.

An auditor reads the rationale to learn why the team wrote the requirement. See Trace Reports In An Audit, below, and [Trace Reports](Trace-Reports.md).

#### Trace Comment

A trace comment is a comment in the code that names a requirement. The developer puts one before the code that delivers the requirement, and one after it.

```csharp
/// @RequirementSourceStart CR1001-LLR-1
return routeLevel <= selectedLevel;
/// @RequirementSourceEnd CR1001-LLR-1
```

ATC reads the two comments and links the code between them to `CR1001-LLR-1`. That is the link from a requirement to its code. With it, the trace report shows the requirement as coded. See Code And Trace Comment on [Development](Development.md).

#### Test Case

A test case is a file that says how one requirement is tested. It gives the inputs to try and the result to expect. Its `Requirement` line names the requirement.

A test in the code is a test procedure. Its `@testCaseId` comment names the test case. A test run writes a results file, and ATC ties a result to its procedure by the test's name. So ATC shows, for one requirement, the tests that check it and whether they passed. See Test Cases on [ATC Artifacts](../../Reference/ATC-Artifacts.md).

### Checks

The kit runs a check at each point where an unapproved item could get through. The table lists them.

| Check | Command | Question it answers |
| --- | --- | --- |
| Branch check | `cm change list` | Did each commit on the integration branch come from an approved change? |
| Gate | `cm pipeline gate` | Do the commit this build is made from, and each commit of the branch beneath it, have an approved change behind them? |
| Peer review report | `cm status reviews` | Did a person other than the author approve each pull request? |
| Unit test audit | `cm pipeline audit` | Was each merged pull request reviewed by another person and linked to a change? Where you run ATC, did its latest ATC run pass? |
| Release audit | `cm release audit` | Did each commit the release adds come from an approved change? |
| Unimplemented requirements | `cm status unimplemented` | Where you run ATC, does each requirement of the release's build have code? |
| Test trace | `cm status test-trace` | Where you run ATC, does each requirement of the release's build have tests, and did the latest run of each pass? |
| Component list check | `cm excerpt check` | Does each change in the release have its component list? |
| Library check | `cm document verify` | Is each registered document file still the file that was registered? |
| Transfer check | `cm transfer receive` | Did each file arrive on the other network as it left? |
| Site comparison | `cm install compare` | Does each site system run what it should? |
| Release state | `cm release status` | Do the release's scans block it? |
| Media check | `cm release verify` | Is each file on a copy of the media the file that was recorded? |
| Bundle check | `cm document bundles` | Is each delivery bundle still the file that was built? |
| Delivery status | `cm document deliveries` | Is a deliverable overdue? |
| Deliverable evidence | `cm status evidence` | Is one deliverable submitted, registered, intact, and reviewed? |
| Service requests | `cm service requests` | Does each request name a known service, and did the board approve each service change? |
| Support report | `cm service support` | Has a shared service's support ended, or does it end within 90 days, or the count `--days` gives? |

A check exits 1 when it finds a difference, so a pipeline or a scheduled job can stop on it. A check reads the store, so have such a job run the loads first. A check run on the store as the last load left it gives the answer it gave before, and its count of days stops at the loads it reads. The gate and the release audit each write an evidence file. See Evidence under Build Steps on [Change Control](Change-Control.md).

#### Trace Reports In An Audit

The release audit reads the commits and the approvals behind them. The trace reports read ATC's traces. With ATC in use, an audit of a release also asks whether each requirement has code and a passing test, and how each change traces from its change request to its tests. The trace reports of the release answer those questions.

| Question of the audit | Trace report |
| --- | --- |
| Which requirements are still to be coded? | `cm status unimplemented <tag>` |
| Which tests verify each requirement, and did each pass? | `cm status test-trace <tag>` |
| Which requirements and design elements did each change touch, and which pull requests delivered it? | `cm status requirements-trace <tag>` |
| What is the whole chain for each change, from the change request to the tests? | `cm status matrix <tag>` |
| Which paragraph of a specification does each requirement trace up to? | `cm status parents <tag>` |

`<tag>` is the release's tag. Produce the reports when the release's build stored its ATC run. Each writes its tables as CSV files under `output/reports`, with the tag in each file's name. [Trace Reports](Trace-Reports.md) gives the steps.

### Release Readiness

A release is ready on the word of several commands together. The kit shows `The release may ship` for the findings alone. A release is ready when each row of this table reads as the `Ready when` column says. A reading in the `A no` column means the release is not ready.

`cm release status` exits 0 on some readings that leave the release unready, and the last column names them. So read its rows as well as its exit code. `<iteration-path>` is the iteration path of the release's increment, and `<copy-folder>` is the folder or drive the copy of the media is on. `<database>` is the name of a database's `designs` section. The design findings are findings of the release too, so the `cm governance findings` row reads them once the design commands have run.

| Question | Command | Ready when | Unready when | Exit code when unready |
| --- | --- | --- | --- | --- |
| Did each commit come from an approved change, or is each finding settled? | `cm governance findings <tag>` | The line after the table reads `The release may ship` | The line after the table reads `The release may not ship`, while a finding is `open` or `overdue` | 1 |
| Does the release deliver what its increment planned? | `cm release audit <tag> --iteration '<iteration-path>'` | The audit prints its rows and its `Result` line alone, since the release delivers what the increment planned | A `Plan:` line names a planned change the release leaves out, or a change it delivers outside the plan | 1 |
| Do the scans block the release? | `cm release status <tag>` | The `Scans` row reads `clear` or `exception` | The row reads `blocked`, or `not loaded`. `not loaded` means the scans load is yet to run for the release | 1 for `blocked`, and 0 for `not loaded` |
| Is the media recorded? | `cm release status <tag>` | The `Media` row reads `recorded` | The row reads `not recorded`. Run `cm release media` first, so a copy has a record to be checked against | 0 |
| Is the copy that ships the recorded one? | `cm release verify <tag> <copy-folder>` | The `Result` line reads `intact` | The line reads `differs`, or the command stops with `No media is recorded for <tag>` | 1 for `differs`, and 2 for the stop |
| Does each change have its component list? | `cm excerpt check <tag>` | Each row reads `produced` under `Excerpt` | A row reads another value there | 1 |
| Is the baseline confirmed? | `cm release status <tag>` | The `Baseline` row reads `confirmed` | The row reads `not confirmed`, or `withdrawn` where the tag was moved after the confirmation | 1 |
| Did the release declare its problems? | `cm release status <tag>` | The `Problems` row reads `declared` | The row reads `not declared` | 0 |
| Is the promotion decided? | `cm release status <tag>` | The `Promotion` row reads `decided`, and its `Detail` cell gives a decision to promote | The row reads `not decided`. A decision against promotion reads `decided` too, so read the `Detail` cell | 0 |
| Did the release's build pass ATC's quality gates? | `cm release status <tag>`, where you run ATC | The `ATC` row reads `passed`, or `passed with issues` where you accept that | The row reads `failed`, or `not run` | 1 for `failed`, and 0 for `not run` |
| Is the delivered database the one its design describes? | `cm release design-check <tag> --database <database>`, for each database the settings file names | The first line reads that the design and delivered databases are the same, or `cm governance findings <tag>` lists each difference as `accepted` | A difference is not accepted, or the command stops with `No designed reading` or `No delivered reading` | 1 for a difference, and 2 for the stop |
| Did a reviewed change ask for each change of the database's design? | `cm release design-audit <tag> --database <database>`, for each database | The first line ends `0 not requested, 0 not shown`, or `cm governance findings <tag>` lists each of its findings as `accepted` | A finding is not accepted, or the command stops with `No delivered reading` | 1 for a finding, and 2 for the stop |
| Does each requirement of the release's build have a passing test? | `cm status test-trace <tag>`, where you run ATC | Each requirement reads `verified` | A requirement reads `failing` or `unverified`, or the report reads `No build of <tag> has been loaded` | 1 |

A build can read `passed` on the `ATC` row while a requirement reads `failing` or `unverified` in the test trace. See Run Result under ATC Runs on [Change Control](Change-Control.md). Where the pipeline runs the kit's gate after ATC's store step, the row also reads `passed` for a build the gate stopped, and the findings row and the release audit show the stop. [ATC](../../Configuration/ATC.md) puts the gate before the store step.

The kit records a promotion decision only for a confirmed baseline, and it confirms a baseline only while each finding is closed. A finding can still open after the confirmation, such as a difference a design check run after it finds. The `Promotion` row can then read `decided` while the findings row reads `The release may not ship`. When that happens, the configuration management lead tells the chief engineer. See Scans on [Releases](Releases.md).

### Commands

| Command | Result |
| --- | --- |
| `cm governance findings <tag>` | Lists a release's findings, and exits 1 when one is open or overdue |
| `cm governance assign <tag> <commit>` | Records a finding's owner and due date |
| `cm governance accept <tag> <commit>` | Records a person's acceptance of a finding |
| `cm governance control` | Records the day the rule governs the integration branch from, or shows the branch's policy in effect |
| `cm governance settle <commit>` | Proposes an acceptance of a flagged commit or a run, or of a report period, and records its disposition, a changed due day, or its withdrawal |
| `cm governance settled` | Lists the acceptances |
| `cm governance close <tag>` | Closes an audited release |
| `cm governance measures <tag>` | Shows a release's governance measures, or the trend |
| `cm governance decisions` | Writes the file a build reads the decisions from |
| `cm governance approvals` | Lists the approvals the record has |

The steps are under Baseline Audit on [Releases](Releases.md), Control Change, Acceptance, and Report Period on [Governance](Governance.md), Status Reports on [Reports](Reports.md) for the measures, and Decisions File on [Governance](Governance.md), which gives each decision to the builds.

### Records

Governance owns the finding, acceptance, and commit acceptance records, the closed release record, and the commit flag record. It owns the control change record too. It reads Release's audit and its design findings, and for the approvals it reads Release's baseline confirmations and the records of Record, Transfer, and Document. [Records](../../Reference/Records.md) lists the fields. [Exchanges](../../Reference/Exchanges.md) says who accepts a finding.

## Release Kinds

### Behavior

Release reads each tag in the store as a release, and Record's tag load writes the tags. See Tag.

- The list command shows one row for a tag, with its release type and the release before it. See Release Before. The release type comes from the tag's name, by the types in your settings file. See Types In The Settings File.
- The contents command lists the changes a release installs. What a release adds is the commits its tag reaches that the tag of the release before it does not, and the command lists the change behind those commits, with its change request, its state, and its approval.
- The audit command judges those same commits with Change's rule and shows the status of each. It exits 1 when a commit on the branch has a status that does not pass. [Reports](../../Reference/Reports.md) lists the statuses under Branch List. It writes an evidence file and a release audit record, so the result stays with the release. It judges a release on its repository's integration branch. See Off Branch Commits. It refuses, with exit 2, a tag whose repository the settings file does not name, and a tag whose branch has zero commits in the store, as before the branch's first code load. A repository taken out of the settings file keeps the tags it had, so `cm release list` still lists them, and the audit of one of them is refused. [Settings File](../../Reference/Settings-File.md) says under Code Repositories Section what the audit reads for that branch, and [Reports](../../Reference/Reports.md) says under Release Audit how its report names the repository.
- The media command records the files of a release's media with a hash of each.
- The verify command checks a copy of the media against that record.
- The scans command loads the count of findings each scan tool reported, from a sheet a person fills in or from the tool's own SARIF file.
- The exception command records a named person's exception to those findings.
- The promote command records the decision to promote the release.
- The status command shows the release's state, row by row, from its scans and media to its baseline and promotion, and exits 1 while the scans block the release or the baseline is not confirmed. See Release Readiness under Decisions. With the `evidence_store` line of the `atc` section in the settings file, the status command also shows the result of the ATC run of the commit the release is built from, and exits 1 when that run failed.
- The SBOM command, `cm release sbom`, records the software bill of materials the release's media build wrote, from the build or from the file, with its packages, its files, and their hashes, and the security advisories it gives. It compares the packages with those of the release before it and with the CMDB's components and supplied products, and the files with the media record. Software Bill Of Materials on [Release Delivery](Release-Delivery.md) gives the steps.
- The design command reads the design of a database at a release from SQL Server's own list of the database's objects, and keeps it in the store. It reads one side at a time, the design database or the delivered database, as the settings file's `designs` section names them.
- The design check command compares the two readings of a release, keeps each difference as a finding of the release, and exits 1 when they differ, which means the Database Design Description describes another database than the one that ships. Design Comparison on [Database Designs](Database-Designs.md) gives the steps.
- The design audit command compares the delivered database's readings at a release and at the release before. It reads the database scripts of each commit the release audit judges for the release, and credits each difference to the change of the commit whose script asked for it. It keeps each difference that zero scripts asked for, and each script's request missing from the design, as a finding of the release, and exits 1 for either. Design Audit on [Database Designs](Database-Designs.md) gives the steps.

### Tag

The build engineers tag the commit a release is built from. Record's tag load reads the tags of each repository the settings file names. For a tag it writes the commit the tag marks, with the person who tagged it and the time, and the commits the tag reaches, which are the marked commit and the commits before it in history.

A tag stays on its commit, since a release that changes after its audit is not the release that was audited. The load report lists a tag under `Moved tags` where it marks another commit than the one the store has, and where it moved from one repository the settings file names to another. The kit replaces such a tag's row and its commits. The report lists a tag absent from the server once, under `Absent from the server`, and the kit deletes it from the store. The load exits 1 for a moved tag and for an absent one. [Settings File](../../Reference/Settings-File.md) says under Code Repositories Section how the load treats a tag of a repository the settings file does not name.

### Release Kinds

You ship more than one kind of release, and the kind decides who receives it and how much checking it gets. The table gives the usual kinds. Your plan and its contract say which of them it makes.

| Kind | Purpose | Goes to |
| --- | --- | --- |
| Engineering release | A build for integration work, made before the formal tests | The other organizations you exchange software with, and the integration events |
| Post release | The build that passed the formal qualification test, with the planned work of its increment | The customer |
| Final release | The post release with the corrections from the customer's testing that the chief engineer approved | The customer |
| Maintenance release | Fixes for problems reported after a final release | The customer |
| Patch release | A fix on top of a release, for testing outside the team. The version number stays the same | The outside testers |
| Update | Security fixes and other changes installed on a site system on top of its release. The product security engineers build one each month and each quarter, and out of turn when a fix cannot wait | The sites, and the other organizations that run the product |
| Partner release | A post, final, or maintenance release built for one partner country | That partner |

The post, final, and maintenance releases are the formal releases.

#### Tag Forms

The build engineers name a tag in a form that says which kind of release it marks. The forms below are one working set. Your own forms go in the settings file, and the kit reads them from there.

| Kind | Form of the tag's name | Example |
| --- | --- | --- |
| Engineering release | `Release-`, the version, `-ER-B`, and the build number | `Release-1.0.0.06-ER-B4` |
| Post release | `Release-`, a version of four parts, `-FR-B`, and the build number | `Release-1.0.0.05-FR-B5` |
| Final release | `Release-`, a version of three parts that ends in 0, `-FR-B`, and the build number | `Release-1.0.0-FR-B2` |
| Maintenance release | The same form as a final release, with one added to the third part of the version, tagged on the release branch | `Release-1.0.1-FR-B1` |
| Patch release | `Patch-`, the version the patch goes on, `-P`, and the patch's number | `Patch-1.0.0.05-P1` |
| Update | `Update-`, the month or the quarter, letters for the update's kind, `-B`, and the build number | `Update-2026.10-SEC-B1` and `Update-2026.Q4-SEC-B1` |
| Partner release | The formal form, then a hyphen and the partner country's three-letter code | `Release-1.0.0.05-FR-B5-GBR` |

A rebuild of a release gets the next build number and a tag of its own.

A partner release often has the same source code as the release it is built from, with other data. Its tag then marks the same commit as that release's tag, and the kit judges both on the same commits. See Release Before. The media of each is recorded apart, so where their files differ, a copy of one does not pass the check of the other.

#### Types In The Settings File

You state the forms in the `release.types` section of the settings file. A line gives a type's name and a pattern for the tag names of that type. These lines give each form above a type.

```toml
[release.types]
"Maintenance" = "Release-[0-9]+[.][0-9]+[.][1-9][0-9]*-FR-B[0-9]+"
"Engineering" = "Release-.*-ER-B[0-9]+"
"Formal" = "Release-.*-FR-B[0-9]+"
"Partner" = "Release-.*-FR-B[0-9]+-[A-Z]+"
"Patch" = "Patch-.*-P[0-9]+"
"Update" = "Update-.*-B[0-9]+"
```

The kit gives a tag the first type whose pattern fits the tag's whole name. The patterns are regular expressions. [Settings File](../../Reference/Settings-File.md) describes the section.

The post and final releases share the `Formal` line, and the version in the tag's name tells a person which of the two a tag marks. The `Maintenance` line is above the `Formal` line, since a maintenance tag fits both patterns and the line nearer the top decides. `cm release list` shows the type of each tag under `Type`, and exits 1 when a tag's name matches zero lines of the section, which is how a mistyped tag is caught. A type is the name the settings file gives a form, and the kind it stands for is the one the table under Release Kinds gives.

#### Settings Releases

The settings repository follows the same branching and releases as the products. Each change goes into its integration branch, the settings branch, by a pull request, and each merge that changes what the builds install or check is a settings release, marked by an annotated tag such as `Release-CM-Settings-0.22.0-ER-B1`. The tag marks the settings each build checked against from that day, so a past build's settings are the tag before it. The lead tags the merge after a pipeline passes on it, such as Mission-Planning's, since a change to the compliance stage is proven only by a pipeline run after the merge. See Build Check on [Upgrades](../../Maintenance/Upgrades.md).

The settings tags have a type of their own, `Settings`, above the `Engineering` line, since their names fit its pattern too. The type's pattern also fits the tags `settings-1` to `settings-10`, the settings releases made before the settings branch, since `|` between two patterns fits a name either one fits.

```toml
[release.types]
"Settings" = "Release-CM-Settings-.*|settings-[0-9]+"
"Maintenance" = "Release-[0-9]+[.][0-9]+[.][1-9][0-9]*-FR-B[0-9]+"
"Engineering" = "Release-.*-ER-B[0-9]+"
```

The delivery and release quality reports measure product releases, so they leave out the settings repository's tags, and each type only those tags fit.

### Release Before

The kit works out the release before a release from history and from when each tag was made. Among the tags whose commit this release's tag reaches, it takes the nearest one made before this release's tag. A tag made later is passed over, even on an older commit, so a tag added after a release's audit leaves that audit as it was. The kit compares the times in UTC. Where two tags were made in the same second, or either has no time, history alone decides. An annotated tag's time is its tagger's. A lightweight tag records no time of its own, so its time is when the tag load first read it. The kit also passes over a tag on the same commit as this release's tag, since such a tag reaches the same commits as this release. Name another release before it with `--since`. The kit accepts a tag on the same commit there. The release then adds 0 commits. The audit shows `(no rows)` and passes with `commits 0`.

The first tagged release in a history is compared with the start of the repository.

The kit takes the nearest tag whatever its type. A formal release tagged after an engineering release is compared with that engineering release. To see what a formal release adds since the formal release before it, name that release with `--since` on the contents, audit, findings, and component list check commands.

### Off Branch Commits

The audit judges the commits on the integration branch of the repository the release's tag is in. A release tagged on another branch can reach commits made on that branch, such as the merge that brought the work there. The audit lists such a commit with the status `off branch`. It counts those commits apart on its `Result` line and leaves them out of its pass or fail result, so read that count when the release was tagged on another branch.

### Order Of Work

The work for a release runs in this order, from its tag to the sites. The table names the person who does each step and the page with the commands.

| Step | Done by | Page |
| --- | --- | --- |
| Tag the commit the release is built from, on the integration branch | Build engineer | Release Tag on [Releases](Releases.md) |
| Load the tags, and check that the kit read the tag as a release of the right type | Configuration management lead | Release Audit on [Releases](Releases.md) |
| List the changes the release installs, for the person who writes the document that describes the release | Configuration management lead | Release Audit on [Releases](Releases.md) |
| Audit the commits the release adds | Configuration management lead | Release Audit on [Releases](Releases.md) |
| Give each finding of the audit an owner and a due date, and have it fixed or accepted | Configuration management lead, with the chief engineer, who decides | Baseline Audit on [Releases](Releases.md) |
| Confirm the baseline, once the findings say the release may ship | Configuration management lead | Baseline Audit on [Releases](Releases.md) |
| Declare the problems the release ships with, once | Configuration management lead | Known Problems on [Releases](Releases.md) |
| Write the Software Version Description from the records, once the problems are declared and the media is recorded | Configuration management lead | Software Version Description on [Release Delivery](Release-Delivery.md) |
| Review the Software Version Description against the list of changes, the audit, and the findings list, before the description goes with the release | Chief engineer, on the evidence the configuration management lead gives | [Deliverable Evidence](../../Reference/Deliverable-Evidence.md) |
| Check that each change in the release has its component list | Configuration management lead | Excerpt on [Model Excerpts](Model-Excerpts.md) |
| Scan the release, load the results, and record an exception where the security manager grants one | Product security engineer for the scan, configuration management lead for the record | Scans on [Releases](Releases.md) |
| Read the ATC result of the release's commit, where you run ATC | Configuration management lead | ATC Runs on [Change Control](Change-Control.md) |
| Build the media from the tag, in a build that stops while the release may not ship | Build engineers, with the pipeline engineer who sets the build up | [Pipelines](../../Configuration/Pipelines.md) |
| Record the media with a hash of each file, in the release's folder in the definitive media library. The media is the files the release installs from, which the build engineer puts in one folder and names. The task page says what goes in it | Configuration management lead | Media on [Release Delivery](Release-Delivery.md) |
| Install the recorded media on the test suite and verify it, before any copy is made | System verification test team | Media on [Release Delivery](Release-Delivery.md) |
| Build the bundle with the source and its history, where the release is delivered with its source. It goes beside the media folder, not in it | Configuration management lead | Delivery Bundle on [Release Delivery](Release-Delivery.md) |
| Make the zip of the media, write the hash file, make the copies, and check each copy before it ships | Configuration management lead | Media on [Release Delivery](Release-Delivery.md) |
| Move the zip of the media with its hash file, the bundle where there is one, and the release's reports and documents to the network they ship from, with a record on both networks. The release's reports are the reports in `output/reports` with the release's tag in their file names, which are the release contents and the trace reports the configuration management lead produced for that tag | Requester, data transfer agent, and the person who receives the media | Transfer on [Transfers](Transfers.md) |
| Record the documents submitted with the release | Data manager | Deliverables on [Documents](Documents.md) |
| Record the customer's decision to promote the release. The kit refuses it until the baseline is confirmed | Configuration management lead | Promotion on [Releases](Releases.md) |
| Record which release and updates each site system should run | Configuration management lead | Expected Installs on [Sites](Sites.md) |
| Load the installs the sites report, and list the site systems that differ | Configuration management lead | Site Comparison on [Sites](Sites.md) |

Decisions lists, under Release Readiness, what each check has to read before a release ships.

A kind of release takes the steps its purpose needs. The table gives the usual split, and your plan decides.

| Kind | Steps it takes |
| --- | --- |
| Post, final, maintenance, and partner releases | The whole order above |
| Engineering release | The tag, the load, and the list of changes, then the audit of the commits. Where a Software Version Description goes with the release, the chief engineer reviews it on the audit's evidence. The lead records its media in the baseline library. Then the release is moved to the network it ships from |
| Patch release | The tag, the load, and the list of changes, which goes to the outside testers. The lead records its media in the baseline library |
| Update | The build engineer tags it before its build, and the lead records its media. Then it is moved to the sites, and the site steps follow |

### Work Outside The Kit

A release needs these things as well, and you keep them by other means.

| Need | State in the kit |
| --- | --- |
| The document that describes the release | `cm release svd` writes it from the records, the CMDB's values, and the section files you write. The commercial products with their versions are in the CMDB's records and the text of the section files |
| The list of problems open on the day of delivery | `cm release problems <tag>` records it, and the Software Version Description lists it. The customer's own copy of the list is the description that went |
| The list of organizations that receive each kind of release | You keep the list. A transfer record names the people who asked for, read, and approved a move, and not the organization that received it |
| The team lead's approval of an engineering release or a patch | The kit records two approvals of a release, the promotion decision and the scan exception |
| The marking that says which partner may receive a release | Your release authority keeps it |
| A check of the release as built against its documents | Done by hand |
| A check that each database change has a change behind it | A database change is a Feature whose customer change request number is blank, which the product owner approves. Its script is in the repository, and its pull request is judged like other commits. A change made by hand on a database is outside the kit's record |
| The trace from requirements to code and tests for the release | ATC's reports in the evidence store |
| An update of commercial media alone, which the team leaves untagged | The media commands need a tag, so the media records cover tagged releases alone |
| The notice of commercial products in a release whose support ends soon | `cm service support` covers the shared services the team runs, and not the products inside a release |

### Commands

| Command | Result |
| --- | --- |
| `cm release list` | Lists the tags as releases, with their types |
| `cm release contents <tag>` | Lists the changes a release installs since the release before it |
| `cm release audit <tag>` | Judges the commits a release adds, and exits 1 on a failure |
| `cm release media <tag> <media-folder>` | Records a release's media with a hash of each file |
| `cm release verify <tag> <copy-folder>` | Checks a copy of the media against the record |
| `cm release scans <tag> <scans-file>` | Loads a release's scan results |
| `cm release exception <tag>` | Records an exception to the scan findings |
| `cm release promote <tag>` | Records the promotion decision |
| `cm release sbom <tag> [<sbom-file>]` | Records a release's software bill of materials, from its media build or a file |
| `cm release sbom <tag> --compare <base-tag>`, `--check`, or `--media` | Compares the bill of materials with that of the release `--compare` names, with the CMDB, or with the media |
| `cm release status <tag>` | Shows the release's scans, media, bill of materials, and promotion |
| `cm release design <tag> --database <database> --side designed\|delivered` | Reads one side of a database's design and keeps it for the release |
| `cm release design-check <tag> --database <database>` | Compares the design database with the delivered database |
| `cm release design-audit <tag> --database <database>` | Credits each change of a release's database design to the change that asked for it |

Release Tag and Release Audit on [Releases](Releases.md) have the steps from the tag to the audit. Media on [Release Delivery](Release-Delivery.md) has the steps for the media. Scans on [Releases](Releases.md) has the steps for the scans and the decision. [Reports](../../Reference/Reports.md) explains the columns. [Release Files](../../Reference/Release-Files.md) shows the layout of the scans sheet.

### Records

Release owns the records of its audits, of its media and its software bill of materials, and of its database design readings and findings. It also owns the records of the scan results, and of the scan exception and the promotion decision. It owns the evidence files whose names start with `release-audit-`, `design-check-`, or `design-audit-`, and the report files whose names start with `release-contents-`. Record owns the tag and tag commit records, since its loader writes them. [Records](../../Reference/Records.md) lists the fields. [Exchanges](../../Reference/Exchanges.md) says who tags a release and who receives the audit.

The definitive media library, the DML, is the set of folders where the team keeps the controlled copy of each version it delivers and each piece of software it receives. The configuration management lead keeps the DML. Media on [Release Delivery](Release-Delivery.md) puts a release in it, and Receipt on [Transfers](Transfers.md) puts received software in it.

### Tiers

The library has tiers of software configuration management (SCM), and each one has more control than the one below it. The CMDB module's Library Tier lookup names them.

The Developer Storage Area is a developer's own working area, on the developer's computer and in the feature branches. The developer controls it.

The Software Development Library is the integration branch in version control. The development team controls it, and a change reaches it through a pull request.

The SCM Baseline Library has the work products under configuration control, apart from the people who made them. The configuration management lead records each item in it with `cm cmdb library media`, and each promotion between the tiers. See Promotion on Records, in the CMDB module's manual.

The SCM Master Library has the versions the program approved for formal delivery to the customer. The configuration management lead records each such version in it, with `cm cmdb library media`.

The two lower tiers are in version control. The DML is the two upper tiers, and a document library beside them.

### Releases In The Tiers

A version that leaves the team goes into the DML, so the team can say which version each receiver has and check a copy against the record. The release's kind decides its tier. Release Kinds describes the kinds under Release Kinds.

The releases the customer receives go in the master library. Those are the formal releases, which are the post, final, and maintenance releases. The partner releases built from them and the updates the sites install go there too. An engineering release and a patch release leave the team as informal deliveries, and go in the baseline library. Software another organization sent goes in the baseline library too. The DML takes tagged builds alone.

### Folders

The DML has one folder for each product. `<dml-folder>` is the folder of the DML, and `<product>` is the product's short name, both of which the configuration management lead gives. A release's folder is named for its tag, since the kit names each release by its tag and a rebuild gets a tag of its own. The drawing gives the folders, with one release folder shown in full.

```text
<dml-folder>\<product>\
├── scm-master-library\                the SCM Master Library
│   └── <tag>\                         one formal release
│       ├── build\                     the media, which cm release media records
│       ├── <zip-file>                 the zip of build, as it goes to a receiver
│       ├── SHA256SUMS.txt             the hashes of the files that go out
│       ├── <tag>.bundle               the source and its history, where the source is delivered
│       ├── <tag>-lfs.tar              the large files the bundle leaves out, where there are any
│       ├── sbom\                      the software bill of materials the media build wrote
│       ├── docs\                      the documents the release delivers, as they shipped
│       ├── components\                a folder for each component build, named for its version
│       ├── certifications\            the scans, the exceptions, and the accreditation papers
│       ├── reports\                   the release's reports and the audit's evidence files
│       └── release-notes.md
├── scm-baseline-library\              the SCM Baseline Library
│   ├── releases\
│   │   └── <tag>\                     an engineering or patch release, laid out as above
│   └── received\
│       └── <reference>\               one library receipt, named for its reference
├── docs\                              the document library
│   ├── <category>\                    such as specifications, design, configuration, or operations
│   │   ├── current\                   the approved revision of each document
│   │   └── archive\                   the revisions a later revision superseded
│   └── drafts\                        working drafts and the PDFs for review
└── intake\                            the files that wait for their checks
```

The media is the folder `build`, and the kit records its files. A copy goes to a receiver as one zip of that folder, on a CD or by an electronic transfer, with the hash file, the bundle, and the `reports` and `docs` folders beside it. The record keeps the folder and not the zip, since the bill of materials lists the files inside the media and `cm release sbom <tag> --media` compares them with the record.

The bundle and the zip go beside `build`, not in it. The media record lists the media's files alone, so a file added to `build` after the record reads `not listed` when a copy is checked.

### Document Library

A controlled document's drafts go in `drafts`. The board approves a revision, and its file goes in the `current` folder of its category, where the records owner registers it. See Document Revision on [Documents](Documents.md). A release copies the revisions it delivers into its own `docs` folder.

Each revision of a document moves the revision before it from `current` to `archive`. A revision stays in `archive` until the team moves it to long-term storage. The register keeps each file's path, so after a move the records owner writes the file's path in the revisions sheet and loads it again. See Document Revision on [Documents](Documents.md). The kit checks that the file is the one registered, takes the path, and names the revision on the report's `Moved` line.

### Records Of The DML

The CMDB module keeps the records that say what each folder has. A Library Item record names an artifact accepted into the library, with its place and its checksum, and the version or the document it is a copy of. A release's folder is its `Product Suite` item's place. It keeps the result of each intake check, and the person who accepted the item. Its distribution status reads `Held` until the item passes its last check, then `Releasable`, then `Distributed` once a copy has gone, or `Withdrawn`. A document revision's place is its `Document` item's.

A Baseline record names the versions and the documents that make up a baseline, and those files are already in the DML. So the DML keeps a baseline's files in the folders of its releases and documents, and the record names them there. A product baseline's evidence goes in its release's `reports` folder, and the reports of the reviews and audits that approve a baseline go in the document library under `configuration`.

A retired release keeps its folder. Its Version record gets the day it was withdrawn, and its Library Items read `Withdrawn`, so the kits' records of it can still be checked.
