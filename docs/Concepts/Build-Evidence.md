# Build Evidence

Evidence is a record that a check ran and what it found, kept so a person can read it later. This page describes the evidence file a gate run writes and where it is kept. The gate itself is on [Pipeline](../Overviews/Pipeline.md).

## Evidence File

A gate run judges the commit it is given and the commits of the branch beneath it, and writes one file under `output/evidence` in the workspace folder. The file's name is `gate-<commit>-<time>-<run>.json`. `<commit>` is the first eight characters of the commit's id, `<time>` is when the gate ran, and `<run>` is the run's number in the store.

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

In a build, the gate's code load reads the details of the completed pull requests alone, such as their work items, their votes, and their commits, since the gate judges a commit by the completed pull request that brought it to the branch. It writes an active or abandoned pull request from the server's list of pull requests, with no detail. The gate run from your terminal, and `cm record load code` in your workspace, read the details of every pull request, which the warehouse and the release audit read. The work item load, in a build and in your workspace, leaves out a work item the server lists and no longer has, such as one deleted while the load ran, and its report names it on the `Absent from the server` line.

The gate also writes a gate run record in the store of the workspace folder it ran in. Run from your own terminal, that is your store. In a build it is a store the build makes for itself, as the next section explains.

## Build Artifact

In a build, the workspace folder is the folder the agent checks the repository out to. The pipeline definition that `cm pipeline template` prints has a checkout line that tells the agent to clean that folder, so a build starts with no store and no earlier evidence. The gate loads the project's work items and the whole branch into a new store and judges the commit. A step after the gate publishes `output/evidence` as a build artifact named `cm-evidence`, and the server keeps that file with the build, where you open it from the build's page. The store is gone at the next build. So the evidence file kept with the build is the lasting record of a gate run in a build, and a build knows a decision you recorded in your own store, such as the control day, only from the decisions file in the repository.

## Release Audit Evidence

A release audit writes a file under `output/evidence` named `release-audit-`, then the tag, the time, and the run's number. It names the workspace, the network, and the project. It names the release's tag and the earlier release's tag. It has the rows the audit printed and the result. Release also writes a release audit record in the store with the path of the file.

## Deliverable Evidence

`cm status evidence` writes a file under `output/evidence` named `deliverable-`, then the deliverable's identifier and the time. It has the state of the deliverable's submission, revision, library copy, and reviews, and the checksum of the revision's file.

## ATC Evidence

ATC's store step keeps each run's reports and exports in the evidence store, with a run record. Those files are ATC's evidence, and the kit does not copy them. It records each run and can check the files against the checksums in the run record. [ATC](ATC.md) says more.

## Load Reports

A load that wrote to the store keeps a copy of its report under `output/reports`. A report says what a load read and wrote. [Reports](../Reference/Reports.md) explains its lines and names the one load that keeps no copy.
