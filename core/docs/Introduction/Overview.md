# Overview

The configuration management system is three kits and a module, each a command-line program. This page says what each one does and who uses it. It also says where each kit keeps its files, and how its commands report. Each role the Users table names reads it before installing a kit. A manager deciding whether to adopt the system reads Kit Summary. After this page you know which kit does each job.

| Kit | Command | What it does |
| --- | --- | --- |
| cm-kit | `cm` | Reads the work items, pull requests, and commits on Azure DevOps Server, and reports whether each commit came from an approved change. It keeps the rest of the configuration management record too |
| CMDB-kit | `cm cmdb` | Keeps the CM database on SQL Server, with the configuration items and their records. cm-kit builds its reporting warehouse from those tables |
| ATC with the additions | `atc-lab` | Traces a repository's requirements, code, test cases, and test results against each other. The additions run ATC in a build on Azure DevOps Server |
| cm-kit-platform | `cm platform` | A module of `cm` that lists the platform team's baselines from CMDB-kit records |

To try the system on one repository, follow [First Run](First-Run.md).

## Users

Each role works with the kits in its own way. [Roles](Roles.md) describes each role's work in full.

| Role | Use of the kits |
| --- | --- |
| Configuration management lead and analysts | Run the loads, the branch check, and the status reports from a terminal. The lead also keeps the CM database with `cm cmdb` |
| Requirements developer | Runs the intake commands after an export from the customer's tracker, writes its requirement files with ATC's converter, and reads the parents report of a release |
| Pipeline engineer | Puts the kit's steps in the pipeline definition |
| Developer | Works in Git and on the server alone. Where the repository runs ATC, its commit check runs `atc-lab` on the developer's files before each commit. The kit reads the pull request and the work item link that a developer's work leaves on the server. Branch And Pull Request on [Development](../User-Guide/cm-kit/Development.md) says what it reads |
| Records owner | Registers the approved document revisions and their reviews |
| Data manager | Records the deliverable submissions |
| Requester | Lists the files of a transfer and asks for the move |
| Data transfer agent | Reads a transfer's request and approves the batch |
| Database designer | Keeps the file to component map that the Excerpt module reads, and builds the warehouse's tables |
| DBA group | Scripts each database change and reviews the changes the other members script, and keeps the design database. The kit reads the scripts and the pull request's link. Works in the repository and on the server alone |
| Product owner | Approves a change on the server, and the kit reads the approval from there |
| Chief engineer | Decides which findings of a release audit are acceptable, decides the control day, and accepts a commit that reads `unauthorized` on the integration branch. The lead records each decision |
| Team lead | Approves pull requests into the integration branch with a project lead, answers for the pull requests the review reports flag, and says which components a change did not affect. Works on the server alone |
| Build engineer | Tags a release and acts when the gate stops a build |
| Project administrator | Sets the states, fields, and branch policies on the server |
| Integration test leader | Judges a branch ready for integration testing from the branch check and the unit test audit, and reads the test trace of a release |
| Records team | Fills in its workbook of the records it keeps in the CM database, and returns it to the configuration management lead |
| Platform maintainer | Reads the platform baselines with `cm platform` |

## Modules

cm-kit is built in modules. A module serves one part of the team's work, and its name is the word after `cm` in its commands, as in `cm record load`. The second column names the chapter with the module's tasks.

| Module | Chapter of the User Guide | Purpose |
| --- | --- | --- |
| `record` | [Records](../User-Guide/cm-kit/Records.md) | Keeps the store and loads it from the server |
| `intake` | [Change Requests](../User-Guide/cm-kit/Change-Requests.md) | Turns a customer change request into a Feature with its branch |
| `change` | [Change Control](../User-Guide/cm-kit/Change-Control.md) | Ties a commit on the integration branch to the approved change it was made for |
| `pipeline` | [Change Control](../User-Guide/cm-kit/Change-Control.md) | Links a pull request to its change and stops a build whose change is unapproved |
| `status` | [Reports](../User-Guide/cm-kit/Reports.md) and [Metrics](../User-Guide/cm-kit/Metrics.md) | Produces the status reports and the metrics from the store |
| `release` | [Releases](../User-Guide/cm-kit/Releases.md) and [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md) | Lists the releases, what each installs, and audits a release from its tag |
| `install` | [Sites](../User-Guide/cm-kit/Sites.md) | Records what each site system should run and compares it with the installs reported |
| `warehouse` | [Reports](../User-Guide/cm-kit/Reports.md) | Builds the warehouse the dashboards read, and loads it from the CM tables and the record export |
| `document` | [Documents](../User-Guide/cm-kit/Documents.md) | Registers controlled document revisions, their reviews, and the deliverable submissions |
| `transfer` | [Transfers](../User-Guide/cm-kit/Transfers.md) | Records a move of files between networks, with a hash of each file before and after |
| `excerpt` | [Model Excerpts](../User-Guide/cm-kit/Model-Excerpts.md) | Lists the components and interfaces a change touched |
| `service` | [Shared Services](../User-Guide/cm-kit/Shared-Services.md) | Keeps the register of shared services and checks the requests and changes made for them |
| `governance` | [Governance](../User-Guide/cm-kit/Governance.md) | Records the owner and the acceptance of each audit finding, and reports the approvals |
| `platform` | Platform Baselines, in the platform module's pages | Lists the platform baselines and shows what each contains. It comes in the package cm-kit-platform, installed beside cm-kit |

Where you run ATC, it traces requirements to code and tests, and cm-kit reads ATC's results into its own record. See ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md).

In cm-kit, a record has one owner, which is the module that writes it. The other modules read it. The exceptions are `cm pipeline gate` and `cm pipeline release-check`, which take Governance's decisions from the decisions file into the store. [Exchanges](../Reference/Exchanges.md) lists what passes between the roles and which module records it.

CMDB-kit has modules of its own, each a chapter of CMDB-kit's User Guide.

| Module | What it does |
| --- | --- |
| CM tables | Plans the CM tables from the model, writes the script that builds them, and creates what a database lacks |
| Data files | Checks the data files against the model and loads them into the CM tables |
| Working sets | Takes the database to a folder of files and back, records the cutover, backs up, and rebuilds |
| Team workbooks | Writes each team's workbook of the records it keeps, and takes the returned workbook in |
| Exchange files | Writes the sheets cm-kit loads, from the records |

The additions to ATC are one Python package, `atc-additions`. They add the commit to each ATC report, convert a change request export into requirement files, post the quality gate outcome to a pull request, and store each run's evidence on the build agent.

## Workspace Folder

Each of cm-kit and CMDB-kit runs from a folder you make, called its workspace folder. A kit writes its own files under its folder alone. ATC runs in the clone of the repository it traces.

| In cm-kit's workspace folder | Purpose |
| --- | --- |
| `settings.toml` | The settings file. You write it, and the kit reads it. It names the server, the projects, and the repositories to read |
| `cm-local.toml` | The settings of this computer alone, such as its clone folders and its wheel folder. Git leaves it out of the settings repository |
| `workspace.toml` | The pin, which names the cm-kit version the workspace runs and the version of each module package |
| `envs` | The workspace's environments, one for each pinned version, built from the wheel folder |
| `record.db` | The store, a SQLite database with what the kit loaded |
| `backups` | The copies of the store the kit makes before it changes the store's tables |
| `output` | The files the kit writes for you to keep or hand on, such as the reports and the evidence files. Record Store on [Records](../User-Guide/cm-kit/Records.md) lists its folders |

| In CMDB-kit's workspace folder | Purpose |
| --- | --- |
| `settings.toml` | The settings file. It names the workspace and the CM database on its SQL Server. It also says how to sign in, and names the model folder |
| `model` | The model, which states the record types and their attributes, with the data files of the records |
| `output\scripts` | The scripts the kit writes to build tables |
| `trial` | The source documents of a record collection, their numbered text, and the records drafted from them |

Record Store on [Records](../User-Guide/cm-kit/Records.md) explains cm-kit's store, and [Settings File](../Reference/Settings-File.md) lists the lines of cm-kit's `settings.toml`. Workspace Pin on [Workspaces](../Installation/Workspaces.md) explains the pin and the environments.

## Commands

A command is the kit's program, then the module, then a verb, as in `cm record status` or `cm cmdb records check`. cm-kit and CMDB-kit end each command with the same exit codes, so a script or a pipeline step can act on them.

| Exit code | Meaning |
| --- | --- |
| 0 | The command ran, and each check in it passed |
| 1 | The command ran, and its output lists an item for a person to look at |
| 2 | The command could not run. It shows the reason. `cm intake create` shows its report first, with the line that was refused |

Add `--json` after `cm` or `cm cmdb` to show a result as JSON, for a command that has a JSON form. `cm record create`, `issue`, and `model`, `cm pipeline template`, `cm document bundle`, `cm transfer approve`, `cm excerpt mark`, `cm governance assign`, `accept`, `settle`, and `decisions`, and `cm release exception` and `promote` show text either way. Add `--workspace <workspace-folder>` after `cm` or `cm cmdb` to name the workspace folder when the terminal is in another folder. [Commands](../Reference/Commands.md) lists cm-kit's commands with their options.

`atc-lab` takes the arguments ATC's own command takes. Before it calls ATC, it checks for ATC's known defects, and stops with exit code 64 and a message that names the cause when it finds one. Where ATC runs, `atc-lab` returns ATC's own code.

## Kit Summary

The system shows, from records the team already keeps on Azure DevOps Server, whether each commit in a build came from a change the product owner approved. CMDB-kit keeps the configuration items those changes deliver, in the CM database. Each team changes a little in how it works. In return cm-kit gives a branch check, a release audit with evidence, and its status reports from one command each. A manager who has to decide whether to adopt the system reads the sections below.

### Results

| Result | From |
| --- | --- |
| A list of the integration branch's commits, each with the approved change behind it or the reason it lacks one | The branch check |
| A build that goes on only for a commit that traces to an approved change | The gate, once its steps are in the pipeline that builds the product. It also stops on a commit of the branch beneath the one it builds |
| An audit of each release, with a file of evidence and a named owner for each finding | The release audit |
| The change status, approved changes, and peer review reports | The status commands |
| Each pull request's and each release's ATC result beside its approval, with a check that ATC's stored evidence is unchanged | The ATC commands, where you run ATC |
| For a release, the requirements with their code, tests, design elements, and parents, beside the changes that delivered them | The trace reports, where you run ATC |
| A record of what each site runs, of the controlled documents, and of each move of files between networks | The other modules |
| The configuration items of each product with their records, checked against the model | CMDB-kit |
| The platform team's fielded and lab baselines | The platform module |

### Changes To Each Team's Work

| Team | Change to its work |
| --- | --- |
| Product owner | Moves each Feature, and each Bug at the top of its own work item tree, into an Approved state on the server |
| Developers | Link each pull request to the Story or Bug it was done under. Branch names and titles stay theirs. Each developer completes their own approved pull request as a squash |
| Team leads and project leads | Approve each pull request into the integration branch, which is the unit test audit |
| Project administrator | Adds the Approved state and turns on the branch policies, once |
| Pipeline engineer | Puts the kit's wheel where the build agent reads it and adds its pipeline, once. Replaces the pipeline's token when it expires |
| Build engineers | Tag each formal, update, and engineering release before its build, with an annotated tag on a commit of the integration branch, in a form you state |
| Requirements developer | Converts each change request export with the kit, in place of making the Features by hand |
| Configuration management | Runs the loads, the checks, and the reports, and keeps the kit's record |
| Records owner, data manager, database designer | Keep their sheets in the spreadsheets they use, and load each with one kit command in a terminal |
| Requester and data transfer agent | Record each transfer with a kit command, beside the site's own authorization |
| Chief engineer | Decides each finding of a release audit and the control day, and accepts a commit that reads `unauthorized` on the integration branch. The lead records each decision under the engineer's name |

### Requirements

Each kit installs from a folder of wheels, its own and those of the packages it needs, and pip reads each package from that folder. Each needs Python 3.12 or later on the computer that runs it. cm-kit needs an account on the server and a folder for its record. CMDB-kit needs a SQL Server with the CM database, and a sign-in to it. The additions install beside ATC's own wheel.

### Limits

[Limits](Limits.md) states where each check stops and what is still to be proved. The main points are these. The gate judges the commit a build is made from and the commits of the branch beneath it, and the release audit is the check that states what one release adds. cm-kit judges a commit by its links and approvals, and not by what the commit changes. The kit ran with several commands at once in one workspace folder over a share on one computer.
