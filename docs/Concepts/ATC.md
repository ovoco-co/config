# ATC

ATC is the traceability tool your builds run. This page says what ATC does, what the kit does, and where the two meet. The kit does none of ATC's work again. It reads what ATC leaves and puts it beside its own record. [Use ATC With The Kit](../Tasks/Use-ATC-With-The-Kit.md) gives the steps.

## Division Of Work

| Question | Answered by | From |
| --- | --- | --- |
| Is each requirement traced to code and to a test, and do the measures meet the quality gates? | ATC | The requirement files and the test results, with the trace comments that tie the code to both |
| Did each commit come from a change the product owner approved? | The kit | The work items, pull requests, and commits on the server |
| Did the build of this pull request or this release pass ATC's gates, and is its evidence still as stored? | The kit, from ATC's run records | The evidence store |
| For a release, which requirements have code, which are tested and with what result, and which change delivered each? | The kit, from ATC's exports and its own record of changes | The evidence store, with the work items, pull requests, commits, and tags |

ATC reads the repository. It does not read the server's work items, and it does not know whether a change was approved. The kit reads the server. It does not read the code, and it does not know whether a requirement is tested. A build that has both checks answers both questions. The last question needs both records side by side, so the kit reads what ATC found into its own store and reports from there. The kit works out no trace of its own. Each trace it reports is one ATC wrote.

## Requirement Files

ATC converts the customer's change request export into requirement files, one for a change request, named by the change request's number and ending in `.req.md`. ATC then traces those files, so they are ATC's to write. The files are in the repository, in the folder its `atc_config.yaml` names for requirements.

The kit's Intake module reads the same export. Its work is the part ATC leaves, which is the Feature and the feature branch on the server for each change request. `cm intake convert` records the change requests in the store and writes no requirement file. With the `requirements` line of the `atc` section in the settings file, `cm intake list` says for each change request whether ATC's file is there.

The requirement file ATC keeps for a change request has the safety and security lines, which say whether the requirement bears on safety and on security. The responsible engineers decide both, and write the answer on the `Safety Relevant` and `Security Relevant` lines of the requirement, as `Yes` or `No`, with a line that gives the reason for a `Yes`. The product owner reads those lines before approving the change. Where the pull request's description says the answer is the requirements developer's own reading and not the engineers', the owner asks the engineers before approving, as [Role Guide](../Overviews/Role-Guide.md) gives under Product Owner. ATC checks those lines, and the kit keeps no copy of them. [ATC Artifacts](../Reference/ATC-Artifacts.md) shows the lines under Requirements.

## Pipeline

ATC's steps and the kit's steps go in one pipeline, in this order.

| Step | Tool | Result |
| --- | --- | --- |
| Link the pull request to its change | The kit | The pull request has its work item link |
| Validate, adapt the artifacts, build, adapt the test results, and run the quality gates | ATC | The build fails when a gate fails, and ATC posts its status to the pull request |
| Store the run | ATC's store step | The run's files and a run record are in the evidence store |
| Stop the build when the change is not approved | The kit's gate, in a build of the integration branch | The build fails when its commit, or a commit of the branch beneath it, has no approved change behind it |

This order ran in one pipeline on a Linux agent, with ATC's own pipeline definition and the kit's steps added to it. In the build of a pull request the kit linked the pull request, and ATC ran and stored its run. In the build of the integration branch ATC ran and stored its run, and the gate passed the commit. The kit then collected those runs from the evidence store and found each file intact. The unit test audit showed the pull request's ATC result, and the release status showed the ATC run of the release's commit. The same order also ran in a repository whose pull request build runs ATC in a container on a Windows agent, with the same results.

ATC's own steps and settings are on these pages. The kit's steps alone, for a pipeline without ATC, are on [Set Up The Pull Request Build](../Tasks/Set-Up-The-Pull-Request-Build.md).

| Page | Subject | Reader |
| --- | --- | --- |
| [Add ATC To A Repository](../Tasks/Add-ATC-To-A-Repository.md) | The wheel folder, the configuration file, and a run of ATC by hand | Pipeline engineer |
| [Run ATC In The Pull Request Build](../Tasks/Run-ATC-In-The-Pull-Request-Build.md) | The pipeline with ATC's commands and the kit's steps | Pipeline engineer |
| [ATC Configuration](../Reference/ATC-Configuration.md) | The lines of `atc_config.yaml` | Pipeline engineer |
| [Set Up ATC On Your Workstation](../Tasks/Set-Up-ATC-On-Your-Workstation.md) | The install on a developer's computer, with the check before each commit | Developer |
| [Write The ATC Files For A Change](../Tasks/Write-The-ATC-Files-For-A-Change.md) | The files ATC reads for one change | Developer |
| [Fix A Refused Commit Or A Failed ATC Run](../Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) | ATC's messages, with the cause and the fix of each | Developer |
| [ATC Artifacts](../Reference/ATC-Artifacts.md) | The form of each file a developer writes for ATC | Developer |
| [Trace Comments](../Reference/Trace-Comments.md) | The comment that ties code to its requirement | Developer and reviewer |

## Evidence Store

The evidence store is a folder that keeps each build's ATC output after the build is gone. The server deletes a build's artifacts with the build, and you need the evidence for longer. ATC's store step copies a run into the store after the quality gates, also when a gate failed.

`cm pipeline collect` reads the run records into the kit's store. `cm pipeline runs` lists them, and with `--verify` it works out each file's checksum again and says whether the run's evidence is intact.

### Stored Run

The store step makes one folder for a run, at this path. `<evidence-store>` is the store's folder, and `<repository>` and `<project>` are the names on the server. `<pipeline-id>` is the number the server gives the pipeline, and `<build-id>` is the number the server gives the build.

```text
<evidence-store>/<repository>/<project>/<pipeline-id>/<build-id>
```

A job that is tried again keeps its build's number. The store step then adds `-attempt-` and the attempt's number to the folder's name, and the earlier attempt stays where it was.

| In the run's folder | Contents |
| --- | --- |
| `run.json` | The run record |
| `<atc-project>/<build-id>/artifacts` | What ATC read, as it wrote it |
| `<atc-project>/<build-id>/exports` | The trace measures and the authorship, as ATC wrote them |
| `<atc-project>/<build-id>/reports` | The reports |
| `<atc-project>/<build-id>/exports/<atc-team>-warehouse-export-bundle.export.json` | A list of the run's export files, which the store step writes |

`<atc-project>` and `<atc-team>` are the `project` and `team` lines of `atc_config.yaml`, the ATC configuration file. The stored run of a small repository took 126,846 bytes.

The run record has these fields.

| Field | Contents |
| --- | --- |
| `run.source_repository`, `run.team_project`, `run.definition_id`, `run.build_id` | The four parts of the folder's path |
| `run.definition_name`, `run.build_number`, `run.job_attempt` | The pipeline's name, the build's number as the server shows it, and the attempt |
| `run.branch`, `run.commit_hash` | The code the run read |
| `run.job_status` | `Succeeded`, `SucceededWithIssues`, or `Failed`. The kit reads the run's result from this field |
| `run.is_protected_branch`, `run.branch_protection` | Whether the branch has a blocking policy, and `measured` when the pipeline read the policies. A run stored by hand has `unmeasured` and no value for the first field |
| `run.identity_provenance` | For each value of the run's identity, `supplied` when the pipeline gave the value and `defaulted` when ATC made it up |
| `run.atc_version` | The ATC version |
| `stored_at` | The time the run was stored |
| `evidence.files` | Each file with its path, its size, and its SHA-256 checksum |

A run that fails a quality gate has written its files by then, so the store keeps it, and `job_status` reads `Failed`.

### Folder Choice

The store is as safe as the disk it is on. Choose a folder on storage that is backed up, that has a written procedure for restoring it, and that has a named owner. The store step prints the kind of storage on each run, so a store on an agent's own disk shows in each build's log.

```text
evidence storage: ext4 on /dev/sdd, local to this build agent, so it is backed up only if this agent disk is backed up
```

To keep the evidence in one place, the configuration management lead has the store in the workspace folder, as a folder named `atc-evidence` beside `output`. The pipeline engineer sets the `evidenceRoot` variable of ATC's pipeline definition to that folder's path, as the agent reaches it.

Make the folder before the first build. The store step makes no folder of its own, so a mistyped path fails the build and no run goes to a folder that no person looks at.

Give the agent's account write access to the folder, and give other accounts read access. The file permissions are the store's protection. A folder keeps no history, so an account that can write there can change a file and its checksum together. `cm pipeline runs --verify` finds a file that was damaged or cut short. It does not show who changed a file.

### Refused Store

The store step ends with one of these exit codes.

| Exit code | Case | Message |
| --- | --- | --- |
| 0 | The run and its record are stored | `run record written:` and the path, then `job status:`, `address:`, and `files stored:` |
| 0 | ATC wrote no file, so the store step stores no run and leaves the build's own failure as the one reported | `no evidence to store:` and the output folder |
| 1 | The folder is missing | `The evidence root does not exist:` and the path |
| 1 | The agent's account cannot write to the folder | `The evidence root is not writable by this account:` and the path |
| 1 | The store has a run at this path already. The store step replaces no stored run | `The run address is already occupied:` and the address |
| 2 | An argument is missing | The argument's name, then `is required and was empty` |
| 3 | The run has the build `build_123` or the pipeline `9999999`, which ATC makes up when the command line gives none. No build is behind such a run | `The set states an identifier ATC invents when no pipeline supplies one` |

A person can store a run that exit code 3 refused, as a decision on record, by adding `--accept-default`, `--decided-by` with a name, and `--reason` with a reason to the command. The run record then says who decided, why, and which values ATC made up.

Where the output folder has more than one run in it, the store step stores them together, prints `The stored set holds 2 exports folders, so it mixes runs`, and writes no list of export files. A pipeline whose checkout step has `clean: true` starts each build with an empty output folder.

### Retention

No step of the pipeline deletes a run from the store, and no run expires. Keep the evidence of a repository for as long as the repository is in use. The owner of the storage removes the evidence of a repository that is gone, after the record it supports is closed.

[Run ATC In The Pull Request Build](../Tasks/Run-ATC-In-The-Pull-Request-Build.md) shows, under Store By Hand, how to store a run and check it before a pipeline exists.

## Run Evidence

ATC writes what it found in a run as export files, each a list of records of one kind. The store step writes a bundle file beside them, which names each export file of the run. `cm pipeline collect` reads the bundle file and the exports it names, and writes the run's evidence into the store, once for a run. `cm pipeline collect --reload` reads each stored run again and replaces its rows, which is how a change to the `sources_folders` line or to the specifications reaches the runs the store has.

| ATC's export | What the kit keeps from it |
| --- | --- |
| Verification | Each requirement with the test that verifies it and the test's result |
| Design trace | Each requirement with the design element it traces to |
| Test result summaries | The counts of tests that ran, passed, and failed, for each test type |
| Implementation | Each trace comment in the code, and whether each requirement has code behind it |
| Authorship | Who wrote each requirement, test, and traced source file |
| Requirements | Each requirement's parent, and the specification the parent belongs to |

A row names the run it came from. Through the run's commit it meets the commit, the pull request, and the release tag the kit has from the server. The numbers of ATC's summary exports, such as its coverage and its orphan count, are the run's measures, which the warehouse loads for the dashboards.

The collect refuses the evidence of a run whose exports disagree about the run they belong to, or whose files it cannot read. It names the run and the reason, writes none of that run's evidence, and loads the others. A run stored before the store step wrote a bundle file has none, and the kit keeps its run record alone.

## Run Result

The run list, the unit test audit, and the release status give a run's result as `passed`, `passed with issues`, or `failed`. The kit reads it from the status of the build job that ran ATC, which the store step recorded in the run record. The test trace gives each requirement a state from its tests. The two are different readings of one build.

`passed` means the job succeeded. Its steps ended without an error, and each quality gate in the repository's `atc_config.yaml` passed. A quality gate is a threshold on one of ATC's measures. The configuration management lead decides which gates are in the file and the threshold of each, and [ATC Configuration](../Reference/ATC-Configuration.md) lists the gates under Quality Gates. So `passed` says the build met the gates as they are configured, and no more than that.

The test trace reads the tests ATC tied to each requirement in the same run.

| State | Meaning |
| --- | --- |
| `verified` | The latest result of each test of the requirement is `PASS` |
| `failing` | A test of the requirement has a latest result other than `PASS`. A test that did not run is one of these, and its result reads `UNSPECIFIED` or blank |
| `unverified` | No test case names the requirement |

A build can read `passed` and have requirements that read `failing` or `unverified`, for one of these reasons.

| Reason | Sign |
| --- | --- |
| The configuration has no gate on the measure, or its list of gates is empty | The `quality_gates` section of `atc_config.yaml` |
| A gate's threshold lets some requirements go without a passing test | The threshold of the gate in that section |
| The build gave ATC no test results. ATC then finds no test to fail and passes the gate on passing tests | The table `Test Results By Type` of the test trace reads 0 under `Tests`, and each test's result reads `UNSPECIFIED` |

The third reason goes to the pipeline engineer. The results folder had no test results in it when ATC's `post_build` command ran. The pipeline engineer has the test run write its results before `post_build`, as [ATC Configuration](../Reference/ATC-Configuration.md) says under Settings That Go Wrong, in the row `No test results in the results folder`. After a build with that correction has stored its run, collect the runs and print the test trace again. The table `Test Results By Type` then reads above 0 under `Tests`.

The signs of the first two reasons are in `atc_config.yaml`, which is in the repository and not in the workspace folder. The file is at the top of the repository unless the pipeline names another, which the pipeline engineer knows. The kit prints no file of the repository, so read this one in one of these ways.

| You have | Way to read the file |
| --- | --- |
| A browser and an account that can read the repository | In the project on the server, open Repos, then Files, choose the repository and the integration branch, and open `atc_config.yaml` in the list of files |
| A terminal and a clone of the repository | Print the file as the integration branch has it, with the Git command under this table |
| A terminal with the workspace folder and no clone | Ask the pipeline engineer, who keeps the file, to read you its `quality_gates` section. A developer who has the repository cloned can do the same |

In a clone, bring the server's branches up to date and print the file. Run both commands in the clone's folder. `<integration-branch>` is the name of the integration branch.

PowerShell:

```powershell
git fetch
git show origin/<integration-branch>:atc_config.yaml
```

Bash:

```bash
git fetch
git show origin/<integration-branch>:atc_config.yaml
```

The second command prints the file. The first prints the branches it brought up to date, or no line.

In the file, find the line `quality_gates:`. Each gate under it starts with a `gate_type` line and has a `threshold` line.

| In the `quality_gates` section | Reading |
| --- | --- |
| The line reads `quality_gates: []`, or no `gate_type` line is under it | ATC checks no gate, so no gate stops a build |
| No `gate_type` line reads `TESTS_PASSING_PERCENT` | No gate is on the share of tests that pass, so a build with a failing test can read `passed` |
| No `gate_type` line reads `REQUIREMENTS_TEST_COVERAGE_PERCENT` | No gate is on the share of requirements with a test, so a build with an `unverified` requirement can read `passed` |
| The `threshold` under one of those two gates is below 100 | The gate passes while some tests fail, or while some requirements have no test |

Read the result as the answer to whether the build met its gates, and the test trace as the answer to whether each requirement has a passing test. [ATC Configuration](../Reference/ATC-Configuration.md) lists, under Settings That Go Wrong, the settings that pass a gate on an empty run.

## Trace Reports

The trace reports of a release read the runs of the commit the release's tag marks. A run of a pull request's build is left out, since it examined the merge and not the branch. `cm status parents` reads one run, which is the run of the release's build. Without a tag it reads the run of the highest build number among the builds of a branch of the `code` section's repository.

| Report | Question | Read by |
| --- | --- | --- |
| `cm status unimplemented <tag>` | Which requirements have no code behind them in the release? | Configuration management lead |
| `cm status test-trace <tag>` | Which tests verify each requirement, and what was each test's latest result? | Integration test leader |
| `cm status requirements-trace <tag>` | For each change the release installs, which requirements and design elements did it touch, and which pull requests delivered it? | Configuration management lead |
| `cm status matrix <tag>` | What is the whole chain for each change, from the customer's change request to the tests? | A reviewer of the release |
| `cm status parents <tag>` | Which paragraph of which specification does each requirement trace up to, and which parents fit no specification the settings file lists? | Requirements developer |

The changes, pull requests, and commits in these reports come from the kit's own record. A change's requirements come from a field on its work items, which the settings file names. The design elements, the tests, and the parents come from ATC. [Produce The Trace Reports Of A Release](../Tasks/Produce-The-Trace-Reports-Of-A-Release.md) gives the steps.

## ATC Results In The Kit

| Command | What it shows of ATC |
| --- | --- |
| `cm pipeline collect` | For each run, the count of rows of its evidence it wrote. With `--reload` it reads the evidence of each stored run again, after a change to the `atc` section of the settings file |
| `cm pipeline runs` | Each run with its result, and whether its evidence is intact |
| `cm pipeline audit` | For each completed pull request, the result of its latest ATC run |
| `cm release status <tag>` | The result of the ATC run of the commit the release is built from |
| `cm intake list` | Whether each change request has its requirement file |

The trace reports above show the traces ATC found in the runs of a release.

The kit reads a run's result from the job status the store step recorded. It reads ATC's traces from the run's exports. It reads the numbers of ATC's summary exports as the run's measures. ATC's own reports stay in the evidence store for the people who review them.
