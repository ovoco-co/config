# Use ATC With The Kit

Collect the runs ATC left in the evidence store, and check their evidence, so the kit's reports show each pull request's and each release's ATC result beside its approval. The configuration management lead collects the runs before each report. [ATC](../Overviews/ATC.md) explains what each tool does. [Produce The Trace Reports Of A Release](Produce-The-Trace-Reports-Of-A-Release.md) covers the reports of the traces ATC found.

## Prerequisites

- ATC running in your pipeline, with its store step writing to an evidence store. See [ATC](../Administration/ATC.md).
- The settings file's `atc` section, which names the evidence store. See Add The ATC Section on [ATC](../Administration/ATC.md).
- The workspace folder with its settings file and store, and the terminal in that folder. [Workspaces](../Administration/Workspaces.md) says what a terminal you open later needs. The collect and runs commands need no token.
- For the audit and the release status in the Check section, the work item, code, and tag loads, which need a token. [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md) and [Load And Audit A Release](Load-And-Audit-A-Release.md) show them, and [Record](../Overviews/Record.md) gives the loads in one sequence under Record Update.

## Steps

### Try The Collect

Collect ATC's run records as a dry run.

PowerShell:

```powershell
cm pipeline collect --dry-run
```

Bash:

```bash
cm pipeline collect --dry-run
```

The kit prints the collection report, with the store left as it was. The first line reads `Collect ATC runs`, then the time, and the second reads `Dry run: nothing written`.

| Line | On a dry run |
| --- | --- |
| `Read` | The count of run records under the evidence store |
| `New` | The count of runs a real collect would write |
| `Already loaded` | The count of runs the store has |
| `Another project's` | Present where the evidence store has runs of another project. Their count. They are not written |
| `Another project's removed` | Present where an earlier collect stored runs of another project. Their count. The collect takes them out of the store |
| `Skipped` | `none`, or a file named `run.json` that is no run record |
| `No bundle file` | Present for a run stored without a bundle file. The run has no evidence to load |
| `Refused` | Present for a run whose evidence cannot be loaded, with the reason |

Under those lines the report has a block of lines for each run whose evidence a real collect would write. A block starts `Evidence of`, then the run's folder, and its lines give the counts of the rows. [Reports](../Reference/Reports.md) explains each line under ATC Collection Report.

### Collect The Runs

Collect them.

PowerShell:

```powershell
cm pipeline collect
```

Bash:

```bash
cm pipeline collect
```

The kit prints the same report without the dry run line. The `New` line counts the runs the store lacked, and the `Already loaded` line counts the ones it had. For a run with a bundle file, the collect also loads the run's evidence and prints the block that starts `Evidence of`, with the count of rows it wrote. Among them are the run's measures, the numbers its code coverage and traceability summaries give, which the warehouse loads for the dashboards. [Reports](../Reference/Reports.md) explains them under ATC Collection Report. Run this again whenever you want the builds since the last time.

The collect keeps its report in the workspace folder, as the file `output/reports/collect-<time>.json`. `<time>` is when the collect ran, as the date and the time of day in UTC. The file has the report as JSON, with the figures of the lines the collect printed. A dry run keeps no file.

### Verify The Runs

List the runs and check their evidence.

PowerShell:

```powershell
cm pipeline runs --verify
```

Bash:

```bash
cm pipeline runs --verify
```

The kit prints one row for a run, newest first, with its result and `intact` in the `Evidence` column.

## Check

Run the unit test audit, and the release status where a release is tagged. `<tag>` is a release's tag, as `cm release list` lists the tags. On a first use with no tag yet, the audit alone is the check.

PowerShell:

```powershell
cm pipeline audit
```

Bash:

```bash
cm pipeline audit
```

PowerShell:

```powershell
cm release status <tag>
```

Bash:

```bash
cm release status <tag>
```

The audit has an `ATC` column with `passed`, `passed with issues`, `failed`, or `none` for each completed pull request. The release status has an `ATC` row for the commit the release is built from.

| Where | Value | Meaning |
| --- | --- | --- |
| Run list, `Result` | `passed` | The job that ran ATC succeeded up to the store step, so each quality gate in the repository's ATC configuration passed |
| Run list, `Result` | `passed with issues` | The job succeeded with a warning |
| Run list, `Result` | `failed` | A quality gate or another step failed. The run's evidence is stored all the same |
| Run list, `Evidence` | `altered` or `missing` | A file of the run differs from its recorded checksum, or is gone |
| Audit, `Finding` | `ATC gates failed` | The pull request's latest ATC run failed, and it was completed all the same |
| Audit, `Finding` | `no ATC run` | The store has no ATC run of the pull request |
| Release status, `ATC` | `not run` | The store has no ATC run of the release's commit on the integration branch or built from the tag. A run of a pull request's build does not count. Have the build engineer queue the pipeline on the integration branch at the commit's id, then collect again. See Queue A Build Of A Commit on [Act On A Stopped Build](Act-On-A-Stopped-Build.md). |

`cm pipeline audit` exits 1 when a row has a finding. `cm pipeline runs --verify` exits 1 when a run's evidence is not intact. `cm release status` exits 1 while the `ATC` row reads `failed`.

The run list's `Result` column and the release status's `ATC` row read the job's status when ATC's store step ran. With the kit's gate before the store step, a build the gate stopped reads `failed`. See [ATC](../Administration/ATC.md). Where the gate comes after the store step, such a build reads `passed` where ATC's gates passed, and the branch check and the release audit show the stop. See [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) and [Load And Audit A Release](Load-And-Audit-A-Release.md).

A run that reads `passed` met the quality gates as they are configured. The test trace of the same build can still show a requirement as `failing` or `unverified`. [ATC](../Overviews/ATC.md) explains the two readings under Run Result.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| A run's `Written` line had no `measures`, or the warehouse has no measures of a run | The run was collected by a kit that did not keep the measures, and a collect reads a run's evidence once | Run `cm pipeline collect --reload`, then export and load the facts again |
| `Settings file names no atc.evidence_store` | The settings file lacks the `atc` section or its `evidence_store` line | Add the line |
| `is not valid TOML: Cannot declare`, then `atc` and `twice` | The file has the `[atc]` line twice | Open the file, move the lines under the second `[atc]` line up under the first, and delete the second `[atc]` line |
| `No folder: <evidence-store>` | The path is wrong, or the evidence store is on a drive this computer has not opened | Correct the path, or open the drive. Where this computer cannot open the folder at all, use a copy in the workspace folder. See Choose The Evidence Store's Path on [ATC](../Administration/ATC.md). |
| `Skipped:` names a `run.json` | A file of that name under the evidence store is no run record | Look at the file. ATC's store step writes each run record whole |
| The audit's `ATC` column reads `none` for a pull request that had a build | The runs were collected before that build was stored | Collect again |
| `No code load has run; run cm record load code` | The audit needs the pull requests | Run `cm record load code`, with the token set |
| `Refused:` names a run | The run's evidence could not be loaded, and the line gives the reason | Look the reason up under ATC Collection Report on [Reports](../Reference/Reports.md), and take it to the pipeline engineer. The run's record is collected all the same |
| A specification's table in the parents report is empty, or the collect's `Source paths not made relative` line stays above 0, after you added lines to the `atc` section | The runs were collected before the lines were there, and a collect reads a run's evidence once | Run `cm pipeline collect --reload` |
| `is not valid TOML: Unescaped`, then a backslash | A Windows path is written with backslashes inside double quotation marks | Write the path with forward slashes, or in single quotation marks |
| `is not valid TOML: Invalid statement`, then a line number at the end of the file | The lines were added with `>>` or `Out-File -Append` in Windows PowerShell, which write them in another encoding | Open the file in a text editor, delete what was added at its end, and save the file as UTF-8. Then add the lines again. See Add The ATC Section on [ATC](../Administration/ATC.md). |
