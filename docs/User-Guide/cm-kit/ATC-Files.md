# ATC Files

This chapter is the developer's work with ATC on one change. A developer writes the files ATC reads for the change, from the requirement to the commit, and corrects a commit or a run that ATC refuses. [ATC Artifacts](../../Reference/ATC-Artifacts.md) has the full form of each file, and [Trace Comments](../../Reference/Trace-Comments.md) the full rules for the comment.

## ATC Files For A Change

Write the files ATC reads for one change, from the requirement to the commit. A developer does this for each change that alters code, on the branch the change is worked on. You write a low level requirement, a comment in the code that names it, a test case, and a test procedure, and you check each one as you go. [ATC Artifacts](../../Reference/ATC-Artifacts.md) has the full form of each file, and [Trace Comments](../../Reference/Trace-Comments.md) the full rules for the comment. Branch And Pull Request on [Development](Development.md) covers the branch and the pull request.

This section needs the following.

- ATC and the commit check on your computer, and a terminal at the top of your clone, where `atc_config.yaml` is. Developer Computers on [ATC](../../Configuration/ATC.md) gets you there. In a terminal you opened after the setup, set the path again, unless you ran the command under Account Path on [ATC](../../Configuration/ATC.md), which keeps the path for your account. See After A Restart on [ATC](../../Configuration/ATC.md).
- Your branch checked out. Developer Work on [Development](Development.md) gives the commands under Branch Checkout.
- The change request's number, such as `CR1001`. It is the customer's number for the request, and the product owner or the requirements developer can give it to you. Where ATC's conversion wrote the change's requirement file, the file is named by the number, so the number finds you that file. The kit ties your files to the change by the pull request's link to your work item, so the kit finds the change through that link. Write it at the start of your commit message, for a reader, as the commit step does. Write it in a file's name or in an identifier where your repository's names have it there, and in a folder that is yet to have ATC files. See Repository Conventions.
- The identifier of the requirement your work comes under. That requirement is in a file whose name ends in `.req.md`, in a folder `atc_config.yaml` names for requirements. ATC writes the file from the change request's export, and the requirements developer runs that conversion. The examples use the high level requirement `CR1001-HLR-1`. When those folders lack a requirement for your change, the file is still on the requirements developer's branch, and Requirement File On Another Branch says what to do. ATC refuses a low level requirement whose parent is missing from the requirement files.
- The folder for each type of file. Open `atc_config.yaml` and look under `adaption`, then under `requirements`, `source_code`, `test_cases`, and `test_procedures`, for the lines named `directory_paths`. The examples use the folders `atc_config.yaml` names in the sample repository. ATC reads the folders those lines name, with the folders inside them, alone. Code in another folder stays out of the trace, also where a file of the same name is in a folder ATC reads. Work in the copy that is in the folder `directory_paths` names. A repository can have a second copy of a source file outside those folders, such as one at the top of the repository. ATC passes over that copy. Whether the two copies are kept the same is your team's rule, so ask your team lead. Where you changed one copy and left the other as it was, say so in the pull request's description, so the reviewer knows.
- The form your repository's test procedures have. Under `adaption`, `test_procedures` in `atc_config.yaml`, look at the `plugin_id` of each entry. A plugin is ATC's word for the part of ATC that reads one format of file, and the `plugin_id` line names it. With `test_procedures_source_comments`, the procedures are comments in the test source, and the entry's `directory_paths` line is the folder of the test source. The steps on this page show that form. With `test_procedures_json`, a procedure is a file of its own whose name ends in `.tpw.json`, and Test And Test Procedure says what differs.

### Low Level Requirement

Write the low level requirement, in the folder for low level requirements. First choose its file.

- A file in that folder whose requirements name the same requirement after `Trace Parent` as yours does, for the component you are changing. Add your requirement at its end.
- A file of your own beside the others, named as they are named, such as for the component and the feature your change adds. Make it in a folder that lacks a file of the first kind. A file for the same component whose requirements name another parent is not the file to add to.

ATC reads the requirement the same way from both and ties it to the rest by its identifier. So the choice changes one thing, which is where a reviewer finds the requirement.

This page makes a file and names it for the change request, as in `low_level_requirements/CR1001.req.md`. It starts the identifier with the change request's number. Name the requirement above yours after `Trace Parent`.

```markdown
# CR1001 Low Level Requirements

## Low Level Requirements

### Low Level Requirement (CR1001-LLR-1)

- `Name` Threat level comparison
- `Software Level` D
- `Safety Relevant` No
- `Security Relevant` No
- `Verification Method` Test
- `Relations`
  - `Trace Parent` CR1001-HLR-1
- `Body` The route filter shall drop a route whose threat level exceeds the selected level.
```

To add the requirement to a file that is there, leave out the first two headings. Write the lines from `### Low Level Requirement` down under the file's last requirement, with a blank line above them.

Give `Software Level` the letter the requirement above has, or a letter nearer A. ATC refuses a level lower than the parent's.

Where the neighboring requirements write the parent as a link, write yours the same way. ATC reads the parent's identifier from the end of the link's target. See Parent Links on [ATC Artifacts](../../Reference/ATC-Artifacts.md).

### Requirements Check

Check the requirements.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t requirements
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t requirements
```

ATC shows a line for each folder and file it reads. The command exits 0, and near the end of its output is the line `All requirements were validated successfully!`. ATC shows that line once for each entry under `adaption`, `requirements` in `atc_config.yaml`. A repository with an entry for its high level requirements and an entry for its low level requirements shows it twice. Where the command shows a line with `ERROR`, it exits 1. Correct what the line names and run the command again.

Near the top of its output, ATC shows a line with `Branch:` and a name, as in `Branch: main`. ATC takes that name from `atc_config.yaml`, in place of Git. It shows the `branch` line under `command_data`, and `main` where the file leaves that line out. So this check and the checks after it on this page can show `Branch: main` while you are on another branch. Each check reads the files in your folder whichever name it shows. Refused Commit Or Failed Run says more under Build Checks.

Once the check passes, write the identifier in the change's requirement field, with the change's requirement before it. See Requirement Field.

### Requirement Field

Your work item can have a field that names the requirements the work is done against. The kit's trace reports read a change's requirements from that field. Requirement Field on [Trace Reports](Trace-Reports.md) says how the configuration management lead finds the field.

Fill the field once you have written the low level requirement. Open the change on the server. Write the change's requirement and each low level requirement you wrote in the field, as ATC spells them. Put a comma or a semicolon between two, such as `CR1001-HLR-1; CR1001-LLR-1`, and save. The traceability matrix lists a change whose field is blank under `Changes That Name No Requirement`.

### Code And Trace Comment

Write the code, and put a trace comment round it. The start comment and the end comment name the low level requirement. Put them inside the function, under its first line, or round the whole function where your repository's other trace comments are there.

```csharp
namespace Planner
{
    public class RouteFilter
    {
        public bool Keep(int routeLevel, int selectedLevel)
        {
            /// @RequirementSourceStart CR1001-LLR-1
            return routeLevel <= selectedLevel;
            /// @RequirementSourceEnd CR1001-LLR-1
        }
    }
}
```

### Trace Comments Check

Check the trace comments.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t source_code
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t source_code
```

The command exits 0, and its output has the line `All source code traces were validated successfully!!`.

### Test Case

Write the test case, in a file in the folder for test cases, such as `test_cases/CR1001.tc.md`. Name the low level requirement after `Requirement`. Where your repository lists tags for test cases, add a line such as `` - `Tags` planning `` under `Name`, with a tag from the list. The paragraphs under the example say how to choose what goes in its tables.

```markdown
# CR1001 Test Cases

## Test Case (CR1001-TC-1)

### Summary

- `Relations`
  - `Requirement` CR1001-LLR-1
- `Name` Route filter threshold
- `Purpose` Verify the filter drops a route above the selected threat level.
- `Assumptions` The planner is loaded with one route.
- `Constraints` None
- `Testing Method` Requirements based unit test
- `Pass/Fail Criteria` Expected outputs match.

### Equivalence Class Partitions

#### Inputs

| Name          | Equivalence Class | Description        |
| ------------- | ----------------- | ------------------ |
| routeLevel    | 3                 | Route threat level |
|               | 2                 |                    |
| selectedLevel | 2                 | Selected level     |

#### Expected Outputs

| Name | Equivalence Class | Description |
| ---- | ----------------- | ----------- |
| keep | F                 |             |
|      | T                 |             |

### Sub-Cases Table

- `Condition` keep = routeLevel <= selectedLevel
- `Inputs`
  - routeLevel
  - selectedLevel
- `Expected Outputs`
  - keep
- `Preconditions` One route loaded.
- `Objectives` Verify the comparison at and above the boundary.
- `Pass/Fail Criteria` The table's expected output matches.

| routeLevel | selectedLevel | keep | Sub Case Labels              | Notes           | Sub-Case ID     |
| ---------- | ------------- | ---- | ---------------------------- | --------------- | --------------- |
| 3 (T)      | 2 (T)         | F    | NORMAL_RANGE_BOUNDARY_VALUES | Above the level | CR1001-TC-1-SC1 |
| 2 (T)      | 2 (T)         | T    | NORMAL_RANGE_BOUNDARY_VALUES | At the level    | CR1001-TC-1-SC2 |
```

The inputs table lists the values your sub-cases use for each input, under `Equivalence Class`. ATC's documents use that term for a part of an input's possible values that the code handles one way. One value from such a part stands for the rest of it, so a test case needs one sub-case for each part and not one for each value. The example's requirement drops a route above the selected level. So the example has one route level above the selected level and one at it, which is the boundary between the two parts. The expected outputs table lists the values of each output the same way.

An input that is text, such as a key or a status, is written the same way. Write one line in the table for each value a sub-case uses. [ATC Artifacts](../../Reference/ATC-Artifacts.md) has a whole test case for such an input, under Equivalence Classes.

Give each sub-case a row, with a value for each input and each expected output, a label, and an identifier of its own. Write a value as the inputs table or the expected outputs table has it, since ATC compares the two as text. The label under `Sub Case Labels` says what kind of test the sub-case is, in ATC's own words. A label that starts `NORMAL_RANGE` is for a sub-case that tests normal inputs and conditions, and one that starts `ROBUSTNESS` is for one that tests abnormal inputs and conditions. ATC Artifacts lists the labels with ATC's meaning for each, under Sub-Case Labels.

The `Condition` line above the rows is required. ATC's documents call it the boolean equation that says how the inputs are evaluated to give the outputs. ATC refuses a table that lacks the `Condition` line and accepts any words after it, so write the rule your sub-cases test.

In a sub-case's row, a value has a letter in parentheses after it, as in `3 (T)`. ATC calls the letter a truth value, and this manual calls the letter with its parentheses a truth marker.

| Marker | Meaning |
| --- | --- |
| `(T)` | True. ATC's own documents give `10.0 (T)` as a value that makes its equivalence class `> 9.9` true |
| `(F)` | False |
| `(X)` | A third marker ATC accepts, which its source calls an indeterminate state |

ATC checks that a marker is there, and accepts either one. A value that is itself `T` or `F` stands as its own marker. A number or other text needs one, in an input column and in an expected output column, so an expected output of 2 is written `2 (T)`.

### Test Cases Check

Check the test cases.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t test_cases
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t test_cases
```

The command exits 0, and its output has the line `All Test Cases were validated successfully!`.

### Test And Test Procedure

Write the test, and put the test procedure above the test method as comments. Give `@procedureId` the test method's own name. ATC ties the test's result to the procedure by that name, and `atc-lab` stops the commit check and the build on a procedure named otherwise. See Repository Conventions. Name the test case after `@testCaseId` and each sub-case the test covers after `@subCase`. The lines at the top of the file that start with `@global` give the values each procedure in the file has, so a test file that has them already needs the lines above the method only.

```csharp
/// @globalTestType RBUT
/// @globalFormalTestEnvRationale Unit tests run on the build agent only.
/// @globalFormalTestEnvs DTE
/// @globalSupportedTestEnvs DTE
/// @globalAssumptions The route list is loaded from a fixture.
/// @globalConstraints None
/// @globalIsAutomated True
/// @globalSupportedSoftwareConfigs DTE
/// @globalSupportedAssets LINUX
namespace Planner.Tests
{
    public class RouteFilterTests
    {
        /// @procedureId FiltersAtTheBoundary
        /// @testCaseId CR1001-TC-1
        /// @subCase CR1001-TC-1-SC1
        /// @subCase CR1001-TC-1-SC2
        /// @testStep Keep a route at the selected level and drop one above it.
        public void FiltersAtTheBoundary() { }
    }
}
```

The example's test method has the comments alone, to show them. Yours has the test in it.

Where your repository has its procedures in `.tpw.json` files, write the test in the test source with these comments left out, and write the procedure as a file in the folder `atc_config.yaml` names for test procedures. [ATC Artifacts](../../Reference/ATC-Artifacts.md) has an example of the file and its rules under Test Procedure Files. Give `procedureId` the test method's name there too, also where the folder's other procedure files have identifiers of another form, since ATC ties a result to a procedure by that name alone.

Your own build runs the tests, in a step the pipeline engineer adds to the pull request build. See [ATC](../../Configuration/ATC.md). Ask your team lead how the team runs its tests on a workstation, since each team runs them its own way.

A repository can have procedure files and lack a test project, so the test is yet to have a place to go. Write the procedure all the same, with the steps the test is to do. ATC writes the path after `globalScriptFileSourcePath` into its record of the procedure and leaves the file unopened, so the check passes on a path to a file that is still to be written. Ask your team lead where the team's unit tests are to be kept.

Then write the test as far as your computer lets you, and say in the pull request's description what you did and why, so the reviewer knows what to look for on the Files page.

| Your computer has | What you do | Unit test evidence item |
| --- | --- | --- |
| The language's compiler | Write the test as a program of its own at the path the procedure's `globalScriptFileSourcePath` line names. Build it against the code it tests and run it. Commit the test's source and not the program you built, and say in the description how you built and ran it | Write the run. See Branch And Pull Request on [Development](Development.md). |
| A computer that lacks a compiler, or a tool that runs the tests | Write the test where you can, or the procedure alone | Leave it unchecked, with the reason in it. See Branch And Pull Request on [Development](Development.md). |

Until a build runs the test, the configuration management lead's test trace shows the procedure's result as `UNSPECIFIED` or blank, and shows the requirement as `failing`. ATC Runs on [Change Control](Change-Control.md) says why under Run Result. The build runs the test once the pipeline engineer adds a test step to the build. See ATC Pipeline on [ATC](../../Configuration/ATC.md).

### Test Procedures Check

Check the test procedures.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t test_procedures
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t test_procedures
```

The command exits 0, and its output has the line `All Test Procedures were validated successfully!!`. Above it is a line such as `Extracted 1 test procedures from 1 source files`, which counts the test files with a procedure in them. For procedures in files of their own the line reads `Extracted 1 test procedures from 1 .tpw.json files`. A count that leaves your file out means ATC does not read the folder the file is in.

### Commit

Stage the files and commit. The folder names here are the ones this page uses, so type your repository's own folders in their place. Where you made `.pre-commit-config.yaml` or changed `.gitignore` during the setup, name those files in the first command too, as in `git add .gitignore .pre-commit-config.yaml low_level_requirements source_code test_cases tests`.

PowerShell:

```powershell
git add low_level_requirements source_code test_cases tests
git commit -m "CR1001: drop a route above the selected threat level"
```

Git Bash:

```bash
git add low_level_requirements source_code test_cases tests
git commit -m "CR1001: drop a route above the selected threat level"
```

Git runs the checks, then records the commit.

```text
validate requirements....................................................Passed
validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
[<branch> 7a43e11] CR1001: drop a route above the selected threat level
 4 files changed, 95 insertions(+)
 create mode 100644 low_level_requirements/CR1001.req.md
 create mode 100644 source_code/RouteFilter.cs
 create mode 100644 test_cases/CR1001.tc.md
 create mode 100644 tests/RouteFilterTests.cs
```

The brackets have your branch's name and the first characters of the commit's id. Git shows a `create mode` line for each file the commit adds, so a commit with `.pre-commit-config.yaml` in it has a line for that file too, and a higher count of files.

Where a check shows `Failed`, Git stops before the commit. Refused Commit Or Failed Run shows how to find the message, and the tables under Troubleshooting list each message with its fix.

### Trace Lists

Each check before this one in this section reads one type of file at a time. They accept a name that is missing from the other types of file, such as a trace comment with a mistyped requirement. To see that your files are tied to each other, build the trace on your computer and read ATC's lists. The first command reads each type of file and writes the trace under the build name `local`.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -i local --pipeline_id 1 metrics -t trace_metrics
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -i local --pipeline_id 1 metrics -t trace_metrics
```

The command shows a line for each folder and file it reads, and ends with exit code 0. Among its lines are some marked `WARNING` that start `There appear to be no plugins configured for`, each with the name of a type of artifact, and each with the line `No plugin instances are configured.` under it. They are normal. Each one names a type of file that `atc_config.yaml` leaves out, and ATC goes on past it.

Then show the requirements with the code that implements them.

PowerShell:

```powershell
(Get-Content atc_output\*\local\exports\atc\TRACE_METRICS\*-implementation.imp.tm.export.json | ConvertFrom-Json) | Select-Object requirement_id, status, source_function, source_start_line | Format-Table
```

Git Bash:

```bash
python3 -c "import json, glob
for f in glob.glob('atc_output/*/local/exports/atc/TRACE_METRICS/*-implementation.imp.tm.export.json'):
    for r in json.load(open(f)):
        print(r['requirement_id'], r['status'], r['source_function'], r['source_start_line'])"
```

Your low level requirement reads `POPULATED`, with the function your trace comment is in. PowerShell shows a table, and Bash shows the same values with spaces between them.

```text
requirement_id status      source_function source_start_line
-------------- ------      --------------- -----------------
CR1001-HLR-1   UNPOPULATED                                 0
CR1001-LLR-1   POPULATED   Keep                            8
```

The list has a row for each requirement in the repository, so it has rows for other people's requirements too. Find the rows with your identifiers, and leave the others as they are, whatever they read.

| Row | Meaning |
| --- | --- |
| A high level requirement reads `UNPOPULATED` | It reads this way by design, since trace comments name the low level requirements under it |
| A row with a blank identifier reads `UNPOPULATED`, with a blank function and line 0 | The row is a design element, which is traced through the requirements it names. A repository with design elements has such a row, often the last one, and the row is information alone |
| A row reads `ORPHAN` | A trace comment names an identifier missing from the requirement files. Where the comment is yours, correct its identifier |
| Your low level requirement reads `UNPOPULATED` | Each trace comment names another identifier. Correct the identifier in your start comment and your end comment |
| A `POPULATED` row's function is the name of a call or a constructor inside the block | `function_regex` matched that line. See Function Name on [Trace Comments](../../Reference/Trace-Comments.md). Where the trace is yours, move the call out of the block or close the block above it. Where it is another change's, leave the row and tell the team lead |

Then show the requirements with their tests.

PowerShell:

```powershell
(Get-Content atc_output\*\local\exports\atc\TRACE_METRICS\*-verification.ver.tm.export.json | ConvertFrom-Json) | Select-Object requirement_id, test_case_id, sub_case_id, test_procedure_id, @{n="status";e={$_.flags.status}} | Format-Table
```

Git Bash:

```bash
python3 -c "import json, glob
for f in glob.glob('atc_output/*/local/exports/atc/TRACE_METRICS/*-verification.ver.tm.export.json'):
    for r in json.load(open(f)):
        print(r['requirement_id'], r['test_case_id'], r['sub_case_id'], r['test_procedure_id'], r['flags']['status'])"
```

Your low level requirement has a row for each sub-case, with the test case and the test procedure, and reads `POPULATED`. This list too has rows for the requirements of other people's work. A requirement of theirs that reads `UNVERIFIED` is theirs to settle.

```text
requirement_id test_case_id sub_case_id     test_procedure_id    status
-------------- ------------ -----------     -----------------    ------
CR1001-HLR-1                                                     UNVERIFIED
CR1001-LLR-1   CR1001-TC-1  CR1001-TC-1-SC1 FiltersAtTheBoundary POPULATED
CR1001-LLR-1   CR1001-TC-1  CR1001-TC-1-SC2 FiltersAtTheBoundary POPULATED
```

| Row | Meaning |
| --- | --- |
| A requirement reads `UNVERIFIED`, with its test case, sub-case, and procedure blank | Each test case names another requirement. A high level requirement reads this way where the test cases name the low level requirements under it, as `CR1001-HLR-1` does above. Where the row is your low level requirement, write its test case, or correct the line after `Requirement` in the test case you wrote |
| A row with its requirement and test case blank reads `UNVERIFIED` | The row is a design element that each test case passes over. A repository with design elements has such a row for each one, and the row is yours to act on only where your change wrote the design element |
| The requirement reads `UNVERIFIED`, with its test case blank, and other rows read `ORPHAN` with your test case | The test case names an identifier missing from the requirement files. Correct the line after `Requirement` |
| The requirement has its test case and sub-case, a blank `test_procedure_id`, and reads `UNVERIFIED` | The procedure names another test case or another sub-case. Correct the lines after `@testCaseId` and `@subCase` |
| A row with its requirement blank, a procedure's name, and `ORPHAN` | That procedure names a test case or a sub-case missing from the test cases |
| A row with its requirement, test case, and procedure blank reads `ORPHAN` | A results file in the folder `atc_config.yaml` names for test results names a test that each procedure leaves out. Where the test is yours, give its procedure the test method's name. Where the test is another person's, leave the row |

The test procedures check and the commit check stop on a procedure whose identifier differs from its test method. The command that writes this list does not. For a procedure in a `.tpw.json` file, which `atc-lab` leaves to you, the row reads `POPULATED` with the identifier you wrote, and in the build the test's result reaches the procedure only where the results file names the test by that identifier. [ATC Artifacts](../../Reference/ATC-Artifacts.md) says under Result Tie how you tell.

The `atc_output` folder is ATC's working folder. Keep it out of Git, with the line `atc_output/` in `.gitignore`.

### Checks Before The Push

Before you push, run on your computer the checks the pull request build runs. A fault then shows on your computer, before the push, and not in a build after it.

First read the two lists under Trace Lists, which show whether your files are tied to each other. Then run `pre_build` and `post_build`. Refused Commit Or Failed Run gives the commands under Build Checks, and says when to set `PYTHONPATH` first.

- `pre_build` reads each type of file in the repository in one run and checks it, as each check before it in this section does for one type.
- `post_build` works out the trace measures from those files and checks the quality gates, which are the thresholds in `atc_config.yaml` that fail a build.

### Push

Push the branch and open the pull request. See Branch And Pull Request on [Development](Development.md). The pull request build reads the same files. Where the build has a step that runs the tests, ATC ties each test's result to its procedure.

### Division Of Work

ATC records the ties you write down in trace comments, and those comments alone tie code to a requirement.

| Work | Done by |
| --- | --- |
| Write the low level requirement, and name the requirement above it | You |
| Put the trace comment round the code | You |
| Write the test case, and name the requirement it verifies | You |
| Write the test, and the comments above it that name the test case | You |
| Check that each file is written correctly | ATC, at each commit on your computer and again in the pull request build |
| Tie the requirement to its code, its test case, and its test procedure | ATC, from the names in your files |
| Run the test and write its result | The build |
| Tie the result to the test procedure | ATC, in the build, by the test's name in the results file |
| Write the design element, where the repository keeps them | You |
| Stop a pull request with a mistake in a file or a failed quality gate | The build |

A repository keeps design elements where `atc_config.yaml` has an entry named `design_elements` under `adaption`. A change that alters a component's design then adds a design element to that component's design document, in the folder the entry names, with the change's requirement after `Trace Parent` and in the form of the document's other elements. [ATC Artifacts](../../Reference/ATC-Artifacts.md) shows the block under Design Elements. The reviewer looks for the element, since the definition of done for a pull request into the feature branch names design elements among the ATC artifacts.

### Repository Conventions

The examples on this page name a file for the change request and start each identifier with the change request's number. That naming is this page's own suggestion. A repository that has ATC files already has its own naming, and its naming wins. Before you write a file, open a file of the same type in the same folder, and write yours the way that one is written. In a folder that is yet to have ATC files, write this page's form, which is a file named for the change request and identifiers that start with its number.

| On this page | In your repository |
| --- | --- |
| A file named for the change request, such as `CR1001.req.md` | ATC reads a file by the end of its name, which is `.req.md`, `.tc.md`, or `.tpw.json`. The start of the name is yours, so name the file the way the folder's other files are named. A repository can name them for the component the file describes |
| An identifier that starts with the change request's number, such as `CR1001-LLR-1` | ATC accepts an identifier in another form, such as `rf-llr-2`, and asks that each artifact of the type has one of its own. Follow the identifiers the folder's other files have. A test procedure is the exception, since its identifier is its test method's name, as the row for the procedure says. The converted requirement file names the change's requirement by the change request's number alone, such as `CR1001`, so write that after `Trace Parent` as its file spells it, whatever form your own identifiers take |
| The lines of each example | ATC refuses a file that lacks a line [ATC Artifacts](../../Reference/ATC-Artifacts.md) marks as required. Your repository's files can have more lines, such as `Data Rights` and `Export Control` on a requirement. ATC accepts a requirement with such a line or with the line left out, so write the lines the neighboring files have |
| The lines `atc_config.yaml` asks for | A field in an `allowed_custom_fields` list of `atc_config.yaml` is required in your repository. ATC refuses an artifact that lacks it, with `ATCVR-CF-0001` and the field's name |
| Trace comments inside the function, under its first line | ATC also reads the comments round the whole function, with the start comment above the function's first line and the end comment under its last. Both places record the function's name. Put yours where the file's other trace comments are. [Trace Comments](../../Reference/Trace-Comments.md) shows both |
| `Testing Method` with the words `Requirements based unit test` | ATC asks for the line and accepts any text after it. Use the words the other test cases use. A short word there, such as `SDIT`, is your repository's own. ATC accepts any word there and reads it as text, so ask your team lead what the word stands for |
| A test procedure named for its test method, such as `FiltersAtTheBoundary` | ATC ties the test's result to the procedure by the method's name, and `atc-lab` stops the commit check and the build on a procedure named otherwise. [ATC Artifacts](../../Reference/ATC-Artifacts.md) says under Result Tie which procedures it passes over |
| Sub-cases as rows of a table | ATC also reads a sub-case written under a heading of its own, such as `### Sub-Case (CR1001-TC-1-SC1)`. [ATC Artifacts](../../Reference/ATC-Artifacts.md) shows that form. Use the form the other test cases use |
| Tags | Tag Lists below says how to tell whether your repository asks for tags |

### Tag Lists

A tag is a label on a test case, a trace comment, or a test procedure. A repository can list the tags it accepts. Open `atc_config.yaml` and look under `adaption`, then under `test_cases`, `source_code`, and `test_procedures`, for an entry named `tag_configuration` with a list named `allowable_tags`.

| List under | What ATC then asks for |
| --- | --- |
| `test_cases` | A `Tags` line with a tag from the list, in the summary of each test case. ATC refuses a test case that lacks the `Tags` line, so write the line before the first check |
| `source_code` | A trace comment passes with its tag left out. ATC refuses a tag that is outside the list. Where the other trace comments have a `@Tag` line, write the same line. See [Trace Comments](../../Reference/Trace-Comments.md). |
| `test_procedures` | A test procedure passes with its tag left out. ATC refuses a tag that is outside the list. Where the other procedures have a tag, write the same one |

ATC accepts any tag on a type the tag lists leave out, and a tag is optional there.

### Requirement File On Another Branch

The requirements developer writes the requirement file on a branch of their own, with a pull request into the integration branch. That pull request completes once the product owner approved the change. Ask the requirements developer for the file's path and its branch, and take one of these routes.

| Route | When | What you do |
| --- | --- | --- |
| Wait for their pull request | Your work can wait for the approval | After it completes, merge the integration branch into yours. See Integration Branch Changes under Developer Work on [Development](Development.md). The file is then in your branch |
| Merge their branch | Your work cannot wait, or a pull request ahead of theirs keeps it open | Merge the requirements developer's branch into yours. Their commits are then in your pull request too, so say in its description which commits are theirs, and ask the team lead to complete their pull request before yours. Your last merge of the integration branch then brings in their squash, and your pull request's Files page shows your change alone |

## Refused Commit Or Failed Run

Find what ATC objected to, correct it, and commit again. A developer does this when Git refuses a commit because a check failed, or when the pull request build stops at an ATC step. The page lists each message with its cause and its fix. It shows how to run the checks on their own, before a commit, how to run the build's checks on your computer before a push, and how to commit past the checks. ATC Files For A Change shows the files as they should be, and [ATC Artifacts](../../Reference/ATC-Artifacts.md) has the rules for each.

This section needs the following.

- ATC and the commit check on your computer, and a terminal at the top of your clone. Developer Computers on [ATC](../../Configuration/ATC.md) gets you there. In a terminal you opened after the setup, set the path again, unless you ran the command under Account Path on [ATC](../../Configuration/ATC.md), which keeps the path for your account. See After A Restart on [ATC](../../Configuration/ATC.md).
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

Find the message in the tables under Troubleshooting, and correct the file it names. Where the message names a requirement and a line alone, search the repository for the trace comment. Type the identifier from your message in place of `CR1001-LLR-1`.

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

The build runs `validate` in the step named `Validate the configuration`. A good log of that step ends with `Issues to address: 0`. In PowerShell, set `PYTHONUTF8` first. ATC shows a check mark in its summary, and with the variable unset Windows PowerShell cannot write the mark to a pipe or a file. The table under Stops Before ATC Starts has the message.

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

A build can also stop after the tests, at a quality gate. A quality gate is a threshold ATC checks the build's trace measures against, and the gates are in `atc_config.yaml` under `quality_gates`. [ATC Configuration](../../Reference/ATC-Configuration.md) lists them. The step's log ends with lines like these, which name the gate's measure and each item that failed it.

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

Each line is one report, such as `atc_output\<atc-project>\local\reports\IMPLEMENTATION_REPORT\Implementation_Report.report.md`. Which reports there are depends on the `reports` section of `atc_config.yaml`. The implementation report lists each requirement with the code that traces to it, and the verification report lists each requirement with the tests that verify it. A report that ends in `.md` is Markdown, a text file with formatting marks. Open it in Visual Studio Code and press Ctrl+Shift+V to see it formatted, with its tables. It starts with a table of the branch, the commit, and the ATC version the run used. A build of the pipeline writes the same reports, and the evidence store keeps them. See Evidence Store under ATC Runs on [Change Control](Change-Control.md).

To tell whether the build takes test results, look in `atc_config.yaml` under `adaption` for an entry named `test_results`. Its `directory_paths` line names the folder the build's test step writes the results to. A run on your computer has results only where you run the tests into that folder, so a gate on test results reads differently here than in the build.

Where the file leaves out the `test_results` entry, the build passes over the test results. `post_build` then shows `There appear to be no plugins configured for TEST_RESULTS artifacts` among its warnings, and the ATC checks on your computer read the requirements, the code, and the procedures alone. The kit's test trace then shows each test of your requirement as `UNSPECIFIED` or blank. See Run Result under ATC Runs on [Change Control](Change-Control.md). The pipeline engineer adds a test step to the build. See ATC Pipeline on [ATC](../../Configuration/ATC.md).

| Line in the log | Cause | Fix |
| --- | --- | --- |
| `Source Trace`, a function, an arrow, and an identifier | A trace comment in that function names a requirement missing from the requirement files | Correct the identifier in the start comment and the end comment |
| `Verification`, then a procedure's name | The procedure names a test case or a sub-case missing from the test cases | Correct the lines after `@testCaseId` and `@subCase` |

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

The checks pass on some mistakes, which the last table under Troubleshooting lists. Read the two lists under Trace Lists to find those before you push. See ATC Files For A Change.

## Examples

On the development computer, a change was written in the repository `Proto` by this page's steps, on the branch of Feature 3687. `Proto` keeps its procedures in `.tpw.json` files, names its files for the component, and lists the tag `llr`. So the change followed those forms.

| File | What was added |
| --- | --- |
| `low_level_requirements/range-ring-view-ring-count.req.md` | `DLN-1042-LLR-117`, with the parent written as a link to `DLN-1042` |
| `source_code/RangeRingView.cs` | The function `LimitedRingCount`, with its trace comment and `@Tag llr` |
| `test_cases/range-ring-view-ring-count.tc.md` | `DLN-1042-TC-117`, with two sub-cases written under headings of their own |
| `test_procedures/range-ring-view-ring-count.tpw.json` | The procedure `RingCountStopsAtTen`, named for its test method |
| `test_procedures/RangeRingViewRingCount.cs` | The test, as a program of its own |

Each check passed, and the commit check ran at the commit. The commit ran in Bash. The check of the procedures ran again in PowerShell, in the clone `C:\cm\projects\Proto` with ATC's commands on the path.

```text
PS C:\cm\projects\Proto> atc-lab -c atc_config.yaml -p 1 adapt -t test_procedures
INFO: Extracted 8 test procedures from 8 .tpw.json files.
INFO: All Test Procedures were validated successfully!!
```

```text
$ git commit -m "DLN-1042: draw no more than 10 range rings"
validate requirements....................................................Passed
validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
validate design elements.................................................Passed
[3687 2091288] DLN-1042: draw no more than 10 range rings
 5 files changed, 127 insertions(+)
```

The push and pull request 1471 started build 2017. Its step `Adapt artifacts` ran `pre_build`, which read each type of file and ended `Finished adapting pre-build artifacts.` Its step `Run the tests` built and ran each procedure's test program and showed `RingCountStopsAtTen: pass` and `tests: 8, failed: 0`. Its step `Build trace metrics, reports, and quality gates` ran `post_build`.

```text
INFO: There are no quality gates defined, so this check passes by default.
Added the commit to 0 CSV reports.
```

The pull request was completed, and the lead tagged the merge `Release-8.1.0-ER-B14`. The pipeline file then named another evidence store, so build 2018 of `DevMaster` stored its run there, and the lead's workspace was missing a build of B14. After the file named the system's store, builds 2106 to 2108 of `DevMaster` stored their runs in it, and the lead tagged that commit `Release-8.1.0-ER-B15`. After the tag load and the collect, the test trace showed the requirement with the test's result.

```text
PS C:\cm\projects\proto-workspace> cm status test-trace Release-8.1.0-ER-B15
Release-8.1.0-ER-B15, builds read: 2106, 2107, 2108. 8 requirements verified, 0 failing, 6 unverified, and 0 tests ran with no requirement.
Requirement       Type    State       By hand  Test case        Procedure            Sub-case             Result  Build
DLN-1042-LLR-117  LLR     verified             DLN-1042-TC-117  RingCountStopsAtTen  DLN-1042-TC-117-SC1  PASS    2108
DLN-1042-LLR-117  LLR     verified             DLN-1042-TC-117  RingCountStopsAtTen  DLN-1042-TC-117-SC2  PASS    2108
```

The command exited 1, since six requirements read `unverified`.

## Troubleshooting

### Stops Before ATC Starts

`atc-lab` shows these as plain lines and exits 2, except where the row says the command exits 1. Those messages are ATC's own, showed before it reads a file, and `atc-lab` exits with ATC's code.

| Message | Cause | Fix |
| --- | --- | --- |
| A file and a line number, then `the annotation testStep has no value`, then `1 annotations have no value. Fix them in the test procedure files and run again.` | A test procedure comment has a name with its text left out, such as `/// @testStep` alone on its line. The name in the message is the one in your comment | Write the text after the name, or delete the line |
| `The pipeline ID 'abc' is not a whole number` | The value after `-p` or `--pipeline_id` is not a number | Type `-p 1` for a run by hand |
| `No pipeline ID was given` | The value after `-p` is missing | Type `-p 1` |
| `git is not installed or not on the path` | Git is missing from the path in this terminal | Open a terminal that has Git |
| `The installed ATC is`, then a version, then `and lab/ATC_VERSION names`, then another | The installed ATC is another release than the one your additions were made for | Install again. See Developer Computers on [ATC](../../Configuration/ATC.md). |
| A file and a line number, then `the procedure CR1001-TP-1 annotates the test method FiltersAtTheBoundary; name the procedure FiltersAtTheBoundary`, then `1 procedures differ from their test methods. Name each procedure for its test method, renaming the two together, and run again.` | A procedure's `@procedureId` differs from the name of the test method under it, most often after a test was renamed. ATC would pass the build with the procedure's result blank | Give the procedure the method's name, and rename the two together |
| A file and a line number, then `the procedure EachLevel annotates a parameterized test; ATC's JUnit plugin names each case's result apart, such as EachLevel/0, so the procedure links no result`, then `1 procedures annotate parameterized tests, which ATC links no result to. Annotate a test that is not parameterized, or mark the procedure @automated false, and run again.` | The procedure is above a Google Test `TEST_P` or a pytest test under `parametrize`, whose cases each have a result of their own name | Annotate a test that is not parameterized, or mark the procedure `@automated false` |
| `Error: Invalid value for '--artifact_type' / '-t'` | The type's name after `-t` is mistyped | Use a name from the list in the message |
| ``Executable `atc-lab` not found`` | The path of the terminal or of Visual Studio lacks the environment's folder | Set the path. See After A Restart on [ATC](../../Configuration/ATC.md). |
| `Failed to read configuration file`, then a path, then `does not exist` | The terminal is not at the top of the clone. This one exits 1 | Go to the folder with `atc_config.yaml` |
| `unrecognized plugin_id`, then an id that starts with `plugins.`, from `validate`, which ends with `Issues to address:` and a count. This one exits 1 | `atc_config.yaml` names a plugin of the repository's own, and `PYTHONPATH` is not the top of the clone | Set `PYTHONPATH`, and run the command again. See Build Checks. |
| `Couldn't create a class object from plugins.`, then the plugin's name, then `No module named 'plugins'`, from `post_build`. This one exits 1 | `atc_config.yaml` names a plugin of the repository's own, and `PYTHONPATH` is not the top of the clone | Set `PYTHONPATH`, and run the command again. See Build Checks. |
| `UnicodeEncodeError`, then `charmap`, then a line with `\u2705`, from `validate` in Windows PowerShell | The output of `validate` goes through a pipe or into a file, and Windows PowerShell cannot write the check mark of ATC's summary there. In a window that shows the output itself, the command passes. This one exits 1 | Run `$env:PYTHONUTF8 = "1"` in the window, then the command again |

### Requirements

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-REQ-0009: Missing Name` | The requirement lacks the `Name` line, or the field's name is missing its backticks | Add the line, with the name in backticks |
| `ATCVR-REQ-0010: Missing Body` | The `Body` line is missing | Add the text of the requirement after `Body` |
| `ATCVR-REQ-0006: Missing or Invalid Safety Relevant Value` | The `Safety Relevant` line is missing, or has a value other than `Yes` or `No` | Add or correct the line |
| `ATCVR-REQ-0007: Missing or Invalid Security Relevant Value` | The `Security Relevant` line is missing, or has a value other than `Yes` or `No` | Add or correct the line |
| `ATCVR-REQ-0011: Missing or Invalid Verification Method` | The `Verification Method` line is missing, or has a value other than `Test`, `Demonstration`, `Inspection`, or `Analysis` | Add or correct the line |
| `ATCVR-REQ-0012: Missing Verification Method Rationale` | The method is missing, or is other than `Test` and lacks a rationale | Correct the method, or add a `Verification Method Rationale` line |
| `ATCVR-REQ-0016: Missing or Invalid Software Level and/or Level of Rigor` | The `Software Level` line is missing | Add the line |
| `ATCVR-REQ-0015: Missing or Invalid Development Assurance Level and/or Level of Rigor` | A system requirement that lacks the `Development Assurance Level` line | Add the line. See Requirements on [ATC Artifacts](../../Reference/ATC-Artifacts.md). |
| `ATCVR-REQ-0045: Lower Software Level than Parent(s)` | The level is lower than the level of the requirement above, or is missing | Give the parent's letter, or a letter nearer A |
| `ATCVR-REQ-0042: Missing Trace Parent, Derived Rationale, or specified as Trace Child` | The requirement's `Relations` lines are missing | Add the `Relations` and `Trace Parent` lines |
| `ATCVR-REQ-0023: Non Existent Trace Parents`, then an identifier | The identifier is missing from the requirement files. Where the parent is written as a link, the identifier is the text ATC read after the `#` in the link's target, and it is blank where the target lacks a `#` | Correct the identifier. For a link, [ATC Artifacts](../../Reference/ATC-Artifacts.md) says under Parent Links what ATC reads. Where the parent's file is on the requirements developer's branch, get the file. See Requirement File On Another Branch. |
| `ATCVR-REQ-0043: Missing Derived Rationale` | A derived requirement lacks the `Derived Rationale` line | Add the line |
| `ATCVR-REQ-0040: Missing Safety Relevant Rationale` | `Safety Relevant` is `Yes` and the requirement's reason is missing | Add a `Safety Relevant Rationale` line |
| `ATCVR-REQ-0032: Lack of Safety Relevant Parent` | `Safety Relevant` is `Yes` and the requirement above reads `No` | Correct the value. A safety relevant requirement has a parent that reads `Yes` too |
| `ATCVR-REQ-0003: Duplicate ID`, then an identifier | Another requirement has the same identifier. ATC names both files | Give yours an identifier of its own |
| A requirement and its file, then `has a duplicate 'Verification Method' field. Check that there are no missing Markdown headers.` | The requirement has the same field on a second line. The field in the message is the one in your file | Delete the second line. The message also tells you to look for a heading that is missing above a later requirement |
| `ATCVR-CF-0001 - A custom field`, then a name in parentheses, then `specified in the configuration does not exist` | `atc_config.yaml` lists that field under `allowed_custom_fields`, and the requirement lacks a line for it. ATC shows the same message for another type of artifact that lacks a field its list names | Add the line, written the way the neighboring files write it |

### Test Cases

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-TC-0004: Missing Name` | The `Name` line is missing from the summary | Add the line |
| `ATCVR-TC-0005: Missing Purpose` | The `Purpose` line is missing | Add the line |
| `ATCVR-TC-0008: Missing Testing Method` | The `Testing Method` line is missing | Add the line |
| `ATCVR-TC-0009: No requirement or design element relations` | The `Relations` lines are missing | Add `Relations` with a `Requirement` line under it |
| `ATCVR-TC-0003: ID is used more than once` | Another test case has the same identifier | Give yours an identifier of its own |
| `ATCVR-TC-SC-0002: Duplicate Sub-Case ID`, then an identifier | Another sub-case has the same identifier | Give each sub-case its own |
| `KeyError`, then `SubCaseLabel.` and a label, at the end of `post_build`, and a line for each sub-case that `has the label` and `which this ATC accepts and cannot count` | ATC's release 6.13.0 is installed, and a sub-case has one of the four labels its summary does not count. The line names the sub-case and its file | Ask the pipeline engineer for your build `6.14.0+local.1`, or ATC 6.14.0, which counts them. See ATC on [Upgrades](../../Maintenance/Upgrades.md). On the release, use another label. See Sub-Case Labels on [ATC Artifacts](../../Reference/ATC-Artifacts.md). |
| `ATCVR-TC-SC-0004`, then a sub-case, then `Invalid Sub-Case types` | A label under `Sub Case Labels` is not on ATC's list. `NORMAL_RANGE_VALUES` is a common one | Use a label on the list, such as `NORMAL_RANGE_BOUNDARY_VALUES` or `NORMAL_RANGE_OTHER` |
| `ATCVR-TC-SCP-0003`, then `INPUT parameter` or `EXPECTED_OUTPUT parameter`, a name, and `with no truth value` | A value in a sub-case lacks its truth marker after it. The name is the input or the expected output the value belongs to. A number in an expected output column needs the marker as an input does | Write the value as `3 (T)`. A value that is itself `T` or `F` stands as its own marker. [ATC Artifacts](../../Reference/ATC-Artifacts.md) says what the markers are, under Truth Markers |
| `ATCVR-TC-SCP-0005`, then `INPUT parameter value` or `EXPECTED_OUTPUT parameter value`, a name and a value, and `that isn't in the equivalence class` | A sub-case uses a value the inputs table or the expected outputs table lacks. ATC compares the text as written, so `true` does not match `T` | Add the value to the table, or write it in the sub-case as the table has it |
| `ATCVR-TC-SCW-0003: No Sub-Case condition found` | The sub-cases lack the `Condition` line | Add the line above the rows of the table, or in the sub-case under its heading, with the rule the sub-cases test |
| `ATCVR-TC-SCW-0002: No Sub-Case preconditions found` | A sub-case written under a heading of its own lacks the `Preconditions` line | Add the line |
| `ATCVR-TAG-VAL: Has invalid tags`, then `Valid tags are` and a list | The repository lists the tags a test case can have, and this one has another tag, or lacks the `Tags` line. For a test case that lacks the line, the message goes straight to `Valid tags are` | Add a `Tags` line with a tag from the list |

### Test Procedures

The rows name the lines of a test source file. A test procedure file has the same lines with the `@` left out, and ATC shows the same messages for it. [ATC Artifacts](../../Reference/ATC-Artifacts.md) says under Test Procedure Files what each line is.

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-TP-0004: Missing or Invalid Test Type` | The `@globalTestType` line is missing from the top of the file, or has a value outside ATC's list | Add the line, with `RBUT` or `DBUT` |
| `ATCVR-TP-0005: Missing Formal Test Environment Rationale` | The `@globalFormalTestEnvRationale` line is missing | Add the line |
| `ATCVR-TP-0006: Missing Formal Test Environments` | The `@globalFormalTestEnvs` line is missing | Add the line |
| `ATCVR-TP-0007: Missing Supported Test Environments` | The `@globalSupportedTestEnvs` line is missing | Add the line |
| `ATCVR-TP-0008: Missing Assumptions` | The `@globalAssumptions` line is missing | Add the line |
| `ATCVR-TP-0009: Missing Constraints` | The `@globalConstraints` line is missing | Add the line, with the procedures' constraints, or `None` for procedures free of them |
| `ATCVR-TP-0011: Missing Supported Software Configurations` | The `@globalSupportedSoftwareConfigs` line is missing | Add the line |
| `ATCVR-TP-0012: Missing Supported Assets` | The `@globalSupportedAssets` line is missing | Add the line |
| `ATCVR-TP-0015: Missing Non-Automated Rationale` | The file lacks the `@globalIsAutomated` line, or the line reads `False` and the file's reason is missing | Write `@globalIsAutomated True` for an automated test. For a procedure run by hand, add a `@globalNonAutomatedRationale` line with the reason |
| `Schema Validation failed in`, a `.tpw.json` file, then `'True' is not of type 'boolean'` | `globalIsAutomated` in a test procedure file has quotation marks round its value | Write `true` or `false` as a bare word |
| `ATCVR-TP-0010: Missing Test Steps` | The procedure lacks a `@testStep` line | Add one line for each step |
| `ATCVR-TP-0013: Missing Test Case and Sub Case information` | The procedure has `@testCase` in place of `@testCaseId`, or lacks its test case | Write `@testCaseId`, and a `@subCase` line for each sub-case |
| `ATCVR-TP-0018: Non-Requirements Based Test Procedure should not trace to a Test Case or Sub Case` | The file's test type is other than `RBUT` and the procedure names a test case | Set the type to `RBUT`, or take the test case lines out |
| `ATCVR-TP-0003: Duplicate ID`, then a name | Another procedure has the same `@procedureId` | Give each procedure an identifier of its own, such as the name of its test method |
| `ATCVR-TAG-VAL: Has invalid tags`, then `Valid tags are` and a list | The repository lists the tags a test procedure can have, and the procedure has a tag outside the list | Use a tag from the list, or take the tag out |
| `Schema Validation failed in`, a `.tpw.json` file, then `'globalScriptFileSourcePath' is a required property`, with `ATCVR-TP-0016: Missing Procedure Path` and `ATCVR-TP-0017: Missing Procedure File` above it | A test procedure file lacks the `globalScriptFileSourcePath` line | Add the line, with the path of the test's source file |
| `Schema Validation failed in`, a `.tpw.json` file, then `'subCaseId' is a required property`, with `ATCVR-TP-0014: Incomplete test case traces` above it | An entry under `testCases` names a test case and leaves out its sub-case | Add the `subCaseId` line to the entry |

### Trace Comments

| Message | Cause | Fix |
| --- | --- | --- |
| `Requirement`, an identifier, then `from line`, a number, and `not closed` | A start comment lacks an end comment with the same identifier. The message names the requirement and the line alone | Find the file with the search under Correction. Add the end comment, or correct its identifier |
| `Requirement`, an identifier, then `not found for closing statement on line`, and a number | An end comment lacks a start comment with the same identifier above it | Add the start comment, or correct the identifier |
| `ATCVR-SRT-0003: Missing Function or Missing Function Justification` | The comments are above the first function of the file, so ATC finds the function missing | Put the comments inside the function. For a requirement that a function outside the code meets, give a justification line. See Function Name on [Trace Comments](../../Reference/Trace-Comments.md). |
| `ATCVR-TAG-VAL: Has invalid tags`, then `Valid tags are` and a list | The `@Tag` line has a tag outside the repository's list | Use a tag from the list |

### Other Files

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-DES-0014: Missing Data Rights` | A design element lacks the `Data Rights` line | Add the line, with the words your document's marking uses |
| `ATCVR-DES-0013: Missing Export Control Value` | A design element lacks the `Export Control` line | Add the line |
| `File ended while still capturing design element body` | A design element lacks its end comment | Add the end comment, with the same identifier as the start |
| `ATCVR-MV-0006: Missing Parent Requirement IDs and Parent Design Element IDs` | A manual verification lacks its requirement and its design element | Add `Relations` with a `Requirement` line |
| `ATCVR-MV-0007: Invalid Verification Method` | The method is other than `Demonstration`, `Inspection`, or `Analysis` | Correct the line |
| `ATCVR-MV-0008: Missing or Invalid Verification Date` | The date is missing, or in another form | Write the date as month, day, and year with slashes |
| `ATCVR-ICD-0006: Missing Version` | An interface control document lacks the `Version` line | Add the line |
| `ATCVR-CCBA-0004: Missing description` | A coverage by analysis block lacks the `@Description` line | Add the line |
| `ATCVR-CCBA-0003: Missing or Invalid Analysis Type Value` | The `@AnalysisType` line is missing, or has a value outside ATC's list | Write `ANALYSIS_STD`, or the value your team uses |
| `The number of start and end lines are different` | A coverage by analysis block lacks its end comment | Add `@CoverageByAnalysisEnd` |

### Mistakes The Checks Accept

The commit check and `pre_build` both pass on these. The lists under Trace Lists show the first three. A build whose `atc_config.yaml` has the gate `ORPHAN_ARTIFACT_COUNT` stops on the first and the third.

| Mistake | Result | Fix |
| --- | --- | --- |
| A trace comment names a requirement missing from the requirement files | The requirement you meant reads `UNPOPULATED`, and a row with the mistyped identifier reads `ORPHAN` | Correct the identifier in both comments |
| A test case names a requirement missing from the requirement files | The requirement reads `UNVERIFIED` | Correct the line after `Requirement` |
| A test procedure names a test case or a sub-case missing from the test cases | The requirement reads `UNVERIFIED` with its procedure blank, and the procedure reads `ORPHAN` | Correct the lines after `@testCaseId` and `@subCase` |
| A procedure in a `.tpw.json` file has an identifier other than the test's name in the build's results file | The build leaves the test's result untied, so the requirement's result is blank | Give the procedure the test method's name, and change the two together when you rename a test. [ATC Artifacts](../../Reference/ATC-Artifacts.md) says under Result Tie how you tell |
| A test file is in a folder outside the ones ATC reads | The check passes and passes over the file's procedures | Move the file to the folder `atc_config.yaml` names for test procedures |
| A source file is outside the folders `atc_config.yaml` names for source code, also where a file of the same name is inside them | The check passes and passes over the file's trace comments | Work in the copy that is in a folder the `directory_paths` line under `source_code` names |
