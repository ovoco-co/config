# Overview

The kit is a command-line program named `cm`. It reads the work items, pull requests, and commits that Azure DevOps Server records. From them it reports whether a commit on the integration branch came from a change the product owner approved. To try it, follow [First Run](First-Run.md).

## Users

| Role | Use of the kit |
| --- | --- |
| Configuration management lead and analysts | Run the loads, the branch check, and the status reports from a terminal |
| Requirements developer | Runs the intake commands after an export from the customer's tracker, and reads the parents report of a release |
| Pipeline engineer | Puts the kit's steps in the pipeline definition |
| Developer | Runs no kit command. The kit reads the pull request and the work item link that a developer's work leaves on the server. Branch And Pull Request on [Development](../User-Guide/Development.md) says what it reads |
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

The kit is built in modules. A module serves one part of the team's work, and its name is the word after `cm` in its commands, as in `cm record load`. The second column names the chapter with the module's tasks.

| Module | Chapter of the User Guide | Purpose |
| --- | --- | --- |
| `record` | [Records](../User-Guide/Records.md) | Keeps the store and loads it from the server |
| `intake` | [Change Requests](../User-Guide/Change-Requests.md) | Turns a customer change request into a Feature with its branch |
| `change` | [Change Control](../User-Guide/Change-Control.md) | Ties a commit on the integration branch to the approved change it was made for |
| `pipeline` | [Change Control](../User-Guide/Change-Control.md) | Links a pull request to its change and stops a build whose change is unapproved |
| `status` | [Reports](../User-Guide/Reports.md) and [Metrics](../User-Guide/Metrics.md) | Produces the status reports and the metrics from the store |
| `release` | [Releases](../User-Guide/Releases.md) and [Release Delivery](../User-Guide/Release-Delivery.md) | Lists the releases, what each installs, and audits a release from its tag |
| `install` | [Sites](../User-Guide/Sites.md) | Records what each site system should run and compares it with the installs reported |
| `warehouse` | [Reports](../User-Guide/Reports.md) | Builds the warehouse the dashboards read, and loads it from the CM tables and the record export |
| `document` | [Documents](../User-Guide/Documents.md) | Registers controlled document revisions, their reviews, and the deliverable submissions |
| `transfer` | [Transfers](../User-Guide/Transfers.md) | Records a move of files between networks, with a hash of each file before and after |
| `excerpt` | [Model Excerpts](../User-Guide/Model-Excerpts.md) | Lists the components and interfaces a change touched |
| `service` | [Shared Services](../User-Guide/Shared-Services.md) | Keeps the register of shared services and checks the requests and changes made for them |
| `governance` | [Governance](../User-Guide/Governance.md) | Records the owner and the acceptance of each audit finding, and reports the approvals |

Where you run ATC, the traceability tool, you keep ATC for tracing requirements to code and tests. The kit reads ATC's results into its own record. See ATC Runs on [Change Control](../User-Guide/Change-Control.md).

A record has one owner, which is the module that writes it. The other modules read it. The one exception is `cm pipeline gate`, which takes Governance's control day and accepted commits from the decisions file into the store. [Exchanges](../Reference/Exchanges.md) lists what passes between the roles and which module records it.

## Workspace Folder

The kit runs from a folder you make, called the workspace folder. You write one file in it, `settings.toml`, which tells the kit the address of the server, the project, and the repositories to read. The kit writes its own files under that folder and in no other place on the computer.

| In the workspace folder | Purpose |
| --- | --- |
| `settings.toml` | The settings file. You write it, and the kit reads it |
| `record.db` | The store, a SQLite database with what the kit loaded |
| `backups` | The copies of the store the kit makes before it changes the store's tables |
| `output` | The files the kit writes for you to keep or hand on, such as the reports and the evidence files. Record Store on [Records](../User-Guide/Records.md) lists its folders |

Record Store on [Records](../User-Guide/Records.md) explains the store, and [Settings File](../Reference/Settings-File.md) lists the lines of `settings.toml`.

## Commands

A command is `cm`, then the module, then a verb, as in `cm record status`. The table shows what each exit code means, so a script or a pipeline step can act on them.

| Exit code | Meaning |
| --- | --- |
| 0 | The command ran, and its output has no item for a person to look at |
| 1 | The command ran, and its output lists an item for a person to look at |
| 2 | The command could not run. It prints the reason. `cm intake create` prints its report first, with the line that was refused |

Add `--json` after `cm` to print a result as JSON, for a command that has a JSON form. `cm record create`, `issue`, and `model`, `cm pipeline template`, `cm document bundle`, `cm transfer approve`, `cm excerpt mark`, `cm governance assign`, `accept`, `settle`, and `decisions`, and `cm release exception` and `promote` print text either way. Add `--workspace <workspace-folder>` after `cm` to name the workspace folder when the terminal is in another folder. [Commands](../Reference/Commands.md) lists the commands with their options.

## Kit Summary

The kit shows, from records the team already keeps on Azure DevOps Server, whether each commit in a build came from a change the product owner approved. Each team changes a little in how it works, and in return the kit gives a branch check, a release audit with evidence, and its status reports from one command each. A manager who has to decide whether to adopt it reads the sections below.

### Results

| Result | From |
| --- | --- |
| A list of the integration branch's commits, each with the approved change behind it or the reason it has none | The branch check |
| A build that stops when its commit has no approved change | The gate, once its steps are in the pipeline that builds the product. It also stops on a commit of the branch beneath the one it builds |
| An audit of each release, with a file of evidence and a named owner for each finding | The release audit |
| The change status, approved changes, and peer review reports | The status commands |
| Each pull request's and each release's ATC result beside its approval, with a check that ATC's stored evidence is unchanged | The ATC commands, where you run ATC |
| For a release, the requirements with their code, tests, design elements, and parents, beside the changes that delivered them | The trace reports, where you run ATC |
| A record of what each site runs, of the controlled documents, and of each move of files between networks | The other modules |

### Changes To Each Team's Work

| Team | Change to its work |
| --- | --- |
| Product owner | Moves each Feature, and each Bug that has no parent, into an Approved state on the server |
| Developers | Link each pull request to the Story or Bug it was done under. Branch names and titles stay theirs. Each developer completes their own approved pull request as a squash |
| Team leads and project leads | Approve each pull request into the integration branch, which is the unit test audit |
| Project administrator | Adds the Approved state and turns on the branch policies, once |
| Pipeline engineer | Puts the kit's wheel where the build agent reads it and adds its pipeline, once. Replaces the pipeline's token when it expires |
| Build engineers | Tag each formal, update, and engineering release before its build, with an annotated tag on a commit of the integration branch, in a form you state |
| Requirements developer | Converts each change request export with the kit, in place of making the Features by hand |
| Configuration management | Runs the loads, the checks, and the reports, and keeps the kit's record |
| Records owner, data manager, database designer | Keep their sheets as before, and load each with one kit command in a terminal |
| Requester and data transfer agent | Record each transfer with a kit command, beside the site's own authorization |
| Chief engineer | Decides each finding of a release audit and the control day, and accepts a commit that reached the integration branch with no approved change. The lead records each decision under the engineer's name |

### Requirements

The kit installs from a folder of wheels, its own and those of the packages it needs, with no package index. It needs Python 3.12 or later on the computer that runs it, an account on the server, and a folder for its record.

### Limits

[Limits](Limits.md) states where each check stops and what is still to be proved. The main points are these. The gate judges the commit a build is made from and the commits of the branch beneath it, and the release audit is the check that states what one release adds. The kit judges a commit by its links and approvals, and not by what the commit changes. The kit ran with several commands at once in one workspace folder over a share on one computer.
