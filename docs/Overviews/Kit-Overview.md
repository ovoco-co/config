# Kit Overview

The kit is a command-line program named `cm`. It reads the work items, pull requests, and commits that Azure DevOps Server records. From them it reports whether a commit on the integration branch came from a change the product owner approved. This page says who uses the kit, what its modules are, and where it writes. To try it, follow [First Run](../Tasks/First-Run.md).

## Users

| Role | Use of the kit |
| --- | --- |
| Configuration management lead and analysts | Run the loads, the branch check, and the status reports from a terminal |
| Requirements developer | Runs the intake commands after an export from the customer's tracker, and reads the parents report of a release |
| Pipeline engineer | Puts the kit's steps in the pipeline definition |
| Developer | Runs no kit command. The kit reads the pull request and the work item link that a developer's work leaves on the server. [Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) says what it reads |
| Records owner | Registers the approved document revisions and their reviews |
| Data manager | Records the deliverable submissions |
| Requester | Lists the files of a transfer and asks for the move |
| Data transfer agent | Reads a transfer's request and approves the batch |
| Database designer | Keeps the file to component map that the Excerpt module reads, and builds the warehouse's tables |
| DBA group | Scripts each database change and reviews the changes the other members script, and keeps the design database. The kit reads the scripts and the pull request's link. Runs no kit command |
| Product owner | Approves a change on the server, and the kit reads the approval from there |
| Chief engineer | Decides which findings of a release audit are acceptable, decides the control day, and accepts a commit that reached the integration branch with no approved change. The lead records each decision |
| Team lead | Approves pull requests into the integration branch with a project lead, answers for the pull requests the review reports flag, and says which components a change did not affect. Runs no kit command |
| Build engineer | Tags a release and acts when the gate stops a build |
| Project administrator | Sets the states, fields, and branch policies on the server |
| Integration test leader | Judges a branch ready for integration testing from the branch check and the unit test audit, and reads the test trace of a release |

## Modules

The kit is built in modules. A module serves one part of the team's work, and its name is the first word of its commands.

| Module | Purpose |
| --- | --- |
| [Record](Record.md) | Keeps the store and loads it from the server |
| [Intake](Intake.md) | Turns a customer change request into a Feature with its branch |
| [Change](Change.md) | Ties a commit on the integration branch to the approved change it was made for |
| [Pipeline](Pipeline.md) | Links a pull request to its change and stops a build whose change is unapproved |
| [Status](Status.md) | Produces the status reports from the store |
| [Release](Release.md) | Lists the releases, what each installs, and audits a release from its tag |
| [Install](Install.md) | Records what each site system should run and compares it with the installs reported |
| [Warehouse](Warehouse.md) | Builds the warehouse the dashboards read, and loads it from the CM tables and the record export |
| [Document](Document.md) | Registers controlled document revisions, their reviews, and the deliverable submissions |
| [Transfer](Transfer.md) | Records a move of files between networks, with a hash of each file before and after |
| [Excerpt](Excerpt.md) | Lists the components and interfaces a change touched |
| [Service](Service.md) | Keeps the register of shared services and checks the requests and changes made for them |
| [Governance](Governance.md) | Records the owner and the acceptance of each audit finding, and reports the approvals |

Where you run ATC, the traceability tool, you keep ATC for tracing requirements to code and tests. The kit reads ATC's results into its own record, as [ATC](../Concepts/ATC.md) explains.

A record has one owner, which is the module that writes it. The other modules read it. The one exception is `cm pipeline gate`, which takes Governance's control day and accepted commits from the decisions file into the store. [Exchanges](../Reference/Exchanges.md) lists what passes between the roles and which module records it.

## Workspace Folder

The kit runs from a folder you make, called the workspace folder. You write one file in it, `settings.toml`, which tells the kit the address of the server, the project, and the repositories to read. The kit writes its own files under that folder and in no other place on the computer.

| In the workspace folder | Purpose |
| --- | --- |
| `settings.toml` | The settings file. You write it, and the kit reads it |
| `record.db` | The store, a SQLite database with what the kit has loaded |
| `output` | The files the kit writes for you to keep or hand on, such as the reports and the evidence files. [Record Store](../Concepts/Record-Store.md) lists its folders |

[Record Store](../Concepts/Record-Store.md) explains the store, and [Settings File](../Reference/Settings-File.md) lists the lines of `settings.toml`.

## Commands

A command is `cm`, then the module, then a verb, as in `cm record status`. The table shows what each exit code means, so a script or a pipeline step can act on them.

| Exit code | Meaning |
| --- | --- |
| 0 | The command ran, and its output has no item for a person to look at |
| 1 | The command ran, and its output lists an item for a person to look at |
| 2 | The command could not run. It prints the reason. `cm intake create` prints its report first, with the line that was refused |

Add `--json` after `cm` to print a result as JSON, for a command that has a JSON form. `cm record create`, `issue`, and `model`, `cm pipeline template`, `cm document bundle`, `cm transfer approve`, `cm excerpt mark`, `cm governance assign`, `accept`, `settle`, and `decisions`, and `cm release exception` and `promote` print text either way. Add `--workspace <workspace-folder>` after `cm` to name the workspace folder when the terminal is in another folder. [Commands](../Reference/Commands.md) lists the commands with their options.
