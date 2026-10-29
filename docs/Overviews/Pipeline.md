# Pipeline

Pipeline is the part of the kit that a build runs. The pipeline engineer puts its steps in the pipeline definition once, and from then on a build runs them. [Build Evidence](../Concepts/Build-Evidence.md) explains what a gate run leaves behind.

## Behavior

The link step runs in the build of a pull request. It reads the name of the pull request's source branch. Where the branch is named by the id of a Feature or a parentless Bug, the step links the pull request to that work item on the server. A developer who works on the feature branch gets the link without adding it, and Change's rule reads it later. Where a developer has linked the pull request to work under a change, the step finds that link and passes. Where the pull request has no such link and its branch name is no such id, the step exits 1 and the build fails, and the developer adds the link by hand.

The gate runs in a build of the integration branch. It runs Record's work item load and code load, applies Change's rule to the commit being built and to each commit of the branch beneath it, and prints the built commit's row and the rows it flags. It writes an evidence file under `output/evidence` and a gate run record in the store. It exits 0 when each of those commits has a status that passes, 1 when one has another status, and 2 when it could not judge. [Reports](../Reference/Reports.md) lists the statuses under Branch List. A pipeline that runs the gate before its deploy step stops on a build with a commit that has no approved change behind it.

A build makes a store of its own, so the gate reads the control day and the accepted commits from the file `cm-decisions.json` at the top of the repository. [Accept A Commit On The Branch](../Tasks/Accept-A-Commit-On-The-Branch.md) shows how the file gets there.

The audit command lists each completed pull request with its approvals. It flags a pull request that was bypassed, links no change, or lacks an approval from another person. Whether a change is tested is ATC's to say. Where the settings file names ATC's evidence store, the audit shows the result of each pull request's latest ATC run.

The template command prints a pipeline definition with both steps and a step that keeps the evidence with the build, for a Linux agent or a Windows one.

The collect command reads the run records ATC's store step leaves in the evidence store, and with each run the evidence ATC wrote for it. That evidence is what ATC found in the run, such as the trace from a requirement to its code and to its test. The runs command lists the runs and checks their files against the recorded checksums. With the `evidence_store` line in the settings file, the audit has an `ATC` column, which shows each pull request's result once the runs are collected. [ATC](../Concepts/ATC.md) says what ATC does and what the kit does.

The link step and the gate read one repository. In a build it is the repository the build checked out, so each repository the settings file names has a pull request build of its own, as [Add The Pull Request Build Of A Further Repository](../Tasks/Add-The-Pull-Request-Build-Of-A-Further-Repository.md) gives. Outside a build it is the `code` section's, or the one `--repository` names. The gate's code load reads that repository's commits and pull requests alone, and with `--no-load` it reads that repository's rows in the store. The audit reads the `code` section's repository, or the one `--repository` names. [Settings File](../Reference/Settings-File.md) lists the repositories each command reads.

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
