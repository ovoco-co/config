# Use ATC With The Kit

Set the kit up to read what ATC leaves, so the kit's reports show each pull request's and each release's ATC result beside its approval. The configuration management lead does this once, and then collects the runs before each report. [ATC](../Concepts/ATC.md) explains what each tool does. [Produce The Trace Reports Of A Release](Produce-The-Trace-Reports-Of-A-Release.md) covers the reports of the traces ATC found.

## Prerequisites

- ATC running in your pipeline, with its store step writing to an evidence store. [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) covers that setup.
- The folder ATC's store step writes its runs to, which the pipeline engineer knows, and whether this computer can open it. The first step says what to do in each case.
- The folder ATC writes its requirement files to, where you have one and want `cm intake list` to say whether each change request has its file. Without such a folder, leave the `requirements` line out, as the step that adds the section says.
- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The collect and runs commands need no token.
- For the audit and the release status in the Check section, the work item, code, and tag loads, which need a token. [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md) and [Load And Audit A Release](Load-And-Audit-A-Release.md) show them, and [Record Store](../Concepts/Record-Store.md) gives the loads in one sequence under Record Update.

## Steps

1. Choose the evidence store's path. `<evidence-store>` is that path, and it can be any folder this computer can open.

   | The folder ATC's store step writes to | Path to give | Copying |
   | --- | --- | --- |
   | This computer can open it, on its own disk or on a shared drive | That folder's path | None. The kit reads the runs where ATC stored them |
   | It is on a computer or a network this computer cannot open | `atc-evidence`, a folder you make in the workspace folder beside `output` | Have the pipeline engineer bring you the contents of ATC's folder. Copy them into `atc-evidence` before each collect, with `Copy-Item -Recurse -Force` in PowerShell or `cp -r` in Bash. A collect loads the runs the store lacks, so a copy over the earlier one is fine |

   The pipeline engineer can also have ATC's store step write to a folder named `atc-evidence` in the workspace folder, with the variable of ATC's pipeline that names the evidence root. That is the first row, and it keeps ATC's evidence beside the kit's own in `output`. The name `atc-evidence` is this manual's, and the kit accepts another.

   ATC's store step writes each run in a folder for its project, then its repository, under the root the pipeline's `evidenceRoot` variable names. The collect reads the runs of the settings file's project under the path you give, and counts another project's runs on an `Another project's` line without writing them. So two workspace folders, one for each project, can both give the root.

   The kit knows a run by its project, repository, build, and attempt. Where the line changes, such as from the root to the project's folder under it, a collect reads each stored run as already loaded and records it under its new folder.

   The kit reads a path with no drive from the workspace folder, so a store in the workspace folder is written `evidence_store = "atc-evidence"`. Write another Windows path with forward slashes, as in `"C:/agent/atc-evidence"`, or in single quotation marks. A backslash inside double quotation marks is not read as part of a path.

2. Open `settings.toml` in a text editor and add the `atc` section at the end of the file, then save the file.

   PowerShell:

   ```powershell
   notepad settings.toml
   ```

   Bash:

   ```bash
   nano settings.toml
   ```

   The editor opens the file. Any text editor does. A section's name is in the file once, so where the file has an `[atc]` line already, put the `evidence_store` line under that line and add no second one.

   ```toml
   [atc]
   evidence_store = "<evidence-store>"
   ```

   Where you have a folder with ATC's requirement files, add the `requirements` line under the `evidence_store` line. `<requirements-folder>` is that folder in a clone on your computer. Its name in the repository differs from one repository to another, such as `high_level_requirements` or `requirements`, so ask the requirements developer for it. The line gives `cm intake list` its `Requirement file` column.

   ```toml
   requirements = "<requirements-folder>"
   ```

   Where you have no such folder, leave the `requirements` line out. The list then has no `Requirement file` column, and the other commands on this page work the same.

   You can add the section with a command in place of the editor. The command puts the lines at the end of the file, so use it only where the file has no `[atc]` line. Print the file to see.

   PowerShell:

   ```powershell
   Get-Content settings.toml
   ```

   Bash:

   ```bash
   cat settings.toml
   ```

   The command prints the file. Where no line reads `[atc]`, add the section. Type your own value in place of `<evidence-store>`, and add the `requirements` line under it in the block where you have that folder.

   PowerShell:

   ```powershell
   @'

   [atc]
   evidence_store = "<evidence-store>"
   '@ | Add-Content -Encoding UTF8 settings.toml
   ```

   Bash:

   ```bash
   cat >> settings.toml <<'EOF'

   [atc]
   evidence_store = "<evidence-store>"
   EOF
   ```

   The command prints no line, and the file ends with the lines of the block. The empty first line of the block puts `[atc]` on a line of its own where the file's last line has no line end. In PowerShell the line `'@` has to start at the left edge, with no space before it.

   In Windows PowerShell use `Add-Content -Encoding UTF8` and not `>>` or `Out-File -Append`. Those two add the lines in another encoding, and the kit then refuses the file as not valid TOML.

3. Where you mean to produce the trace reports of a release, set their lines of the `atc` section before the first collect. The collect reads the `sources_folders` line and the `atc.specifications` section when it loads a run's evidence, and the work item load reads the `requirement_field` line. The first step of [Produce The Trace Reports Of A Release](Produce-The-Trace-Reports-Of-A-Release.md) says what each line is and how to find its value. Do that step, then come back to this page.

   A collect reads a run's evidence once. Where you add or change those lines after a collect, run `cm pipeline collect --reload`, which reads the evidence of each stored run again with the lines as they stand. Without the trace reports, the `evidence_store` line is enough for this page. Where the pipeline engineer has not yet told you the agents' checkout folders for the `sources_folders` line, collect anyway, and run the reload once the line is in.

4. Skip this step where your pipeline already runs ATC and the kit, and go on to the next. Otherwise the pipeline engineer puts the kit's steps in ATC's pipeline once, as [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) shows. [ATC](../Concepts/ATC.md) gives the order of the steps.

5. Collect ATC's run records as a dry run.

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

6. Collect them.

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

7. List the runs and check their evidence.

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
| Release status, `ATC` | `not run` | The store has no ATC run of the release's commit on the integration branch or built from the tag. A run of a pull request's build does not count. Have the build engineer queue the pipeline on the integration branch at the commit's id, as [Act On A Stopped Build](Act-On-A-Stopped-Build.md) gives under Queue A Build Of A Commit, then collect again |

`cm pipeline audit` exits 1 when a row has a finding. `cm pipeline runs --verify` exits 1 when a run's evidence is not intact. `cm release status` exits 1 while the `ATC` row reads `failed`.

The run list's `Result` column and the release status's `ATC` row read the job's status when ATC's store step ran. With the kit's gate before the store step, as [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) gives it, a build the gate stopped reads `failed`. Where the gate comes after the store step, such a build reads `passed` where ATC's gates passed, and the branch check and the release audit show the stop, as [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) and [Load And Audit A Release](Load-And-Audit-A-Release.md) give them.

A run that reads `passed` met the quality gates as they are configured. The test trace of the same build can still show a requirement as `failing` or `unverified`. [ATC](../Concepts/ATC.md) explains the two readings under Run Result.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| A run's `Written` line had no `measures`, or the warehouse has no measures of a run | The run was collected by a kit that did not keep the measures, and a collect reads a run's evidence once | Run `cm pipeline collect --reload`, then export and load the facts again |
| `Settings file names no atc.evidence_store` | The settings file lacks the `atc` section or its `evidence_store` line | Add the line |
| `is not valid TOML: Cannot declare`, then `atc` and `twice` | The file has the `[atc]` line twice | Open the file, move the lines under the second `[atc]` line up under the first, and delete the second `[atc]` line |
| `No folder: <evidence-store>` | The path is wrong, or the evidence store is on a drive this computer has not opened | Correct the path, or open the drive. Where this computer cannot open the folder at all, use a copy in the workspace folder, as the first step shows |
| `Skipped:` names a `run.json` | A file of that name under the evidence store is no run record | Look at the file. ATC's store step writes each run record whole |
| The audit's `ATC` column reads `none` for a pull request that had a build | The runs were collected before that build was stored | Collect again |
| `No code load has run; run cm record load code` | The audit needs the pull requests | Run `cm record load code`, with the token set |
| `Refused:` names a run | The run's evidence could not be loaded, and the line gives the reason | Look the reason up under ATC Collection Report on [Reports](../Reference/Reports.md), and take it to the pipeline engineer. The run's record is collected all the same |
| A specification's table in the parents report is empty, or the collect's `Source paths not made relative` line stays above 0, after you added lines to the `atc` section | The runs were collected before the lines were there, and a collect reads a run's evidence once | Run `cm pipeline collect --reload` |
| `is not valid TOML: Unescaped`, then a backslash | A Windows path is written with backslashes inside double quotation marks | Write the path with forward slashes, or in single quotation marks |
| `is not valid TOML: Invalid statement`, then a line number at the end of the file | The lines were added with `>>` or `Out-File -Append` in Windows PowerShell, which write them in another encoding | Open the file in a text editor, delete what was added at its end, and save the file as UTF-8. Then add the lines with the command in the step |
