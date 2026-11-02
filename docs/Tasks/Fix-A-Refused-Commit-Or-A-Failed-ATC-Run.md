# Fix A Refused Commit Or A Failed ATC Run

Find what ATC objected to, correct it, and commit again. A developer does this when Git refuses a commit because a check failed, or when the pull request build stops at an ATC step. The page lists each message with its cause and its fix. It shows how to run the checks without a commit, how to run the build's checks on your computer before a push, and how to commit without the checks. [Write The ATC Files For A Change](Write-The-ATC-Files-For-A-Change.md) shows the files as they should be, and [ATC Artifacts](../Reference/ATC-Artifacts.md) has the rules for each.

## Prerequisites

- ATC and the commit check on your computer, and a terminal at the top of your clone. [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) gets you there. In a terminal you opened after the setup, set the path again as that page gives under After A Restart, unless you ran the command under Keep The Path In Later Terminals, which keeps the path for your account.
- The output of the refused commit, or the log of the build's ATC step.

## Steps

1. Find the check that failed. Git prints one line for each check, and `Failed` on the one that stopped the commit. The lines under it are that check's output.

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

   The lines that start with `[WARNING]` and `[INFO]` are from `pre-commit`, and they show only where your folder has changes you did not stage. `pre-commit` sets those changes aside in the file it names while the checks run, and puts them back after. They report no fault. The file is in the folder `.cache/pre-commit` in your home folder, and `pre-commit` prints its whole path.

   ATC prints the date and the time before each of its lines, and the whole path of a file. The example leaves both out. The lines marked `DEBUG` report no fault, and neither do the many lines marked `INFO`, which the example leaves out. Read the lines marked `ERROR`. The first one tells you where the file is named.

   ATC's lines use the word plugin. A plugin is the part of ATC that reads one format of file, such as the requirement files, and `atc_config.yaml` lists the plugins your repository uses. The `CRITICAL` line of the example says that one of them found a fault in a file.

   | First `ERROR` line | Where the file is named | Lines under it |
   | --- | --- | --- |
   | `Validation Error(s) in Requirements File at`, then a path | In that line | One line for each fault, with the requirement, the rule's number, and the fault |
   | `Validation Error(s) in Test Case File at`, then a path | In that line | One line for each fault, with the test case, the rule's number, and the fault |
   | `Validation Error(s) in Test Procedure File at`, then a path | In that line | One line for each fault, with the procedure, the rule's number, and the fault |
   | `Validation Error(s) in Source code traces at`, then a path | In that line | One line for each fault, with the trace, the rule's number, and the fault. ATC writes the trace as its file, its function, and its lines |
   | `Validation failed due to plugin-specific or format-specific errors:` | In the line under it for a requirement or a test procedure file. For a trace comment with no partner, no line names the file | The fault in words, with no rule number. For a trace comment it reads `Requirement CR1001-LLR-1 from line 7 not closed.`, which gives the requirement and the line of the start comment |

   The line after `exit code` tells you what stopped the check.

   | Exit code | Meaning |
   | --- | --- |
   | 1 | ATC read the files and found a fault in one. The `ERROR` lines name it |
   | 2 | `atc-lab` stopped before ATC started, or the command itself is mistyped. The check's output is one or a few plain lines with no `ERROR` mark |

2. Find the message in the tables under [Failures](#failures), and correct the file it names. Where the message names a requirement and a line and no file, search the repository for the trace comment. Type the identifier from your message in place of `CR1001-LLR-1`.

   PowerShell:

   ```powershell
   git grep -n "RequirementSourceStart CR1001-LLR-1"
   ```

   Bash:

   ```bash
   git grep -n "RequirementSourceStart CR1001-LLR-1"
   ```

   Git prints the file, the line's number, and the line, as in `source_code/RouteFilter.cs:7:`, then the comment. Search for `RequirementSourceEnd` the same way for a message that reads `not found for closing statement`.

3. Run the checks without a commit.

   PowerShell:

   ```powershell
   pre-commit run --all-files
   ```

   Bash:

   ```bash
   pre-commit run --all-files
   ```

   It prints the same lines a commit prints, and exits 1 while a check fails. When each line ends in `Passed`, it exits 0.

4. To run one check alone, name it. The name is the text after `hook id` in the output.

   PowerShell:

   ```powershell
   pre-commit run atc-validate-requirements --all-files
   ```

   Bash:

   ```bash
   pre-commit run atc-validate-requirements --all-files
   ```

   It prints the line of that check alone, with its output where it fails.

5. Stage the corrected file and commit again. Your earlier changes are still staged from the refused commit. This example stages the folder of low level requirements.

   PowerShell:

   ```powershell
   git add low_level_requirements
   git commit -m "CR1001: drop a route above the selected threat level"
   ```

   Bash:

   ```bash
   git add low_level_requirements
   git commit -m "CR1001: drop a route above the selected threat level"
   ```

   Each check prints `Passed`, and Git records the commit.

   Where your correction returns the file to what the last commit has, Git has no change left to record. The checks print `Passed`, then Git prints `nothing to commit, working tree clean` and exits 1. Your branch is as it was before the refused commit, and no step is left to do.

## Build Checks

The pull request build runs the ATC commands of this table over the whole repository, and you can run the same commands on your computer. Run them before you push, so that a fault shows on your computer and not in a build. Run them again when a build stopped at an ATC step, to see the fault without waiting for the next build.

| Command | Work |
| --- | --- |
| `validate` | Checks `atc_config.yaml`, and reads no other file |
| `pre_build` | Reads the files that are there before the code is built, such as the requirements and the trace comments. It checks each file against the rules of its type. It is the commit check for each type of file, in one run |
| `post_build` | Reads the test results where the repository has them, works out the trace measures, writes the reports, and checks the quality gates |

Run them in that order, from the top of the clone. `<branch>` is the branch you are on, and the name after `-i` is one you give the run. Your change needs `validate` only where it altered `atc_config.yaml`.

Where `atc_config.yaml` names a plugin of the repository's own, whose `plugin_id` starts with `plugins.`, set `PYTHONPATH` to the top of the clone in the terminal first. The pipeline sets it the same way. Without it, `validate` refuses the plugin's id and `post_build` ends with `No module named 'plugins'`.

PowerShell:

```powershell
$env:PYTHONPATH = (Get-Location).Path
```

Bash:

```bash
export PYTHONPATH=$PWD
```

The command prints no line, and the setting lasts as long as the terminal window.

The build runs `validate` in the step named `Validate the configuration`. A good log of that step ends with `Issues to address: 0`. In PowerShell, set `PYTHONUTF8` first. ATC prints a check mark in its summary, and without the variable Windows PowerShell cannot write the mark to a pipe or a file. The table under Stops Before ATC Starts has the message.

PowerShell:

```powershell
$env:PYTHONUTF8 = "1"
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 validate
```

Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 validate
```

It prints a summary with a check mark beside each quality gate and each plugin, ends with these lines, and exits 0. The count is of the plugins your file has.

```text
  Issues to address: 0
  Plugins configured: 5
============================================================
```

The build then runs `pre_build`. A fault in a file stops it there, and the step's log has the same `ERROR` lines a refused commit prints, then these.

```text
ERROR: System exit called while adapting artifact type REQUIREMENTS. 1
CRITICAL: There was a failure in the pre-build execution. Exiting now.
```

Run the same command on your computer, on the branch of the pull request. Type the branch you are on after `-b`.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 pre_build
```

Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 pre_build
```

It exits 1 while the fault is there, and 0 once the files are right. Correct the file, commit, and push. The push starts the build again.

Near the top of its output, ATC prints a line with `Branch:` and a name. ATC does not read that name from Git. It prints the name after `-b`. Without `-b` it prints the `branch` line under `command_data` in `atc_config.yaml`, and where the file has no such line it prints `main`. So a command without `-b` can print `Branch: main` while you are on another branch. ATC writes the name into the files of the run, and the checks read the files in your folder whichever name it prints.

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

Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i local -p 1 post_build --skip_publish
```

It prints a line such as `The orphan count quality gate passed!` for each gate that passes, and exits 0 when each one does. It exits 1 when a gate fails. Where `atc_config.yaml` has the line `quality_gates: []`, your repository checks no gate. ATC then prints `There are no quality gates defined, so this check passes by default.` and exits 0, which is normal for such a repository.

`pre_build` and `post_build` both print lines marked `WARNING` that start `There appear to be no plugins configured for`. They are normal, and a good run has them too. Each one names a type of artifact or a report that `atc_config.yaml` leaves out, and ATC goes on past it. A warning about a type of artifact ends with the word `artifacts` and has the line `No plugin instances are configured.` under it. A warning about a report ends with the word `reports` and has no such line under it. `post_build` prints the warnings about reports.

```text
WARNING: There appear to be no plugins configured for MANUAL_VERIFICATIONS artifacts
WARNING: No plugin instances are configured.
WARNING: There appear to be no plugins configured for TRACEABILITY_REPORT reports.
```

`post_build` can also print lines marked `ERROR` that name Loki, a server that collects logs. They ask for no action. `atc_config.yaml` names no Loki server, so ATC keeps the run's records in the clone and goes on. The command still exits 0.

```text
ERROR: The Grafana Loki endpoint was not configured in the configuration file. Export data will not be uploaded.
ERROR: An error occurred when sending content to Grafana Loki.
```

A run that exits 0 ends with a line from `atc-lab`, such as `Added the commit to 0 CSV reports.` It is normal. `atc-lab` writes the commit's id into each report the run wrote in the CSV format, and the line gives the count of those reports. The count is 0 where `atc_config.yaml` asks for no report with `output_format: CSV`.

`post_build` writes the reports as files in the `atc_output` folder of the clone. Each report has a folder of its own under `atc_output\<atc-project>\local\reports`, where `<atc-project>` is the `project` line of `atc_config.yaml` and `local` is the name you gave after `-i`. List them with these commands.

PowerShell:

```powershell
Get-ChildItem atc_output -Recurse -Filter *.report.* | Select-Object FullName
```

Bash:

```bash
find atc_output -name "*.report.*"
```

Each line is one report, such as `atc_output\<atc-project>\local\reports\IMPLEMENTATION_REPORT\Implementation_Report.report.md`. Which reports there are depends on the `reports` section of `atc_config.yaml`. The implementation report lists each requirement with the code that traces to it, and the verification report lists each requirement with the tests that verify it. A report that ends in `.md` is Markdown, a text file with formatting marks. Open it in Visual Studio Code and press Ctrl+Shift+V to see it formatted, with its tables. It starts with a table of the branch, the commit, and the ATC version the run used. A build of the pipeline writes the same reports, and the evidence store keeps them, as [ATC](../Overviews/ATC.md) says under Evidence Store.

To tell whether the build takes test results, look in `atc_config.yaml` under `adaption` for an entry named `test_results`. Its `directory_paths` line names the folder the build's test step writes the results to. A run on your computer has results only where you run the tests into that folder, so a gate on test results reads differently here than in the build.

Where the file has no `test_results` entry, the build takes no test results. `post_build` then prints `There appear to be no plugins configured for TEST_RESULTS artifacts` among its warnings. You then have no tests to run for ATC on your computer. The kit's test trace then shows each test of your requirement with no result, which reads `UNSPECIFIED` or blank, as [ATC](../Overviews/ATC.md) says under Run Result. The pipeline engineer adds the step that runs the tests, as [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) says.

| Line in the log | Cause | Fix |
| --- | --- | --- |
| `Source Trace`, a function, an arrow, and an identifier | A trace comment in that function names a requirement no file has | Correct the identifier in the start comment and the end comment |
| `Verification`, then a procedure's name | The procedure names a test case or a sub-case no file has | Correct the lines after `@testCaseId` and `@subCase` |

## Commit Without The Check

To record one commit without the checks, add `--no-verify`.

PowerShell:

```powershell
git commit --no-verify -m "Work in progress on CR1001"
```

Bash:

```bash
git commit --no-verify -m "Work in progress on CR1001"
```

Git records the commit and prints no check lines. The pull request build still reads each file. A fault you committed this way stops the build at `pre_build`, as [Build Checks](#build-checks) shows, and the build fails until a later commit corrects it. You find out after a push and a build in place of at the commit.

To take the check out of a clone, uninstall it. Your commits then run with no check until you install it again.

PowerShell:

```powershell
pre-commit uninstall
```

Bash:

```bash
pre-commit uninstall
```

It prints `pre-commit uninstalled`. `pre-commit install` puts the check back.

## Check

`pre-commit run --all-files` prints `Passed` on each line and exits 0, and your commit is in `git log`. In PowerShell, `$LASTEXITCODE` has the exit code after a command. In Bash, `echo $?` prints it.

The checks pass on some mistakes, which the last table under Failures lists. Read the two lists under Check on [Write The ATC Files For A Change](Write-The-ATC-Files-For-A-Change.md) to find those before you push.

## Untested

The build's own log has not been read on a build server. The `pre_build` and `post_build` commands are the ones the build runs, and they ran by hand with the gates `UNIQUE_ID_COUNT` and `ORPHAN_ARTIFACT_COUNT` in the configuration file. A refused commit in Visual Studio has not been run. To prove it, commit a requirement with its `Verification Method` line deleted from Visual Studio's Git Changes window and see where the `ERROR` lines show.

## Failures

### Stops Before ATC Starts

`atc-lab` prints these as plain lines and exits 2, except where the row says the command exits 1. Those messages are ATC's own, printed before it reads a file, and `atc-lab` exits with ATC's code.

| Message | Cause | Fix |
| --- | --- | --- |
| A file and a line number, then `the annotation testStep has no value`, then `1 annotations have no value. Fix them in the test procedure files and run again.` | A test procedure comment has a name and no text after it, such as `/// @testStep` alone on its line. The name in the message is the one in your comment | Write the text after the name, or delete the line |
| `The pipeline ID 'abc' is not a whole number` | The value after `-p` or `--pipeline_id` is not a number | Type `-p 1` for a run by hand |
| `No pipeline ID was given` | The value after `-p` is empty | Type `-p 1` |
| `git is not installed or not on the path` | `atc-lab` found no Git | Open a terminal that has Git |
| `The installed ATC is`, then a version, then `and lab/ATC_VERSION names`, then another | The installed ATC is another release than the one your additions were made for | Install again, as [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) shows |
| A file and a line number, then `the procedure CR1001-TP-1 annotates the test method FiltersAtTheBoundary; name the procedure FiltersAtTheBoundary`, then `1 procedures differ from their test methods. Name each procedure for its test method, renaming the two together, and run again.` | A procedure's `@procedureId` differs from the name of the test method under it, most often after a test was renamed. ATC would tie no result to it and pass the build | Give the procedure the method's name, and rename the two together |
| A file and a line number, then `the procedure EachLevel annotates a parameterized test; ATC's JUnit plugin names each case's result apart, such as EachLevel/0, so the procedure links no result`, then `1 procedures annotate parameterized tests, which ATC links no result to. Annotate a test that is not parameterized, or mark the procedure @automated false, and run again.` | The procedure is above a Google Test `TEST_P` or a pytest test under `parametrize`, whose cases each have a result of their own name | Annotate a test that is not parameterized, or mark the procedure `@automated false` |
| `Error: Invalid value for '--artifact_type' / '-t'` | The type's name after `-t` is mistyped | Use a name from the list in the message |
| ``Executable `atc-lab` not found`` | The path of the terminal or of Visual Studio lacks the environment's folder | Set the path, as [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) shows under After A Restart |
| `Failed to read configuration file`, then a path, then `does not exist` | The terminal is not at the top of the clone. This one exits 1 | Go to the folder with `atc_config.yaml` |
| `unrecognized plugin_id`, then an id that starts with `plugins.`, from `validate`, which ends with `Issues to address:` and a count. This one exits 1 | `atc_config.yaml` names a plugin of the repository's own, and `PYTHONPATH` is not the top of the clone | Set `PYTHONPATH`, as Build Checks shows, and run the command again |
| `Couldn't create a class object from plugins.`, then the plugin's name, then `No module named 'plugins'`, from `post_build`. This one exits 1 | `atc_config.yaml` names a plugin of the repository's own, and `PYTHONPATH` is not the top of the clone | Set `PYTHONPATH`, as Build Checks shows, and run the command again |
| `UnicodeEncodeError`, then `charmap`, then a line with `\u2705`, from `validate` in Windows PowerShell | The output of `validate` goes through a pipe or into a file, and Windows PowerShell cannot write the check mark of ATC's summary there. In a window with no pipe the command passes. This one exits 1 | Run `$env:PYTHONUTF8 = "1"` in the window, then the command again |

### Requirements

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-REQ-0009: Missing Name` | The requirement has no `Name` line, or the field's name has no backticks round it | Add the line, with the name in backticks |
| `ATCVR-REQ-0010: Missing Body` | No `Body` line | Add the text of the requirement after `Body` |
| `ATCVR-REQ-0006: Missing or Invalid Safety Relevant Value` | No `Safety Relevant` line, or a value other than `Yes` or `No` | Add or correct the line |
| `ATCVR-REQ-0007: Missing or Invalid Security Relevant Value` | No `Security Relevant` line, or a value other than `Yes` or `No` | Add or correct the line |
| `ATCVR-REQ-0011: Missing or Invalid Verification Method` | No `Verification Method` line, or a value other than `Test`, `Demonstration`, `Inspection`, or `Analysis` | Add or correct the line |
| `ATCVR-REQ-0012: Missing Verification Method Rationale` | The method is missing, or is other than `Test` and has no rationale | Correct the method, or add a `Verification Method Rationale` line |
| `ATCVR-REQ-0016: Missing or Invalid Software Level and/or Level of Rigor` | No `Software Level` line | Add the line |
| `ATCVR-REQ-0015: Missing or Invalid Development Assurance Level and/or Level of Rigor` | A system requirement with no `Development Assurance Level` line | Add the line, as [ATC Artifacts](../Reference/ATC-Artifacts.md) gives under Requirements |
| `ATCVR-REQ-0045: Lower Software Level than Parent(s)` | The level is lower than the level of the requirement above, or is missing | Give the parent's letter, or a letter nearer A |
| `ATCVR-REQ-0042: Missing Trace Parent, Derived Rationale, or specified as Trace Child` | The requirement names no requirement above it | Add the `Relations` and `Trace Parent` lines |
| `ATCVR-REQ-0023: Non Existent Trace Parents`, then an identifier | No requirement file has that identifier. Where the parent is written as a link, the identifier is the text ATC read after the `#` in the link's target, and it is empty where the target has no `#` | Correct the identifier. For a link, [ATC Artifacts](../Reference/ATC-Artifacts.md) says under Parent Links what ATC reads |
| `ATCVR-REQ-0043: Missing Derived Rationale` | A derived requirement has no `Derived Rationale` line | Add the line |
| `ATCVR-REQ-0040: Missing Safety Relevant Rationale` | `Safety Relevant` is `Yes` and the requirement gives no reason | Add a `Safety Relevant Rationale` line |
| `ATCVR-REQ-0032: Lack of Safety Relevant Parent` | `Safety Relevant` is `Yes` and the requirement above reads `No` | Correct the value. A safety relevant requirement has a parent that reads `Yes` too |
| `ATCVR-REQ-0003: Duplicate ID`, then an identifier | Another requirement has the same identifier. ATC names both files | Give yours an identifier of its own |
| A requirement and its file, then `has a duplicate 'Verification Method' field. Check that there are no missing Markdown headers.` | The requirement has the same field on a second line. The field in the message is the one in your file | Delete the second line. The message also tells you to look for a heading that is missing above a later requirement |
| `ATCVR-CF-0001 - A custom field`, then a name in parentheses, then `specified in the configuration does not exist` | `atc_config.yaml` lists that field under `allowed_custom_fields`, and the requirement has no line for it | Add the line, written the way the neighboring files write it |

### Test Cases

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-TC-0004: Missing Name` | No `Name` line in the summary | Add the line |
| `ATCVR-TC-0005: Missing Purpose` | No `Purpose` line | Add the line |
| `ATCVR-TC-0008: Missing Testing Method` | No `Testing Method` line | Add the line |
| `ATCVR-TC-0009: No requirement or design element relations` | No `Relations` lines | Add `Relations` with a `Requirement` line under it |
| `ATCVR-TC-0003: ID is used more than once` | Another test case has the same identifier | Give yours an identifier of its own |
| `ATCVR-TC-SC-0002: Duplicate Sub-Case ID`, then an identifier | Another sub-case has the same identifier | Give each sub-case its own |
| `KeyError`, then `SubCaseLabel.` and a label, at the end of `post_build`, and a line for each sub-case that `has the label` and `which this ATC accepts and cannot count` | ATC's release is installed, and a sub-case has one of the four labels its summary does not count. The line names the sub-case and its file | Ask the pipeline engineer for your build `6.13.0+local.2` or later, which counts them, as [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) gives under Move The Pipeline To A New Build. On the release, use another label, as [ATC Artifacts](../Reference/ATC-Artifacts.md) gives under Sub-Case Labels |
| `ATCVR-TC-SC-0004`, then a sub-case, then `Invalid Sub-Case types` | A label under `Sub Case Labels` is not on ATC's list. `NORMAL_RANGE_VALUES` is a common one | Use a label on the list, such as `NORMAL_RANGE_BOUNDARY_VALUES` or `NORMAL_RANGE_OTHER` |
| `ATCVR-TC-SCP-0003`, then `INPUT parameter` or `EXPECTED_OUTPUT parameter`, a name, and `with no truth value` | A value in a sub-case has no truth marker after it. The name is the input or the expected output the value belongs to. A number in an expected output column needs the marker as an input does | Write the value as `3 (T)`. A value that is itself `T` or `F` needs none. [ATC Artifacts](../Reference/ATC-Artifacts.md) says what the markers are, under Truth Markers |
| `ATCVR-TC-SCP-0005`, then `INPUT parameter value` or `EXPECTED_OUTPUT parameter value`, a name and a value, and `that isn't in the equivalence class` | A sub-case uses a value the inputs table or the expected outputs table lacks. ATC compares the text as written, so `true` does not match `T` | Add the value to the table, or write it in the sub-case as the table has it |
| `ATCVR-TC-SCW-0003: No Sub-Case condition found` | The sub-cases have no `Condition` line | Add the line above the rows of the table, or in the sub-case under its heading, with the rule the sub-cases test |
| `ATCVR-TC-SCW-0002: No Sub-Case preconditions found` | A sub-case written under a heading of its own has no `Preconditions` line | Add the line |
| `ATCVR-TAG-VAL: Has invalid tags`, then `Valid tags are` and a list | The repository lists the tags a test case can have, and this one has another tag or no `Tags` line. With no `Tags` line the message has no tag before `Valid tags are` | Add a `Tags` line with a tag from the list |

### Test Procedures

The rows name the lines of a test source file. A test procedure file has the same lines without the `@`, and ATC prints the same messages for it. [ATC Artifacts](../Reference/ATC-Artifacts.md) says under Test Procedure Files what each line is.

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-TP-0004: Missing or Invalid Test Type` | No `@globalTestType` line at the top of the file, or a value ATC does not know | Add the line, with `RBUT` or `DBUT` |
| `ATCVR-TP-0005: Missing Formal Test Environment Rationale` | No `@globalFormalTestEnvRationale` line | Add the line |
| `ATCVR-TP-0006: Missing Formal Test Environments` | No `@globalFormalTestEnvs` line | Add the line |
| `ATCVR-TP-0007: Missing Supported Test Environments` | No `@globalSupportedTestEnvs` line | Add the line |
| `ATCVR-TP-0008: Missing Assumptions` | No `@globalAssumptions` line | Add the line |
| `ATCVR-TP-0009: Missing Constraints` | No `@globalConstraints` line | Add the line, with `None` where the procedures have no constraint |
| `ATCVR-TP-0011: Missing Supported Software Configurations` | No `@globalSupportedSoftwareConfigs` line | Add the line |
| `ATCVR-TP-0012: Missing Supported Assets` | No `@globalSupportedAssets` line | Add the line |
| `ATCVR-TP-0015: Missing Non-Automated Rationale` | The file has no `@globalIsAutomated` line, or the line reads `False` and the file gives no reason | Write `@globalIsAutomated True` for an automated test. For a procedure run by hand, add a `@globalNonAutomatedRationale` line with the reason |
| `Schema Validation failed in`, a `.tpw.json` file, then `'True' is not of type 'boolean'` | `globalIsAutomated` in a test procedure file has quotation marks round its value | Write `true` or `false` with no quotation marks |
| `ATCVR-TP-0010: Missing Test Steps` | The procedure has no `@testStep` line | Add one line for each step |
| `ATCVR-TP-0013: Missing Test Case and Sub Case information` | The procedure has `@testCase` in place of `@testCaseId`, or names no test case | Write `@testCaseId`, and a `@subCase` line for each sub-case |
| `ATCVR-TP-0018: Non-Requirements Based Test Procedure should not trace to a Test Case or Sub Case` | The file's test type is other than `RBUT` and the procedure names a test case | Set the type to `RBUT`, or take the test case lines out |
| `ATCVR-TP-0003: Duplicate ID`, then a name | Another procedure has the same `@procedureId` | Give each procedure an identifier of its own, such as the name of its test method |
| `ATCVR-TAG-VAL: Has invalid tags`, then `Valid tags are` and a list | The repository lists the tags a test procedure can have, and the procedure has a tag outside the list | Use a tag from the list, or take the tag out |
| `Schema Validation failed in`, a `.tpw.json` file, then `'globalScriptFileSourcePath' is a required property`, with `ATCVR-TP-0016: Missing Procedure Path` and `ATCVR-TP-0017: Missing Procedure File` above it | A test procedure file has no `globalScriptFileSourcePath` line | Add the line, with the path of the test's source file |
| `Schema Validation failed in`, a `.tpw.json` file, then `'subCaseId' is a required property`, with `ATCVR-TP-0014: Incomplete test case traces` above it | An entry under `testCases` names a test case and no sub-case | Add the `subCaseId` line to the entry |

### Trace Comments

| Message | Cause | Fix |
| --- | --- | --- |
| `Requirement`, an identifier, then `from line`, a number, and `not closed` | A start comment has no end comment with the same identifier. The message names no file | Find the file with the search in the steps. Add the end comment, or correct its identifier |
| `Requirement`, an identifier, then `not found for closing statement on line`, and a number | An end comment has no start comment with the same identifier above it | Add the start comment, or correct the identifier |
| `ATCVR-SRT-0003: Missing Function or Missing Function Justification` | The comments are above the first function of the file, so ATC has no function to record | Put the comments inside the function |
| `ATCVR-TAG-VAL: Has invalid tags`, then `Valid tags are` and a list | The `@Tag` line has a tag outside the repository's list | Use a tag from the list |

### Other Files

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-DES-0014: Missing Data Rights` | A design element has no `Data Rights` line | Add the line, with the words your document's marking uses |
| `ATCVR-DES-0013: Missing Export Control Value` | A design element has no `Export Control` line | Add the line |
| `File ended while still capturing design element body` | A design element has no end comment | Add the end comment, with the same identifier as the start |
| `ATCVR-MV-0006: Missing Parent Requirement IDs and Parent Design Element IDs` | A manual verification names no requirement and no design element | Add `Relations` with a `Requirement` line |
| `ATCVR-MV-0007: Invalid Verification Method` | The method is other than `Demonstration`, `Inspection`, or `Analysis` | Correct the line |
| `ATCVR-MV-0008: Missing or Invalid Verification Date` | No date, or a date in another form | Write the date as month, day, and year with slashes |
| `ATCVR-ICD-0006: Missing Version` | An interface control document has no `Version` line | Add the line |
| `ATCVR-CCBA-0004: Missing description` | A coverage by analysis block has no `@Description` line | Add the line |
| `ATCVR-CCBA-0003: Missing or Invalid Analysis Type Value` | No `@AnalysisType` line, or a value ATC does not know | Write `ANALYSIS_STD`, or the value your team uses |
| `The number of start and end lines are different` | A coverage by analysis block has no end comment | Add `@CoverageByAnalysisEnd` |

### Mistakes The Checks Accept

The commit check and `pre_build` both pass on these. The lists under Check on [Write The ATC Files For A Change](Write-The-ATC-Files-For-A-Change.md) show the first three. A build whose `atc_config.yaml` has the gate `ORPHAN_ARTIFACT_COUNT` stops on the first and the third.

| Mistake | Result | Fix |
| --- | --- | --- |
| A trace comment names a requirement no file has | The requirement you meant reads `UNPOPULATED`, and a row with the mistyped identifier reads `ORPHAN` | Correct the identifier in both comments |
| A test case names a requirement no file has | The requirement reads `UNVERIFIED` | Correct the line after `Requirement` |
| A test procedure names a test case or a sub-case no file has | The requirement reads `UNVERIFIED` with no procedure, and the procedure reads `ORPHAN` | Correct the lines after `@testCaseId` and `@subCase` |
| A procedure in a `.tpw.json` file has an identifier other than the test's name in the build's results file | The build ties the test's result to no procedure, so the requirement shows no result | Give the procedure the test method's name, and change the two together when you rename a test. [ATC Artifacts](../Reference/ATC-Artifacts.md) says under Result Tie how you tell |
| A test file is in a folder ATC does not read | The check passes and counts no procedure from the file | Move the file to the folder `atc_config.yaml` names for test procedures |
| A source file is outside the folders `atc_config.yaml` names for source code, also where a file of the same name is inside them | The check passes and reads no trace comment from the file | Work in the copy that is in a folder the `directory_paths` line under `source_code` names |
