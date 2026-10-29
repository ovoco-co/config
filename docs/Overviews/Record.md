# Record

Record keeps the store and loads it from the server. The configuration management lead or an analyst runs it. The other modules read what Record loads, so its loads run first. [Record Store](../Concepts/Record-Store.md) explains what the store is.

## Behavior

`cm record start` writes the settings file from your values and makes the store, and a second start with the same values leaves the folder as it was. `cm record create` makes the store in the workspace folder, with one table for a record type.

`cm record resume` reads the workspace folder against the order of [Tasks](../Tasks.md), lists the pages it shows done, and names the next page with its command. `cm record restart` empties the store's rows and the output folder in place, keeping the settings file, so the pages start again from the top.

Record keeps no configuration item number. A configuration item's number is CMDB-kit's: an alias of kind `CI Number` on the item's record, which CMDB-kit's data files and its workbooks show. No report of the kit reads one. A store made before the kit stopped keeping numbers keeps its `configuration_item` table, which no command reads.

The work item load reads the project's work items from the server. It writes a row for a revision of a work item. It also writes a row when a work item changes state, with the person who changed it and the time. The approval of a change is one of those state changes.

The code load reads the commits on each repository's integration branch and the pull requests into it. A commit on two repositories' branches is kept once for each. For a pull request it reads the linked work items, the reviewers' votes, and the commits the pull request brought.

The tag load reads each repository's tags and the commits each reaches, which Release reads. The files load reads the files each commit on the `code` section's integration branch changed, which Excerpt reads.

The model command writes the kit's modules and record types as files a modeling tool imports.

A load writes a fact once. A second load of an unchanged server adds no row but the one in the load run record that counts the load, so you can run a load as often as you like. A load prints a report and keeps a copy under `output/reports`.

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

Record owns the records it loads from the server.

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

[Records](../Reference/Records.md) lists the fields. [Exchanges](../Reference/Exchanges.md) says who produces what Record loads and who reads it.
