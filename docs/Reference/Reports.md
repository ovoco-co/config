# Reports

A command shows lines or a table for a person. Each time the kit shows is in UTC and ends with a `Z`. Where a report counts days, or says a day is past, it uses the day on the computer's own clock.

With `--json` after `cm`, a command that shows a list, a report, or a load report shows it as JSON for a script. For most tables the names in the JSON are the column names on this page. The table itself is under `rows`, and each line shown around it has a name of its own, such as `as_of` for the `As of` line. Some results use names of their own, among them the record types and the items of a transfer request, so look at one result before you write a script against it. The JSON of the gate has the commit's row, with the flagged rows beneath it and the path of the evidence file.

With `--project <project>` after `cm`, a report reads one project alone. It reads the repositories the app's list names in that project, and their records, such as commits, pull requests, tags, and the decisions of their branches. It reads the work items and iterations under the project's area and iteration paths. A work item whose area path is blank in the store is in each project's report. A report run with `--project` left off covers each repository the app's settings list.

A command that records one decision, and on a real run shows one line, shows that line either way. [Commands](Commands.md) lists the exit codes of each command. The sections follow the modules in the order [Overview](../Introduction/Overview.md) lists them.

## Store Status

`cm record start` shows a line for each part it made. The lines are `Made` and the folder, `Wrote settings.toml`, and `Created record.db with` and the count of record types. Under `Wrote settings.toml` an indented line gives each value written and where it came from: `given`, `the clone's remote`, `the clone's default branch`, `the folder's name`, or `the default`, as in `network: local, the default`. An indented line that starts `manual.` gives each line of the `manual` section. A part the folder had is followed by `kept`. Where the store lacks a table for a record type of the kit, the line `Added`, the count, and `record types to record.db` comes first. Then come `Run cm record resume to see the next step` and, last, the command that fills the manual, as in `Fill the manual: cm record manual` and the kit's `docs` folder. On a folder started with the same values it shows the folder and `is already started; nothing changed`. Where the file states a value otherwise, it shows `settings.toml differs from the values given; nothing changed` and a line for each difference, such as `workspace.network: the file has east, start was given south`. With `--dry-run` each line starts with `Would`, and the last is `Dry run: nothing written`.

`cm record resume` shows a table with a row for each step the folder shows done, with the columns `Step`, `State`, and `Shown by`. `Step` is the step's name, which is its page's title or the heading of its section of the page. `State` is `done`, or `findings` where the step's check found rows for you to act on. `Shown by` says what in the folder shows the step done, and for findings their count and the page. Under the table it shows the next step and the lines this table gives.

| Line | Meaning |
| --- | --- |
| `Next:` | The name of the first step not done |
| `Page:` | The page the step is on, with `under` and its section where the step is one section of the page. Where the filled copy of the manual has the page, its path in that copy follows |
| `Run:` | The command that does the step, with the newest tag filled in for a release step. A value in angle brackets is yours to give. Absent where the step is done on the server's web pages or in a repository |
| `Set <token-variable> first` | The next step reads the server, and `<token-variable>` is unset in this terminal |
| `Not seen from this folder:` | The steps done elsewhere whose result the folder cannot show |
| `Other work in the store:` | The sections of the manual outside the walk that the store has records of, each with its count, and those the settings file names a section for. The walk is the order of steps `cm record resume` checks. See Next Step on [Records](../User-Guide/cm-kit/Records.md). |

With `--run`, it shows `Running:` and the command, then what that command shows.

`cm record restart` shows `Rows to empty:` with a line for each record type that has rows, its name and its count. A record type that keeps a person's decision, which only a person can enter again, has `(a person's decision; no load brings it back)` after its count. `Output to empty:` names the output folder, with a line for each entry in it, and a folder's count of files. `Kept:` lists `settings.toml` and the other entries the command keeps, with `cm-decisions.json` marked `(the gate reads it into the store)`. Then it asks. After `yes` it shows `Emptied`, the count of record types, and the output folder, then `Next:` and `Page:` with the first page to do again. A file it could not remove is on a line of its own that starts `Could not remove`. On a folder that a restart emptied already, it shows `Nothing to empty in` and the folder. With `--dry-run` the last line is `Dry run: nothing emptied`.

`cm record create` shows `Created record.db with`, then the count of record types. Run on a store that exists, it shows `record.db exists; nothing changed`, or `record.db exists; added` with the count of record types and of columns it added. After a migration that only adds, run on a store that had each of its tables and columns already, it shows `record.db exists; brought forward`. After either line, `Backed up to` names the folder the store was copied into first. Where a migration waits to change the store's keys, the last line is `A migration waits to change the store's keys. Run cm workspace upgrade --dry-run, then cm workspace upgrade`.

`cm record status` shows one row for a record type, with the columns `Record type` and `Rows`. With `--project <project>` before the module, it counts that project's records alone.

`cm record join <project-workspace>` shows a line for each record type it read, such as `control_change: 1 copied, 0 already present`. Then comes `Left out:` with the record type and the key of each record it left out, and `Evidence:` with the evidence file. A dry run ends with `Dry run: nothing written`. `cm record types` shows one row for a field of a record type, with the columns `Record type`, `Field`, `Type`, and `Description`. [Records](Records.md) is the same list as a page.

## Workspace Upgrade

`cm workspace upgrade` shows `Backed up to` and the backup folder, such as `<workspace-folder>\backups\20261116-093005`. A line for each migration it ran follows, such as `Ran migration 2, later keys`, with the count of keys it changed where it changed any. A line `Added table` or `Added column` follows for each table or column it added, then `record.db is format` with the store's format. Where it changed the pin, the last line is `Pinned cm-kit`, the version, and `in workspace.toml`, then `from` and the version before where there was one. When the store and the pin are current, it shows `record.db is format`, the format, and `the latest; nothing to upgrade`.

With `--dry-run` the first line is `record.db is format`, the store's format, then `cm-kit writes format` and the kit's. A line `Would run migration` follows for each migration, with its number, its name, and `which only adds` or `which changes tables`. A line `Would add table` or `Would add column` follows for each one, and `Would pin cm-kit` for the pin. The last line is `Dry run: nothing changed. Run cm workspace upgrade to make these changes`.

With `--kit`, a first line `Built`, the environment's folder, and `with cm-kit` and the version shows where the kit built the environment. The lines after it are that version's upgrade.

## Workspace Environment

`cm workspace environment` shows `Built`, the environment's folder, `with cm-kit` and the version, each module package it installed beside the kit, and `from` with the wheel folder. Where the environment was built before, the first line is the folder, then `is built with cm-kit` and the version. The next line is `Each installed wheel matches its copy in` and the wheel folder. Where a wheel differs, a line names it instead, with its version and `changed` and the files that differ, or `not in the folder`.

`cm workspace wheels` shows `Folder:` and each wheel folder, then a line for each wheel. A wheel to delete reads `unused`. A wheel to keep reads `kept` with its reason: `newest`, `pinned by` and what pins it, or `required by` and the wheel that needs it. The last line is `Would delete` with the count and `Run with --delete to delete them`, or with `--delete`, `Deleted` and the count.

## Load Report

`cm record load work-items` and `cm record load code` show this report. The kit also writes it to `output/reports/<loader>-<time>.json`, where `<loader>` is `work-items` or `code` and `<time>` is when the load ran. Each load of a sheet writes its report there too, under its own loader's name. A dry run shows its report on the screen alone. The scans load is the exception, and shows its report on the screen alone too. So does the load of a sheet that a skipped row stopped.

The expected, services, submissions, scans, map, and interfaces sheets are loaded whole, or left as they were, and so is the CDRL list. A report of such a sheet with a skipped row has the line `Nothing written: correct the skipped rows and load the sheet again`, or on a dry run `A real run would write nothing: correct the skipped rows first`, in place of the `Kept` line. The expected and services reports then leave out their `Added`, `Changed`, `Removed`, and `Unchanged` lines too. The store is then as it was.

| Line | Meaning |
| --- | --- |
| `Load <loader>, <start> to <end>` | The loader that ran, with the times it started and ended |
| `Dry run: nothing written` | Present on a dry run. The store is unchanged |
| `Read` | What the server returned. The work item load counts work items by type, and the project's iterations as `iteration`. Where the settings file names a field for the load to read, such as the `requirement_field` line of the `atc` section, the line ends with `work_item_field` and the count of field values the server returned. The code load counts commits and pull requests, as in `commit 13, pull_request 4`. Its pull request figure is one count of the active, the completed, and the abandoned pull requests into the integration branch. Where a control commit is recorded for the branch, the line has `converted_commit` too, with the count of commits the control commit reaches, and 0 where the server does not list that commit on the branch. Where the settings file names another repository under `code.repositories`, the line counts each repository apart, as `commit in <repository> 13, pull_request in <repository> 4`. It shows `converted_commit in <repository>` for a repository whose branch has a recorded control commit |
| `New` | The rows written to each table. A table reads 0 when the store had each fact the server gave for it. `work_item_field` counts the field values the store lacked, so it is above 0 on the first load after a field's line is added and on a load after a value changed on the server. `iteration` counts the iterations the store lacked. On a work item load with `--reload`, `filled` counts the revisions the store had whose values the load filled. The work item load also writes each type's states with their categories, which this line does not count |
| `Parents absent from the store` | Work items whose parent is missing from the store, or `none` |
| `Absent from the server` | Work items in the store that the server did not return, or `none` |
| `States the server no longer lists` | Present where the store has a category for a state that the type's list on the server dropped, each as `<type>: <state>`. The store keeps the category it had |

The work item load exits 1 when the `Parents absent from the store` line or the `Absent from the server` line names a work item, or a `States the server no longer lists` line names a state. A parent can be missing when it is in another project. A work item can be absent from the server when it was deleted or moved there.

## Tag Load Report

`cm record load tags` shows this report and writes it to `output/reports/tags-<time>.json`.

| Line | Meaning |
| --- | --- |
| `Load tags, <start> to <end>` | The times the load started and ended |
| `Dry run: nothing written` | Present on a dry run. The store is unchanged |
| `Read` | The count of tags the server returned. Where the settings file names another repository, the line counts each repository apart, as `tag in <repository> 3` |
| `New` | The count of tags the store did not have, and of rows written for the commits that added and moved tags reach |
| `Moved tags` | Tags that mark another commit than when they were loaded, or that the load read from another repository the settings file names, or `none`. The kit replaces the tag's row and its commits. [Settings File](Settings-File.md) says under Code Repositories Section how the load treats a tag of a repository the settings file does not name |
| `Absent from the server` | Tags in the store that the server did not return, or `none`. The kit deletes such a tag from the store, so the next load does not list it again |

The load exits 1 when the `Moved tags` line or the `Absent from the server` line names a tag.

## People Load Report

`cm record load people` shows this report and writes it to `output/reports/people-<time>.json`. [People Sync](../Maintenance/People-Sync.md) says what to do with each line.

| Line | Meaning |
| --- | --- |
| `Load people, <start> to <end>` | The times the load started and ended |
| `Dry run: nothing written` | Present on a dry run. The store is unchanged |
| `Read` | The count of the project's groups, as `group`. The count of accounts that are a direct member of one, as `account`. The count of pairs of an account and a group, as `membership` |
| `Added`, then a count | The accounts the store did not have. A line for each follows, with the account's unique name, its display name in brackets, and its groups. The first load lists each account here |
| `Changed`, then a count | The accounts whose groups or display name differ from the store's. A line for each follows, with `joined` and the groups it is in and was not, `left` and the groups it was in and is not, and `display name was` with the name before the change |
| `No longer on the server`, then a count | The accounts the store had that the project's groups on the server dropped. A line for each follows, with `was in` and the groups the store had. The kit deletes such an account from the store, so it is on this one load's list alone |

With `--json` the report has the lists `added`, `changed`, and `absent`. An item of `added` or `absent` has `unique_name`, `display_name`, and `groups`. An item of `changed` has `unique_name`, `display_name`, `was_display_name`, `joined`, and `left`.

The load exits 0 whatever the report names.

## Objectives Load Report

`cm record load objectives` shows this report.

| Line | Meaning |
| --- | --- |
| `Load objectives from`, then the sheet and the time | The sheet read, and the time the load gives each row it writes |
| `Dry run: nothing written` | Present on a dry run. The store is unchanged |
| `Read`, then each increment with a count | The objectives read for each increment |
| `Skipped line`, then a line and a fault | A row the load skipped, and why. One line for each |
| `Nothing written: correct the skipped rows and load the sheet again` | Present where a row was skipped. The store is unchanged |

The load exits 1 when it skipped a row.

## Files Load Report

`cm record load files` shows this report. It also writes the report to `output/reports/files-<time>.json`.

| Line | Meaning |
| --- | --- |
| `Load files, <start> to <end>` | The times the load started and ended |
| `Dry run: nothing written` | Present on a dry run. The store is unchanged |
| `Read` | The count of commits on the integration branch in the store |
| `New` | The count of commits read in this load, and of files written for them |
| `Counted` | Present where the repository's table under `code.repositories` has a `clone` line. The count of commits whose line counts the load read from the clone in this load. It counts those it read in this load and those a load before it read with the counts left out |
| `Not counted` | Present with `Counted`. Each commit the clone did not have and could not fetch from the server, by its id, or `none` |

## Field List

`cm record fields` shows a row for each field of the work item type, with the columns `Field`, `Reference name`, and `Allowed values`, by the field's name. `Allowed values` has the values a field with a fixed list takes, divided by semicolons, and is blank for a field that takes free text.

## Record Lookup

`cm record find` shows one line for each record the checksum matches. The line gives the kind of record, then the record, such as `document revision SDD rev C`, `submission CDRL A001 due 2026-11-01`, `transfer item north-3 report.pdf (before crossing)`, or `ATC run <run-folder>: reports/r.html`. For a checksum outside the store's records, it shows the checksum and `matches no record`.

## Model Files

`cm record model` shows the paths of the files it wrote under `output/cameo`.

| File | Columns | Rows |
| --- | --- | --- |
| `elements.csv` | `Kind`, `Name`, `View` | One for a capability, a module, or a record type. For a module, `View` names the framework view the module creates. For a record type it reads `Rs-If Resources Information Model`, and for a capability it is blank |
| `relations.csv` | `From`, `Relation`, `To` | One for a module and the capability it serves, and one for a module and a record type it owns |
| `model.xmi` | A UML file, in place of columns | The same elements and relations as packages, with a record type's fields as attributes. Model Export on [Records](../User-Guide/cm-kit/Records.md) describes it |

## Record Export

`cm record export` shows one row for a file it wrote, with the columns `Record type`, `File`, and `Rows`, then `Wrote` and the path of the manifest. With `--json` it shows the manifest. [Record Export Files](Record-Export-Files.md) shows the files.

## Manual Fill Report

`cm record manual` shows this report.

| Line | Meaning |
| --- | --- |
| `No settings file in` | The workspace folder, for a folder that lacks `settings.toml`, then `filled from the default folder layout`. The line shows on such a fill alone |
| `Manual filled` | The count of pages copied, and of blocks shown again with your values |
| `Values unused` | The lines of the `manual` section that the pages' placeholders leave unused, or `none` |
| `A settings line would fill` | Each placeholder left that a line of the settings file would fill, with the line, or `none` |
| `Lines with several entries` | Each line of the settings file with several entries whose placeholder is left, with the entries, since a command takes one of them, or `none` |
| `For the PowerShell blocks` | Each placeholder left in the PowerShell blocks alone, since its value is a Linux path, with the `manual.powershell` line that gives the Windows value, or `none` |
| `The reader's` | The placeholders that the settings files leave unfilled, or `none` |
| `Folder` | The folder the copy is in |

The command exits 1 when the `Values unused` line names a line.

## Conversion Report

`cm intake convert` shows this report. Its first line reads `Convert change requests`, and a dry run adds the line `Dry run: nothing written`.

| Line | Meaning |
| --- | --- |
| `Converted` | The numbers of the change requests recorded or updated in this run |
| `Unchanged` | The numbers of the change requests that the store had with the same content |
| `Skipped` | The documents left out for a fault, with the reason for each in brackets |
| `Other types` | The documents whose type is another one than the `export_type` line names, with the type in brackets. They are left out on purpose |
| `Unresolved references` | The numbers of the change requests whose requirement reference is blank |

A document is skipped for one of these reasons.

| Reason | Meaning |
| --- | --- |
| `no field table` | The document lacks a table of fields |
| `type absent` | The document's field table leaves the `Type` value blank. A document of another type is on the `Other types` line instead |
| `no`, then a field name | The document lacks the field that has the change request's number |
| `duplicate of`, then a number | A document read before it in the folder has the same number |
| The name of the number field, the number, and `cannot name a file` | The number has a character a filename cannot have, such as a slash |
| `not UTF-8 text` | The document is saved in another encoding |
| The name of the field `category_field` names, a value in quotation marks, and `is in no line of intake.categories` | The settings file has the `intake.categories` section, and its lines leave out the document's CR Type. Add the line, and convert again |

The command exits 1 when the `Skipped` or `Unresolved references` line lists an item.

## Create Report

`cm intake create` shows the line `Create Features`, which on a dry run ends with `(dry run, nothing sent)`. Then it shows one line for a change request. The line starts with the change request's number.

| Word on the line | Meaning |
| --- | --- |
| `created`, then an id | The kit made the Feature, and this is its id |
| `found`, then an id | A Feature on the server had the number, and the kit recorded its id |
| `to create` | A dry run. The real run would make the Feature |
| `refused`, then a reason in brackets | The server refused the Feature and gave this reason |
| `branch created` | The kit made the feature branch |
| `branch found` | The feature branch was there |
| `branch refused` | The server refused the feature branch |
| `branch to create` | A dry run. The real run would make the feature branch |
| `its work is on`, then a repository, then `run with --repository` and its name | The conversion recorded the change request as work on that repository, so the kit skipped the branch. Run the command again with `--repository` and that name |
| `absent fields`, then names | Export fields that the settings file maps and the document lacks |
| `skipped (no category)` | The settings file has the `intake.categories` section, and the change request's CR Type is outside it, so the kit skipped its Feature. Add the line for its CR Type, and convert the export again |

The command exits 2 when a line reads `refused` or `branch refused`, and 1 when a line reads `skipped`. Before the first conversion, it shows `No change request in the store; run cm intake convert`.

The command stops before its report when a line of the settings file's `intake.fields` section names a server field that is not the reference name of a field on the Feature type. It shows a message for each such line on standard error and exits 2, on a dry run and on a real run. A message starts `Settings file intake.fields`, then has the line and what is wrong with its value. [Settings File](Settings-File.md) lists the messages under Intake Fields Section.

## Change Request List

`cm intake list` shows one row for a change request.

| Column | Contents |
| --- | --- |
| `Number` | The change request's number |
| `Title` | The title from the export |
| `Feature` | The Feature's id. Blank until `cm intake create` has run |
| `State` | The Feature's latest state in the store |
| `Approved by` | The person who moved the Feature into the approved state. Blank for a Feature whose approval ended or is still to come |
| `Approved at` | The time of that move |
| `Requirement file` | `found` or `missing`, for ATC's file in the folder the `atc.requirements` line names. The file's name is the document's `Formal Number`, or the key on its title line where the Formal Number is blank, then `.req.md`. The list has this column where the settings file has that line |

## Branch List

`cm change list` shows one row for a commit on the default repository's integration branch, newest first. With `--repository <repository>`, it shows the rows of that repository's integration branch, each commit judged by that repository's pull requests.

| Column | Contents |
| --- | --- |
| `Commit` | The first eight characters of the commit's id |
| `Author` | The commit's author. The person who pushed the commit can be another, and the server's Pushes page for the branch names that person |
| `Date` | The commit's date |
| `Pull request` | The id of the completed pull request that brought the commit. Blank for a commit pushed straight to the branch |
| `Change` | The id of the change the pull request leads to |
| `Type` | `Feature` or `Bug` |
| `Title` | The change's title. The table shortens a long title and ends it with three dots. `--json` shows it whole |
| `State` | The change's latest state. It can be a state after the approved one, such as `Active`, on a row that reads `authorized`, since an approval stands from the move into the approved state and through the states that follow. Rule on [Change Control](../User-Guide/cm-kit/Change-Control.md) explains it under Change Approval |
| `Approved by` | The person who approved the change. Blank for an unapproved change |
| `Approved at` | The time of the approval |
| `Status` | The kit's verdict on the commit, from the next table |

| Status | Meaning |
| --- | --- |
| `authorized` | A completed pull request ties the commit to a change whose approval stands. It passes |
| `bypassed` | The pull request was completed with the branch policies bypassed, and the commit's change is unapproved or missing. It does not pass |
| `accepted` | A named person accepted the commit as it is, with `cm governance settle`. It passes. The row reads `authorized` once the commit's change is approved. The row keeps the pull request and the change the rule found |
| `before control` | The commit was authored before the day the rule began to govern the branch. It passes. The row keeps the pull request and the change the rule found |
| `converted` | The commit is one the branch's control commit reaches, from the history converted from Subversion. It passes |
| `promotion` | The commit merges a promotion. A promotion is a pull request into a release branch, from the integration branch or another release branch. It passes. See Release And Protected Branches on [Change Control](../User-Guide/cm-kit/Change-Control.md) |
| `closed` | The newest closed release reaches the commit, and its own status does not pass. It passes. See Closed Release |
| `unapproved` | The commit's change is still to be approved, or its approval ended. The change is still short of the approved state, it was sent back after the move, or a person off the `approvers` line approved it. It does not pass |
| `unlinked` | The pull request's linked work items lead up to neither a Feature nor a Bug at the top of its tree. It does not pass |
| `unauthorized` | The commit reached the branch by a direct push, outside a completed pull request. It does not pass |

The command exits 1 when a row has a status that does not pass.

A commit merged before its change was approved reads `authorized` once the change is approved, and the `Approved at` column gives the time of the approval. [Limits](../Introduction/Limits.md) says under Rule that an approval counts whenever it is given.

## Change Detail

`cm change show <change-id>` shows these lines.

| Line | Contents |
| --- | --- |
| First line | The change's id, type, and state, then its title |
| `Pull request`, then an id | A pull request tied to the change, with the work item it links, the person who completed it, and the time. The line has the pull request's status before the word `by`, such as `completed`, and `policy bypassed` where it was completed that way |
| `vote`, indented | A reviewer's vote on that pull request |
| `commit`, indented | A commit that pull request brought |
| `No completed pull request is tied to it` | Present when each pull request of the change is active or abandoned |
| `Files:` | Present when the change's commits on the integration branch altered a file. Each line after it gives the kind of change, such as `add`, `edit`, `delete`, or `rename`, the file's path, and `in` and the commit that made that change. A file appears once, with its latest change, and a renamed file appears under each path |
| `Files not read for commit`, then a commit | A commit of the change on the integration branch whose files `cm record load files` has not read, or a hotfix's commit on the release branch, whose files the load reads once it is merged back. Run that load, then show the change again |

The server records a vote as a number.

| Vote | Meaning |
| --- | --- |
| 10 | Approved |
| 5 | Approved with suggestions |
| 0 | No vote |
| -5 | Waiting for the author |
| -10 | Rejected |

## Gate Verdict

`cm pipeline gate` shows the commit's row in the layout of the branch list. For a commit on a release branch or a protected branch, a line `Branch:` follows with the branch and `release branch` or `protected branch`. Where a commit of the branch beneath it is flagged, it shows `Flagged commits beneath it:` and a row for each such commit, in the same layout. The last line starts with `Evidence:` and gives the path of the evidence file. With `--json` it shows the commit's row with more entries: `Flagged` with the flagged rows, `Branch` with the commit's branch, and `Evidence` with the path. Rule on [Change Control](../User-Guide/cm-kit/Change-Control.md) describes the file.

## Release Check

`cm pipeline release-check` shows `Release check of`, the tag, and the release it compares with, then a row for each finding in the layout of the findings list, or `No finding`. A `Baseline:` line follows, `confirmed by` with the person and the time, or `not confirmed` or `withdrawn`. Where the folder has a decisions file, a `Decisions:` line names what it read. The next line is the verdict: `The release may ship`, `The release may not ship:` with the count of findings open or overdue, or `The baseline is not confirmed; the release may not ship`. The last line starts with `Evidence:` and gives the path of the evidence file, `release-check-<tag>-<time>-<run>.json`, with the findings, the confirmation, and the verdict.

`cm pipeline decisions` shows `Took cm-decisions.json from`, the integration branch, `of`, and the repository. For an integration branch that lacks the decisions file, it shows the branch, `of`, the repository, and `has no cm-decisions.json`.

## Link Result

`cm pipeline link` shows one line.

| Line | Meaning |
| --- | --- |
| `Pull request <id> linked to <work-item>`, then the type in brackets | The step added the link |
| `Pull request <id> is linked to <work-item> already` | The link was there, and the step kept it as the one link |
| `Pull request <id> is linked to <work-item> by hand; its change is <change-id>` | A person linked the pull request to work under a change |
| `Would link pull request <id> to <work-item>` | A dry run. The real run would add the link |
| `Branch <name> names no work item` | The source branch has a name other than a work item's id, and the pull request still lacks a link to work under a change |
| `<id> is a <type>; its change is <change-id>; link the pull request by hand` | The source branch is named by work under a change, and the pull request still lacks a link |

## Settings Audit

`cm settings check` shows `No fault: each repository's settings agree with the app's`, or a table with the columns `Repository`, `Fault`, `Line`, and `Detail`, a row for each fault. A fault the app's file lists reads its kind and `(expected)`. A table `Workspaces:` follows, with the columns `Workspace`, `Folder`, `Kit`, and `Environment`. The last line is `Evidence:` and the path of the file it wrote. With `--json` it shows the faults and the exit code.

## Joined Settings

`cm settings show` shows `Repository:` and the name, then `Layout: joined` or `Layout: single file`. A table follows with the columns `Line`, `Value`, and `File`. Last come `Branch policies:` and each policy's lines, or the line `Branch policies: none; the repository has no cm-repository.toml`. With `--json` it shows the same values as JSON.

## Policy Check

`cm pipeline ready` shows the repository, its integration branch, the last build with its number, result, and finish time, the first failed step, the number of flagged commits with a line for each, the Feature and its state where `--feature` names one, and `Ready`, then `yes` or `no`.

`cm pipeline definitions` shows a row for each pipeline that runs ATC, with the columns `Project`, `Definition`, `Repository`, `File`, `Pin`, `Stage`, `Listed`, and `Note`.

`cm pipeline policies` shows a first line with the time it read the server, then a row for each stated policy of each repository, then a row for each other policy on the repository's integration branch, and the path of the evidence file. A row `Gate step` reads the gate step of the repository's pipeline file on the integration branch. A row `Gate step on`, then a branch, reads it on a release branch or a protected branch the server has. With `--write`, a policy it added reads `added`. With the app's settings file, the last rows are the settings repository's. One reads its required reviewer, the configuration management group. The row `Required template` reads the check that makes each pipeline that reads the settings extend the compliance stage, on the settings repository's version line. A pipeline file that extends the stage reads `present` in its `Gate step` row.

`cm pipeline create` shows a row for the pipeline, a row for its trigger, named `Trigger from the file`, and a row for its right to use the agent pool, each with its result and, where it differs, what differs.

`cm project setup` shows a first line with the process and the projects on it, then a row for each item the settings file needs. The Type column names the work item type the item is on. The Item column names the state, field, or rule. The Result column reads `present`, `absent`, `different`, or `added`, and the Detail column says what differs or what to make first.

A Groups table follows, with the columns Group, Item, Result, and Detail. Its Item column reads `Group` for the group itself and `Member of Contributors` for its membership of the project's Contributors group. Then comes a Repository permissions table, with the columns Repository, Holder, Permission, Result, and Detail. The Holder column names the group or person, and the Permission column the permission as the repository's Security page names it, such as `Create tag`. A row that reads `held` names a holder of a right that bypasses the branch policies, and does not fail the check. With `--json`, the rows are under `groups` and `permissions` beside the process's `rows`.

| Column | Contents |
| --- | --- |
| `Repository` | The repository whose integration branch the row is for |
| `Policy` | The policy's type as the server names it, such as `Minimum number of reviewers`. For a build, the pipeline's name follows, and for a required reviewer, the group's name. On a `not stated` row, the pipeline's name or the policy's groups follow as the server names them |
| `Result` | `present`, `absent`, `different`, or `not stated`. See the next table. |
| `Detail` | For `different`, each setting that differs, by the server's name for it, with its value on the server and in the settings file, joined by `; `. [Settings File](Settings-File.md) says under Policies Section which line each name is. For `not stated`, the policy's number on the server |

| Result | Meaning |
| --- | --- |
| `present` | A policy of the type covers the branch, is on, blocks completion, and has each setting the settings file states |
| `absent` | The branch's policies leave out that type. For a build or a required reviewer, the branch's policies of that type leave out the pipeline or the group |
| `different` | Such a policy covers the branch, but a setting differs, or the policy is off, `isEnabled false`, or does not block completion, `isBlocking false` |
| `not stated` | A policy on the branch that the `policies` section leaves out. It leaves the exit code as it is |

The evidence file in `output/evidence` is named `policies-`, then the time. It has the workspace's name and network, the time the server was read, the rows, and the exit code.

## Unit Test Audit

`cm pipeline audit` shows a first line with the time of the code load, then one row for a completed pull request into the integration branch, newest first, and the path of the CSV file. The code load also reads the active and the abandoned pull requests into that branch, and the audit lists completed ones alone. `cm change show` lists such a pull request under its change, with its status.

| Column | Contents |
| --- | --- |
| `Pull request` | The pull request's id |
| `Title` | Its title |
| `Change` | The change its linked work items lead to |
| `Completed by` | The person who completed it |
| `Approvals` | The count of approving votes from people other than the one who opened it |
| `Approvers` | Each person who approved, by name, with `team lead` or `project lead` in parentheses where their vote counted for the group the settings file's `team_lead_group` or `project_lead_group` line names. The author is named where the author approved, and the `Approvals` count and the findings leave that approval out |
| `Finding` | Each finding the pull request has, joined by `; `, in the order the next table gives. Blank for a pull request that passes |
| `ATC` | Present where the settings file has the `evidence_store` line of the `atc` section, before `Finding`. The result of the pull request's latest ATC run, `passed`, `passed with issues`, or `failed`, or `none` |

| Finding | Meaning |
| --- | --- |
| `no commit brought` | The server completed it with 0 commits brought, so the integration branch stayed as it was. This is the row's one finding |
| `policies bypassed` | The pull request was completed with its branch policies bypassed |
| `no change linked` | Its linked work items lead up to work items outside the change types |
| `more than one change:`, then ids | Its linked work items lead to more than one change, each named |
| `self-approved` | Only the person who opened it approved it |
| `no approval` | Each reviewer's vote is waiting, rejected, or not cast |
| `team lead approval missing` | The approvals that counted for the team lead group came from its author alone, or the group is still to vote |
| `project lead approval missing` | The approvals that counted for the project lead group came from its author alone, or the group is still to vote |
| `approval before the last push` | A team lead's or project lead's approval was given before the last push to the pull request, so it does not cover the last push's changes |
| `definition of done items open` | Its description's definition of done has an item not checked |
| `unit test evidence missing` | The checked items of its definition of done leave out the settings file's `unit_test_evidence` words, `unit test` unless the line names others |
| `ATC gates failed` | Its latest ATC run failed |
| `no ATC run` | The store lacks an ATC run of its build. The audit skips this finding for a repository whose table has `atc = false` |

Under the table, `Not completed:` gives the count of pull requests into the integration branch that are active and the count that were abandoned, where the store has one. The JSON form has the line under `notes`.

The findings from `more than one change` to `unit test evidence missing` come from the pull request's pushes and description, which the code load reads. A row has them once a code load has read the pull request's pushes and description, and lacks them until that load.

The audit reads the build's result, and leaves the tests to ATC. `passed` means the build job that ran ATC succeeded, and ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) says under Run Result what that does and does not show.

## ATC Collection Report

`cm pipeline collect` shows this report. It also writes the report to `output/reports/collect-<time>.json`, where `<time>` is when the collect ran. A dry run shows its report on the screen alone.

| Line | Meaning |
| --- | --- |
| `Collect ATC runs`, then a time | When the collection ran |
| `Dry run: nothing written` | Present on a dry run. The store is unchanged |
| `Read` | The count of run records under the evidence store |
| `New` | The count of runs written |
| `Already loaded` | The count of runs the store had, by the run's folder, or by its project, repository, build, and attempt where its folder under the evidence store changed. Such a run takes the folder it has under the evidence store |
| `Another project's` | Present where the evidence store has runs of a project other than the settings file's. Their count. They are not written |
| `Another project's removed` | Present where the store had runs of another project from a collect before this one. Their count. The collect takes them and their evidence out of the store |
| `Read again` | Present with `--reload`. The count of runs the store had evidence of, whose evidence this collect read again. The rows it read take the place of the run's stored rows |
| `Skipped` | Each file named `run.json` whose content is outside the run record's form, by its path under the evidence store, or `none` |
| `No bundle file` | Present when a run's folder lacks its bundle file. Each such run, by its folder under the evidence store. Its run record is collected, and its evidence stays out of the store |
| `Refused` | Present when a run's evidence was refused. Each such run with the reason. The collect writes its run record and leaves its evidence out |

Under those lines the report has a block for each run whose evidence this collect wrote, or on a dry run would write. A run whose evidence the store has already is skipped, and the report leaves it out. With `--reload` each stored run is read again and has a block. On a reload, a run that is refused or has lost its bundle file keeps the rows the store had for it.

| Line | Meaning |
| --- | --- |
| `Evidence of`, then a folder | The run, by its folder under the evidence store |
| `Written` | The count of rows of each kind. [Records](Records.md) lists the record type of each. `measures` is the count of the run's measures, which the paragraph after this table explains |
| `Verification` | The records of the verification export, counted four ways. `verified` names a requirement and a test case. `requirements with no test case` names a requirement alone. `tests with no requirement` names a test alone, or a test whose requirement ATC did not find. `records with no requirement and no test` names a design element alone |
| `Design` | The records of the design trace. `traced` ties a requirement to a design element. `orphan` names a requirement that ATC did not find. `unpopulated` is a design element whose requirement is blank. `derived` is a design element ATC marks as derived, so its blank requirement is expected |
| `Implementation records with a design element and no requirement` | The count of such records whose source path is blank too. They implement a design element alone |
| `Parents that name no listed specification` | The count of parents outside the prefixes of the `atc.specifications` section of the settings file. A parent that is another requirement is counted here |
| `Requirements that name no parent` | The count of requirements whose parent is blank in ATC's requirements export. A system requirement is counted here, and so is a derived requirement. Each has one row among the `requirement parents` on the `Written` line, with a blank parent. So `requirement parents`, less this count and the count on the line above, is the count of parents that belong to a listed specification |
| `Export kinds not loaded` | The kinds of export file in the run that the kit skips, or `none` |
| `Exports with no row that has a field the kit reads` | Each export kind and field that the kit reads and that the run's records leave out, or `none`. A name here means ATC wrote that export in another form |
| `Rows whose commit the store does not have` | The count of source trace and authorship rows whose commit the code load has not read. For the build of a pull request a count above 0 is expected. That run examined the merge the server made to try the pull request, and that commit stays off the integration branch, which is the branch the code load reads. For a build of the integration branch a count above 0 means the code load is behind the build. Run `cm record load code`. The rows are in the store either way and meet their commit once the code load has read it, so one collect of the run is enough |
| `Source paths not made relative` | The count of source files whose path starts at a root, such as `/` or a drive letter, and outside each folder on the `sources_folders` line of the settings file. The path is kept as ATC wrote it. A path that starts at a folder name counts as relative |

A measure is a number in one of the run's summary exports. The code coverage summary gives the statements, branches, and conditions the tests covered. The traceability summary gives the counts of requirements, design elements, and tests that have each kind of trace, and of those that lack it, and the orphan count. The volatility summary, which ATC writes where a build compares its artifacts with a build before it, gives the count of requirements, design elements, source files, tests, and other artifacts added, removed, and modified. The quality gate results give each gate's verdict. Each measure is named by the export's kind, such as `code-coverage-summary` or `calculate-artifact-volatility-summary`, and the number's path in the export's record, such as `code_coverage_details.covered_statements` or `orphan_count`. A field the export writes as `true` or `false` reads 1 or 0, and a text field stays out of the measures. The fields that name the run are not measures. They are the build, the commit, and the branch it ran on, and whether that branch is protected. A record that names a test type, or a part other than the whole project, keeps it as the measure's part. A run that lacks an export of a kind lacks that kind's measures too, and the warehouse leaves them out in place of a 0. Your builds of ATC from `6.13.0+local.2` write the quality gate results, a record for each gate the run checked, and so does `6.14.0+local.1`. The record's part is the gate type, with its setting after a space where it has one, such as `TESTS_PASSING_PERCENT ALL`, and its measures are `threshold`, `measured`, the value the gate compared with the threshold, and `passed`, which reads 1 or 0. ATC's releases 6.13.0 and 6.14.0 leave the quality gate results out, so their runs lack `quality-gates` measures. `cm warehouse facts` loads the measures into `fact_atc_measure`. See ATC Measures on [Warehouse Tables](Warehouse-Tables.md).

A run on ATC 6.14.0 can count more test results than a run of the same tests on 6.13.0. ATC 6.14.0 keeps a test's result in each environment it ran in, where 6.13.0 kept one, so a test run in two environments counts twice. Compare a repository's counts across the two releases with that in mind.

| Reason on the `Refused` line | Cause |
| --- | --- |
| `more than one bundle file`, then their paths | The run's folder has two bundle files, so two runs are in one folder |
| A path, then `is not a bundle file` | The bundle file is not a list with one record that names its export files |
| `bundle format version`, then a version, then `is not one the kit reads` | The store step wrote the bundle in a form this version of the kit does not know |
| `no export file`, then a path | The bundle names an export file that is not in the run's folder |
| A path, then `is not a list of records` | An export file is not in the form ATC writes |
| `the exports disagree on`, then the facts | The records of the run's exports name more than one branch, build, pipeline, commit, project, team, or ATC version |
| `no export has a record` | Each export file of the run has 0 records |
| `an implementation record names neither a requirement nor a design element` | A record of the implementation export has its requirement and its design element both blank |

The command exits 1 when the `Skipped` line names a file or the `Refused` line names a run.

## ATC Run List

`cm pipeline runs` shows one row for an ATC run, newest first.

| Column | Contents |
| --- | --- |
| `Stored at` | The time ATC's store step stored the run |
| `Repository` | The repository the run examined |
| `Build` | The build's id on the server |
| `Branch` | The branch the run examined, `pull request` and its id for the build of a pull request, or `tag` and its name for a build queued on a tag |
| `Commit` | The first eight characters of the commit the run examined. For a pull request it is the merge the server made to try the pull request |
| `Result` | `passed`, `passed with issues`, or `failed`, from the status of the job that ran ATC when its store step ran. With the kit's gate before the store step, a build the gate stopped reads `failed`. Where the gate comes after it, such a build reads the status the job had before the gate, and the release audit shows the stop |
| `ATC version` | The ATC version that produced the run |
| `Files` | The count of evidence files the run record lists |
| `Evidence` | Present with `--verify`. `intact` when each file has its recorded checksum, `altered` when one differs, and `missing` when a file or the run record is gone |

The command exits 1 when a row's `Evidence` reads `altered` or `missing`.

## Pipeline Definition

`cm pipeline template` shows the pipeline definition, which is a YAML file with a step that installs the kit, the link step, the gate, and a step that keeps the gate's evidence. With the app's settings file, it extends the compliance stage of the settings repository at a tag. With `--compliance` it shows the stage. Its `trigger` names the integration branch, and each release branch and protected branch item of the repository's branching scheme where the settings file has one. [Pipelines](../Configuration/Pipelines.md) says where the file goes.

## Status Report Lines

The change status, approved changes, planned changes, and peer review reports share a first line and a last line.

| Line | Contents |
| --- | --- |
| `As of`, then a time and a load's name in brackets | The finish time of the last run of that load. The report describes the store as of that time |
| `File:`, then a path | The CSV file the kit wrote. It has the table's columns, then an `As of` column |

## Change Status Report

`cm status changes` shows one row for a change, in order of id.

| Column | Contents |
| --- | --- |
| `Change` | The change's work item id |
| `Type` | `Feature` or `Bug` |
| `Title` | The change's title. The table shortens a long title, and the file has it whole |
| `Change request` | The number of the change request the Feature was made from. Blank for a change made on the server |
| `State` | The change's latest state |
| `Since` | The time the change entered that state |
| `Days` | The whole days from that time to the report's `As of` time |
| `Approved by` | The person who moved the change into the approved state. Blank for a change whose approval ended or is still to come |
| `Approved at` | The time of the approval |
| `Pull requests` | The count of completed pull requests whose linked work items lead to the change |
| `Commits` | The count of commits on the integration branch that the rule ties to the change |

## Approved Changes Report

`cm status approved` shows the changes in the approved state, oldest approval first. Its columns are `Change`, `Type`, `Title`, `Change request`, `Approved by`, `Approved at`, and `Days`, with the meanings above. With `--iteration`, it lists only the changes whose iteration path is the one given or below it.

## Planned Changes Report

`cm status planned --iteration <iteration-path>` shows one row for each change planned for the iteration, in order of id. A planned change is a Feature, or a Bug at the top of its tree, whose iteration path is the one given or below it. The report lists the changes of each area. `Change request` is blank for a change that came from the team rather than a change request. Its columns are `Change`, `Type`, `Title`, `Change request`, and `State`, with the meanings above, and `Iteration`, the change's iteration path.

## Design Documents Report

`cm status design-documents` shows a first line with the time of the work item load, then one row for each Feature whose design document field is blank, in a state outside the `withdrawn_states` line, in order of id, and the path of the CSV file. Where each such Feature names a design document, the table reads `(no rows)`, and the command exits 0.

| Column | Contents |
| --- | --- |
| `Feature` | The Feature's id |
| `Title` | Its latest title |
| `State` | Its latest state |

## Lines Of Code Report

`cm status lines` shows a first line with the time of the files load, then the rows, then a line that says the counts are Git's changed lines, each line counted as one in every language, and the path of the CSV file. The counts cover the merge commit of each pull request completed into the integration branch that the release adds, or that completed on the period's days in UTC, so a change is counted once. The table counts the merge commits of pull requests alone, so a commit made straight to the branch stays out, and of those the commits the files load counted.

| Column | Contents |
| --- | --- |
| `Class` | `source`, `generated`, `untracked`, or `outside`. See Tracked Files Section on [Settings File](Settings-File.md). |
| `Language` | For a `source` row, the language, and `Total` on the row after the languages. Blank on the other rows |
| `Files` | The count of file changes. A file two of the commits changed counts twice |
| `Added` | For a `source` row, the lines added. A binary file counts 0. A file in Git Large File Storage adds the lines of its pointer file |
| `Removed` | For a `source` row, the lines removed |

The `source` rows come first, the language with the most lines added first. A line `Lines not counted for commit`, then a commit, names a commit the files load has not read the counts of. Add the `clone` line to the repository's table under `code.repositories`. With the split layout, list the clone under `clones` in `cm-local.toml` instead. Then run the files load and the report again.

## Work Metrics Report

`cm status metrics` shows a heading, then a table of figures and a table of days. Lines after the tables name the work items a data check found, and give the path of each CSV file. [Work Metrics](Work-Metrics.md) gives each metric's counting rules.

| Line | Contents |
| --- | --- |
| `Work metrics for`, then the iteration and its days, or the period and its iterations | What the figures cover, the area or `all areas`, and the time of the warehouse's last facts load. The days end on the day of that load where the iteration runs past it, and a period that runs past it reads `counted to`, then that day. The iterations are the project's own, which the settings file's `work_tracking` section names |
| `Members:`, then a count | The work items the metrics count, which are in the iteration and the area at the end of the last day counted, and not `Removed` |
| A line that starts `Scope:` | How the days table counts its points |
| `Finished with no points, counted as 0:`, then work item ids | Finished work items whose story points field, which the settings file's `story_points_field` line names, is blank. The command exits 1 |
| `Finished with no move into a started state, timed from the first revision:`, then work item ids | Finished work items that went straight from a `Proposed` state to a `Completed` one. The command exits 1 |
| `Finished defects with no severity, counted apart:`, then work item ids | Finished defects whose severity field, which the settings file's `severity_field` line names, is blank. The command exits 1 |
| `Past the 85th percentile of cycle time:`, then work item ids | Finished work items whose cycle time is longer than the eighty-fifth percentile |
| `Added to the scope after the first day:`, then work item ids and a day | Work items that joined the iteration on that day |
| `File:`, then a path | One for each CSV file, `status-metrics-`, `status-metrics-days-`, and `status-metrics-items-`. Each file has the table's columns, then an `As of` column with the time of the facts load |

The figures table, which the `status-metrics-` file also has, gives one row for each figure.

| Column | Contents |
| --- | --- |
| `Metric` | The figure's name, such as `Velocity`. Cycle time and lead time have a row for the median and a row for the eighty-fifth percentile. Work by type has a row for each type finished. The defect rate has a row for the defects together, a row for each severity, and a row for the defects whose severity is blank |
| `Figure` | The value. Points show the digits they need, days have one decimal, and a share has three. A work by type row gives the count, then the share in brackets. Blank when each work item is still open at the end of the days |
| `Rule` | The rule the figure was counted by |

The days table, which the `status-metrics-days-` file also has, gives one row for each day counted.

| Column | Contents |
| --- | --- |
| `Day` | The day, in UTC |
| `Scope` | The points of the members in the iteration at the end of the day and not `Removed` |
| `Done` | The points of those in a `Completed` state |
| `Remaining` | The scope less done |
| `Ideal` | The straight line from the first day's scope to 0 on the last day |
| `Proposed`, `InProgress`, `Resolved`, `Completed` | The count of members in the iteration in a state of each category at the end of the day |
| `Added` | The ids of the work items in the iteration on this day and not on the day before. Blank on the first day, since the report starts there |

The `status-metrics-items-` file gives one row for each work item finished within the days, in order of id.

| Column | Contents |
| --- | --- |
| `Work item` | The work item's id |
| `Type` | Its type at its finish |
| `Points` | The story points it has when it finishes. Blank where its story points field, which the settings file's `story_points_field` line names, is unfilled on the server |
| `Severity` | The severity it has when it finishes. Blank where its severity field, which the settings file's `severity_field` line names, is unfilled on the server |
| `Started` | The time of its first move into an `InProgress` or `Resolved` state. Blank for a work item that went straight from a `Proposed` state to a `Completed` one |
| `Finished` | The time of its first move into a `Completed` state |
| `Cycle days` | The days from its start to its finish. For a work item that went straight from a `Proposed` state to a `Completed` one, the days from its first revision |
| `Lead days` | The days from its first revision to its finish |

## Engineering Metrics Report

`cm status engineering` shows a heading, then a table of figures. Lines after the table name the pull requests, the runs, and the repositories a data check found, and give the path of the CSV file. [Work Metrics](Work-Metrics.md) gives each metric's counting rules under Engineering Metrics.

| Line | Contents |
| --- | --- |
| `Engineering metrics for`, then the iteration and its days, or the period and its iterations | What the figures cover, the repository or `all repositories`, and the time of the warehouse's last facts load. A period that runs past that load reads `counted to`, then its day. The iterations are the project's own, which the settings file's `work_tracking` section names |
| `Completed without another person's review:`, then pull requests | Each pull request completed into an integration branch whose review result is `self-approved` or `no approval`, by its repository and number, with the result in brackets. The command exits 1 |
| `Past the 85th percentile of review time:`, then pull requests | Each pull request whose review time is longer than the eighty-fifth percentile of the program's |
| `Completed with its policy bypassed:`, then pull requests | Each pull request whose completion bypassed the branch's policies |
| `Failed:`, then a repository, a build, and the hours | A failed run of an integration branch and the hours until the next passed run |
| `Failed and not restored:`, then runs | Each failed run of an integration branch that is still the branch's last run, or whose runs after it failed too, by its repository and build. The command exits 1 |
| `The latest run has no traceability summary:`, then a repository and a build | The repository's latest run within the days lacks a traceability summary, so the requirements test coverage reads the newest run that has one |
| `File:`, then a path | The CSV file `status-engineering-`, with the table's columns, then an `As of` column with the time of the facts load |

The figures table gives one row for each metric and repository, and one for each metric and the program, which counts every repository together.

| Column | Contents |
| --- | --- |
| `Metric` | `Peer review`, `Review time`, `Build health`, `Time to restore`, `Requirements test coverage`, or `Statement coverage` |
| `Repository` | The repository, or `Program` |
| `Figure` | A share has three decimals, then the counts it was worked out from. Hours have one decimal. The requirements test coverage gives a share for the system, high-level, and low-level requirements, then the build of the run it read. `none` when the days hold neither a pull request nor a run to count. A coverage row reads `none`, then the build, when that build's summary counts 0 requirements of the level or 0 statements |
| `Rule` | The rule the figure was counted by |

## Release And Delivery Metrics Report

`cm status delivery` shows a heading, then a table of figures. Lines after the table name the releases, the installs, and the deliverables a data check found, and give the path of the CSV file. [Work Metrics](Work-Metrics.md) gives each metric's counting rules under Release And Delivery Metrics.

| Line | Contents |
| --- | --- |
| `Release and delivery metrics for`, then the iteration and its days, or the period and its iterations | What the figures cover, and the time of the warehouse's last facts load. The days end on the day of that load, and a period that runs past it reads `counted to`, then that day. The iterations are the project's own, which the settings file's `work_tracking` section names |
| `Failed:`, then a release and the defects found in it | A release within the days that a defect names as its found-in release |
| `Installed with no release tag:`, then a release, a site, a system, and a day | An install within the days whose release is outside the warehouse's release tags. The lead time leaves it out |
| `Late:`, then a deliverable, its document in brackets, its due day, and its submitted day | A submission made after its due day. The command exits 1 |
| `Overdue:`, then a deliverable and its due day | A submission due within the days, not submitted by the day of the last facts load. The command exits 1 |
| `Not accepted:`, then a deliverable, the decision, and its day | A decision within the days that did not read `approved` or `approved with comments`. The command exits 1 where it is the deliverable's latest decision within the days |
| `File:`, then a path | The CSV file `status-delivery-`, with the table's columns, then an `As of` column with the time of the facts load |

A deliverable is named by its contract, or `no contract`, its number, its revision, and the document it delivers in brackets where the sheet names one.

| Column | Contents |
| --- | --- |
| `Metric` | `Release frequency`, `Change failure rate`, `Delivery lead time`, `On-time delivery`, or `Acceptance` |
| `Group` | A release type or `All releases` for the release metrics, and a contract or `All contracts` for the deliverable metrics |
| `Figure` | A count of releases, a share with three decimals then the counts it was worked out from, or days with one decimal. `none` when the days hold neither a release, an install, a submission, nor a decision to count |
| `Rule` | The rule the figure was counted by |

## Release Quality Metrics Report

`cm status release-quality` shows a heading, then a table of figures. Lines after the table name the releases and the site systems a data check found, and give the path of the CSV file. [Work Metrics](Work-Metrics.md) gives each metric's counting rules under Release Quality Metrics.

| Line | Contents |
| --- | --- |
| `Release quality metrics for`, then the iteration and its days, or the period and its iterations | What the figures cover, and the time of the warehouse's last facts load, as the release and delivery metrics give it |
| `Blocking findings:`, then a release and its blocking findings of all | A release within the days whose scans have findings that block. The command exits 1 |
| `Not scanned:`, then a release | A release within the days whose scan results are still to be loaded |
| `Database findings:`, then a release and a count | A release within the days with design findings |
| `Design not read:`, then a release | A release within the days whose design is still to be read |
| `Not at the expected release:`, then a site, a system, the expected release, and the release it runs or `not installed` | An expected site system whose latest install by the last day counted is of another release, or that is still to be installed |
| `File:`, then a path | The CSV file `status-release-quality-`, with the table's columns, then an `As of` column with the time of the facts load |

| Column | Contents |
| --- | --- |
| `Metric` | `Security findings`, `Scan coverage`, `Database findings`, `Design coverage`, or `Sites at the expected release` |
| `Group` | A release type or `All releases` for the release metrics, and a site or `All sites` for the sites |
| `Figure` | Counts of findings, or a share with three decimals then the counts it was worked out from. `none` when the days hold neither a scanned release, a read release, nor an expected site system |
| `Rule` | The rule the figure was counted by |

## Increment Commitment Report

`cm status commitment` shows a heading, then a table of figures and a table of Features. Lines after the tables name the Features the increment did not commit and the data checks, and give the path of each CSV file. [Work Metrics](Work-Metrics.md) gives the counting rules under Increment Commitment.

| Line | Contents |
| --- | --- |
| `Increment commitment for`, then the increment, its iteration, and its days | What the report covers, the area or `all areas`, and the time of the warehouse's last facts load. The days end on the day of that load where the increment runs past it. `no iteration` when the settings file's `work_tracking.increments` section lacks a line for the increment |
| `Committed:`, then a count | The Features of category ER or DR that name the increment at the end of the last day counted |
| `The settings file names no iteration for` | The settings file's `work_tracking.increments` section lacks a line for the increment |
| `Taken on after planning:`, then Feature ids, each with the increment it names | Features in the increment's iteration that name another increment |
| `States no increment, out of the totals:`, then Feature ids and titles | Features in the increment's iteration whose increment field, which the settings file's `planned_increment_field` line names, is blank. The command exits 1 |
| `No category, out of the totals:`, then Feature ids and titles | Features committed or in the iteration whose change request type is outside the settings file's `intake.categories` section. The command exits 1 |
| `Increment changed after the first day:`, then Feature ids | Committed Features whose increment field named otherwise at the end of the increment's first day |
| `File:`, then a path | One for each CSV file, `status-commitment-figures-` and `status-commitment-`. Each file has the table's columns, then an `As of` column with the time of the facts load |

The figures table, which the `status-commitment-figures-` file also has, gives one row for each figure, with the columns `Metric`, `Figure`, and `Rule` of the work metrics' figures table. Its rows are the points planned, now, and done, the share of planned points done, and the counts of the Features moved out, taken on after planning, with a blank increment field, and outside the categories.

The Features table, which the `status-commitment-` file also has, gives one row for each Feature the report lists, committed Features first, each list in order of id.

| Column | Contents |
| --- | --- |
| `List` | `committed`, `taken on after planning`, `states no increment`, or `no category` |
| `Feature` | The Feature's id |
| `Title` | Its title at the end of the last day counted |
| `Category` | `ER` or `DR`, from its change request type. Blank where the type is outside the settings file's `intake.categories` section |
| `Increment` | The increment its increment field names. Blank where the field, which the settings file's `planned_increment_field` line names, is unfilled on the server |
| `Iteration` | Its iteration at the end of the last day counted |
| `Moved` | `moved` for a committed Feature whose iteration is outside the increment's |
| `Planned` | The points of its children, not `Removed`, at the end of the increment's first day. Blank where the settings file's `work_tracking.increments` section lacks a line for the increment |
| `Now` | The points of its children, not `Removed`, at the end of the last day counted. A committed Feature's alone |
| `Done` | The points of those children in a `Completed` state. A committed Feature's alone |

## PI Predictability Report

`cm status predictability` shows a heading and its rule, then a table with one row for each team and a last row for the program. A line after the table names the objectives whose achieved value is blank, once the increment's last day passed, and the last line gives the path of the CSV file, `status-predictability-`, which has the table's columns, then an `As of` column with the time of the facts load. [Work Metrics](Work-Metrics.md) gives the rule under PI Predictability.

| Line | Contents |
| --- | --- |
| `PI predictability for`, then the increment and the area | The area or `all areas`. Then the time of the objectives load the report reads, which is the increment's latest, and the time of the warehouse's facts load |
| `Predictability:`, then the rule | How the share is counted |
| `Not assessed:`, then teams and objectives | Each objective of the latest load whose achieved value is blank, after the increment's last day. The command exits 1 |

| Column | Contents |
| --- | --- |
| `Team` | The team's area path, or `Program` on the last row |
| `Committed` | The count of committed objectives |
| `Uncommitted` | The count of uncommitted objectives |
| `Planned value` | The business value planned for the committed objectives |
| `Achieved value` | The business value achieved by all the objectives, committed and uncommitted |
| `Predictability` | The achieved value over the planned value, with three decimals. Blank where the planned value is blank |

## Problem Status Report

`cm status problems` shows a heading, then a table of figures and a table of problems. Lines after the tables name the Duplicates and the data checks, and give the path of each CSV file. [Work Metrics](Work-Metrics.md) gives the counting rules under Problem Status.

| Line | Contents |
| --- | --- |
| `Problem status`, then the area | The area or `all areas`, and the time of the warehouse's last facts load |
| `Problems:`, then a count | The problems the report lists, as they stand at the end of the day of that load, with the Duplicates left out |
| `Duplicates, left out:`, then work item ids | Each problem whose Duplicate Of link names another work item, with that work item's id in brackets |
| `No Board Priority:`, then work item ids | Problems whose Board Priority field, which the settings file's `board_priority_field` line names, is blank. The command exits 1 |
| `No found in release:`, then work item ids | Problems whose found in release field, which the settings file's `found_in_release_field` line names, is blank. The command exits 1 |
| `File:`, then a path | One for each CSV file, `status-problems-figures-` and `status-problems-`. Each file has the table's columns, then an `As of` column with the time of the facts load |

The figures table, which the `status-problems-figures-` file also has, has the columns `Metric`, `Figure`, and `Rule`. Its rows count the open problems and the closed ones. Then come the days the oldest open problem has stood, the median of the open problems' days, and last the count of Duplicates left out.

The problems table, which the `status-problems-` file also has, gives one row for each problem, open ones first, the oldest first, then closed ones, the latest closed first.

| Column | Contents |
| --- | --- |
| `Problem` | The work item's id |
| `Type` | Its type |
| `Title` | Its title |
| `State` | Its state |
| `Board priority` | The priority the board gave it. Blank where its Board Priority field, which the settings file's `board_priority_field` line names, is unfilled on the server |
| `Found in` | The release it was found in. Blank where its found in release field, which the settings file's `found_in_release_field` line names, is unfilled on the server |
| `Fixed in` | The earliest release whose tag reaches a commit that a completed pull request linked to the problem, or to one of its children, brought. Blank until a release's tag reaches such a commit. An open problem with one has a fix in that release that the team has not verified and closed |
| `Closed` | The time of its latest move into a `Completed` or `Removed` state, for a closed problem |
| `Age days` | The days from its first revision to the day of the facts load, for an open problem |
| `Cause` | Its Cause. Blank where its Cause field, which the settings file's `cause_field` line names, is unfilled on the server |

## Pareto Of Causes Report

`cm status pareto` shows a heading, then a table with one row for each Cause, largest first. A line after the table names the problems whose Cause field is blank, and the last line gives the path of the CSV file.

| Line | Contents |
| --- | --- |
| `Pareto of causes`, then the release and the area | The release whose problems it counts, or `all releases`, the area or `all areas`, and the time of the warehouse's last facts load |
| `Problems with a Cause:`, then two counts | The problems counted with a Cause, and those whose Cause field is blank |
| `No Cause, counted apart:`, then work item ids | Problems whose Cause field, which the settings file's `cause_field` line names, is blank. The command exits 1 |
| `File:`, then a path | The CSV file, `status-pareto-`, with the table's columns, then an `As of` column with the time of the facts load |

| Column | Contents |
| --- | --- |
| `Cause` | The Cause |
| `Problems` | The count of problems with that Cause |
| `Share` | That count over the problems with a Cause, with three decimals |
| `Running share` | The shares of this Cause and the Causes above it, added, with three decimals |

## Problem Screening Report

`cm status screening` shows a heading, then a table of figures and a table with one row for each open problem, in the order of the problem status. The last lines give the path of each CSV file, `status-screening-figures-` and `status-screening-`. Each file has the table's columns, then an `As of` column with the time of the facts load. [Work Metrics](Work-Metrics.md) gives the rules under Problem Screening.

| Line | Contents |
| --- | --- |
| `Problem screening`, then the day and the area | The day `--since` gives, or `every day`, the area or `all areas`, and the time of the warehouse's last facts load |
| `Open problems screened:`, then a count | The open problems the problem status lists, with the Duplicates left out |

The figures table, with the columns `Metric`, `Figure`, and `Rule`, first counts the site systems with an install, whose release the screening reads. Then come the counts of each screening's outcomes: the non-conformances and the non-conformance screenings that read `undetermined`, then the corrective actions and the corrective action screenings that read `undetermined`.

| Column | Contents |
| --- | --- |
| `Problem` | The problem's id |
| `Title` | Its title |
| `Non-conformance` | `yes`, `no`, or `undetermined` |
| `Non-conformance reason` | Why: the release it is in and the site system that runs it, the Board Priority that is not 1, `In no release a site system runs`, or each input that is missing, divided by semicolons |
| `Corrective action` | `yes`, `no`, or `undetermined` |
| `Corrective action reason` | The Cause and the count of other problems that share it, or `No Cause` |

## Peer Review Report

`cm status reviews` shows one row for a completed pull request into the integration branch, newest first.

| Column | Contents |
| --- | --- |
| `Pull request` | The pull request's id |
| `Title` | The pull request's title |
| `Change` | The change the pull request's linked work items lead to. Blank for an unlinked pull request |
| `Opened by` | The person who opened the pull request |
| `Completed by` | The person who completed it |
| `Completed at` | The time of the completion |
| `Approvals` | The count of approving votes from people other than the one who opened it |
| `Rejections` | The count of votes that read waiting for the author or rejected |
| `Override` | `yes` when the pull request was completed with the branch policies bypassed |
| `Review` | The review result, from the next table |

| Review | Meaning |
| --- | --- |
| `reviewed` | A person other than the one who opened the pull request approved it. The unit test audit says whether the vote counted for the team lead group or the project lead group |
| `self-approved` | The one approval is from the person who opened it |
| `no approval` | The pull request was completed while each reviewer's vote was waiting, rejected, or not cast |

The command exits 1 when a row reads `self-approved` or `no approval`.

## Deliverable Evidence

`cm status evidence <deliverable>` shows a first line with the deliverable, its contract and delivery order where the submission has them, and the time of the submissions load. Then it shows the rows in the table below with the columns `Item`, `State`, and `Detail`, then the path of the evidence file. The rows come from the deliverable's latest row on the contract `--contract` names, or the settings file's contract when the command leaves `--contract` out. Where the number is on two delivery orders of that contract, `--order <order>` chooses one.

| Item | States |
| --- | --- |
| `Submission` | `submitted`, `late`, `due`, or `overdue` |
| `Decision` | `approved`, `approved with comments`, `disapproved`, or `awaiting` for a submission still waiting for its decision, with the day of the decision. Blank until the submission goes |
| `Revision` | `registered` or `not registered` |
| `Library copy` | `intact`, `altered`, or `missing`. Blank for a revision still to be registered |
| `Reviews` | `reviewed`, `open comments`, or `no review` |
| `CDRL` | `listed`, with the CDRL's values from the CDRL sheet in the detail. `not listed` when the CDRL list is loaded and lacks the deliverable on its contract and order. `not checked` while the CDRL list is still to be loaded |

`not listed` is a gap. The evidence file also has the deliverable's `contract` and `delivery_order`.

## Trace Report Lines

The trace reports put what ATC found in a run beside the kit's record of a release. They share their first lines and the lines under each table.

| Line | Contents |
| --- | --- |
| `As of`, then a time and the loads in brackets | The earliest finish time among the last runs of those loads. The report describes the store as of that time |
| A sentence | What the report found, with its counts |
| A title, then a table | One of the report's tables. A table with 0 rows reads `(no rows)` |
| `File:`, then a path | The CSV file the kit wrote for the table above it, under `output/reports`. Its name starts with `status-` and the report's name, and ends with the time of the run. Between them are the table's name and the tag. It has the table's columns, then an `As of` column |

With `--json` the result has `as_of`, `load`, `statement`, and `tables`, and each table has `name`, `title`, `file`, and `rows`.

The runs of a release are the collected runs of the commit its tag marks, leaving out the build of a pull request. Where a release has more than one, the report names each build it read.

The sentence of the requirements trace and of the matrix starts with the tag, then `since` and the release before it, which the kit compares it with. The report lists the changes the release adds to that release. It reads `since the start` for the first tagged release in its history. Such a release is compared with the start of the repository, so the report lists each change up to the tag. For a release that adds 0 changes, the requirements trace's sentence starts `<tag> installs no change, so no change can be traced.`, with the `since` part left off, while the matrix's keeps its `since` part and gives `0 changes.` The requirements trace's sentence then names each part of the trace with 0 rows for the release, after `Parts of the trace with no rows for the release:`, and ends `The settings file names no atc.requirement_field.` when the settings file lacks that line. Release Kinds on [Releases](../User-Guide/cm-kit/Releases.md) explains how the kit finds the release before.

A trace report shows a requirement as ATC spells it. The requirements trace and the matrix read a change's requirements from its work items, and show each as the latest collected run that has the requirement spells it. A requirement outside each collected run is shown as the work item spells it. Such a requirement is one ATC does not know, or one whose build has not been collected.

## Unimplemented Requirements

`cm status unimplemented <tag>` lists each requirement that the runs of the release found unimplemented. A requirement with a trace comment in a source file is left out. So is a requirement with such a comment on a requirement beneath it, which is how ATC's own implementation report counts a high level requirement.

| Column | Contents |
| --- | --- |
| `Requirement` | The requirement, as ATC spells it |
| `Builds` | The builds whose run found it unimplemented |
| `Reason` | The reason ATC's files give for a requirement that stands apart from a function, where they give one |

A release whose builds are still to be collected shows `No build of <tag> has been loaded, so the report lists nothing. An unread release is not an implemented one.`, and leaves the table out.

## Test Trace

`cm status test-trace <tag>` shows the tables below. The first, `Requirements`, has a row for each test of a requirement, and one row for a requirement that test cases leave out.

| Column | Contents |
| --- | --- |
| `Requirement` | The requirement |
| `Type` | The requirement's level, copied from ATC. `HLR` is a high level requirement, `LLR` is a low level requirement, and `SYSTEM` is a system requirement. The heading of a requirement in its requirement file names the level. See Requirements on [ATC Artifacts](ATC-Artifacts.md). |
| `State` | `verified` when the latest result of each of its tests is `PASS`. `failing` when the latest result of one reads another word, which includes a test whose result is blank. `unverified` when the test cases leave it out |
| `By hand` | `yes` when ATC's record of the requirement has a manual verification. That is a file in which a person records a demonstration, an inspection, or an analysis of the requirement. See Manual Verifications on [ATC Artifacts](ATC-Artifacts.md). The state comes from the requirement's tests |
| `Test case`, `Procedure`, `Sub-case` | The test. The test case is its identifier in ATC's files. The procedure is the test method that runs it. The sub-case is the row of the test case's sub-cases table that the result is for, which is one set of input values. See Test Cases on [ATC Artifacts](ATC-Artifacts.md). The cell is blank for a test whose test case has zero sub-cases |
| `Result` | The test's latest result in ATC's words, such as `PASS` or `FAIL`. A test still to run reads `UNSPECIFIED` or blank. The paragraph under the `Tests` table lists ATC's other words |
| `Build` | The build the result came from |

The table lists each requirement the release's runs have, whether or not a change of the release names it. ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) says under Run Result why a build that reads `passed` in the run list can have a requirement that reads `failing` or `unverified` here.

The table `Tests` has one row for a test, with the requirements it verifies in the `Verifies` column and, after `Result`, the columns `Status`, `Type`, `Environment`, and `Result time` from ATC's test result, then `Build`.

`Status` and `Result` are separate fields of the test result in ATC's verification export, and the kit copies each as ATC wrote it. `Status` says whether the test ran, and reads `RUN` or `NOTRUN`. `Result` says how it came out. Beside `PASS` and `FAIL`, ATC writes `SKIP`, `DISABLED`, `CRASH`, and `TIMEOUT` there. Both read `UNSPECIFIED` for a test ATC is still to give a result for. The kit works a requirement's state out from `Result` alone, and leaves `Status` as ATC wrote it.

The `Type` of the `Tests` table is the test's type, copied from ATC. `RBUT` is a requirements based unit test and `DBUT` is a developer based one, which the `@globalTestType` line of the test's file states. See Test Procedures on [ATC Artifacts](ATC-Artifacts.md). A test whose type ATC leaves out reads `UNSPECIFIED`.

The table `Tests That Ran With No Requirement` lists each test whose requirement is blank, with the columns `Procedure`, `Test case`, `Result`, and `Build`. The table `Test Results By Type` has ATC's totals for each test type, with the columns `Build`, `Type`, `Name`, `Tests`, `Passes`, `Failures`, and `Disabled`. Its `Type` and `Name` are ATC's names for the group of tests a row counts, such as `RBUT` and `RBUT_TESTS`, with `ALL` for the tests of each type together.

## Requirements Trace

`cm status requirements-trace <tag>` has one row for each change the release installs and each requirement the change names. A change whose work items leave the requirement field blank has one row with the two middle cells blank.

| Column | Contents |
| --- | --- |
| `Change` | The change's id |
| `Work items` | The change, and the work items under it that the release's completed pull requests link |
| `Requirement` | A requirement those work items name, in the field the `requirement_field` line of the settings file gives. It reads as ATC spells it. See Trace Report Lines. |
| `Design elements` | The design elements ATC traced the requirement to, in the latest collected run that traces it. A blank cell means the design traces of the collected runs leave the requirement out |
| `Pull requests` | The completed pull requests that delivered the change in this release |
| `Commits` | The commits of the release those pull requests tie to the change |

The sentence starts with the tag and the release before it, in the same form as `since the start` under Trace Report Lines. It names each part of the trace with 0 rows for the release, among `changes`, `requirements named on a work item`, and `design traces`.

A blank `Design elements` cell is information for the reviewer of the release, and the lead goes on to the next step. The command's exit code stays as it is. The command exits 1 only for a release that adds 0 changes.

## Traceability Matrix

`cm status matrix <tag>` has one row for each change the release installs, in id order.

| Column | Contents |
| --- | --- |
| `Change request` | The customer's change request number, where Intake recorded one for the change |
| `Category` | The change request's category, `ER` or `DR`, where the settings file has the `intake.categories` section, and otherwise the value of the export field the `category_field` line names |
| `Change` | The change's id |
| `Title` | Its title |
| `Specification trace` | Each parent of the change's requirements that belongs to a specification, as the specification then the parent |
| `Requirement trace` | The requirements the change's work items name |
| `Requirements paper` | The change's id, copied from the `Change` cell. The change's id is the kit's one record of a requirements paper |
| `Design paper` | The design elements ATC traced those requirements to, copied from the design trace of the latest collected run that has them, or `none`. The design trace is the kit's one record of a design paper |
| `Code and unit test` | The change, then its completed pull requests |
| `Test plan traces` | Each test of those requirements, as its test case, procedure, sub-case, and result. The sub-case is the row of the test case's sub-cases table the result is for. See Test Trace. |
| `Verification method` | How those requirements are verified, in ATC's words, such as `TEST` or `INSPECTION`. A requirement file states the method on its `Verification Method` line, as test, demonstration, inspection, or analysis |

For a requirement the matrix reads the latest collected run that has rows for it. Under the matrix are its lists. `Requirements With No Test Case` lists a requirement with its change. It has the requirements the changes of the release name, and those alone. The test trace lists each requirement of the release's runs, so it can show more requirements as `unverified` than this list has rows. `Changes That Name No Requirement` and `Changes With No Completed Pull Request` each list a change. The kit finds the changes of a release through their completed pull requests, so the last list reads `(no rows)` for a release read that way.

The command exits 1 while a list has a row. A row of `Requirements With No Test Case` or of `Changes That Name No Requirement` goes to the developer who did the change.

| List | What the developer does |
| --- | --- |
| `Requirements With No Test Case` | Writes a test case that names the requirement, and brings it in by a pull request. Where the build does not have the requirement at all, the developer corrects its name in the work item's field |
| `Changes That Name No Requirement` | Fills in the requirement field on the change's work items on the server. You then run `cm record load work-items` |

A requirement tested through the requirements beneath it, or verified by hand outside a test case, stays on the list `Requirements With No Test Case`, and the command exits 1 on each run for it. [Trace Reports](../User-Guide/cm-kit/Trace-Reports.md) says more under Matrix Lists.

## Requirement Changes

`cm status requirement-changes <tag>` checks the release's requirement changes against its change requests. A change request is a requirement of its own in the repository, which its conversion writes and names by the change request's number. The sentence names the tag and the release before it, counts the requirement files changed and those changed outside a change request, and counts the change requests the release installs and those not in the run. It goes on to name the commits of the release the files load has still to scan, and says when each build of the release is still to be collected.

A requirement file is a file whose name ends in `.req.md`. The table `Requirement Files Changed` has a row for each one a commit of the release changed.

| Column | Contents |
| --- | --- |
| `File` | The file's path in the repository |
| `Commits` | The commits of the release that changed it |
| `Changes` | The changes those commits were made for |
| `Change requests` | The change requests of those changes |
| `Status` | `under a change request`, or `no change request` where a commit that changed it came outside a change, such as a commit pushed straight to the branch, or for a change that came from the team rather than a change request |

Two change requests that change one file both pass, since the check counts change requests.

The table `Change Requests Of The Release` has a row for each change request the release installs. The parents come from the run of the highest build number among the runs of the release.

| Column | Contents |
| --- | --- |
| `Change request` | The change request's number |
| `Change` | Its Feature |
| `Category` | Its category, as the matrix gives it |
| `Requirement reference` | Its `Requirement Reference`, as the customer's export wrote it |
| `Parents` | The parents its requirement names in the run. The conversion writes a parent where the reference names a requirement identifier, and leaves the parent blank for a reference such as `New Requirement` |
| `Status` | `in the run`, or `not in the run` where the run's requirements leave that number out |

The status comes from the change requests alone, and the parents leave it as it is. The command exits 1 when a row reads `no change request` or `not in the run`, when a commit of the release is still to be scanned, and when each build of the release is still to be collected. A commit still to be scanned reads as if it changed 0 files, so run `cm record load files` and the report again.

## Requirement Parents

`cm status parents <tag>` reads one collected run, and its sentence names that run. With a tag, the run is the one of the highest build number among the runs of the release, and the sentence starts with the tag. For a command with the tag left off, it is the one of the highest build number among the builds of a branch of your repository, which the `repository` line of the settings file's `code` section names. The repository's name matches whatever its capitals. The build of a pull request is left out, and so is a run whose evidence is still to be collected.

The report shows a table for each specification in the `atc.specifications` section of the settings file, then the table `Requirements Lacking A Parent Paragraph`, then the table `Parents That Name No Listed Specification`. With a tag, each file's name has the tag before the time. A requirement of the system level is left out of the specifications' tables and of the lacking table, since it is a paragraph of a specification itself.

| Column | Contents |
| --- | --- |
| `Requirement` | The requirement |
| `Paragraph` | The paragraph of the specification, which is the parent with its prefix taken off |
| `Parent` | The parent as ATC traced it |
| `Verification method` | How the requirement is verified |

The table `Requirements Lacking A Parent Paragraph` has the columns `Requirement` and `Reason`. The reason reads `names <specification> and no paragraph` or `states no parent`.

The table `Parents That Name No Listed Specification` has a row for each parent of the run outside the prefixes in the settings file. They are the parents the collect counts on its line of the same words, for a requirement of any level.

| Column | Contents |
| --- | --- |
| `Requirement` | The requirement that names the parent |
| `Parent` | The parent as ATC traced it |
| `Parent is a requirement` | `yes` when the parent is another requirement of the same run, whatever its capitals. Such a requirement traces up to a requirement. A blank means the run's requirements leave that name out, so the parent is a paragraph written with a prefix the settings file lacks, or a requirement outside the build. A parent that fits a prefix of the settings file is on that specification's table and not in this one, whether or not it is also a requirement of the run |

The command exits 1 when the lacking table has a row. The last table's rows leave the exit code as it is.

A row of the lacking table goes to the requirements developer, who keeps the requirement files. For `names <specification> and no paragraph`, the requirements developer writes the paragraph on the requirement's `Trace Parent` line. For `states no parent`, the requirements developer adds the parent, or records in the requirement file that the requirement is derived, which means its parent is blank by decision. A derived requirement's parent is blank, so it stays in the table and the command exits 1 on each run for it. [Trace Reports](../User-Guide/cm-kit/Trace-Reports.md) says more under Requirements Lacking A Parent.

When the store's runs are still to be collected, the report shows `No build of <tag> has been loaded, so the report lists nothing.`, or for a command with the tag left out `No build of a branch of <repository> has been loaded, so the report lists nothing.`, and leaves the table out. For a run with 0 requirements, the sentence names the run and ends `has no requirements, so the report lists nothing.`, and the report leaves the table out. The command exits 1 in both cases.

## Release List

`cm release list` shows a first line with the time of the tag load, then one row for a tag. The tag that reaches the most commits comes first.

| Column | Contents |
| --- | --- |
| `Tag` | The tag's name |
| `Type` | The release type, from the first pattern in the settings file that fits the name. Blank when the name is outside each pattern |
| `Commit` | The first eight characters of the id of the commit the tag marks |
| `Tagged by` | The person who made an annotated tag, by the name in that person's Git settings. For a lightweight tag, made with `-a` left off, the account that pushed the tag |
| `Tagged at` | The time an annotated tag was made, in UTC with `Z`. The server gives that time in the local time of the person who made the tag, with the zone left off, and the tag load reads the zone from the clone the settings file's `code.clone` line names. When the clone lacks the tag, or the line is left out, the time is the server's, followed by `local`. For a lightweight tag, the time of the commit it marks, in UTC with `Z`. A time followed by `local` cannot be compared with the others, so the `Commits` column gives the order |
| `Commits` | The count of commits the tag reaches |
| `Previous` | The release before this one, which the kit compares it with. Blank for the first tagged release in its history |

## Release Contents

`cm release contents <tag>` shows a first line that names the release, the release before it, and the time the figures describe. That time is the earliest of the last work item load, code load, and tag load. Then it shows one row for a change the release installs, in order of id, and the path of the CSV file.

| Column | Contents |
| --- | --- |
| `Change` | The change's work item id |
| `Type` | `Feature` or `Bug` |
| `Title` | The change's title |
| `Change request` | The number of the change request the Feature was made from |
| `State` | The change's latest state |
| `Approved by` | The person who approved the change. Blank for a change whose approval ended or is still to come |
| `Approved at` | The time of the approval |
| `Pull requests` | The count of completed pull requests behind the commits the release adds for this change |
| `Commits` | The count of commits the release adds for this change |

With `--files`, the rows and the CSV file have these columns instead, one row for each file a change's commits in the release altered, by change and then by path. A line `Files not read for commit`, then a commit, follows the table for each of the release's commits whose files `cm record load files` has not read.

| Column | Contents |
| --- | --- |
| `Change` | The change's work item id |
| `Path` | The file's path |
| `Change kind` | The kind of its latest change in the release, such as `add`, `edit`, `delete`, or `rename` |
| `Commit` | The first eight characters of the id of the commit that made that change |

## Release Audit

`cm release audit <tag>` shows the same first line, then one row for a commit the release adds, newest first. Where the settings file names more than one repository, the first line names the repository the tag is in, as `Release <tag> in <repository> since <base-tag>, as of <time>`. The evidence file, the JSON, and the release audit record always name the repository.

| Column | Contents |
| --- | --- |
| `Commit` | The first eight characters of the commit's id |
| `Author` | The commit's author |
| `Date` | The commit's date |
| `Pull request` | The completed pull request that brought the commit |
| `Change` | The change the pull request leads to |
| `Type` | `Feature` or `Bug` |
| `Title` | The change's title |
| `State` | The change's latest state |
| `Approved by` | The person who approved the change |
| `Status` | A status from the branch list, or `off branch` for a commit not on the integration branch of the tag's repository or its release branch. A commit on the release branch that a hotfix brought reads `not merged back` until a completed pull request into the integration branch links its change, and is a finding |

| Line | Contents |
| --- | --- |
| `Plan scope:` | Present with `--iteration`. `iteration`, the path, then `planned, not delivered for area`, the area path the settings file gives the tag's repository, and `alone`. The audit then names a planned change still to be delivered only where it is of that area. `the whole iteration`, the path, and that the repository lacks an area line, where it names such a change of any area |
| `Plan:` | Present with `--iteration`. `planned, not delivered:` and a change planned for the iteration that the releases up to the tag have still to deliver, or `delivered, not planned:` and a change this release is the first to deliver that the iteration did not plan |
| `Result:` | `pass` or `fail`, then the count of commits the release adds, the count whose status does not pass, as the Branch List section lists them, and the count that are off branch. A `Plan:` line does not change it |
| `Evidence:` | The path of the evidence file. The file has the rows and the result, and with `--iteration` it also has the `Plan:` lines and the area |

The command exits 1 when the result reads `fail` or a `Plan:` line is present.

## Scan Load Report

`cm release scans` shows this report.

| Line | Meaning |
| --- | --- |
| `Scans of <tag> loaded` | The release whose scan results the load replaced. On a dry run, and for a sheet with a skipped row, it reads `to load` |
| `Dry run: nothing written` | Present on a dry run. The store is unchanged |
| `Nothing written: correct the skipped rows and load the sheet again` | Present for a sheet with a skipped row. The release's scan results from the last load stay. On a dry run the line reads `A real run would write nothing: correct the skipped rows first` |
| `Read` | The count of rows in the sheet. For a SARIF file, the count of rows the kit made from it, one for each tool and level |
| `Kept` | The count of rows in the store for the release after the load. On a dry run, the count a real run would keep. Absent for a sheet with a skipped row |
| `Skipped` | The rows left out, each with its line number and the reason in brackets, or `none` |

The load exits 1 when the `Skipped` line names a row.

## Release Status

`cm release status <tag>` shows one row for each check, with the columns `Check`, `State`, and `Detail`.

| Row | State | Detail |
| --- | --- | --- |
| `Scans` | `not loaded`, `clear`, `blocked`, or `exception` | For `blocked` and `exception`, the count of findings in a blocking category of the sheet or at a blocking level of a SARIF file, with the exception where one is recorded |
| `Media` | `recorded` or `not recorded` | The count of files and the time |
| `Bill of materials` | `recorded` or `not recorded`. The row does not block the release | Where it was read from, its SHA-256, and the counts of its packages and advisories |
| `Baseline` | `confirmed`, `not confirmed`, or `withdrawn`, where the tag names another commit than the one confirmed | The person, the time, and the reason |
| `Problems` | `declared` or `not declared` | The count of problems and the day they were declared as open on |
| `Promotion` | `decided` or `not decided` | The person, the time, and the decision |
| `Gate` | `present`, `absent`, or `continues on error`, as the newest policy check read the gate step of the repository's pipeline, or `not read` until a policy check runs. The row does not block the release | The check's detail, and when it was read |
| `Branch` | The branch the tag's commit is on, or `not known` where the store lacks that commit. The row does not block the release | `integration branch`, `release branch`, or `off branch` for a branch the repository's branching scheme does not name |
| `ATC` | `passed`, `passed with issues`, `failed`, or `not run`, or `not used` for a repository whose table has `atc = false`. Present where the settings file has the `evidence_store` line of the `atc` section | The build and the ATC version of the latest ATC run of the commit the tag marks on the integration branch |

The `ATC` row reads the newest run of the release's commit on the integration branch or built from the tag, with the job's status when ATC's store step ran. With the kit's gate before the store step, a build the gate stopped reads `failed` here. Where the gate comes after it, such a build reads `passed` where ATC's gates passed, and the release audit shows the stop.

## Problem Declaration

`cm release problems <tag>` shows a first line and a count, a table of the problems, and a line for the Duplicates it left out.

| Line | Contents |
| --- | --- |
| `Problems of`, the tag, `declared, as open on`, then a day | The declaration this run recorded, with the release's day and whether it is the day of the baseline's confirmation or of the tag. Where the declaration has an area, `area` and the path follow `declared,`. With `--again`, the line reads `declared again`. With `--dry-run`, `to declare` in place of `declared`, and a last line `Dry run: nothing written` |
| The tag, `declared its problems on`, then a day | The declaration a run before this one recorded. This run left the store as it was. Where the declaration has an area, the line reads `declared its problems of area`, then the path |
| `Problems:`, then a count | The count of problems, or `none open on`, then the day |
| `Duplicates left out:`, then work item ids | The work items open on the day that are marked a Duplicate of another |
| `Declaration`, a number, `of`, then a day | A declaration of the release that a declaration made with `--again` withdrew. The line gives its count of problems, who withdrew it, and why |

| Column | Contents |
| --- | --- |
| `Work item` | The problem's work item |
| `Type` | Its work item type |
| `Category` | `DR` for a Feature that is a discrepancy report, blank for a defect |
| `Title` | Its title on the release's day |
| `State at delivery` | Its state on the release's day |
| `State now` | Its state at its latest revision in the store. Present when a run before this one recorded the declaration |

## Release Values Load

`cm release values` shows `Release values loaded from` and the sheet's path, or `to load` in place of `loaded` on a dry run and for a sheet with a skipped row. A dry run adds `Dry run: nothing written`. A sheet with a skipped row adds the line the Release Values Sheet section of [Release Files](Release-Files.md) gives. Then it shows `Read:` and the count of rows, a line for each tag with its count of rows, and `Skipped:` with each skipped row's line and reason, or `none`. With `--json` it shows the counts read and kept, the count of each tag, and the skipped rows.

## Software Version Description

`cm release svd <tag>` shows `Software Version Description of` and the tag, then a line for each value of the release values sheet, its name, the value, and `from` the record it came from. When the description is written, its last line is `Wrote` and the document's path, `output/reports/svd-<tag>-<time>.md`. Otherwise a line names each thing absent, and the last line is `No document written`.

| Line | Meaning |
| --- | --- |
| `absent:`, a value's name, `from`, and a record | The release values sheet lacks that value for the tag |
| `absent: svd.`, a line's name, `in the settings file` | The `svd` section lacks the line |
| `absent: section`, a number and title, `from the file`, and its name | The sections folder lacks a file of that name, or the file has 0 bytes |
| `absent: the media; record it with cm release media` | The release's media is not recorded |
| The tag, `has not declared its problems; run cm release problems` | The release has not declared its problems |
| `absent: the Proposed Fix of problem`, or `the Workaround of problem`, and the work item | The declared problem's field is blank in the store |

The document has a title page and the sections of DI-IPSC-81442A in order. The title page's revision is the `SVD Rev` value, and its date the `DocDate` value. Each section comes from the records, from its section file, or reading `This paragraph has been tailored out.` Section 1.1 lists each value with the record it came from. Section 3.1 lists the baseline's components and the media's date, and the software bill of materials, with its file's name, its format, and its SHA-256, where one is recorded. Section 3.2 lists the media's files with their sizes and SHA-256 hashes. Section 3.3 lists the changes `cm release contents` gives, and 3.5 the baseline's documents with their revisions. Section 3.7 lists each declared problem with its state on the release's day, its Proposed Fix, and its Workaround. With `--json` the command shows the tag and each value with its record. It also shows the absent lines, and the document's path where it wrote one.

## Design Readings

`cm release design` shows `Read`, the database, the side, `at`, the tag, and the count of each kind of object, then `Kept`, `Replaced the earlier reading`, or with `--dry-run` `Dry run: nothing written`. With `--json` it shows the database, the side, the release, the counts, and `kept`, `replaced`, or `dry run`. `cm release design-check` shows that the design and delivered databases are the same, or the count of differences and a row for each, with `Object type`, `Table`, `Object`, `Designed`, and `Delivered`. Its last line is `Evidence:` and the evidence file's path. With `--json` it shows the database, the release, the result, `same` or `differ`, the differences, and the evidence file's path.

`cm release design-audit` first shows a line that names the two releases and counts the changes, the changes not requested, and the requests not shown. A table of the changes follows, with `Change`, `Object type`, `Table`, `Object`, `Before`, `After`, and `Requested by`. Then, where they have rows, it shows the requests not shown, the requests of a commit made outside a change, and the data scripts, each under its own line. Its last line is `Evidence:` and the evidence file's path. With `--json` it shows the database, the release, the release before, the result, `pass` or `fail`, the changes, the three lists, and the evidence file's path.

## Software Bill Of Materials

`cm release sbom <tag>` shows `Bill of materials of`, the tag, and `recorded`, or `to record` with the line `Dry run: nothing written` on a dry run. These lines follow.

| Line | Meaning |
| --- | --- |
| `Source:` | The file's path, or the build's number and id, the artifact, and the file's path in it |
| `SHA-256:` | The file's SHA-256 hash |
| `Format:` | `SPDX 2.2` or `SPDX 2.3` |
| `Created:` and `Creators:` | When the tool wrote the file, and the organization and the tool that wrote it, as the file states them |
| `Packages:` | The count of packages, then a table of them with `Package`, `Version`, `Supplier`, `License`, `Package URL`, and `Described`. `yes` under `Described` marks the package the document describes, which is the release |
| `Files:` | The count of files the bill of materials lists |
| `Advisories:` | The count of security advisories, then a table of them with `Package`, `Version`, `Advisory`, `Severity`, and `Summary`, where the file has any. `Severity` reads `unknown` where the file leaves the severity out |

A comparison shows `Bill of materials of`, the tag, and what it compares with: `against` and the tag it compares with, `against the CMDB`, or `against the media`. A table of the differences follows, or `No difference`. `--check` and `--media` end with `Result:`, then `matches` or `differs from`, and the CMDB or the media.

| Comparison | Columns | Rows |
| --- | --- | --- |
| `--compare` | `Package`, `Change`, `Version`, `Earlier version` | `added`, `removed`, or `changed`, for a package other than the one the document describes |
| `--check` | `Name`, `Finding`, `Bill of materials`, `CMDB` | `not in the CMDB`, `not in the bill of materials` for a COTS or GOTS product, or `version differs`. The `CMDB` column gives the supplied product's version and origin |
| `--media` | `File`, `Finding`, `Bill of materials`, `Media` | `only in the bill of materials`, `only in the media`, or `hash differs`, with each side's hash |

With `--json` the record shows the tag, the source, and what the file states, and a comparison shows the tag, its rows, and its result.

## Media Lists

`cm release media` shows `Media of`, the tag, and `recorded`, then one row for a file, with `Item`, `Size`, and `Hash`. The first line ends with `in place of the record of` and that record's time when it replaces a record of the tag. `cm release verify` shows the columns of the transfer items, then a `Result` line that reads `intact` or `differs`.

## Expected Load Report

`cm install expect` shows this report, and saves it under `output/reports` before it writes the store. Where it cannot save the file, it leaves the store as it was and exits 2.

| Line | Meaning |
| --- | --- |
| `Load expected, <start> to <end>` | The times the load started and ended |
| `Dry run: nothing written` | Present on a dry run. The store is unchanged |
| `Nothing written: correct the skipped rows and load the sheet again` | Present for a sheet with a skipped row. The store keeps the last sheet loaded. On a dry run the line reads `A real run would write nothing: correct the skipped rows first` |
| `Read` | The count of rows in the sheet |
| `Added` | The site systems the store lacked, or `none`. Absent for a sheet with a skipped row, as are the `Changed`, `Removed`, and `Unchanged` lines |
| `Changed` | The site systems whose release or updates differ from the last load, or `none` |
| `Removed` | The site systems in the store that the sheet does not have, or `none` |
| `Unchanged` | The count of site systems whose expected release and updates the sheet did not change |
| `Skipped` | The rows left out, each with its line number and the reason in brackets, or `none` |

## Install Load Report

`cm install report` shows this report.

| Line | Meaning |
| --- | --- |
| `Load installs, <start> to <end>` | The times the load started and ended |
| `Dry run: nothing written` | Present on a dry run. The store is unchanged |
| `Read` | The count of rows in the table |
| `New` | The count of installs written |
| `Already loaded` | The count of installs the store had from a table loaded before, the same in each cell |
| `Corrected` | The installs the store had with other updates, media, installer, or case. The row replaces them. Each is named by its site, system, and date, or the line reads `none` |
| `Skipped` | The rows left out, each with its line number and the reason in brackets, or `none` |

Both loads exit 1 when the `Skipped` line names a row.

## Install List

`cm install list` shows one row for an install, newest first, with the columns `Date`, `Site`, `System`, `Release`, `Updates`, `Media`, `Installed by`, and `Case`, as the install table gave them.

## Site Comparison

`cm install compare` shows a first line with the time the figures describe, which is the earlier of the last sheet load and the last table load. Then it shows one row for a site system that differs, and the path of the CSV file.

| Column | Contents |
| --- | --- |
| `Site` | The site's name |
| `System` | The system's name |
| `Expected release` | The release the sheet names |
| `Installed release` | The release of the latest install |
| `Expected updates` | The updates the sheet names |
| `Installed updates` | The updates of the latest install |
| `Installed on` | The day of the latest install |
| `Difference` | `not installed`, `release differs`, `updates differ`, or `not expected`. With `--all`, also `matches` |

The latest install of a site system is the one with the latest date. Two installs with one date give the one loaded last.

## Document Load Reports

`cm document register` and `cm document reviews` show a report with these lines. `cm document submissions` and `cm document cdrls` show the first three, then `Kept` with the count of valid rows in the sheet, which are the rows in the store after a load. A sheet that a skipped row stopped shows `Skipped` in place of the `Kept` line. `cm document submissions` also shows `CDRL list:` after the first lines, with the count of CDRLs it checked each deliverable against, or `not loaded; deliverables not checked`. The count covers the CDRLs of every contract.

| Line | Meaning |
| --- | --- |
| `Load <loader>, <start> to <end>` | The load that ran, with the times it started and ended |
| `Dry run: nothing written` | Present on a dry run. The store is unchanged |
| `Read` | The count of rows in the sheet |
| `New` | The count of rows written |
| `Already registered`, or `Already loaded` for reviews | The count of rows the store had |
| `Corrected` | Present for reviews. Reviews the store had with other counts for the same reviewer and day, which the row replaces, or `none` |
| `Changed` | Present for the register. Registered revisions whose file or approval differs in this sheet, or `none`. The stored row stays |
| `Moved` | Present for the register. Registered revisions whose file is unchanged and at another path in this sheet, or `none`. The register records the path in this sheet |
| `Skipped` | The rows left out, each with its line number and the reason in brackets, or `none` |

## Document List

`cm document list` shows one row for a registered revision, in order of document and approval day.

| Column | Contents |
| --- | --- |
| `Document` | The document's identifier |
| `Title` | The document's title |
| `Revision` | The revision |
| `Approved on` | The day the revision was approved |
| `Approved by` | The person who approved it |
| `Reviewers` | The count of people who reviewed the revision. A reviewer who reviewed it twice counts once |
| `Open comments` | The comments open, counted from the latest review of each reviewer |
| `Review state` | `reviewed`, `open comments`, or `no review` |

## Library Check

`cm document verify` shows one row for a registered revision, with the columns `Document`, `Revision`, `File`, and `Result`. The result reads `intact` when the file's checksum equals the registered one, `altered` when it differs, and `missing` when the file is absent.

## Delivery Status

`cm document deliveries` shows a first line with the time of the submissions load, in UTC, then the day on this computer's clock that the statuses go by. The second line is `Contract:` with the contract the report lists as you gave it, or `all`. Then it shows one row for a deliverable in order of due day, and the path of the CSV file. The columns `Deliverable`, `Document`, `Revision`, `Due`, `Submitted`, `Letter`, and `Tracking` are as the sheet gave them. With `--json` the result also has `contract`, which is blank where the report lists every contract.

| Column | Contents |
| --- | --- |
| `Contract` | The contract the deliverable is on, as the CDRL list spells it, or as the sheet does while the list is still to be loaded |
| `Delivery Order` | The delivery order the deliverable is on, spelled as `Contract` is |
| `Registered` | `yes` when the revision delivered is in the register, `no` otherwise |
| `Decision` | The government's decision as the sheet gave it, `approved`, `approved with comments`, or `disapproved`. `awaiting` for a submitted row still waiting for its decision, and blank until the submission goes |
| `Decided` | The day of the decision, as the sheet gave it |
| `Decision Letter` | The number of the government's letter that gives the decision, as the sheet gave it |
| `Status` | `submitted`, `late`, `due`, or `overdue`. The kit counts against the day of the submissions load |

The report lists one contract's deliverables, or every contract's. With `--contract <contract>` it lists that contract's, and with `--contract all` every contract's. With the option left out it lists the contract the settings file names under `[document]`, or every contract when the section leaves the contract out. A submission whose `Contract` cell is blank, loaded before the first CDRL list, is listed only with `--contract all`. The command exits 1 when a row it lists reads `overdue`, or when the latest row of a deliverable it lists reads `disapproved`. A deliverable is its contract, delivery order, and number together.

## Bundle List

`cm document bundles` shows one row for a bundle, with the columns `Tag`, `Commit`, `File`, `Built at`, and `Result`. The result reads `intact` when the file's checksum equals the recorded one, `altered` when it differs, and `missing` when the file is absent.

## Transfer List

`cm transfer list` shows one row for a transfer, newest first.

| Column | Contents |
| --- | --- |
| `Transfer` | The reference, which is the sending network's name, a dash, and a number |
| `Direction` | The direction, as the requester stated it |
| `Requester` | The person who asked for the transfer |
| `Reviewer` | The person who read the files before they crossed |
| `Agent` | The data transfer agent who approved the batch. Blank until the approval |
| `Media` | The media the files moved on |
| `Classification` | The classification of the batch |
| `Items` | The count of files the request listed |
| `State` | `requested`, `approved`, or `received` |
| `Result` | `intact` or `differs`, once the files are checked on arrival |
| `Requested at` | The time of the request |

## Transfer Items

`cm transfer request`, `cm transfer receive`, and `cm transfer show` show one row for a file. The request shows `Item`, `Size`, and `Hash`. The other commands show these columns.

| Column | Contents |
| --- | --- |
| `Item` | The file's path under the folder, with forward slashes |
| `Size` | The file's size in bytes |
| `Hash before` | The SHA-256 hash the request recorded. Blank for a file the manifest does not list |
| `Hash after` | The SHA-256 hash on arrival. Blank for a file that did not arrive |
| `Result` | `intact`, `altered`, `missing`, or `not listed` |

`cm transfer show` shows the transfer's facts above the rows, one to a line, each as a name, a colon, and a value. `Received by` names the person who checked the files on arrival, and is blank until then.

## Receipt List

`cm transfer receipts` shows one row for a receipt, newest first.

| Column | Contents |
| --- | --- |
| `Receipt` | The reference, which is the network's name, a dash, the letter R, and a number |
| `Sender` | The organization or person who sent the software |
| `Received by` | The person who received it |
| `Accepted against` | What the software was accepted against |
| `Checks` | The intake checks made, with a semicolon between them |
| `Exception` | An exception to the checks, when one was made |
| `Authorized by` | The person who authorized the exception |
| `Items` | The count of files |
| `Received at` | The time the receipt was recorded |

With `--reference`, the command shows one row for a file of that receipt, with the columns `Item`, `Size`, and `Hash`.

## Excerpt Load Reports

`cm excerpt map` and `cm excerpt interfaces` show a report with the lines `Load map` or `Load interfaces`, `Read`, `Kept`, and `Skipped`. `Kept` counts the valid rows of the sheet, which are the rows in the store after a load. A sheet that a skipped row stopped shows `Skipped` in place of the `Kept` line. `Skipped` names a row left out by its line number, with the reason in brackets.

The map and interfaces sheets are loaded whole or not at all. The Load Report section above gives the lines a report of such a sheet has when a row is skipped.

## Component List

`cm excerpt components <change-id>` shows a first line with the change's id, then one row for a component and one for an interface.

| Column | Contents |
| --- | --- |
| `Kind` | `component` or `interface` |
| `Name` | The component's or the interface's name |
| `Files` | For a component, the count of files the change touched in it |
| `Note` | For a marked component, `not affected:`, the reason, and the name of the person who marked it |

| Line | Contents |
| --- | --- |
| `Unmapped files:` | The files outside each pattern of the map, or `none` |
| `File:` | The path of the names file, which leaves out the marked components |

## Release Excerpt Check

`cm excerpt check <tag>` shows one row for a change the release installs, with the columns `Change`, `Type`, and `Title`, then these.

| Column | Contents |
| --- | --- |
| `Excerpt` | `produced`, `unmapped files`, or `not produced`, from the change's latest component list |
| `Produced at` | The time of that list |

## Services Load Report

`cm service register` shows the lines of the expected load report, with services in place of site systems, and one more line.

| Line | Meaning |
| --- | --- |
| `Unknown dependencies` | A service and a service it depends on that the sheet's rows leave out, or `none` |

The load exits 1 when the `Skipped` line names a row or the `Unknown dependencies` line names a service.

## Service List

`cm service list` shows one row for a service, with the columns `Service`, `Owner`, `Host`, `Version`, `Support end`, `Criticality`, and `Depends on`, as the sheet gave them.

## Support Report

`cm service support` shows a first line with the time of the last register load, then one row for a service whose support ended or ends soon, soonest first.

| Column | Contents |
| --- | --- |
| `Service` | The service's name |
| `Owner` | Its owner |
| `Version` | Its version |
| `Support end` | The day its support ends |
| `Days left` | The days from the day of the load to that day. A minus sign means the day is past |
| `Support` | `ended` or `ends soon` |

## Service Impact

`cm service impact <service>` shows one row for a service that depends on the one you named.

| Column | Contents |
| --- | --- |
| `Service` | The dependent service's name |
| `Criticality` | Its criticality |
| `Through` | The path from it to the service you named, with `>` between the services |

## Service Requests

`cm service requests` shows a first line `As of` with the later of the work item load's and the services load's times, then one row for a work item of the request type, and for one of the change type that names a service, then `File:` with the CSV file it wrote under `output/reports`, whose name starts with `service-requests-`.

| Column | Contents |
| --- | --- |
| `Id` | The work item's id |
| `Kind` | `request` or `change` |
| `Title` | The work item's title |
| `Service` | The service the work item names |
| `State` | The work item's latest state |
| `Decided by` | For a change whose approval stands, the person who moved it into the approved state |
| `Decided at` | The time of that move |
| `Finding` | `no service named`, `unknown service`, `approved outside the board`, or blank for a row that passes |

## Findings List

`cm governance findings <tag>` shows the first line of the release audit, then one row for a finding, then a line that says whether the release may ship. A design finding is a difference that the last `cm release design-audit` or `cm release design-check` of a database found for the release. Its id has one of these forms, with a hyphen for a space in a name.

| Column | Contents |
| --- | --- |
| `Commit` | The first eight characters of the commit's id, or a design finding's id, such as `Planner/audit/added/column/Orders.Region` |
| `Status` | The commit's status in the release audit. For a design finding of the audit, `not requested` or `not shown`. For one of the comparison, `on the designed side alone`, `on the delivered side alone`, or `the two types differ`. A design finding's status ends with `found` and the day of the run that last found it, so the day shows when the databases were last read |
| `Change` | The change the commit's pull request leads to. For a request not shown, each change whose script asked for it |
| `Owner` | The person the finding is assigned to |
| `Due` | The day the finding is due to be settled |
| `Disposition` | `open`, `overdue`, `accepted`, or `resolved`. A finding is overdue when its due date is before the day of the audit's `As of` time |
| `Accepted by` | The person who accepted the finding |
| `Reason` | The reason for the acceptance |

A resolved design finding has `Status` and `Change` blank.

| Design finding | Id |
| --- | --- |
| A change outside each script's requests | `<database>/audit/`, then `added`, `removed`, or `retyped`, then the kind of object and the object, as in `Planner/audit/added/column/Orders.Region` |
| An object a script asked for that the design does not show | `<database>/audit/not-shown/`, then `add`, `delete`, or `update`, then the kind of object and the object |
| A difference of the comparison | `<database>/check/`, then the kind of object and the object, as in `Planner/check/table/Log` |

A column's or a key's object is its table and its name, joined by a period.

The line after the table reads `The release may ship`, or `The release may not ship`, a colon, and the count, and `open or overdue`. Where an approved acceptance has an open corrective action, the line `Corrective actions open:` and a table follow it.

## Approvals List

`cm governance approvals` shows one row for an approval, newest first.

| Column | Contents |
| --- | --- |
| `Kind` | The kind of approval. See the next table. |
| `Item` | What was approved. For a change it is the id and the title. For a transfer it is the reference. For a document revision it is the document and the revision. For a finding it is the release tag and the commit, or the design finding's id. For an accepted commit it is the branch and the commit |
| `Approved by` | The person who approved or accepted it |
| `Approved at` | The time, or for a document revision the day |

| Kind | Approval |
| --- | --- |
| `change` | The approval of a change |
| `service change` | The approval of a change to a shared service |
| `transfer` | The approval of a transfer |
| `document revision` | The approval of a document revision |
| `finding accepted` | A person's acceptance of a finding of a release audit |
| `commit accepted` | A person's acceptance of a flagged commit on the integration branch |
| `acceptance` | The chief engineer's approval of an acceptance of commits. The item is the branch and the acceptance's identifier, then the count of its commits, or the last day of its period |
| `baseline confirmed` | The configuration management lead's confirmation of a release's baseline. The item is the release's tag |

## Control Day

`cm governance control` with a day shows the branch's name, `is controlled from`, the day, and the person who decided it. With `--commit` or `--tag` it shows the commit, or the release and its commit, in place of the day. A dry run shows the same line, then `Dry run: nothing written`.

With `--withdraw` it shows `The control commit`, or `The control release` with its tag, the commit, the branch, `is withdrawn by`, the name, and the reason. A second line reads that the branch is controlled from its control day again, or that its control point is still to be recorded. The last line names `cm governance decisions`, or reads `Dry run: nothing written`.

With the day, the commit, and the tag left out, it shows `Policy in effect on` and the branch's name, then one line for each part of the branch's policy. The gate shows the same lines under `Decisions:` in the build's log, after the name of the decisions file it read. With `--json` the parts are the entries of one object.

| Line | Contents |
| --- | --- |
| `Control` | The control point: the day, the converted commit, or the audited release with its commit and audit reference, with who decided it and the plan reference, `not stated` where the decision left it out. `none` until a control is recorded |
| `Report period` | The approved report period with the latest end day, by its acceptance, `until` its end day, or `ended` after it. `none` until a report period is approved |
| `Closed release` | The newest closed release and the commit its tag marked. `none` until a release is closed |
| `Acceptances` | The acceptances of commits in effect, by identifier, and the count of commits cm-kit 0.1.0 accepted. `none` until an acceptance is recorded |
| `Withdrawn control` | Present where the branch has a withdrawn control commit or control release. Each one's commit and kind, and its tag for a release. Then the person who withdrew it, with the day and the reason |

## Acceptances

`cm governance settle` with a commit, or with `--from` and `--through`, shows `Acceptance`, the new identifier, `proposed for`, the count of its commits, the branch, and the person who proposed it. A table of its commits follows, with the columns `Commit`, `Pull request`, `Status`, and `Date`, then `Evidence:` and the path of the list it wrote, and the command the chief engineer runs to decide it. With `--report` it shows the same first line for a report period, with its end day in place of the count. A dry run shows `Dry run: nothing written` in place of the evidence line.

With a disposition it shows `Acceptance`, the identifier, `on`, the branch, `is`, the disposition, `by`, and the person. After an approval a line names `cm governance decisions`, which brings the decision to the builds. `--reschedule` shows the action's new due day. `--withdraw` shows that the acceptance, or the acceptance cm-kit 0.1.0 made of a commit, is withdrawn, and by whom.

`cm governance settled` shows a row for each acceptance of the integration branch, by identifier. It shows `No acceptance on` and the branch's name for a branch whose acceptances are still to be recorded.

| Column | Meaning |
| --- | --- |
| `Acceptance` | The identifier, `A-` and a number |
| `Class` | `minor` or `major` |
| `Disposition` | `proposed`, `approved`, `deferred`, `disapproved`, or `closed` |
| `Covers` | The count of its commits, or `until` and the end day of a report period |
| `Owner` | Who owns the corrective action |
| `Due` | The corrective action's due day |
| `Action` | `open`, `overdue` once the due day passed, or `closed` |
| `Withdrawn by` | The person who withdrew the acceptance, blank where it stands |

Then a table lists each commit that cm-kit 0.1.0 accepted on its own, with the columns `Commit`, `Accepted by`, `Reason`, `Accepted at`, and `Withdrawn by`. With `--json` the acceptances are under `acceptances`, and those commits under `earlier`.

`cm governance findings` lists, after its verdict, each approved acceptance whose corrective action is open, under `Corrective actions open:`, with the columns of `cm governance settled`. With `--json` they are `actions`.

## Closed Release

`cm governance close` shows `Release`, the tag, `on`, the branch, `is closed at commit`, the first eight characters of the commit, and the person. Where the close made an acceptance of the findings accepted at the audit, a line names it. A last line says to load the code and bring the decisions file to the integration branch. With `--withdraw` it shows `The close of`, the tag, the branch, and the person who withdrew it.

The branch list reads a commit the newest closed release reaches as `closed` where its own status does not pass. `cm change list --json` gives each row two more entries: `Own status`, the commit's status judged with acceptances and closes left out, and `Acceptance`, the acceptance in effect that covers it, `earlier` for one cm-kit 0.1.0 made, or blank.

## Governance Measures

`cm governance measures <tag>` shows `Governance measures of`, the tag, `since`, and the release before it, then a row for each measure, with the columns `Question`, `Measure`, and `Count`.

| Measure | Count |
| --- | --- |
| `Commits` | The commits the release adds, by status |
| `Report days` | The days of an approved report period after the release before, through this release's tag |
| `Days to settle` | For the flagged commits the kit judged, the mean and the longest days from the first flag to the first passing reading, then the counts settled and not settled |
| `Corrected` | The flagged commits that read `authorized` now |
| `Acceptances` | The acceptances that cover the release's commits, by classification and disposition, then their corrective actions open and closed |
| `Findings` | The release's findings open, accepted, and resolved |

`cm governance measures --trend` shows a row for each release with the columns `Release`, `Flagged`, and `Findings`, then the rows `Mean` and `Standard deviation`.

## Decisions File

`cm governance decisions` shows `Decisions file:` and the path of the file it wrote, then a line that says a build reads it as `cm-decisions.json` in its workspace folder.

| In the file | Meaning |
| --- | --- |
| `workspace` | The workspace's name, from the settings file |
| `network` | The network's name, from the settings file |
| `branch` | The integration branch |
| `written_at` | The time the file was written |
| `controlled_from` | The control day, with who decided it, the reason, and when it was recorded. It is `null` until a control day is recorded |
| `controlled_from_commit` | The control commit of a branch converted from Subversion, or of a release audited before the kit, with who decided it, the reason, and when it was recorded. It is `null` until such a decision is recorded, and again after a withdrawal |
| `accepted` | One entry for each commit an acceptance in effect covers. Its `commit` is the commit's whole id. Its `by` is the person who approved the acceptance, and `reason` the justification. Its `at` is the time of the approval, and `acceptance` the identifier, blank for an acceptance cm-kit 0.1.0 made |
| `acceptances` | Each acceptance of the branch whole, by `id`, with its disposition and its commits, withdrawn ones too |
| `report_until` | The approved report period with the latest end day: its `acceptance` and its `until`. It is `null` until a report period is approved |
| `closed_releases` | Each closed release of the branch. An entry has the release's `tag` and the `commit` its tag marked. It names who decided the close and why, the acceptance the close made, and the withdrawal where the close was withdrawn |
| `releases` | Each release's finding records and baseline confirmation |

A build refuses a file whose `workspace` and `network` are not its settings file's, and one where an entry is missing or in another form. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md). It refuses a file whose `accepted` names an acceptance the file does not give as approved or closed, and a `report_until` that names an acceptance the file does not give as approved. The build's log names the file and the decisions it read under `Decisions:`.

## Warehouse Tables

The `cm warehouse tables` commands show these lines.

| Command | What it shows |
| --- | --- |
| `cm warehouse tables plan` | The warehouse database, the count of dimensions and facts, and the schema, then a line for each CM table a dimension reads and the CM database lacks |
| `cm warehouse tables check` | The database and `ready` where it has the whole plan. Otherwise a line `lacks:` with the first line of each statement it lacks, a line `describes otherwise:` with each description `apply` sets, and a line for each column the database types otherwise and each table the plan does not state |
| `cm warehouse tables script` | `Wrote`, the path of the script, and its count of statements. The script is `output/scripts/<warehouse-database>-<schema>.sql` under the workspace folder, one batch of statements after another, each ended with `GO`, to run by hand |
| `cm warehouse tables apply` | The count of statements it ran |
| `cm warehouse tables drop` | The database and the count of tables it dropped. With `--dry-run`, the script. With `--json` alone, an object with `database` and `dropped`, the count |

`cm warehouse dimensions` shows a line for each dimension with the rows it opened, closed, and retired, and the rows it left unchanged. With `--dry-run` it shows a line for each row it would open, close, or retire, with the Name of its record, then the line `Dry run: nothing written`.

`cm warehouse control` shows a table with a row for each loader in each workspace and network: `Loader`, `Network`, `Workspace`, `Last run` in UTC, `Watermark`, and `Message`, what the last run reported. Before the first load it shows `No load has run in`, then the warehouse database.

`cm warehouse settings` shows `Added to`, the settings file's path, and the section it added.

`cm warehouse facts` shows a line for each fact with the rows it read, added, changed, and left unchanged. A line `fact_install:` follows for each Name outside the dimension rows. A line `Not loaded:` names the record types of the export the load skips. With `--dry-run` it shows a line for each row it would add or change, then the line `Dry run: nothing written`.

## Result Lines

A command that records one decision shows one line to confirm it. The table shows the line of a real run. Each of these commands except `cm excerpt mark` takes `--dry-run`. On a dry run the line reads `to record`, `to approve`, `to confirm`, or `to build` in place of `recorded`, `approved`, `confirmed`, or `built`, and the line `Dry run: nothing written` follows it. The lines of `cm governance assign` and `cm governance accept` read the same on a dry run, with that line after them.

| Command | Line |
| --- | --- |
| `cm excerpt mark` | The component's or the interface's name, then `marked as not affected by change` and the change's id. Where it replaced a mark, `, in place of the mark by`, the replaced mark's name, and its reason. With `--clear`, `Mark cleared for`, then the component and the change |
| `cm transfer approve` | `Transfer <reference> approved by <agent>`, then the path of the manifest |
| `cm transfer receipt` | `Receipt <reference> recorded`, then one row for a file with `Item`, `Size`, and `Hash` |
| `cm release exception` | `Scan exception for <tag> recorded, by <name>` |
| `cm release confirm` | `Baseline of <tag> confirmed, by <name>, at commit`, then the first eight characters of the commit the tag names. While the release may not ship, `<tag> may not ship:`, the count of findings open or overdue, and the findings |
| `cm release promote` | `Promotion decision for <tag> recorded, by <name>`. While the baseline is not confirmed, `The baseline of <tag> is not confirmed` or `is withdrawn` |
| `cm governance assign` | `Finding <commit> of <tag> assigned to <owner>, due <day>` |
| `cm governance accept` | `Finding <commit> of <tag> accepted by <name>`. With `--withdraw`, `Acceptance withdrawn for finding <commit> of <tag>` |
| `cm governance settle` | `Commit <commit> on <integration-branch> is accepted by <name>`. With `--withdraw`, `The acceptance of commit <commit> on <integration-branch> is withdrawn` |
| `cm governance control`, with a day | `<integration-branch> is controlled from <day>, decided by <name>` |
| `cm document bundle` | `Bundle of <tag> built`, then a `File:` line with the bundle's path and a `SHA-256:` line with its checksum. Where the tag has files kept with Git Large File Storage, a line `Outside the bundle:` with their count, then a line for each path |
