# Glossary

The manual uses some words in its own sense, and names roles. A word that belongs to Azure DevOps Server, such as Feature or pull request, has the meaning the server gives it.

## Core

These words name what the kit is for: only approved changes get into a build, every approved change is in it, and every change is reviewed and tested. They are in bold under Words.

- Change: what the product owner approves.
- Approved state: the approval.
- Integration branch: the branch each change's pull request completes into, and the one builds are made from.
- Status: the rule's verdict on each commit, from its change's approval.
- Gate: the build step that stops a commit whose status does not pass.
- Release: a build you ship, and what the kit audits.

## Words

| Word | Meaning |
| --- | --- |
| Acceptance | A record that a flagged commit or a run of them, or a report period, departs from the rule with the chief engineer's approval. It has an identifier, `A-` and a number, a classification, a cause, and a corrective action. It is the team's own disposition on its development line |
| Accepted commit | A flagged commit on the integration branch that an approved or closed acceptance covers. It reads `accepted` and passes |
| Alpha | The network the configuration management lead's computer is on, which reaches a package index. The kit's wheels are built there, and the files Bravo installs from are gathered there |
| **Approved state** | The work item state that means the product owner approved a change. The settings file names it. An approval stands from the move into it until the change is sent back to the state it started in or moved to a withdrawn state. Change Rule on [Concepts](../User-Guide/cm-kit/Concepts.md) says more |
| As of | The time of the oldest of the latest runs of the loads a status report reads. The report describes the store as of that time. The kit shows a time in UTC, marked with a `Z`, and counts a day on the computer's own clock. Late in the evening the showed day can be the day after the computer's own |
| ATC | The traceability tool your builds run. ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) says more |
| ATC export | A file ATC writes in a run with what it found of one kind, such as the verification of each requirement. The collect reads the exports of a run into the store |
| Baseline | A set of approved items at a known point. The kit's baseline is a release. Decisions on [Concepts](../User-Guide/cm-kit/Concepts.md) says more |
| Batch | The files of one transfer, approved together |
| Bill of materials | A list of the packages a release is built from and the files it delivers, each file with its hash. The media build writes it. Its short name is SBOM. Build Terms on [Concepts](../User-Guide/cm-kit/Concepts.md) says more |
| Blocking category | A category of scan finding that stops a release. The settings file names them |
| Branch check | The list `cm change list` shows, read before integration testing |
| Branch list | The table of commits the branch check shows |
| Branch policy | A rule the server applies before a pull request can complete into a branch, such as a reviewer's approval |
| Bravo | The closed network the development is on. Each program, kit, and manual it installs comes from Alpha in a transfer. See [Closed Network](../Installation/Closed-Network.md) |
| Build | One run of a pipeline on a build agent, which makes the program from the code and ends as passed or failed |
| Build service | The account the project's pipelines run as, `<project> Build Service (<collection>)` |
| Bundle | One file with a repository's source and history as of a tag, which Git writes and can clone from |
| Bundle file | The file ATC's store step writes beside a run's exports. It names each export file of the run. Its name ends `warehouse-export-bundle.export.json` |
| Capability | A thing the kit is able to do, in the kit's model, which a module serves |
| **Change** | A Feature, or a Bug at the top of its work item tree. Change Rule on [Concepts](../User-Guide/cm-kit/Concepts.md) says more |
| Change request | A customer's request for a change, as the customer's tracker exports it. Intake turns it into a Feature |
| Checksum | A short value worked out from a file's contents. A changed file gives another value. The kit uses SHA-256 |
| Closed release | A release whose audit is decided, closed as the team's internal baseline. The commits its commit reaches read `closed` where their own status does not pass, and the gate judges only the commits after it |
| CM database | The SQL Server database where the CMDB module keeps the configuration items, in its CM tables. The settings file's `warehouse` section names it |
| CM tables | The tables of the CM database, one for each type of configuration item, which the CMDB module builds and its `cm cmdb records load` fills. The kit reads them with `SELECT` statements alone |
| Component | A named part of the product, as the architecture model names it |
| Component list | The components and interfaces a change touched, which the Excerpt module produces |
| Condition | A required line above the sub-cases of a test case in ATC's files. ATC's documents call it the boolean equation that says how the inputs are evaluated to give the outputs. ATC accepts any words there. [ATC Artifacts](ATC-Artifacts.md) shows the line under Test Cases |
| Configuration item | A part of the product, or a document or tool, that you control under its own number |
| Control change | The record of the control day, with who decided it and why. It is a record of the store, apart from the Features the kit reads as changes |
| Control day | The first day the rule governs the integration branch. Commits authored before it read `before control`. The chief engineer decides it, and `cm governance control` shows the day the store has |
| Controlled document | A document with an identifier, whose approved revisions are registered |
| Customer's tracker | The system the customer files change requests in. The kit reaches it through its exports alone |
| DBUT | A developer based unit test, in ATC's words. It is one of the test types a test's file states, and a test of this type stands apart from the test cases, which an `RBUT` test names |
| Decisions file | The file `cm governance decisions` writes, with the integration branch's governance decisions. A build reads it as `cm-decisions.json` at the top of the repository |
| Default repository | The repository a cm-kit command reads when `--repository` is left out. The settings file names it on the `code` section's `default` line, or it is the one repository the file lists. See Code Repositories Section on [Settings File](Settings-File.md) |
| Definition of done | The list of what a change needs before review, which a template file puts in each pull request's description |
| Definitive media library | The DML, the folders where the team keeps the controlled copy of each version it delivers and each piece of software it receives. Release Kinds on [Concepts](../User-Guide/cm-kit/Concepts.md) lays them out |
| Deliverable | A document owed by a due day |
| Derived requirement | ATC's word for a high level or a low level requirement that starts its own trace. Its heading starts with `Derived`, and its `Derived Rationale` line says why it is there, in place of a requirement above it. [ATC Artifacts](ATC-Artifacts.md) shows one under Requirements |
| Design element | A part of the design, written in ATC's files, that a requirement traces to |
| Dimension | A table of the warehouse with the configuration items of one type, keeping each version of an item with the dates it was in effect. Warehouse on [Reports](../User-Guide/cm-kit/Reports.md) says more |
| Disposition | The state of a finding, which is open, overdue, accepted, or resolved. For a review comment, the author's answer that settles it |
| Dry run | A run with `--dry-run`. It shows what the command would do, and leaves the files, the store, and the server as they were |
| Equivalence class | An entry in the `Equivalence Class` column of a test case's inputs table or expected outputs table. The examples in this manual give one value there, and ATC's own documents also show a condition such as `> 9.9`. A sub-case uses values from those tables |
| Evidence file | The file a gate run, a release audit, or `cm status evidence` writes under `output/evidence`. Change Rule on [Concepts](../User-Guide/cm-kit/Concepts.md) says more |
| Evidence store | The folder ATC's store step keeps each run in, with a run record |
| Excerpt | The part of the architecture model that a change touched. The kit gives its component list, and the systems engineering lead extracts that part of the model as an excerpt |
| Export | A folder of documents from the customer's tracker, one for a change request. [Export Format](Export-Format.md) shows the layout |
| Fact | A table of the warehouse with a row for each event, such as a work item's state change or an install. A fact names the dimension rows in effect on its day |
| Feature branch | The branch Intake makes for a Feature, named by the Feature's id |
| Finding | A commit that a release audit flags, or a difference the database design audit or the design comparison found. A finding gets an owner and a due date, and ends when its cause is fixed, when it is accepted for the release, or when its commit is accepted on the branch. In a scan, a finding is a fault the scan tool reported. In other reports, the `Finding` column names what a person has to look at in that row |
| Framework view | A view of the Unified Architecture Framework, which the kit's model names for each module |
| **Gate** | The pipeline step that judges the commit a build is made from and the commits of the branch beneath it, and exits 1 to stop the build |
| Group | A security group of the project, such as Contributors. A group's members take the group's permissions |
| Hash | A SHA-256 checksum of a file, as the Transfer module names it |
| HLR | A high level requirement, in ATC's words. The trace reports show it in a requirement's `Type` column |
| Inherited process | A copy of a system process that you can change |
| Intake check | A check you require of software received from outside, such as a virus scan |
| **Integration branch** | The branch pull requests complete into, and the one builds are made from. Each repository has one, and the settings file names it |
| Interface | A named connection between two components, as the architecture model names it |
| Library | The folders where you keep your controlled files, such as the approved document revisions. The configuration management lead names them. Its two upper tiers, the SCM Baseline Library and the SCM Master Library, with a document library beside them, are the definitive media library |
| Link step | The pipeline step that links a pull request to the change its source branch names |
| LLR | A low level requirement, in ATC's words. Its parent is a high level requirement |
| Load | A run that reads the server, or a sheet you give it, and writes what it reads to the store |
| Manifest | The file a transfer request writes, with the transfer's facts and its items. It travels with the files |
| Manual verification | A file ATC reads in which a person records that a requirement was verified by demonstration, inspection, or analysis. The test trace reads `yes` under `By hand` for such a requirement |
| Media | The files of a release as it ships, on a disc or another medium, which the kit records each with its hash. On the transfer pages, the disc or drive the files of a transfer move on |
| Media build | The build that writes a release's media. It starts when the release's tag is pushed, and runs the release check first |
| Migration | One numbered change to the store's tables. A kit runs each migration the store lacks, in order, and the store lists each one it had. Store Format on [Concepts](../User-Guide/cm-kit/Concepts.md) says more |
| Module | A part of the kit that serves one part of the team's work. Its name is the first word of its commands |
| Off branch | The audit's status for a commit a release adds that is not on the integration branch of the tag's repository. The audit counts it apart and does not fail for it |
| Owner | The one module that writes a record type. Each loader also writes a row of the load run record |
| Parent | The requirement, or the paragraph of a specification, that a requirement traces up to. ATC reads it from the requirement file |
| Parentless Bug | A Bug at the top of its work item tree. It is a change in its own right |
| Peer review report | The list of completed pull requests with whether another person approved each |
| Personal access token | A secret text Azure DevOps Server issues to a person, which a program sends in place of a password. Its scopes limit what the program can do |
| Pin | The cm-kit version a workspace runs, named in `workspace.toml` in the workspace folder. In the settings repository it is also the version the builds install. Pinning a workspace or the settings repository to another version is Pin Commit on [Upgrades](../Maintenance/Upgrades.md) |
| Plugin | ATC's word for a part of ATC that reads one format of file or writes one report. The repository's `atc_config.yaml` lists the plugins the repository uses, each on a `plugin_id` line, and ATC's messages name them, as in `no plugins configured`. [ATC Configuration](ATC-Configuration.md) lists them |
| Pointer file | The few lines of text Git Large File Storage leaves in a folder in place of a large file. [Server Connection](../Troubleshooting/Server-Connection.md) says more under Large Files |
| Process | The set of work item types, states, and fields a project uses. Several projects can share one, and a change to it reaches them all |
| Promotion | The customer's decision to promote a release. The lead records it with the name of the person who decided |
| Quality gate | A threshold ATC checks a build's trace measures against. A failed gate fails the build |
| RBUT | A requirements based unit test, in ATC's words. It is the test type of a test that runs a test case |
| Reach | A tag reaches a commit when the commit is the one it marks or comes before it in history. A change to a service reaches the services that depend on it |
| Receipt | The record of software another organization sent, with a hash of each file |
| Record type | A kind of record in the store, with a table of its own. [Records](Records.md) lists them |
| Reference name | The name the server uses for a field in its interface for programs, such as `Custom.FormalNumber` |
| Register | To write an approved document revision, or a shared service, into the store from its sheet |
| **Release** | A build you ship, marked by a tag in the repository. Release Kinds on [Concepts](../User-Guide/cm-kit/Concepts.md) says more |
| Release audit | The check of each commit a release adds against the rule, which `cm release audit` runs |
| Release check | The step of a media build that stops the build while a finding of the release is open, or its baseline is not confirmed. `cm pipeline release-check` runs it |
| Release type | The kind of a release, read from its tag's name by the forms the settings file states |
| Report file | A file a command writes under `output/reports`. A report you hand on is a CSV file with the table the command showed, and a load's report is a JSON file |
| Report period | An acceptance whose effectivity is a period ending on a day. Through that day the gate reports a flagged commit and the build goes on. From the next day the gate stops the build on a flagged commit again |
| Reporting schedule | The set of days on which the status reports and the checks are run. The configuration management lead sets it |
| Requirement file | A file of requirements that ATC reads, ending in `.req.md`, in which each requirement has the safety and security lines. ATC's conversion of a change request export writes one for each change request, named by the request's number, and the kit checks that the file is there. A requirement file a developer writes follows the repository's own naming |
| Requirements paper, design paper | Columns of the traceability matrix. The requirements paper column has the change's id, and the design paper column has the design elements ATC traced the change's requirements to. These columns are the kit's whole record of either paper |
| Rule | The way Change ties a commit to its change through the pull request's links |
| Run | The commits from one commit through a later one on the branch. The kit reads the run from the server's history, so it covers the commits merged in between |
| Run record | The file `run.json` ATC's store step writes beside a run, with the run's identity, whether it passed, and a checksum of each file |
| Run result | `passed`, `passed with issues`, or `failed`, from the status of the build job that ran ATC. `passed` means the job met the quality gates as they are configured. ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) says more under Run Result |
| Scan exception | A named person's decision that a release goes on despite a scan finding in a blocking category |
| Settings branch | The settings repository's integration branch, such as `release/1`, which the builds read and which the `branch` line of the app's `settings` section names. A change reaches it by Configuration Change on [Workspaces](../Installation/Workspaces.md) |
| Settings file | `settings.toml`, the file that gives the kit your own values. [Settings File](Settings-File.md) lists its lines |
| Shared service | A service the team runs, such as the work tracking server or the build agents |
| Sheet | A table you keep in a spreadsheet and save as a CSV file for the kit to load |
| Site comparison | The list of site systems whose latest install differs from what they should run |
| Site system | One system at one site. The Install module records what it should run and what it runs |
| Software Level | A field of a requirement in ATC's files. ATC accepts a letter from `A` to `E` and ranks `A` highest. A requirement's level is its parent's or higher. [ATC Artifacts](ATC-Artifacts.md) shows the field |
| **Status** | The rule's verdict on a commit. [Reports](Reports.md) lists the values |
| Store | `record.db`, the kit's database in the workspace folder |
| Store format | The number of the last migration the store had. A kit reads a store whose format number is its own or lower, and refuses a store with a higher number |
| Sub-case | One row of the sub-cases table in a test case's file, with one set of input values. Its identifier is the test case's with an ending of its own, as in `CR1001-TC-1-SC1`. The test trace and the matrix name the sub-case a test result is for |
| Sub-case label | A word from ATC's own list that says what kind of test a sub-case is, such as `NORMAL_RANGE_BOUNDARY_VALUES`. A label that starts `NORMAL_RANGE` is for normal inputs and conditions, and one that starts `ROBUSTNESS` is for abnormal ones. [ATC Artifacts](ATC-Artifacts.md) lists the labels under Sub-Case Labels |
| System process | A process the server ships, such as Agile. The server refuses a change to it |
| System verification test team | The team that installs a release's recorded media on the test suite and verifies it before any copy is made |
| Testing Method | A required line of a test case in ATC's files. ATC accepts any text there and keeps it as written, so a word such as `SDIT` is the repository's own, and the team lead can say what it stands for. [ATC Artifacts](ATC-Artifacts.md) says more under Testing Method |
| The CMDB module | cm-kit's module typed as `cm cmdb`, which keeps the configuration items in the CM database and writes the sheets the kit loads from them, such as the expected sheet and the revisions sheet. [Exchanges](Exchanges.md) names each sheet in the row of the exchange that writes it |
| Tie | The rule ties a commit to the pull request whose completion put it on the integration branch |
| Trace report | One of the reports that put ATC's traces beside the kit's record of a release. [Reports](Reports.md) lists them |
| Transfer | A move of files from one network to another, with a record on both |
| Truth marker | A letter in parentheses after a value in a test case's sub-case, which is `(T)` for true, `(F)` for false, or `(X)`. ATC calls the letter a truth value and requires one after each value. [ATC Artifacts](ATC-Artifacts.md) says more under Truth Markers |
| Unit test audit | The approval of a pull request into the integration branch by the team lead and a project lead. `cm pipeline audit` lists the completed pull requests with their review and, where you run ATC, the result of each one's latest ATC run. It reads the reviews and the runs, and leaves the tests to ATC |
| Unknown key | The key -1, of the row named `Unknown` in each dimension. A fact takes the key of the dimension row with its Name, or -1 where its Name is missing from the dimension, so the fact is kept |
| Unverified | The test trace's state for a requirement still waiting for a test case to name it. `failing` is its state for a requirement with a test whose latest result is not a pass, and `verified` for one whose tests each passed |
| Update | A change installed on a site system on top of its release |
| Upgrade backup | The copy of the store, the settings files, and `workspace.toml` the kit makes in the workspace's `backups` folder before it changes the store's tables |
| Warehouse | The tables in SQL Server that your dashboards read, being the dimensions, the facts, and the load control table. Warehouse on [Reports](../User-Guide/cm-kit/Reports.md) says more |
| Wheel | The file the kit is installed from. The wheel folder has it beside the wheels of the packages the kit installs with, which [Kits](../Installation/Kits.md) lists |
| Work item | A record on the server's Boards page, such as a Feature or a Bug |
| Work tracking server | Azure DevOps Server, where the team's work items, repositories, and pipelines are |
| Work under a change | A Story, a Task, or a Bug whose parents lead up to a Feature. The Feature is its change |
| Workspace environment | The folder `envs\cm-kit-<version>` in the workspace folder, a Python environment with the pinned cm-kit version installed from the wheel folder |
| Workspace folder | The folder the kit runs from, with the settings file, the store, and the output folder. One serves the whole system on a network: each repository its settings list, in any project on the server. One Workspace For The System on [Concepts](../User-Guide/cm-kit/Concepts.md) says more |
| Workspace lock | The file `cm.lock` in the workspace folder. Each command takes it shared while it runs, and `cm workspace upgrade` takes it alone |

## Roles

| Role | Part in the work |
| --- | --- |
| Configuration management lead | Also called the CM lead. Sets up the kits, runs the loads, checks the branch, and keeps the CM database with the CMDB module |
| Analyst | Runs the loads and the checks with the lead, shows the status reports, and gives the lead each result |
| Project manager | Reads the monthly status report, which has the change status report in it |
| Requirements developer | Takes the export from the customer's tracker, runs the intake commands, and reads the parents report of a release |
| Product owner | Approves a change by moving its Feature or Bug to the approved state |
| Developer | Does the work on a branch, opens the pull request, and completes it once it is approved |
| Reviewer | Votes on a pull request. For a release, reads its traceability matrix. For a transfer, the person who read the files before they crossed |
| Team lead | Approves a pull request into the integration branch with a project lead, answers for the pull requests the peer review report and the unit test audit flag, and says which components a change did not affect |
| Project lead | Approves a pull request into the integration branch with the team lead |
| Integration test leader | Judges a branch ready for integration testing from the branch check and the unit test audit, and reads the test trace of a release |
| Pipeline engineer | Maintains the pipelines and the build agents |
| Field service representative | Installs releases and updates at a site and reports each install |
| Field service lead | Schedules installs and acts on the differences the site comparison lists |
| Records owner | Registers the approved document revisions and their reviews |
| Records team | Keeps record types in the CM database, fills in its workbook, and confirms its records on the lead's cycle |
| Platform maintainer | Keeps the platform team's records in the CM database, through its workbook, and reads the platform baselines |
| Data manager | Submits the deliverables, records each submission, and assembles the evidence behind a deliverable |
| Requester | Asks for a transfer and lists its files |
| Data transfer agent | Reads a transfer's request and approves its batch |
| Receiver of a transfer | Checks each file of a transfer on arrival against its hash |
| Software receiver | Records each file of software received from another organization, with its hash |
| Database designer | Keeps the file to component map, and builds the warehouse's tables with the configuration management lead |
| DBA group | Scripts each database change, reviews the changes the other members script, keeps the design database, applies each release's scripts to the delivered database at the tag, and gives the configuration management lead's login access to the design and delivered databases |
| Systems engineering lead | Extracts a change's components from the architecture model as an excerpt |
| Change board | The people who approve a change to a shared service. The settings file can list them |
| Build engineer | Tags each release before its build, runs the build, and queues a build of a commit when the lead asks |
| Chief engineer | Decides on the commits a failed release audit names, decides the control day, and accepts a commit that reached the integration branch outside an approved change |
| Project administrator | Sets the states, fields, and branch policies of the project on the server |
| Security manager | Names the categories of scan finding that stop a release, and grants an exception where a release ships with one |
| Product security engineer | Builds the monthly and quarterly updates, scans a release, and reports the findings |
| Customer | Files the change requests and decides which release to promote |
| Auditor | Reads how far the kit's claim goes |
| Service requester | Asks for a shared service by making a work item on the server |
| Service owner | Keeps a shared service and takes the requests for it |
| Responsible engineer | Decides whether a requirement bears on safety or on security. The requirement file ATC keeps has the safety and security lines that state it, which [ATC Artifacts](ATC-Artifacts.md) shows under Requirements |
