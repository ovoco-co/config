# Pipeline

Pipeline is the part of the kit that a build runs. The pipeline engineer puts its steps in the pipeline definition once, and from then on a build runs them. [ATC](ATC.md) says what the test tool's own steps do.

## Behavior

A build runs the link step and the gate, and the other commands run from your terminal.

### Link Command

The link step runs in the build of a pull request. It reads the name of the pull request's source branch. Where the branch is named by the id of a Feature or a parentless Bug, the step links the pull request to that work item on the server. A developer who works on the feature branch gets the link without adding it, and Change's rule reads it later. Where a developer has linked the pull request to work under a change, the step finds that link and passes. Where the pull request has no such link and its branch name is no such id, the step exits 1 and the build fails, and the developer adds the link by hand.

### Gate Command

The gate runs in a build of the integration branch. It runs Record's work item load and code load, applies Change's rule to the commit being built and to each commit of the branch beneath it, and prints the built commit's row and the rows it flags. It exits 0 when each of those commits has a status that passes, 1 when one has another status, and 2 when it could not judge. [Reports](../Reference/Reports.md) lists the statuses under Branch List. A pipeline that runs the gate before its deploy step stops on a build with a commit that has no approved change behind it. The gate writes an evidence file and a gate run record, as Evidence gives.

### Audit Command

The audit command lists each completed pull request with its approvals. It flags a pull request that was bypassed, links no change, or lacks an approval from another person. Whether a change is tested is ATC's to say. With the `evidence_store` line in the settings file, the audit has an `ATC` column, which shows the result of each pull request's latest ATC run once the runs are collected.

### Template Command

The template command prints a pipeline definition for a Linux agent or a Windows one. The definition has the link step, the gate, and a step that keeps the evidence with the build.

### Collect Command

The collect command reads the run records ATC's store step leaves in the evidence store, and with each run the evidence ATC wrote for it. That evidence is what ATC found in the run, such as the trace from a requirement to its code and to its test.

### Runs Command

The runs command lists the runs and checks their files against the recorded checksums.

### Repositories Read

The link step and the gate read one repository. In a build it is the repository the build checked out, so each repository the settings file names has a pull request build of its own, as [Add The Pull Request Build Of A Further Repository](../Tasks/Add-The-Pull-Request-Build-Of-A-Further-Repository.md) gives. Outside a build it is the `code` section's, or the one `--repository` names. The gate's code load reads that repository's commits and pull requests alone, and with `--no-load` it reads that repository's rows in the store. The audit reads the `code` section's repository, or the one `--repository` names. [Settings File](../Reference/Settings-File.md) lists the repositories each command reads.

## Build Store

In a build, the workspace folder is the folder the agent checks the repository out to. The pipeline definition that `cm pipeline template` prints has a checkout line that tells the agent to clean that folder, so a build starts with no store and no earlier evidence. The gate loads the project's work items and the whole branch into a new store and judges the commit. The store is gone at the next build.

### Decisions File

A build knows a decision you recorded in your own store, such as the control day, only from the file `cm-decisions.json` at the top of the repository. [Bring The Decisions To The Builds](../Tasks/Bring-The-Decisions-To-The-Builds.md) shows how the file gets there.

### Loads In A Build

In a build, the gate's code load reads the details of the completed pull requests alone, such as their work items, their votes, and their commits, since the gate judges a commit by the completed pull request that brought it to the branch. It writes an active or abandoned pull request from the server's list of pull requests, with no detail. The gate run from your terminal, and `cm record load code` in your workspace, read the details of every pull request, which the warehouse and the release audit read. The work item load, in a build and in your workspace, leaves out a work item the server lists and no longer has, such as one deleted while the load ran, and its report names it on the `Absent from the server` line.

## Evidence

Evidence is a record that a check ran and what it found, kept so a person can read it later.

### Gate Evidence

A gate run writes one file under `output/evidence` in the workspace folder. The file's name is `gate-<commit>-<time>-<run>.json`. `<commit>` is the first eight characters of the commit's id, `<time>` is when the gate ran, and `<run>` is the run's number in the store.

| In the file | Meaning |
| --- | --- |
| `workspace` | The workspace's name, from the settings file |
| `network` | The network's name, from the settings file |
| `project` | The project's name, from the settings file |
| `commit` | The id of the commit the gate judged |
| `decisions` | What the gate read from `cm-decisions.json` in the folder. It names the file and the control day with the person who set it. It counts the accepted commits. It is empty where the folder has no such file |
| `ran_at` | The time the gate ran |
| `mode` | `report` where an approved report period kept the gate from stopping the build, and `stop` otherwise |
| `report_period` | The approved report period the gate read, by its `acceptance` and its end day `until`. It is empty where none is approved |
| `closed_fault` | Why the gate stopped on the newest closed release, where its commit left the branch or its tag moved. It is blank otherwise |
| `row` | The commit's row as `cm change list` prints it, ending with the status, then its `Own status`, judged with no acceptance and no close, and its `Acceptance` |
| `flagged` | The rows of the flagged commits beneath the commit, in the same layout. It is empty when each of them passes |
| `loads` | The reports of the work item load and the code load the gate ran before it judged |
| `exit` | The exit code the gate returned to the build |

The gate also writes a gate run record in the store of the workspace folder it ran in. Run from your own terminal, that is your store. In a build it is the build's own store, as Build Store gives.

### Build Artifact

A step after the gate publishes `output/evidence` as a build artifact named `cm-evidence`, and the server keeps that file with the build, where you open it from the build's page. Since the build's store is gone at the next build, the evidence file kept with the build is the lasting record of a gate run in a build.

### Release Audit Evidence

A release audit writes a file under `output/evidence` named `release-audit-`, then the tag, the time, and the run's number. It names the workspace, the network, and the project. It names the release's tag and the earlier release's tag. It has the rows the audit printed and the result. Release also writes a release audit record in the store with the path of the file.

### Deliverable Evidence

`cm status evidence` writes a file under `output/evidence` named `deliverable-`, then the deliverable's identifier and the time. It has the state of the deliverable's submission, revision, library copy, and reviews, and the checksum of the revision's file.

### ATC Evidence

ATC's store step keeps each run's reports and exports in the evidence store, with a run record. Those files are ATC's evidence, and the kit does not copy them.

### Load Reports

A load that wrote to the store keeps a copy of its report under `output/reports`. A report says what a load read and wrote. [Reports](../Reference/Reports.md) explains its lines and names the one load that keeps no copy.

## Commands

| Command | Result |
| --- | --- |
| `cm pipeline link --pull-request <id>` | Links the pull request to the change its branch names |
| `cm pipeline gate --commit <sha>` | Judges the commit and the commits beneath it, writes the evidence, and exits 1 to stop a build |
| `cm pipeline audit` | Lists each completed pull request with its review and its ATC result |
| `cm pipeline template` | Prints the pipeline definition |
| `cm pipeline collect` | Reads ATC's run records and each run's evidence from the evidence store. With `--reload` it reads the evidence of each stored run again |
| `cm pipeline runs` | Lists the ATC runs and checks their evidence |

The steps are on [Set Up The Pull Request Build](../Tasks/Set-Up-The-Pull-Request-Build.md), [Add The Deployment Gate To A Pipeline](../Tasks/Add-The-Deployment-Gate-To-A-Pipeline.md), [Act On A Stopped Build](../Tasks/Act-On-A-Stopped-Build.md), and [Run The Unit Test Audit](../Tasks/Run-The-Unit-Test-Audit.md).

## Records

Pipeline owns the gate run record, the ATC run record, and the record types of a run's evidence, whose names start with `atc_`. It also owns the evidence files whose names start with `gate-`, and the report files under `output/reports` whose names start with `pipeline-audit-`. It reads Record's records through Change's rule. [Records](../Reference/Records.md) lists the fields. [Exchanges](../Reference/Exchanges.md) says who takes the gate's verdict.
