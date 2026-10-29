# Write The ATC Files For A Change

Write the files ATC reads for one change, from the requirement to the commit. A developer does this for each change that alters code, on the branch the change is worked on. You write a low level requirement, a comment in the code that names it, a test case, and a test procedure, and you check each one as you go. [ATC Artifacts](../Reference/ATC-Artifacts.md) has the full form of each file, and [Trace Comments](../Reference/Trace-Comments.md) the full rules for the comment. [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) covers the branch and the pull request.

## Division Of Work

ATC records the ties you write down. It works out none by itself, so code with no trace comment is tied to no requirement.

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

A repository keeps design elements where `atc_config.yaml` has an entry named `design_elements` under `adaption`. A change that alters a component's design then adds a design element to that component's design document, in the folder the entry names, with the change's requirement after `Trace Parent` and in the form of the document's other elements. [ATC Artifacts](../Reference/ATC-Artifacts.md) shows the block under Design Elements. The reviewer looks for the element, since the definition of done for a pull request into the feature branch names design elements among the ATC artifacts.

## Repository Conventions

The examples on this page name a file for the change request and start each identifier with the change request's number. That naming is this page's own suggestion. A repository that has ATC files already has its own naming, and its naming wins. Before you write a file, open a file of the same type in the same folder, and write yours the way that one is written. In a folder that has no ATC files yet, write this page's form, which is a file named for the change request and identifiers that start with its number.

| On this page | In your repository |
| --- | --- |
| A file named for the change request, such as `CR1001.req.md` | ATC reads a file by the end of its name, which is `.req.md`, `.tc.md`, or `.tpw.json`. The start of the name is yours, so name the file the way the folder's other files are named. A repository can name them for the component the file describes |
| An identifier that starts with the change request's number, such as `CR1001-LLR-1` | ATC accepts an identifier in another form, such as `rf-llr-2`, and asks that no other artifact of the type has the same one. Follow the identifiers the folder's other files have. A test procedure is the exception, since its identifier is its test method's name, as the row for the procedure says. The converted requirement file names the change's requirement by the change request's number alone, such as `CR1001`, so write that after `Trace Parent` as its file spells it, whatever form your own identifiers take |
| The lines of each example | ATC refuses a file that lacks a line [ATC Artifacts](../Reference/ATC-Artifacts.md) marks as required. Your repository's files can have more lines, such as `Data Rights` and `Export Control` on a requirement. ATC accepts a requirement with such a line and one without, so write the lines the neighboring files have |
| No line that `atc_config.yaml` asks for | A field in an `allowed_custom_fields` list of `atc_config.yaml` is required in your repository. ATC refuses an artifact without it, with `ATCVR-CF-0001` and the field's name |
| Trace comments inside the function, under its first line | ATC also reads the comments round the whole function, with the start comment above the function's first line and the end comment under its last. Both places record the function's name. Put yours where the file's other trace comments are. [Trace Comments](../Reference/Trace-Comments.md) shows both |
| `Testing Method` with the words `Requirements based unit test` | ATC asks for the line and accepts any text after it. Use the words the other test cases use. A short word there, such as `SDIT`, is your repository's own. ATC has no list of methods and gives no meaning for one, so ask your team lead what the word stands for |
| A test procedure named for its test method, such as `FiltersAtTheBoundary` | ATC ties the test's result to the procedure by the method's name, and `atc-lab` stops the commit check and the build on a procedure named otherwise. [ATC Artifacts](../Reference/ATC-Artifacts.md) says under Result Tie which procedures it passes over |
| Sub-cases as rows of a table | ATC also reads a sub-case written under a heading of its own, such as `### Sub-Case (CR1001-TC-1-SC1)`. [ATC Artifacts](../Reference/ATC-Artifacts.md) shows that form. Use the form the other test cases use |
| No tags | Tag Lists below says how to tell whether your repository asks for tags |

## Tag Lists

A tag is a label on a test case, a trace comment, or a test procedure. A repository can list the tags it accepts. Open `atc_config.yaml` and look under `adaption`, then under `test_cases`, `source_code`, and `test_procedures`, for an entry named `tag_configuration` with a list named `allowable_tags`.

| List under | What ATC then asks for |
| --- | --- |
| `test_cases` | A `Tags` line with a tag from the list, in the summary of each test case. ATC refuses a test case that has no `Tags` line, so write the line before the first check |
| `source_code` | A trace comment with no tag passes. ATC refuses a tag that is outside the list. Where the other trace comments have a `@Tag` line, write the same line, as [Trace Comments](../Reference/Trace-Comments.md) shows |
| `test_procedures` | A test procedure with no tag passes. ATC refuses a tag that is outside the list. Where the other procedures have a tag, write the same one |

Where a type has no list, ATC accepts any tag on it and asks for none.

## Requirement File On Another Branch

The requirements developer writes the requirement file on a branch of their own, with a pull request into the integration branch. That pull request completes once the product owner has approved the change. Ask the requirements developer for the file's path and its branch, and take one of these routes.

| Route | When | What you do |
| --- | --- | --- |
| Wait for their pull request | Your work can wait for the approval | After it completes, merge the integration branch into yours, as [Developer Guide](../Overviews/Developer-Guide.md) gives under Integration Branch Changes. The file is then in your branch |
| Merge their branch | Your work cannot wait, or an earlier pull request keeps theirs open | Merge the requirements developer's branch into yours. Their commits are then in your pull request too, so say in its description which commits are theirs, and ask the team lead to complete their pull request before yours. Your last merge of the integration branch then brings in their squash, and your pull request's Files page shows your change alone |

## Prerequisites

- ATC and the commit check on your computer, and a terminal at the top of your clone, where `atc_config.yaml` is. [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) gets you there. In a terminal you opened after the setup, set the path again with the first command of that page's step that sets the path, unless you ran its second command, which keeps the path for your account.
- Your branch checked out. [Developer Guide](../Overviews/Developer-Guide.md) gives the commands under Branch Checkout.
- The change request's number, such as `CR1001`. It is the customer's number for the request, and the product owner or the requirements developer can give it to you. Where ATC's conversion wrote the change's requirement file, the file is named by the number, so the number finds you that file. The kit ties your files to the change by the pull request's link to your work item, so the number needs to be in no file. Write it at the start of your commit message, for a reader, as the commit step does. Write it in a file's name or in an identifier where your repository's names have it there, and in a folder with no ATC files yet, as Repository Conventions says.
- The identifier of the requirement your work comes under. That requirement is in a file whose name ends in `.req.md`, in a folder `atc_config.yaml` names for requirements. ATC writes the file from the change request's export, and the requirements developer runs that conversion. This page uses the high level requirement `CR1001-HLR-1`. Where no file in those folders has a requirement for your change, the file is still on the requirements developer's branch, and Requirement File On Another Branch says what to do. ATC refuses a low level requirement whose parent no file has.
- The folder for each type of file. Open `atc_config.yaml` and look under `adaption`, then under `requirements`, `source_code`, `test_cases`, and `test_procedures`, for the lines named `directory_paths`. This page uses `low_level_requirements`, `source_code`, `test_cases`, and `tests`. ATC reads the folders those lines name, with the folders inside them, and no other folder. Code in another folder is not traced, also where a file of the same name is in a folder ATC reads. Work in the copy that is in the folder `directory_paths` names. A repository can have a second copy of a source file outside those folders, such as one at the top of the repository. ATC does not read that copy. Whether the two copies are kept the same is your team's rule, so ask your team lead. Where you changed one copy and left the other as it was, say so in the pull request's description, so the reviewer knows.
- The form your repository's test procedures have. Under `adaption`, `test_procedures` in `atc_config.yaml`, look at the `plugin_id` of each entry. A plugin is ATC's word for the part of ATC that reads one format of file, and the `plugin_id` line names it. With `test_procedures_source_comments`, the procedures are comments in the test source, and the entry's `directory_paths` line is the folder of the test source. The steps on this page show that form. With `test_procedures_json`, a procedure is a file of its own whose name ends in `.tpw.json`, and the step that writes the test says what differs.

Your work item can have a field that names the requirements the work is done against. The kit's trace reports read a change's requirements from that field, with each identifier written as ATC has it. [Produce The Trace Reports Of A Release](Produce-The-Trace-Reports-Of-A-Release.md) says how the configuration management lead finds the field. You fill it, once you have written the low level requirement. Open the change on the server, write the change's requirement and each low level requirement you wrote in the field, as ATC spells them, with a comma or a semicolon between two, such as `CR1001-HLR-1; CR1001-LLR-1`, and save. The matrix lists a change whose field is empty under `Changes That Name No Requirement`.

## Steps

1. Write the low level requirement, in the folder for low level requirements. First choose its file. Look in that folder for a file whose requirements name the same requirement after `Trace Parent` as yours does. Where the team keeps such a file for the component you are changing, add your requirement at its end. Where the folder has no such file, make a file of your own beside the others, named as they are named, such as for the component and the feature your change adds. A file for the same component whose requirements name another parent is not the file to add to. ATC reads the requirement the same way from both and ties it to the rest by its identifier, so the choice changes one thing, which is where a reviewer finds the requirement.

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

   To add the requirement to a file that is there, leave out the first two headings. Write the lines from `### Low Level Requirement` down under the file's last requirement, with an empty line above them.

   Give `Software Level` the letter the requirement above has, or a letter nearer A. ATC refuses a level lower than the parent's.

   Where the neighboring requirements write the parent as a link, write yours the same way. ATC reads the parent's identifier from the end of the link's target, as [ATC Artifacts](../Reference/ATC-Artifacts.md) says under Parent Links.

2. Check the requirements.

   PowerShell:

   ```powershell
   atc-lab -c atc_config.yaml -p 1 adapt -t requirements
   ```

   Bash:

   ```bash
   atc-lab -c atc_config.yaml -p 1 adapt -t requirements
   ```

   ATC prints a line for each folder and file it reads. The command exits 0, and near the end of its output is the line `All requirements were validated successfully!`. ATC prints that line once for each entry under `adaption`, `requirements` in `atc_config.yaml`. A repository with an entry for its high level requirements and an entry for its low level requirements prints it twice. Where the command prints a line with `ERROR`, it exits 1. Correct what the line names and run the command again.

   Near the top of its output, ATC prints a line with `Branch:` and a name, as in `Branch: main`. ATC does not read that name from Git. It prints the `branch` line under `command_data` in `atc_config.yaml`, and `main` where the file has no such line. So this check and the later checks on this page can print `Branch: main` while you are on another branch. Each check reads the files in your folder whichever name it prints. [Fix A Refused Commit Or A Failed ATC Run](Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) says more under Build Checks.

   Once the check passes, write the identifier in the change's requirement field, with the change's requirement before it, as the paragraph before Steps says.

3. Write the code, and put a trace comment round it. The start comment and the end comment name the low level requirement. Put them inside the function, under its first line, or round the whole function where your repository's other trace comments are there.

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

4. Check the trace comments.

   PowerShell:

   ```powershell
   atc-lab -c atc_config.yaml -p 1 adapt -t source_code
   ```

   Bash:

   ```bash
   atc-lab -c atc_config.yaml -p 1 adapt -t source_code
   ```

   The command exits 0, and its output has the line `All source code traces were validated successfully!!`.

5. Write the test case, in a file in the folder for test cases, such as `test_cases/CR1001.tc.md`. Name the low level requirement after `Requirement`. Where your repository lists tags for test cases, add a line such as `` - `Tags` planning `` under `Name`, with a tag from the list. The paragraphs under the example say how to choose what goes in its tables.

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

   An input that is no number, such as a key or a status, is written the same way. Write one line in the table for each value a sub-case uses. [ATC Artifacts](../Reference/ATC-Artifacts.md) has a whole test case for such an input, under Equivalence Classes.

   Give each sub-case a row, with a value for each input and each expected output, a label, and an identifier of its own. Write a value as the inputs table or the expected outputs table has it, since ATC compares the two as text. The label under `Sub Case Labels` says what kind of test the sub-case is, in ATC's own words. A label that starts `NORMAL_RANGE` is for a sub-case that tests normal inputs and conditions, and one that starts `ROBUSTNESS` is for one that tests abnormal inputs and conditions. ATC Artifacts lists the labels with ATC's meaning for each, under Sub-Case Labels.

   The `Condition` line above the rows is required. ATC's documents call it the boolean equation that says how the inputs are evaluated to give the outputs. ATC refuses a table with no `Condition` line and accepts any words after it, so write the rule your sub-cases test.

   In a sub-case's row, a value has a letter in parentheses after it, as in `3 (T)`. ATC calls the letter a truth value, and this manual calls the letter with its parentheses a truth marker. `(T)` stands for true and `(F)` for false. ATC's own documents give `10.0 (T)` as a value that makes its equivalence class `> 9.9` true. `(X)` is a third marker ATC accepts, which its source calls an indeterminate state. ATC checks that a marker is there and does not check which one you wrote. A value that is itself `T` or `F` needs no marker. A number or other text needs one, in an input column and in an expected output column, so an expected output of 2 is written `2 (T)`.

6. Check the test cases.

   PowerShell:

   ```powershell
   atc-lab -c atc_config.yaml -p 1 adapt -t test_cases
   ```

   Bash:

   ```bash
   atc-lab -c atc_config.yaml -p 1 adapt -t test_cases
   ```

   The command exits 0, and its output has the line `All Test Cases were validated successfully!`.

7. Write the test, and put the test procedure above the test method as comments. Give `@procedureId` the test method's own name. ATC ties the test's result to the procedure by that name, and `atc-lab` stops the commit check and the build on a procedure named otherwise, as Repository Conventions says. Name the test case after `@testCaseId` and each sub-case the test covers after `@subCase`. The lines at the top of the file that start with `@global` give the values each procedure in the file has, so a test file that has them already needs the lines above the method only.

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

   The example has an empty test method, to show the comments. Yours has the test in it.

   Where your repository has its procedures in `.tpw.json` files, write the test in the test source without these comments, and write the procedure as a file in the folder `atc_config.yaml` names for test procedures. [ATC Artifacts](../Reference/ATC-Artifacts.md) has an example of the file and its rules under Test Procedure Files. Give `procedureId` the test method's name there too, also where the folder's other procedure files have identifiers of another form, since ATC ties a result to a procedure by that name alone.

   Your own build runs the tests, in a step the pipeline engineer adds to the pull request build, as [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) says. This manual has no command that runs them. Ask your team lead how the team runs its tests on a workstation.

   A repository can have procedure files and no test project, so that you have no place to write the test. Write the procedure all the same, with the steps the test is to do. ATC writes the path after `globalScriptFileSourcePath` into its record of the procedure and opens no file, so the check passes on a path to a file that is still to be written. Ask your team lead where the team's unit tests are to be kept.

   Then write the test as far as your computer lets you, and say in the pull request's description what you did and why, so the reviewer knows what to look for on the Files page.

   | Your computer has | What you do | Unit test evidence item |
   | --- | --- | --- |
   | The language's compiler | Write the test as a program of its own at the path the procedure's `globalScriptFileSourcePath` line names. Build it against the code it tests and run it. Commit the test's source and not the program you built, and say in the description how you built and ran it | Write the run, as [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) gives in the step that fills the definition of done |
   | No compiler, or no tool that runs the tests | Write the test where you can, or the procedure alone | Leave it unchecked, with the reason in it, as that page gives in the same step |

   Until a build runs the test, the configuration management lead's test trace shows the procedure with no result, which reads `UNSPECIFIED` or blank, and shows the requirement as `failing`. [ATC](../Concepts/ATC.md) says why under Run Result. The build runs the test once the pipeline engineer adds the step that builds and runs the tests.

8. Check the test procedures.

   PowerShell:

   ```powershell
   atc-lab -c atc_config.yaml -p 1 adapt -t test_procedures
   ```

   Bash:

   ```bash
   atc-lab -c atc_config.yaml -p 1 adapt -t test_procedures
   ```

   The command exits 0, and its output has the line `All Test Procedures were validated successfully!!`. Above it is a line such as `Extracted 1 test procedures from 1 source files`, which counts the test files with a procedure in them. For procedures in files of their own the line reads `Extracted 1 test procedures from 1 .tpw.json files`. A count that leaves your file out means ATC does not read the folder the file is in.

9. Stage the files and commit. The folder names here are the ones this page uses, so type your repository's own folders in their place. Where you made `.pre-commit-config.yaml` or changed `.gitignore` during the setup, name those files in the first command too, as in `git add .gitignore .pre-commit-config.yaml low_level_requirements source_code test_cases tests`.

   PowerShell:

   ```powershell
   git add low_level_requirements source_code test_cases tests
   git commit -m "CR1001: drop a route above the selected threat level"
   ```

   Bash:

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

   The brackets have your branch's name and the first characters of the commit's id. Git prints a `create mode` line for each file the commit adds, so a commit with `.pre-commit-config.yaml` in it has a line for that file too, and a higher count of files.

   Where a check prints `Failed`, Git makes no commit. [Fix A Refused Commit Or A Failed ATC Run](Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) lists each message with its fix.

10. Before you push, run on your computer the checks the pull request build runs. First read the two lists under [Check](#check) on this page, which show whether your files are tied to each other. Then run `pre_build` and `post_build`, with the commands under Build Checks on [Fix A Refused Commit Or A Failed ATC Run](Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md), which also says when to set `PYTHONPATH` first. `pre_build` reads each type of file in the repository in one run and checks it, as the checks of the steps above do for one type. `post_build` works out the trace measures from those files and checks the quality gates, which are the thresholds in `atc_config.yaml` that fail a build. A fault then shows on your computer, before the push, and not in a build after it.

11. Push the branch and open the pull request, as [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) shows. The pull request build reads the same files. Where the build has a step that runs the tests, ATC ties each test's result to its procedure.

## Check

The checks in the steps read one type of file at a time. They accept a name that no other file has, such as a trace comment with a mistyped requirement. To see that your files are tied to each other, build the trace on your computer and read ATC's lists. The first command reads each type of file and writes the trace under the build name `local`.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -i local --pipeline_id 1 metrics -t trace_metrics
```

Bash:

```bash
atc-lab -c atc_config.yaml -i local --pipeline_id 1 metrics -t trace_metrics
```

The command prints a line for each folder and file it reads, and ends with exit code 0. Among its lines are some marked `WARNING` that start `There appear to be no plugins configured for`, each with the name of a type of artifact, and each with the line `No plugin instances are configured.` under it. They are normal. Each one names a type of file that `atc_config.yaml` has no entry for, and ATC goes on past it.

Then print the requirements with the code that implements them.

PowerShell:

```powershell
(Get-Content atc_output\*\local\exports\atc\TRACE_METRICS\*-implementation.imp.tm.export.json | ConvertFrom-Json) | Select-Object requirement_id, status, source_function, source_start_line | Format-Table
```

Bash:

```bash
python3 -c "import json, glob
for f in glob.glob('atc_output/*/local/exports/atc/TRACE_METRICS/*-implementation.imp.tm.export.json'):
    for r in json.load(open(f)):
        print(r['requirement_id'], r['status'], r['source_function'], r['source_start_line'])"
```

Your low level requirement reads `POPULATED`, with the function your trace comment is in. PowerShell prints a table, and Bash prints the same values with spaces between them.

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
| A row with no identifier reads `UNPOPULATED`, with no function and line 0 | The row is a design element, which has no trace comment of its own. A repository with design elements has such a row, often the last one, and it reports no fault |
| A row reads `ORPHAN` | A trace comment names an identifier no requirement file has. Where the comment is yours, correct its identifier |
| Your low level requirement reads `UNPOPULATED` | No trace comment names it. Correct the identifier in your start comment and your end comment |
| A `POPULATED` row's function is the name of a call or a constructor inside the block | `function_regex` matched that line, as [Trace Comments](../Reference/Trace-Comments.md) says under Function Name. Where the trace is yours, move the call out of the block or close the block above it. Where it is another change's, leave the row and tell the team lead |

Then print the requirements with their tests.

PowerShell:

```powershell
(Get-Content atc_output\*\local\exports\atc\TRACE_METRICS\*-verification.ver.tm.export.json | ConvertFrom-Json) | Select-Object requirement_id, test_case_id, sub_case_id, test_procedure_id, @{n="status";e={$_.flags.status}} | Format-Table
```

Bash:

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
| A requirement reads `UNVERIFIED`, with no test case, no sub-case, and no procedure | No test case names that requirement. A high level requirement reads this way where the test cases name the low level requirements under it, as `CR1001-HLR-1` does above. Where the row is your low level requirement, write its test case, or correct the line after `Requirement` in the test case you wrote |
| A row with no requirement and no test case reads `UNVERIFIED` | The row is a design element that no test case names. A repository with design elements has such a row for each one, and you have no work to do on the row unless your change wrote the design element |
| The requirement reads `UNVERIFIED`, with no test case, and other rows read `ORPHAN` with your test case | The test case names an identifier no requirement file has. Correct the line after `Requirement` |
| The requirement has its test case and sub-case, an empty `test_procedure_id`, and reads `UNVERIFIED` | The procedure names another test case or another sub-case. Correct the lines after `@testCaseId` and `@subCase` |
| A row with no requirement, a procedure's name, and `ORPHAN` | That procedure is tied to no test case |
| A row with no requirement, no test case, and no procedure reads `ORPHAN` | A results file in the folder `atc_config.yaml` names for test results names a test that no procedure has. Where the test is yours, give its procedure the test method's name, as the step that writes the test says. Where the test is another person's, leave the row |

A procedure whose identifier differs from its test method stops `atc-lab` before ATC writes this list. For a procedure in a `.tpw.json` file, which `atc-lab` leaves to you, the row reads `POPULATED` with the identifier you wrote, and in the build the test's result reaches the procedure only where the results file names the test by that identifier. [ATC Artifacts](../Reference/ATC-Artifacts.md) says under Result Tie how you tell.

The `atc_output` folder is ATC's working folder. Keep it out of Git, with the line `atc_output/` in `.gitignore`.

## Untested

The push and the pull request build have not been run from this page. A commit from Visual Studio has not been run; to prove it, make the commit of these steps from Visual Studio's Git Changes window and see that the check's lines show. The test trace has not been run on a stored run of these files, and what it shows for a procedure with no result is from [Reports](../Reference/Reports.md).

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-REQ-0023: Non Existent Trace Parents` | The requirement after `Trace Parent` is in no requirement file | Correct the identifier, or get the requirement file, as Prerequisites says |
| `ATCVR-REQ-0042: Missing Trace Parent, Derived Rationale, or specified as Trace Child` | The requirement has no `Trace Parent` | Add the `Relations` lines |
| `ATCVR-REQ-0045: Lower Software Level than Parent(s)` | `Software Level` is lower than the level of the requirement above | Give it the parent's level or a higher one |
| `ATCVR-TC-SCP-0003`, then `INPUT parameter` or `EXPECTED_OUTPUT parameter`, a name, and `with no truth value` | A value in a sub-case has no `(T)`, `(F)`, or `(X)` after it. The name is the input or the expected output the value belongs to | Add the marker, as in `3 (T)`. A value that is itself `T` or `F` needs none |
| `ATCVR-TC-SCP-0005`, then a name and a value, and `that isn't in the equivalence class` | A sub-case uses a value the inputs table or the expected outputs table lacks. ATC compares the text as written, so `true` does not match `T` | Add the value to the table, or write it in the sub-case as the table has it |
| `ATCVR-TC-SCW-0003: No Sub-Case condition found` | The sub-cases have no `Condition` line | Add the line above the rows, with the rule the sub-cases test |
| `ATCVR-TAG-VAL: Has invalid tags`, then `Valid tags are` and a list | The repository lists the tags this type can have. A test case has another tag or no `Tags` line, or a trace comment or a test procedure has a tag outside the list | Write a tag from the list in the message, as Tag Lists says |
| `ATCVR-CF-0001 - A custom field`, then a name in parentheses, then `specified in the configuration does not exist` | `atc_config.yaml` lists that field under `allowed_custom_fields`, and the artifact has no line for it | Add the line, written the way the neighboring files write it |
| `the annotation testStep has no value` | A comment above the test has a name and no text after it | Write the text, or delete the line |
| `ATCVR-TP-0013: Missing Test Case and Sub Case information` | The procedure has `@testCase` in place of `@testCaseId`, or names no test case | Write `@testCaseId` and at least one `@subCase` |
| `Requirement CR1001-LLR-1 from line 7 not closed` | A start comment has no end comment with the same identifier | Add the end comment, or correct its identifier |
| ``Executable `atc-lab` not found`` | The terminal's path lacks the environment's folder | [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) sets the path |
