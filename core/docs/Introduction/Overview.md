# Overview

The configuration management system is cm-kit, with its modules, and the additions to ATC. This page says what each part does and who uses it, where each keeps its files, and how its commands report. Every role reads it first. Workspace Folder and Commands are for the roles that run the commands, and the other sections expect only the reader's own tools. [Glossary](../Reference/Glossary.md) explains each term the page uses, such as the store, the gate, and the integration branch. Each role's work is on [Roles](Roles.md), where each check stops is on [Limits](Limits.md), and each command's options are on [Commands](../Reference/Commands.md). A manager deciding whether to adopt the system reads Kit Summary. After this page you can name each part of the system and say what it does.

- cm-kit, the `cm` command, reads the work items, pull requests, and commits on Azure DevOps Server. It reports whether each commit came from an approved change, and keeps the rest of the configuration management record.
- The CMDB module, `cm cmdb`, keeps the CM database on SQL Server, with the configuration items and their records. cm-kit's reporting warehouse takes its dimensions from those tables, and its facts from the export of cm-kit's own records.
- The platform module, `cm platform`, lists the platform team's baselines from the CMDB records. It is the package `cm-kit-platform`, installed beside cm-kit.
- The additions to ATC, the Python package `atc-additions`, give the command `atc-lab`, which runs ATC. ATC traces a repository's requirements, code, test cases, and test results against each other. The additions also run ATC in a build on Azure DevOps Server.

To check one repository's branch, from the kit's install, follow [First Run](First-Run.md).

## Path Of A Change

The kit makes sure that only approved changes get into a build, that every approved change is in it, and that every change is reviewed and tested. A change moves through it in this order.

1. A customer's change request, or a problem the team finds, becomes a change on the server: a Feature, or a Bug at the top of its work item tree.
2. The product owner moves the change to its approved state.
3. A developer's pull request completes into the integration branch, linked to the change. Its build runs ATC, which traces the requirements, code, and tests.
4. The kit's loads read the work items, pull requests, and commits from the server into the store. Each commit gets its status from its change's approval.
5. The gate in each build stops a build whose commit, or a commit of its branch beneath it, has a status that does not pass.
6. A release is a tag. Its audit lists each change it adds, and each commit that does not pass.

The kit keeps to these rules.

- It reads the server, the clones, and ATC's evidence. A command that writes to the server, such as Intake's, which makes Features and branches, says so on its page.
- A decision a person makes is recorded with who made it and when, and a later one replaces it.
- A check that cannot decide stops, with the reason, rather than passing.
- Each report comes from the store, so it is as current as the last load.

The kit fails most easily where the server's record is short: a change approved outside its approved state, a pull request with no link to its change, or loads that stop running, so the store falls behind the server. [Limits](Limits.md) gives each place the record can mislead.

## Users

The configuration management lead and the analysts run cm-kit's commands from a terminal, and the lead keeps the CM database with `cm cmdb`. Other roles run the commands of their own work, such as the requirements developer, who converts each change request export, and the requester, who records a move of files. The other roles work on the server and in the repository, and the kit reads what their work leaves there. [Roles](Roles.md) gives each role's starting point and its work, and the Roles section of [Glossary](../Reference/Glossary.md) names each role.

## Modules

cm-kit is built in modules. A module serves one part of the team's work, and its name is the word after `cm` in its commands, as in `cm record load`. Each module's tasks are a chapter of the User Guide.

- `record` keeps the store and loads it from the server. See [Records](../User-Guide/cm-kit/Records.md).
- `intake` turns a customer change request into a Feature with its branch. See [Change Requests](../User-Guide/cm-kit/Change-Requests.md).
- `change` ties a commit on the integration branch to the approved change it was made for. See [Change Control](../User-Guide/cm-kit/Change-Control.md).
- `pipeline` links a pull request to its change and stops a build whose change is unapproved. See [Change Control](../User-Guide/cm-kit/Change-Control.md).
- `status` writes the status reports and the metrics from the store. See [Reports](../User-Guide/cm-kit/Reports.md) and [Metrics](../User-Guide/cm-kit/Metrics.md).
- `release` lists the releases and what each installs, and audits a release from its tag. See [Releases](../User-Guide/cm-kit/Releases.md) and [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md).
- `install` records what each site system should run and compares it with the installs reported. See [Sites](../User-Guide/cm-kit/Sites.md).
- `warehouse` builds the warehouse the dashboards read, and loads it from the CM tables and the record export. See [Reports](../User-Guide/cm-kit/Reports.md).
- `document` registers controlled document revisions, their reviews, and the deliverable submissions. See [Documents](../User-Guide/cm-kit/Documents.md).
- `transfer` records a move of files between networks, with a hash of each file before and after. See [Transfers](../User-Guide/cm-kit/Transfers.md).
- `excerpt` lists the components and interfaces a change touched. See [Model Excerpts](../User-Guide/cm-kit/Model-Excerpts.md).
- `service` keeps the register of shared services and checks the requests and changes made for them. See [Shared Services](../User-Guide/cm-kit/Shared-Services.md).
- `governance` records the owner and the acceptance of each audit finding, and reports the approvals. See [Governance](../User-Guide/cm-kit/Governance.md).
- `platform` lists the platform baselines and shows what each contains. See [Platform Baselines](../User-Guide/Platform/Platform-Baselines.md).

Where you run ATC, it traces requirements to code and tests, and cm-kit reads ATC's results into its own record. See ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md).

In cm-kit, a record has one owner, the module that writes it, and the other modules read it. `cm pipeline gate` and `cm pipeline release-check` are the exceptions: they take Governance's decisions from the decisions file into the store. [Exchanges](../Reference/Exchanges.md) lists what passes between the roles and which module records it.

The CMDB module has parts of its own, each a chapter of its User Guide.

- CM tables plans the tables from the model, writes the script that builds them, and creates what a database lacks.
- Data files checks the data files against the model and loads them into the CM tables.
- Working sets takes the database to a folder of files and back, records the cutover, backs up, and rebuilds.
- Team workbooks writes each team's workbook of the records it keeps, and takes the returned workbook in.
- Exchange files writes the sheets cm-kit loads, from the records.

The additions to ATC add the commit to each ATC report, convert a change request export into ATC's requirement files, post the quality gate outcome to a pull request, and store each run's evidence on the build agent.

## Workspace Folder

cm-kit runs from a folder you make, called the workspace folder, and the CMDB module runs in the same folder. One workspace serves the whole system on a network: each repository its settings list, in any project on the server, with one store of records. See One Workspace For The System on [Concepts](../User-Guide/cm-kit/Concepts.md). cm-kit writes its files under the workspace folder alone, and the CMDB module under the workspace's `cmdb` folder. ATC runs in the clone of the repository it traces.

cm-kit's workspace folder keeps these files and folders.

- `settings.toml` is the settings file. You write it, and the kit reads it. It names the server, the projects, and the repositories to read.
- `cm-local.toml` keeps the settings of this computer alone, such as its clone folders and its wheel folder. Git leaves it out of the settings repository.
- `workspace.toml` is the pin. It names the cm-kit version the workspace runs, and the version of each module package.
- `envs` keeps the workspace's environments, one for each pinned version, built from the wheel folder.
- `record.db` is the store, a SQLite database with what the kit loaded.
- `backups` keeps the copies of the store the kit makes before it changes the store's tables.
- `output` keeps the files the kit writes for you to keep or hand on, such as the reports and the evidence files. Record Store on [Concepts](../User-Guide/cm-kit/Concepts.md) lists its folders.

The CMDB module reads the `cmdb` section of cm-kit's settings, in `cm-local.toml`, or in `settings.toml` in a workspace with a single settings file. The section names the CM database on its SQL Server. It also says how to sign in, and names the model folder. The module's `cmdb` folder in the workspace folder keeps these files and folders.

- `AGENTS.md` keeps the rules Codex reads.
- `model` keeps the model, which states the record types and their attributes, with the data files of the records.
- `output\scripts` keeps the scripts the kit writes to build tables.
- `trial` keeps the source documents of a record collection, their numbered text, and the records drafted from them.

Record Store on [Concepts](../User-Guide/cm-kit/Concepts.md) explains cm-kit's store, and [Settings File](../Reference/Settings-File.md) lists the lines of cm-kit's `settings.toml`. Workspace Pin on [Workspaces](../Installation/Workspaces.md) explains the pin and the environments.

## Commands

A command is the kit's program, then the module, then a verb, as in `cm record status` or `cm cmdb records check`. cm-kit and the CMDB module end each command with the same exit codes, so a script or a pipeline step can act on them.

- `0` means the command ran, and each check in it passed.
- `1` means the command ran, and its output lists an item for a person to look at.
- `2` means the command could not run. It shows the reason.

Add `--json` after `cm` or `cm cmdb` to show a result as JSON, where the command has a JSON form. Add `--workspace <workspace-folder>` after `cm` to name the workspace folder when the terminal is in another folder. [Commands](../Reference/Commands.md) lists cm-kit's commands with their options, and [Reports](../Reference/Reports.md) says which commands have a JSON form.

`atc-lab` takes the arguments ATC's own command takes. Before it calls ATC, it checks for ATC's known defects. Where it finds one, it stops with exit code 64 and a message that names the cause. Where ATC runs, `atc-lab` returns ATC's own code.

## Kit Summary

The system shows, from records the team already keeps on Azure DevOps Server, whether each commit in a build came from a change the product owner approved. The CMDB module keeps the configuration items those changes deliver, in the CM database. Each team changes a little in how it works. In return, cm-kit gives a branch check, a release audit with evidence, and its status reports, each from one command. A manager deciding whether to adopt the system reads the sections below.

### Results

- The branch check lists the integration branch's commits, each with the approved change behind it or the reason it lacks one.
- The gate lets a build go on only for a commit that traces to an approved change, once its steps are in the pipeline that builds the product. It also stops on a commit of the branch beneath the one it builds.
- The release audit audits each release, with a file of evidence and a named owner for each finding.
- The status commands give the change status, approved changes, and peer review reports.
- The ATC commands give each pull request's and each release's ATC result beside its approval, with a check that ATC's stored evidence is unchanged, where you run ATC.
- The trace reports give a release's requirements with their code, tests, design elements, and parents, beside the changes that delivered them, where you run ATC.
- The other modules record what each site runs, the controlled documents, and each move of files between networks.
- The CMDB module keeps the configuration items of each product with their records, checked against the model.
- The platform module lists the platform team's fielded and lab baselines.

### Changes To Each Team's Work

The teams whose work changes are below, each with its change. Roles gives each team's work in full.

- The product owner moves each Feature, and each Bug at the top of its own work item tree, into an approved state on the server.
- Developers link each pull request to the Story or Bug it was done under, and complete their own approved pull request as a squash. Branch names and titles stay theirs.
- Team leads and project leads approve each pull request into the integration branch, which is the unit test audit.
- The project administrator adds the approved state and turns on the branch policies, once.
- The pipeline engineer puts the kit's wheel where the build agent reads it and adds its pipeline, once, and replaces the pipeline's token when it expires.
- Build engineers tag each formal, update, and engineering release before its build, with an annotated tag on a commit of the integration branch. Release Kinds on [Concepts](../User-Guide/cm-kit/Concepts.md) explains each kind.
- The requirements developer turns each change request export into Features with `cm intake`, in place of making the Features by hand.
- The configuration management lead runs the loads, the checks, and the reports, and keeps the kit's record.
- The records owner, the data manager, and the database designer keep their sheets in the spreadsheets they use, and load each with one command.
- The requester and the data transfer agent record each transfer with a command, beside the site's own authorization.
- The chief engineer decides each finding of a release audit and the control day, and accepts a commit that reads `unauthorized` on the integration branch. The lead records each decision under the engineer's name.

### Requirements

Each part installs from a folder of wheels, its own and those of the packages it needs, and pip reads each package from that folder. Each needs Python 3.12 or later on the computer that runs it. cm-kit needs an account on the server and a folder for its record. The CMDB module needs a SQL Server with the CM database, and a sign-in to it. The additions install beside ATC's own wheel.

### Limits

The gate judges the commit a build is made from and the commits of the branch beneath it, and the release audit states what one release adds. cm-kit judges a commit by its links and approvals, not by what the commit changes. [Limits](Limits.md) states where each check stops.
