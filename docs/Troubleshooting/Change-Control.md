# Change Control

This page says what to do when ATC's checks refuse a commit, when a build's ATC run fails, and when the gate stops a build. The developer fixes the first two, and the build engineer and the configuration management lead act on a stopped build. It expects you to know the change rule on [Concepts](../User-Guide/cm-kit/Concepts.md) and the files ATC reads, under ATC Files on [Development](../User-Guide/cm-kit/Development.md). Tying a commit to an approved change is on the User Guide's [Change Control](../User-Guide/cm-kit/Change-Control.md). After reading it, you can fix a refused commit, a failed run, or a stopped build.

## Refused Commit

Find what ATC objected to, correct it, and commit again. A developer does this when Git refuses a commit because a check failed. Troubleshooting on [Development](../User-Guide/cm-kit/Development.md) lists each message with its cause and its fix. This section shows how to run the checks on their own, before a commit, and how to commit past the checks. ATC Files on [Development](../User-Guide/cm-kit/Development.md) shows the files as they should be, and [ATC Artifacts](../Reference/ATC-Artifacts.md) has the rules for each.

This section needs the following.

- ATC and the commit check on your computer, and a terminal at the top of your clone. Developer Computers on [ATC](../Configuration/ATC.md) gets you there. In a terminal you opened after the setup, set the path again, unless you ran the command under Account Path on [ATC](../Configuration/ATC.md), which keeps the path for your account. See After A Restart on [ATC](../Configuration/ATC.md).
- The output of the refused commit, or the log of the build's ATC step.

### Failed Check

Find the check that failed. Git shows one line for each check, and `Failed` on the one that stopped the commit. The lines under it are that check's output.

```text
[WARNING] Unstaged files detected.
[INFO] Stashing unstaged files to .cache/pre-commit/patch1791884751-26755.
validate requirements....................................................Failed
- hook id: atc-validate-requirements
- exit code: 1

DEBUG: Configuration loaded successfully from atc_config.yaml
DEBUG: Resolved log_level=INFO (source=5)

ERROR: Validation Error(s) in Requirements File at low_level_requirements/CR1001.req.md:
ERROR:   - Requirement CR1001-LLR-1 => ATCVR-REQ-0011: Missing or Invalid Verification Method.
ERROR:   - Requirement CR1001-LLR-1 => ATCVR-REQ-0012: Missing Verification Method Rationale.
CRITICAL: One or more plugins had validation failures that were not skipped. Exiting.

validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
[INFO] Restored changes from .cache/pre-commit/patch1791884751-26755.
```

The lines that start with `[WARNING]` and `[INFO]` are from `pre-commit`, and they show only where your folder has changes you left unstaged. `pre-commit` sets those changes aside in the file it names while the checks run, and puts them back after. They are information alone. The file is in the folder `.cache/pre-commit` in your home folder, and `pre-commit` shows its whole path.

ATC shows the date and the time before each of its lines, and the whole path of a file. The example leaves both out. The lines marked `DEBUG` are information alone, and so are the many lines marked `INFO`, which the example leaves out. Read the lines marked `ERROR`. The first one tells you where the file is named.

ATC's lines use the word plugin. A plugin is the part of ATC that reads one format of file, such as the requirement files, and `atc_config.yaml` lists the plugins your repository uses. The `CRITICAL` line of the example says that one of them found a fault in a file.

| First `ERROR` line | Where the file is named | Lines under it |
| --- | --- | --- |
| `Validation Error(s) in Requirements File at`, then a path | In that line | One line for each fault, with the requirement, the rule's number, and the fault |
| `Validation Error(s) in Test Case File at`, then a path | In that line | One line for each fault, with the test case, the rule's number, and the fault |
| `Validation Error(s) in Test Procedure File at`, then a path | In that line | One line for each fault, with the procedure, the rule's number, and the fault |
| `Validation Error(s) in Source code traces at`, then a path | In that line | One line for each fault, with the trace, the rule's number, and the fault. ATC writes the trace as its file, its function, and its lines |
| `Validation failed due to plugin-specific or format-specific errors:` | In the line under it for a requirement or a test procedure file. For a trace comment that lacks its partner, the message names the requirement and its line alone | The fault in words, with the rule number left out. For a trace comment it reads `Requirement CR1001-LLR-1 from line 7 not closed.`, which gives the requirement and the line of the start comment |

The line after `exit code` tells you what stopped the check.

| Exit code | Meaning |
| --- | --- |
| 1 | ATC read the files and found a fault in one. The `ERROR` lines name it |
| 2 | `atc-lab` stopped before ATC started, or the command itself is mistyped. The check's output is one or a few plain lines from `atc-lab` itself, before ATC writes its marked lines |

### Correction

Find the message in the tables under Troubleshooting on [Development](../User-Guide/cm-kit/Development.md), and correct the file it names. Where the message names a requirement and a line alone, search the repository for the trace comment. Type the identifier from your message in place of `CR1001-LLR-1`.

PowerShell:

```powershell
git grep -n "RequirementSourceStart CR1001-LLR-1"
```

Git Bash:

```bash
git grep -n "RequirementSourceStart CR1001-LLR-1"
```

Git shows the file, the line's number, and the line, as in `source_code/RouteFilter.cs:7:`, then the comment. Search for `RequirementSourceEnd` the same way for a message that reads `not found for closing statement`.

### Checks Again

Run the checks on their own, before a commit.

PowerShell:

```powershell
pre-commit run --all-files
```

Git Bash:

```bash
pre-commit run --all-files
```

It shows the same lines a commit shows, and exits 1 while a check fails. When each line ends in `Passed`, it exits 0.

### One Check Alone

To run one check alone, name it. The name is the text after `hook id` in the output.

PowerShell:

```powershell
pre-commit run atc-validate-requirements --all-files
```

Git Bash:

```bash
pre-commit run atc-validate-requirements --all-files
```

It shows the line of that check alone, with its output where it fails.

### Second Commit

Stage the corrected file and commit again. The changes you staged for the refused commit are still staged. This example stages the folder of low level requirements.

PowerShell:

```powershell
git add low_level_requirements
git commit -m "CR1001: drop a route above the selected threat level"
```

Git Bash:

```bash
git add low_level_requirements
git commit -m "CR1001: drop a route above the selected threat level"
```

Each check shows `Passed`, and Git records the commit.

Your correction can return the file to what the last commit has, and Git then has the file as it was. The checks show `Passed`, then Git shows `nothing to commit, working tree clean` and exits 1. Your branch is as it was before the refused commit, and the task is done.

### Commit Without The Check

To record one commit past the checks, add `--no-verify`.

PowerShell:

```powershell
git commit --no-verify -m "Work in progress on CR1001"
```

Git Bash:

```bash
git commit --no-verify -m "Work in progress on CR1001"
```

Git records the commit and skips the check lines. The pull request build still reads each file. A fault you committed this way stops the build at `pre_build`, and the build fails until a commit corrects it. See [Build Checks](#build-checks). You learn of it after a push and a build, in place of at the commit.

To take the check out of a clone, uninstall it. Your commits then go straight in until you install it again.

PowerShell:

```powershell
pre-commit uninstall
```

Git Bash:

```bash
pre-commit uninstall
```

It shows `pre-commit uninstalled`. `pre-commit install` puts the check back.

### Result

`pre-commit run --all-files` shows `Passed` on each line and exits 0, and your commit is in `git log`. In PowerShell, `$LASTEXITCODE` has the exit code after a command. In Bash, `echo $?` shows it.

The checks pass on some mistakes, which the last table under Troubleshooting on [Development](../User-Guide/cm-kit/Development.md) lists. Read the two lists under Trace Lists, in ATC Files on [Development](../User-Guide/cm-kit/Development.md), to find those before you push.

## Failed Run

Run the pull request build's ATC checks on your computer, find the fault, and correct it. A developer does this when the pull request build stops at an ATC step, and before a push. Troubleshooting on [Development](../User-Guide/cm-kit/Development.md) gives each message with its fix.

### Build Checks

The pull request build runs the ATC commands of this table over the whole repository, and you can run the same commands on your computer. Run them before you push, so that a fault shows on your computer before a build. Run them again when a build stopped at an ATC step, to see the fault before the next build.

| Command | Work |
| --- | --- |
| `validate` | Checks `atc_config.yaml` alone |
| `pre_build` | Reads the files that are there before the code is built, such as the requirements and the trace comments. It checks each file against the rules of its type. It is the commit check for each type of file, in one run |
| `post_build` | Reads the test results where the repository has them, works out the trace measures, writes the reports, and checks the quality gates |

Run them in that order, from the top of the clone. `<branch>` is the branch you are on, and the name after `-i` is one you give the run. Your change needs `validate` only where it altered `atc_config.yaml`.

Where `atc_config.yaml` names a plugin of the repository's own, whose `plugin_id` starts with `plugins.`, set `PYTHONPATH` to the top of the clone in the terminal first. The pipeline sets it the same way. With it unset, `validate` refuses the plugin's id and `post_build` ends with `No module named 'plugins'`.

PowerShell:

```powershell
$env:PYTHONPATH = (Get-Location).Path
```

Git Bash:

```bash
export PYTHONPATH=$PWD
```

The command ends at the next prompt, and the setting lasts as long as the terminal window.

The build runs `validate` in the step named `Validate the configuration`. A good log of that step ends with `Issues to address: 0`. In PowerShell, set `PYTHONUTF8` first. ATC shows a check mark in its summary, and with the variable unset Windows PowerShell cannot write the mark to a pipe or a file. Stops Before ATC Starts, under Troubleshooting on [Development](../User-Guide/cm-kit/Development.md), has the message.

PowerShell:

```powershell
$env:PYTHONUTF8 = "1"
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 validate
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 validate
```

It shows a summary with a check mark beside each quality gate and each plugin, ends with these lines, and exits 0. The count is of the plugins your file has.

```text
  Issues to address: 0
  Plugins configured: 5
============================================================
```

The build then runs `pre_build`. A fault in a file stops it there, and the step's log has the same `ERROR` lines a refused commit shows, then these.

```text
ERROR: System exit called while adapting artifact type REQUIREMENTS. 1
CRITICAL: There was a failure in the pre-build execution. Exiting now.
```

Run the same command on your computer, on the branch of the pull request. Type the branch you are on after `-b`.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 pre_build
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 pre_build
```

It exits 1 while the fault is there, and 0 once the files are right. Correct the file, commit, and push. The push starts the build again.

Near the top of its output, ATC shows a line with `Branch:` and a name. ATC takes that name from the command, in place of Git. It shows the name after `-b`. With `-b` left out it shows the `branch` line under `command_data` in `atc_config.yaml`, or `main` where the file leaves that line out. So a command that leaves out `-b` can show `Branch: main` while you are on another branch. ATC writes the name into the files of the run, and the checks read the files in your folder whichever name it shows.

A build can also stop after the tests, at a quality gate. A quality gate is a threshold ATC checks the build's trace measures against, and the gates are in `atc_config.yaml` under `quality_gates`. [ATC Configuration](../Reference/ATC-Configuration.md) lists them. The step's log ends with lines like these, which name the gate's measure and each item that failed it.

```text
ERROR: The number of orphaned artifacts 1 is more than the configured threshold (0.0).
ERROR: Orphaned artifacts:
ERROR:   - Source Trace: Keep -> CR1001-LLR-9; Location: source_code/RouteFilter.cs
CRITICAL: One or more quality gates failed their checks. Exiting.
ERROR: System exit called while checking quality gates. 1
CRITICAL: There was a failure in the post-build execution. Exiting now.
```

To check the gates on your computer, run `post_build` after `pre_build`, with the same name after `-i`. `--skip_publish` keeps ATC from sending the run's measures to a server.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 post_build --skip_publish
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 post_build --skip_publish
```

It shows a line such as `The orphan count quality gate passed!` for each gate that passes, and exits 0 when each one does. It exits 1 when a gate fails. Where `atc_config.yaml` has the line `quality_gates: []`, your repository leaves the gates out. ATC then shows `There are no quality gates defined, so this check passes by default.` and exits 0, which is normal for such a repository.

`pre_build` and `post_build` both show lines marked `WARNING` that start `There appear to be no plugins configured for`. They are normal, and a good run has them too. Each one names a type of artifact or a report that `atc_config.yaml` leaves out, and ATC goes on past it. A warning about a type of artifact ends with the word `artifacts` and has the line `No plugin instances are configured.` under it. A warning about a report ends with the word `reports` and stands alone. `post_build` shows the warnings about reports.

```text
WARNING: There appear to be no plugins configured for MANUAL_VERIFICATIONS artifacts
WARNING: No plugin instances are configured.
WARNING: There appear to be no plugins configured for TRACEABILITY_REPORT reports.
```

A `post_build` with `--skip_publish` left out also shows lines marked `ERROR` that name Loki, a server that collects logs. Leave them. `atc_config.yaml` leaves the Loki server out, so ATC keeps the run's records in the clone and goes on. The command still exits 0.

```text
ERROR: The Grafana Loki endpoint was not configured in the configuration file. Export data will not be uploaded.
ERROR: An error occurred when sending content to Grafana Loki.
```

A run that exits 0 ends with a line from `atc-lab`, such as `Added the commit to 0 CSV reports.` It is normal. `atc-lab` writes the commit's id into each report the run wrote in the CSV format, and the line gives the count of those reports. The count is 0 where each report `atc_config.yaml` asks for has another `output_format` than `CSV`.

`post_build` writes the reports as files in the `atc_output` folder of the clone. Each report has a folder of its own under `atc_output\<atc-project>\local\reports`, where `<atc-project>` is the `project` line of `atc_config.yaml` and `local` is the name you gave after `-i`. List them with these commands.

PowerShell:

```powershell
Get-ChildItem atc_output -Recurse -Filter *.report.* | Select-Object FullName
```

Git Bash:

```bash
find atc_output -name "*.report.*"
```

Each line is one report, such as `atc_output\<atc-project>\local\reports\IMPLEMENTATION_REPORT\Implementation_Report.report.md`. Which reports there are depends on the `reports` section of `atc_config.yaml`. The implementation report lists each requirement with the code that traces to it, and the verification report lists each requirement with the tests that verify it. A report that ends in `.md` is Markdown, a text file with formatting marks. Open it in Visual Studio Code and press Ctrl+Shift+V to see it formatted, with its tables. It starts with a table of the branch, the commit, and the ATC version the run used. A build of the pipeline writes the same reports, and the evidence store keeps them. See Evidence Store under ATC Runs on the User Guide's [Change Control](../User-Guide/cm-kit/Change-Control.md).

To tell whether the build takes test results, look in `atc_config.yaml` under `adaption` for an entry named `test_results`. Its `directory_paths` line names the folder the build's test step writes the results to. A run on your computer has results only where you run the tests into that folder, so a gate on test results reads differently here than in the build.

Where the file leaves out the `test_results` entry, the build passes over the test results. `post_build` then shows `There appear to be no plugins configured for TEST_RESULTS artifacts` among its warnings, and the ATC checks on your computer read the requirements, the code, and the procedures alone. The kit's test trace then shows each test of your requirement as `UNSPECIFIED` or blank. See Run Result under ATC Runs on the User Guide's [Change Control](../User-Guide/cm-kit/Change-Control.md). The pipeline engineer adds a test step to the build. See ATC Pipeline on [ATC](../Configuration/ATC.md).

| Line in the log | Cause | Fix |
| --- | --- | --- |
| `Source Trace`, a function, an arrow, and an identifier | A trace comment in that function names a requirement missing from the requirement files | Correct the identifier in the start comment and the end comment |
| `Verification`, then a procedure's name | The procedure names a test case or a sub-case missing from the test cases | Correct the lines after `@testCaseId` and `@subCase` |

## Stopped Builds

Learn why the gate stopped a build, send the problem to the person who can fix it, and run the build again. The build engineer does this when a build fails at the step named `Stop the build when the change is not approved`. Your work is on the server. Build Steps on the User Guide's [Change Control](../User-Guide/cm-kit/Change-Control.md) explains what the gate checks.

This section needs the following.

- The names of the pipelines that run the gate, from the pipeline engineer, who gives you each name when the pipeline gains the gate's step.
- `View builds` and `Queue builds` on the pipeline, which [Server Requirements](../Reference/Server-Requirements.md) lists under Permissions.

### Build Log

Open the failed build on the server and select the step named `Stop the build when the change is not approved`.

The log ends with a table of one row, which is the commit the build was made from, and a line that starts with `Evidence:`. The row names the pull request that brought the commit, the change behind it, and the change's state. Its last column is the status. Where the log has the line `Flagged commits beneath it:`, the rows under it are earlier commits of the branch that stop the build.

### Flagged Rows

Read the status of each row that does not read `authorized`, `before control`, `accepted`, or `converted`, and send the row to the person the table under Result names for it.

The first build after the kit comes to a branch flags each commit made before the kit's rule applied to the branch, and most of those rows read `unauthorized`. The configuration management lead clears them together by recording the control day, which is the day from which the rule governs the branch. Send the `unauthorized` rows of such a build to the lead together, as one request for the control day, and the `unlinked` and `bypassed` rows one by one.

### Pipeline Queued Again

When that person acted, queue the pipeline again on the integration branch. See Build Of One Commit. A commit stays on the branch whatever is done later, so the builds of the branch stay stopped until its cause is fixed or the commit is accepted. For `unauthorized`, and for a commit whose change is not going to be approved, that means the chief engineer accepts the commit and the configuration management lead brings the decisions file to the branch.

The gate reads the server afresh in each build, so it sees the fix by itself.

### Build Of One Commit

The configuration management lead asks you for a build of the integration branch at a commit, such as the commit a release's tag marks, so the store gets a run of that commit. Open Pipelines, select the pipeline, then Run pipeline. Under Branch/tag, select the integration branch. Open Advanced options in the same panel, paste the commit's id in the Commit box, and select Run. The build is made from that commit, on the integration branch. Tell the lead when the build ended, so the lead can collect its runs.

Queue the build on the branch with the commit's id also where the commit has a tag. A build queued on the tag itself records its run under `refs/tags/<tag>`, and `cm release status <tag>` reads the runs of the commit on the integration branch alone, so its `ATC` row goes on reading `not run` after such a build.

Queue one the same way at the merge commit where the pipeline's trigger missed a completed pull request, and tell the pipeline engineer.

### Result

For `unapproved`, `bypassed`, and `unlinked`, the step passes in the queued build once the cause is fixed, and the row in its log reads `authorized`. A queued build is made from the newest commit on the branch, which is the same commit unless another pull request completed in between.

| Status | Meaning | Person who acts | Action |
| --- | --- | --- | --- |
| `unapproved` | The commit's change has its approval withdrawn, or still to be given | The product owner | Approves the change on the server. Where the owner will not approve it, the commit goes to the chief engineer, who has the work reverted by a pull request of its own and accepts the commit. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md). |
| `bypassed` | The commit's pull request was completed with the branch policies bypassed, and it lacks an approved change | The product owner, once the row names a change | Approves the change on the server. Where the row's `Change` column is blank, the developer who opened the pull request adds the link first, as in the row below. Where the owner will not approve the change, the commit goes to the chief engineer as in the row above |
| `unlinked` | The commit's pull request lacks a link to work under a change | The developer who opened the pull request | Adds the link. See Pull Request on [Development](../User-Guide/cm-kit/Development.md). Where the pull request's work items are still to get a Feature above them, the change is still to be made. Send the row to the configuration management lead, who has the requirements developer make a Feature. See Work Items on [Server Requirements](../Reference/Server-Requirements.md). |
| `unauthorized` | The commit was pushed straight to the integration branch, outside a pull request | The configuration management lead | Finds who pushed it and takes it to the chief engineer. The lead records the engineer's acceptance. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md). For a commit older than the rule, the lead records the control day in its place, and brings the decisions file to the branch. See Control Change on [Governance](../User-Guide/cm-kit/Governance.md). |

The gate judges the commit a build is made from and each commit of its branch beneath it. After a direct push, the pushed commit stays on the branch, so each build after it stops on it, and the branch check and the release audit flag it, until it is accepted.

The gate reads the decisions file in the repository in each build. Under the table its log has the line `Decisions:` with the file, then a line for each part of the branch's policy in effect. See Control Day on [Reports](../Reference/Reports.md). The evidence file kept with the build records the decisions too. Where the configuration management lead's branch check flags a commit the gate passed, compare those lines with `cm governance control` in the lead's workspace: the file in the repository and the lead's store disagree. The row that starts "The step passes a commit that the lead's branch check flags", under Troubleshooting on the User Guide's [Change Control](../User-Guide/cm-kit/Change-Control.md), says what to do.

Inside an approved report period, a gate that meets a flagged commit shows `Reported, not stopped:` with the period's acceptance and end day, and the build goes on. See Report Period on [Governance](../User-Guide/cm-kit/Governance.md). The row still names the commit's status, so act on it as the table above gives. After the end day, the gate shows that the period ended and stops the build.

Where the log has a line that starts `Closed release`, the gate stopped because the closed release's commit left the branch or its tag moved. Send it to the configuration management lead. See Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md).

The build has an artifact named `cm-evidence`, with a file that records the commit, the status, and the time. It is kept for a stopped build too.
