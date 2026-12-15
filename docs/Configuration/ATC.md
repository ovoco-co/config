# ATC

Set ATC up in each domain. ATC reads a repository's requirement files, design files, code, tests, and test results, and checks the trace between them against quality gates. The additions are this program's own commands and plugins around ATC, such as `atc-lab`, which runs ATC, and the store step, which keeps each run in the evidence store. On Bravo, the pull request build runs ATC with the kit's steps, and the configuration management lead collects the runs. On Alpha, ATC's change request converter turns the customer's change request export into requirement files. The pipeline engineer does this, with the lead, after [Pipelines](Pipelines.md), with ATC installed. See [Kits](../Installation/Kits.md).

Do the sections in this order, on Bravo. Do them once for each repository that runs ATC.

1. Commit Check Tools, then Feature Branch.
2. ATC Folders, then ATC Configuration, in the repository's clone.
3. First Run, by hand in the clone.
4. Evidence Store.
5. ATC Pipeline. Its part Test Results Source says where ATC's test results come from.
6. Settings File, then ATC Runs.
7. Developer Computers, once on each developer's computer.

Quality Gate Thresholds waits for its commands, which are still to come in a kit.

These sections are for reference. Read one when a step above names it.

- Pipeline Variables and Run Identity give the values of ATC's own pipeline definition.
- Store By Hand runs the store step outside a build.
- Log Of A Good Build shows the steps of a build that passed.
- Hook Configuration gives the file of the commit check.
- After A Restart gives a terminal its settings again.

## Before You Begin

- A terminal with the kits' commands, `atc` and `atc-lab` among them. See New Terminal on [Workspaces](../Installation/Workspaces.md). Also set `PYTHONUTF8` to `1`, so ATC can write the check mark of its summary. In PowerShell type `$env:PYTHONUTF8 = '1'`, and in Git Bash `export PYTHONUTF8=1`.
- The repository's clone, `<clone-folder>`, with `Contribute` and `Create branch` on the repository.
- The names of the folders the developers keep, or plan to keep, their requirement files, design files, code, and test files in.
- On Bravo, the pull request build from [Pipelines](Pipelines.md), and the evidence store's path, `<evidence-store>`, as the agent reaches it.

## Each Repository

Each repository that runs ATC has its own `atc_config.yaml`, its own ATC pipeline, and its own ATC environment on the agent. Do the Bravo steps once for each such repository, with its values. The evidence store serves each repository, and keeps each one's runs apart. See [Filled Manuals](../Installation/Filled-Manuals.md).

Each repository also needs these steps, on other pages.

- Its table in the settings file of the settings repository, for a repository in another project too. See Repository In Another Project on [Workspaces](../Installation/Workspaces.md).
- A pipeline file that extends the compliance stage, with the repository's own values. See Repository Onto The Stage under ATC on [Upgrades](../Maintenance/Upgrades.md).
- The pipeline on the server, and its build policy on the integration branch. See Pipeline In The Browser and Build Policy In The Browser on [Pipelines](Pipelines.md).
- The right of the pipeline to read the settings repository, given on its first build. See Pull Request on [Pipelines](Pipelines.md).

## Commit Check Tools

`atc-lab` takes the same arguments as `atc`. It makes its own checks first, then starts ATC. It stops before ATC starts when the installed ATC is not your build, when Git is not on the path, when the pipeline id is not a whole number, when a test procedure has a tag whose value is blank, or when a report filter does not parse. Refused Commit and Failed Run on [Change Control](../Troubleshooting/Change-Control.md) have its messages.

A plugin is ATC's word for a part of ATC that reads one format of file or writes one report. The repository's `atc_config.yaml` lists the plugins the repository uses, and ATC's messages name them, as in `no plugins configured`.

`pre-commit` is the tool Git starts before each commit, which runs the checks. The install puts it in the environment with ATC.

## Feature Branch

Make a Feature for this work and a branch named by its id from the integration branch. See Feature Branch on [Pipelines](Pipelines.md). Run each command on this page from the top of the clone, since ATC reads its folders and the commit from the folder it runs in.

## ATC Folders

### Folders

Make the folders that are missing. These are the folders the example configuration reads. Keep the names your repository has, and write them in the configuration. Git tracks files alone, so a folder reaches the server with its first file.

| Folder | Files | Read by |
| --- | --- | --- |
| `high_level_requirements` | Requirement files, whose names end in `.req.md` | `pre_build` |
| `low_level_requirements` | Requirement files | `pre_build` |
| `design_elements` | Design element files | `pre_build` |
| `source_code` | The code, with its trace comments | `pre_build` |
| `test_cases` | Test case files, whose names end in `.tc.md` | `pre_build` |
| `test_procedures` | Test procedure files, whose names end in `.tpw.json` | `pre_build` |
| `test_results` | The JUnit XML files a test run writes | `post_build` |

PowerShell:

```powershell
New-Item -ItemType Directory -Force high_level_requirements, low_level_requirements, design_elements, source_code, test_cases, test_procedures, test_results
```

Git Bash:

```bash
mkdir -p high_level_requirements low_level_requirements design_elements source_code test_cases test_procedures test_results
```

PowerShell lists the folders it made. Bash ends at the next prompt.

### Ignore File

Add ATC's output folder to `.gitignore`, so a run's output stays out of a commit.

PowerShell:

```powershell
Add-Content .gitignore 'atc_output/'
```

Git Bash:

```bash
echo 'atc_output/' >> .gitignore
```

The next prompt appears when the command ends.

## ATC Configuration

### File

Make `atc_config.yaml` at the top of the clone. Copy the example under Complete Example on [ATC Configuration](../Reference/ATC-Configuration.md) into it, and change these lines. Keep the entry of each artifact type the developers keep files of, and remove the entry of a type they will not write. Where the repository has an `atc_config.yaml` already, bring its `metadata`, `command_data`, and `generic.custom` sections to the example's form, and leave `build_id`, `pipeline_id`, and `branch` out of `command_data`, since the command line gives them.

| Line | Value to type |
| --- | --- |
| `project` | The project's name. ATC writes each run under a folder of this name |
| `team` | A short name for the team. ATC starts each export file's name with it, so choose it once |
| Each `directory_paths` | The folder in your repository, written from the top of the clone, as in `./source_code` |
| `filename_regex` and `function_regex` under `source_code` | The patterns for your language. The example's are for C# |
| `allowable_tags` | The tags your developers write in their trace comments and test files |

### Check

Check the configuration with `validate`, which runs first in each build. `<branch>` is the branch you are on, `hand-1` a build identifier you make up for a run by hand, and `1` the pipeline's identifier, a whole number. `PYTHONPATH` lets ATC find a report plugin the repository keeps of its own.

PowerShell:

```powershell
$env:PYTHONPATH = "$PWD"
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 validate
```

Git Bash:

```bash
export PYTHONPATH="$PWD"
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 validate
```

ATC shows a summary with a check mark beside each quality gate and each plugin, and ends with `Issues to address: 0`. `validate` reads the file and does not look for the folders, so a mistyped folder passes here and shows under First Run.

### Pull Request

Commit `atc_config.yaml`, `.gitignore`, and the folders that have files, push the branch, and open a pull request into the integration branch, with these files in place of the pipeline file. See Pipeline File under Pipelines and Pull Request Pipeline on [Pipelines](Pipelines.md). The ATC pipeline below starts from a branch made after this pull request completes, so it has `atc_config.yaml` to validate.

Add `atc_config.yaml` and `.gitignore`, then list what Git sees, and add each folder the list names, since the list shows a folder once it has a file.

PowerShell:

```powershell
git add atc_config.yaml .gitignore
git status --short
```

Git Bash:

```bash
git add atc_config.yaml .gitignore
git status --short
```

Git lists `atc_config.yaml` and `.gitignore` with `A`, or with `M` where the repository had the file already, and each folder with a file with `??`. Add those folders by name with `git add`, then commit and push.

PowerShell:

```powershell
git commit -m "Add the ATC configuration (<id>)"
git push -u origin <id>
```

Git Bash:

```bash
git commit -m "Add the ATC configuration (<id>)"
git push -u origin <id>
```

Git shows the branch it pushed.

### Converter

Do this on Alpha.

On Alpha, the requirements developer turns each change request export into requirement files with ATC's converter. Add it to `atc_config.yaml` of the repository the conversion runs in, at the end of the file. In a file with a `generic:` line and `custom:` under it, add the lines from `- name` on under that `custom:` line instead. `<requirement-id-pattern>` is a regular expression for the identifiers of the requirement files the change requests trace to, such as `SRS-\\d{4}`, and `<unallocated-id-pattern>` one for a reference still waiting for its number, such as `SRS-NEW\\b`.

```yaml
generic:
  custom:
    - name: Change requests to requirements
      plugin_id: lab.plugins.change_request_conversion.change_requests_to_requirements
      settings:
        required:
          input_path: $ATC_CHANGE_REQUEST_EXPORT
          output_path: "./atc_output/change-requests"
          separate_md_files: true
        optional:
          default_requirement_type: HLR
          origin_system: "Change request export"
          requirement_id_regex: "<requirement-id-pattern>"
          unallocated_id_regex: "<unallocated-id-pattern>"
```

Bring the change in by a pull request as above. The requirements developer then runs the converter for each export. See Requirement Files on [Change Requests](../User-Guide/cm-kit/Change-Requests.md). The requirement tracing is on Bravo, and the way the requirement files reach Bravo's repository is the configuration management lead's to name.

## First Run

### Run By Hand

Read the files that are there, then work out the trace measures, write the reports, and check the quality gates. `--skip_publish` keeps the measures off a metrics service. `atc-lab` puts the folder of the configuration file first on `PYTHONPATH` for ATC, so a plugin the repository keeps in its own folders loads as it does in the build.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 pre_build
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 post_build --skip_publish
$LASTEXITCODE
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 pre_build
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 post_build --skip_publish
echo $?
```

`pre_build` shows one `discovered` line for a plugin, with the count of files it found. The lines read like these, with your folders and counts.

```text
INFO: Plugin 'Markdown design elements' discovered 1 DESIGN_ELEMENTS artifact file(s) in ['./design_elements'].
INFO: Plugin 'Markdown high level requirements' discovered 1 REQUIREMENTS artifact file(s) in ['./high_level_requirements'].
INFO: Plugin 'CSharp trace comments' discovered 1 SOURCE_CODE artifact file(s) in ['./source_code'].
INFO: Plugin 'Markdown test cases' discovered 2 TEST_CASES artifact file(s) in ['./test_cases'].
```

`pre_build` ends with `Finished adapting pre-build artifacts.` The warnings that start `There appear to be no plugins configured for` name the artifact types the configuration leaves out, and ATC goes on past them. For a folder with 0 files, a missing folder, or a mistyped one, it shows `did not extract any artifacts. Skipping it` and still exits 0, so compare each count with the files the folder has. `post_build` shows a line that ends `quality gate passed!` for each gate, then a line from `atc-lab`, then the exit code.

```text
INFO: The unique ID quality gate passed!
INFO: The orphan count quality gate passed!
INFO: The ALL tests passing percentage quality gate passed!
Added the commit to 1 CSV reports.
0
```

When `test_results` has 0 files, ATC shows `found zero total tests for specified type ALL` above the last gate's line, and the gate passes. The run's output is under `atc_output`. Delete that folder before another run by hand, since ATC adds each run to the folder and keeps the runs before it.

### Git LFS Check

Do this for a repository that keeps images in Git LFS. A repository that keeps images as ordinary files skips this check. ATC copies each file as it is on the disk into its reports. A checkout that skipped the LFS objects leaves a pointer file of about 131 bytes where each image belongs, and ATC writes the report with the pointer in it and still exits 0. So fetch the objects before ATC runs, with `git lfs pull`, then check the run's output for pointers. `atc_output` is the output folder of the run by hand. The pipeline runs the same check on each build, in its step `Check the evidence for LFS pointers`. The check is part of the additions, so run it with the Python of ATC's environment. With the kits' path line, `python` alone is cm-kit's, which lacks the additions.

PowerShell:

```powershell
<atc-env>\Scripts\python -m lab.verify.check_lfs_pointers atc_output
```

Git Bash:

```bash
<atc-env>/Scripts/python -m lab.verify.check_lfs_pointers atc_output
```

The check shows `lfs pointers`, then how many of the output's files are pointers, such as `0 of 28 files are Git LFS pointers`, and exits 0 when the count of pointers is 0. It exits 1 and names each pointer it finds. A pointer file begins with `version https://git-lfs.github.com/spec/v1`.

### Model Pull

Do this on Alpha.

Pull the solution model ATC reads. These commands are still to come in a kit.

## Evidence Store

### Folder

Do this on Bravo.

On the agent, make the evidence store's folder, and give the agent's service account write access to it. ATC's store step writes into a folder that is there already, so a mistyped path fails the build.

PowerShell:

```powershell
New-Item -ItemType Directory -Path <evidence-store> -Force
```

Git Bash:

```bash
mkdir -p <evidence-store>
```

PowerShell lists the folder. Bash ends at the next prompt. Give the service account Modify on the folder's Properties, Security tab.

### Path

Choose the path cm-kit's settings file gives for the evidence store. `<evidence-store>` is that path, and it can be any folder the configuration management lead's computer can open.

| The folder ATC's store step writes to | Path to give | Copying |
| --- | --- | --- |
| This computer can open it, on its own disk or on a shared drive | That folder's path | The kit reads the runs where ATC stored them |
| It is on a computer or a network this computer cannot open | `atc-evidence`, a folder you make in the workspace folder beside `output` | Have the pipeline engineer bring you the contents of ATC's folder. Copy them into `atc-evidence` before each collect, with `Copy-Item -Recurse -Force` in PowerShell or `cp -r` in Bash. A collect loads the runs the store lacks, so copying over the last copy is fine |

The pipeline engineer can also have ATC's store step write to a folder named `atc-evidence` in the workspace folder, with the variable of ATC's pipeline that names the evidence root. That is the first row, and it keeps ATC's evidence beside the kit's own in `output`. The name `atc-evidence` is this manual's, and the kit accepts another.

ATC's store step writes each run in a folder for its repository, then its project, under the root the pipeline's `evidenceRoot` variable names. The collect reads the runs of the settings file's project under the path you give, and counts another project's runs on an `Another project's` line, leaving them out of the store. So two workspace folders, one for each project, can both give the root.

The kit knows a run by its project, repository, build, and attempt. Where the line changes, such as from the root to the project's folder under it, a collect reads each stored run as already loaded and records it under the folder the line names.

The kit reads a path that leaves out the drive from the workspace folder, so a store in the workspace folder is written `evidence_store = "atc-evidence"`. Write another Windows path with forward slashes, as in `"C:/agent/atc-evidence"`, or in single quotation marks. A backslash inside double quotation marks is not read as part of a path.

## ATC Pipeline

With the split layout, where the app's `settings.toml` has a `repositories` section, ATC runs inside the compliance stage, and the stage is the repository's ATC pipeline. Its `cm-pipeline.yml` extends the stage. See File and Compliance Stage on [Pipelines](Pipelines.md). Give the repository `runs = true` under `atc` in its `cm-repository.toml`, and put its test steps under `steps` in `cm-pipeline.yml`. See Test Step. The settings file stays in the settings repository. The sections from Pipeline File to Pull Request Build Replaced are for a single settings file, and you leave them out.

### Pipeline File

Do this on Bravo, with a single settings file.

Make a Feature and a branch for the ATC pipeline once the configuration's pull request completed, as above. Then read the folder the additions are installed in, and copy the Windows pipeline definition from its `pipeline` folder to the top of the clone. Name the Python of ATC's environment, `<atc-env>`. With the kits' path line, `python` alone is cm-kit's, which lacks the additions.

PowerShell:

```powershell
$lab = <atc-env>\Scripts\python -c "import lab, os; print(os.path.dirname(lab.__file__))"
Copy-Item "$lab\pipeline\azure-pipelines-atc-windows.yml" .
```

Git Bash:

```bash
lab=$(<atc-env>/Scripts/python -c "import lab, os; print(os.path.dirname(lab.__file__))")
cp "$lab/pipeline/azure-pipelines-atc-windows.yml" .
```

The next prompt appears when the commands end. When the first shows `ModuleNotFoundError: No module named 'lab'`, the Python it ran is not ATC's environment's.

### Pipeline Values

Open `azure-pipelines-atc-windows.yml` and change these lines. A variable the file declares wins over one of the same name set on the server, so change them in the file.

| Line | Change |
| --- | --- |
| The branch names under `trigger` | Replace them with this repository's integration branch, and with each release branch and protected branch item of its branching scheme where it has one. The copied file names the branches of the repository it came from. A merge into one of those branches then starts a build of it, which runs the kit's gate |
| `agentPool` under `variables` | The agent pool's name |
| `evidenceRoot` under `variables` | `<evidence-store>`, as a full path, so each agent stores the runs in one place |
| `atcVenv` under `variables` | `$(Agent.HomeDirectory)\<repository>-atc-venv`, a folder of its own for the repository, so two pipelines on one agent do not install over each other |
| `fetchLfs` under `variables` | `true` for a repository that keeps files with Git Large File Storage |
| `changeRequestExport` under `variables` | The repository's folder of change request exports, such as `requirements/cr-exports`, or `''` for a repository whose change requests come in another way. See Pipeline Variables |
| The `checkout` step | Add `clean: true` under `- checkout: self` when the file lacks it, so a build starts with a clean `atc_output` folder. The definitions of additions 0.2.10 and the versions after it have the line |

Add `CM_WORKSPACE: $(Build.SourcesDirectory)` under `variables`. Then add the kit's install step and link step after the step named `Determine branch protection` and before the step named `Validate the configuration`. `<wheel-folder>` is cm-kit's wheel folder on the agent. The install step puts the kit and `kit-core` into ATC's environment, writes the names and hashes of their wheels to `installed-kit.txt` there, and installs again only when one of those wheels changes.

```yaml
  - powershell: |
      $ErrorActionPreference = 'Stop'
      $wheel = Get-ChildItem "<wheel-folder>\cm_kit-*.whl" |
          Sort-Object { [version]($_.Name -replace '^cm_kit-([0-9.]+)-.*$', '$1') } |
          Select-Object -Last 1
      if (-not $wheel) { Write-Host "##[error]<wheel-folder> has no cm_kit wheel."; exit 1 }
      $installed = "$(atcVenv)\installed-kit.txt"
      $parts = @($wheel) + @(Get-ChildItem "<wheel-folder>\kit_core-*.whl" | Sort-Object Name)
      $chosen = ($parts | ForEach-Object { "$($_.Name) $((Get-FileHash $_.FullName -Algorithm SHA256).Hash)" }) -join ' '
      $listed = ''
      if (Test-Path $installed) { $listed = (Get-Content $installed -Raw).Trim() }
      if (($listed -eq $chosen) -and (Test-Path "$(atcVenv)\Scripts\cm.exe")) {
          Write-Host "installed already: $($wheel.Name) matches $installed, so the step installs nothing"
      } else {
          if (Test-Path $installed) { Remove-Item $installed }
          & "$(atcVenv)\Scripts\python.exe" -m pip install --no-index --find-links "<wheel-folder>" --force-reinstall $wheel.FullName
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
          Set-Content -Path $installed -Value $chosen -Encoding ASCII
          Write-Host "installed $($wheel.Name), and listed it in $installed"
      }
    displayName: Install the kit from the wheel folder

  - powershell: |
      & "$(atcVenv)\Scripts\cm.exe" pipeline link --pull-request "$(System.PullRequest.PullRequestId)"
    displayName: Link the pull request to its change
    condition: and(succeeded(), ne(variables['System.PullRequest.PullRequestId'], ''))
    env:
      CM_TOKEN: $(cm-token)
```

Add the gate just before the step named `Store the evidence in a directory`. The store step runs also after a step before it failed, so a build the gate stopped stores its run with the job's status `Failed`.

```yaml
  - powershell: |
      & "$(atcVenv)\Scripts\cm.exe" pipeline gate --commit "$(Build.SourceVersion)"
    displayName: Stop the build when the change is not approved
    condition: and(succeeded(), eq(variables['System.PullRequest.PullRequestId'], ''))
    env:
      CM_TOKEN: $(cm-token)
```

Add the gate's evidence step at the end of the file, after the step named `Publish the evidence set`.

```yaml
  - task: PublishBuildArtifacts@1
    displayName: Keep the gate's evidence with the build
    condition: and(always(), ne(variables['cmGateEvidence'], ''))
    inputs:
      PathtoPublish: $(Build.SourcesDirectory)/output/evidence
      ArtifactName: cm-evidence
```

Write the name a `token_variable` line of the settings file gives in place of `CM_TOKEN` in each `env` block. Leave the definition's own step `Convert the change request export` where it is. It reads `skipped` while the `changeRequestExport` variable is `''`. The kit's step is the one that links the pull request, since the definition leaves the link step to the kit.

### Test Step

With the split layout, put the step under `steps` in `cm-pipeline.yml`, in place of `[]`. The compliance stage runs it inside ATC's steps, before the trace metrics and the gates. See Compliance Stage on [Pipelines](Pipelines.md). With a single settings file, add it to the ATC pipeline's file as below.

Where the repository has tests, add a step that runs them and writes the results as JUnit XML into the folder the `test_results` entry of `atc_config.yaml` names. Put it before the step named `Build trace metrics, reports, and quality gates`, with the line `continueOnError: true`, so a failing test leaves the build running and ATC's gate reports the failure. Where the developers commit the test results as files, the gates judge those files and not a run, so the pull request template's evidence item says the committed files are the evidence.

### Test Results Source

ATC reads two kinds of file in a build.

- The trace files. They are the requirement files and the test files in the repository, and the trace comments in the code.
- The test results. They are the JUnit XML files in the folder the `test_results` entry names. A test run writes them.

ATC's trace checks read the trace files alone. The test results take as long as the tests do. So choose where the test results come from. The choice matters most where the product's build runs half an hour or more.

#### Tests In The ATC Pipeline

The ATC pipeline runs the tests. Choose this where the tests run in a few minutes. A pull request waits for one build, which has the tests and ATC's checks.

1. Read the folder ATC takes the results from. It is the `directory_paths` line under `test_results` in `atc_config.yaml`, such as `./test_results`.

2. Find the option of your test program that writes its results as JUnit XML. With pytest, the option is `--junitxml`.

3. Run the tests in the clone, with the results written to that folder.

   PowerShell:

   ```powershell
   py -m pytest tests --junitxml=test_results\junit.xml
   ```

   Git Bash:

   ```bash
   py -m pytest tests --junitxml=test_results/junit.xml
   ```

   The test program shows its count of passed tests, and the folder has `junit.xml`.

4. Run ATC by hand on the folder. See Run By Hand. `post_build` ends with the line for the tests' gate.

   ```text
   INFO: The ALL tests passing percentage quality gate passed!
   ```

5. Add the step to the ATC pipeline's file. Put it before the step named `Build trace metrics, reports, and quality gates`.

   ```yaml
   - powershell: |
       py -m pytest tests --junitxml=test_results\junit.xml
     displayName: Run the tests
     continueOnError: true
     workingDirectory: $(Build.SourcesDirectory)
   ```

   `continueOnError: true` keeps the build running after a failed test, so ATC's gate reports the failure. With the split layout, the step goes under `steps` in `cm-pipeline.yml`. See Test Step.

6. Bring the file to the integration branch by a pull request. See Pull Request Build Replaced.

A failed test stops the build at ATC's gate. ATC shows the share of tests that passed and the threshold, and exits 1.

```text
WARNING: The ALL tests passing percentage (94.73684210526315) is less than the configured threshold (100.0).
CRITICAL: One or more quality gates failed their checks. Exiting.
```

The threshold is the `threshold` line of the `TESTS_PASSING_PERCENT` gate in `atc_config.yaml`.

#### Results Files In The Repository

The developers commit the results files, and ATC's gates judge those files. Choose this where the tests need the product's build. The ATC pipeline stays short, and a pull request has its trace checks in that time.

1. Run the tests where they run today, such as in the product's build, with the results written as JUnit XML. See step 2 of Tests In The ATC Pipeline.

2. Copy the results file into the `test_results` folder of the repository's clone, on your branch. Make the folder in a clone that lacks it.

   PowerShell:

   ```powershell
   New-Item -ItemType Directory -Force test_results
   Copy-Item <results-file> test_results\junit.xml
   ```

   Git Bash:

   ```bash
   mkdir -p test_results
   cp <results-file> test_results/junit.xml
   ```

   `<results-file>` is the path of the file the test run wrote. PowerShell lists the folder, and Bash ends at the next prompt.

3. Run ATC by hand on the clone. See Run By Hand. `post_build` ends with `The ALL tests passing percentage quality gate passed!`.

4. Commit the file with your change, and push the branch.

   PowerShell:

   ```powershell
   git add test_results/junit.xml
   git commit -m "Add the test results of the run"
   git push
   ```

   Git Bash:

   ```bash
   git add test_results/junit.xml
   git commit -m "Add the test results of the run"
   git push
   ```

   Git shows the commit, then the branch it sent.

5. Leave the test step out of the ATC pipeline's file. The build then reads the committed file.

ATC judges the file as it is committed, and runs no test. So the results are those of the run that wrote the file. The pull request template's evidence item says the committed files are the evidence. See Pull Request Templates on [Pipelines](Pipelines.md).

#### Trace Checks Alone

The ATC pipeline has the trace files, and the `test_results` folder has 0 files. Choose this to start with the trace checks, while the team's tests are still to write JUnit XML.

This way has no step of its own. Leave the test step out of the pipeline's file, and commit no results file. ATC shows a warning above the tests' gate, and the gate passes.

```text
WARNING: Quality check for TESTS_PASSING_PERCENT found zero total tests for specified type ALL.
INFO: The ALL tests passing percentage quality gate passed!
```

The other gates read the trace files as before. See Run Result under ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md), which says how the test trace reads a requirement.

#### Repository Outside ATC

A repository can run its builds outside ATC. Its table has the line `atc = false`, or `runs = false` under `atc` with the split layout. See Settings File Tables on [Repositories](Repositories.md).

### Pull Request Build Replaced

Do this with a single settings file. With the split layout, the repository's `build` line is in its `cm-repository.toml`, and the settings file stays in the settings repository.

The ATC pipeline runs the kit's steps too, so it takes the place of the pull request build. Write its name, such as `<repository> ATC build`, on the `build` line of the repository's table under `code.repositories`, in your settings file and in the clone's copy. Copy your settings file to the top of the clone, and delete the path lines. See Pipeline File on [Pipelines](Pipelines.md).

PowerShell:

```powershell
Copy-Item <workspace-folder>\settings.toml .
```

Git Bash:

```bash
cp <workspace-folder>/settings.toml .
```

Then bring the definition and `settings.toml` in, make the pipeline, give it the `cm-token` variable, and require it on the branch, with `azure-pipelines-atc-windows.yml` in place of `cm-pipeline.yml`. See [Pipelines](Pipelines.md), under Pipeline File and Pull Request Pipeline. Beside `cm-token`, add the variable `atcWheels`, not secret, with ATC's wheel folder's path on the agent. `cm pipeline policies` then reads the pull request build's requirement as `not stated`, with its policy number. Once the ATC pipeline's `Build` row reads `present`, have the project administrator delete the pull request build's requirement on the integration branch's Policies page, so a pull request runs one build.

## Quality Gate Thresholds

Do this on Bravo.

Set each quality gate's starting threshold from the first build's figures. These commands are still to come in a kit.

## Settings File

### ATC Section

Do this on Bravo.

Name the evidence store in cm-kit's settings file, so the kit reads ATC's runs. Use a text editor, or a command when the file lacks an `[atc]` line. Run the commands in cm-kit's workspace folder.

#### Section In An Editor

Open `settings.toml` in a text editor and add the `atc` section at the end of the file, then save the file.

PowerShell:

```powershell
notepad settings.toml
```

Git Bash:

```bash
nano settings.toml
```

The editor opens the file. Any text editor does. A section's name is in the file once, so in a file with an `[atc]` line already, put the `evidence_store` line under that line.

```toml
[atc]
evidence_store = "<evidence-store>"
```

#### Requirements Line

Add the `requirements` line for a repository with a folder of ATC's requirement files. With a single settings file, it goes under the `evidence_store` line. With the split layout, the app's file refuses it, so it goes under `atc` in the repository's `cm-repository.toml`. `<requirements-folder>` is that folder in a clone on your computer. Its name in the repository differs from one repository to another, such as `high_level_requirements` or `requirements`, so ask the requirements developer for it. The line gives `cm intake list` its `Requirement file` column.

```toml
requirements = "<requirements-folder>"
```

Leave the `requirements` line out when the repository lacks that folder. The list then leaves out the `Requirement file` column, and the collect works the same.

#### Section By A Command

You can add the section with a command in place of the editor. The command puts the lines at the end of the file, so use it only on a file that lacks an `[atc]` line. Print the file to see.

PowerShell:

```powershell
Get-Content settings.toml
```

Git Bash:

```bash
cat settings.toml
```

The command shows the file. Add the section when the file lacks a line that reads `[atc]`. Type your own value in place of `<evidence-store>`, and add the `requirements` line under it in the block where you have that folder.

PowerShell:

```powershell
@'

[atc]
evidence_store = "<evidence-store>"
'@ | Add-Content -Encoding UTF8 settings.toml
```

Git Bash:

```bash
cat >> settings.toml <<'EOF'

[atc]
evidence_store = "<evidence-store>"
EOF
```

The next prompt appears when the command ends, and the file ends with the lines of the block. The blank first line of the block puts `[atc]` on a line of its own when the file's last line lacks a line end. In PowerShell the line `'@` starts at the very left edge.

In Windows PowerShell use `Add-Content -Encoding UTF8` and not `>>` or `Out-File -Append`. Those two add the lines in another encoding, and the kit then refuses the file as not valid TOML.

### Trace Report Lines

Where you mean to produce the trace reports of a release, set their lines of the `atc` section before the first collect. The collect reads the `sources_folders` line and the `atc.specifications` section when it loads a run's evidence, and the work item load reads the `requirement_field` line. [Trace Reports](../User-Guide/cm-kit/Trace-Reports.md) says what each line is and how to find its value. Do those steps, then come back here.

A collect reads a run's evidence once. When you add or change those lines after a collect, run `cm pipeline collect --reload`, which reads the evidence of each stored run again with the lines as they stand. For a team that skips the trace reports, the `evidence_store` line is enough. Collect before the pipeline engineer gives you the agents' checkout folders for the `sources_folders` line, and run the reload once the line is in.

## ATC Runs

Do this on Bravo.

Once a build stored a run, collect the run records, first as a dry run, then for real, and check their evidence.

PowerShell:

```powershell
cm pipeline collect --dry-run
cm pipeline collect
cm pipeline runs --verify
```

Git Bash:

```bash
cm pipeline collect --dry-run
cm pipeline collect
cm pipeline runs --verify
```

The dry run's first line reads `Collect ATC runs` and the time, its second `Dry run: nothing written`, and its `New` line counts the runs a collect would write. The collect shows the same, less the dry run line, with a block that starts `Evidence of` for each run whose evidence it loaded, and keeps its report in `output/reports`, in a file named `collect-` and the time. `runs --verify` shows one row for a run, newest first, with `intact` in the `Evidence` column. The lead collects again as builds store more runs. See ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md).

## Developer Computers

Install ATC on your computer once, and install the check that runs before each commit in each clone you work in. A developer does this once the pipeline engineer added ATC to the repository. One install serves each clone, since the repositories use the same ATC build.

The check goes into a clone of the repository you work in, the one with `atc_config.yaml` at its top, and not into the repository of your additions. After it, Git runs ATC on your requirement files, test cases, test procedures, and trace comments each time you commit. Git refuses a commit that has a mistake in one of them. The pull request build runs the same checks, so this setup saves you a failed build.

A developer needs these.

- Git on your computer, and a clone of the repository with an `atc_config.yaml` file at its top. `<clone-folder>` is the clone's folder. The clone is your own, in a folder of its own, since the setup writes the commit hook into the clone and your checkout changes its branch. Use a clone apart from those the kit reads, such as the one `cm-local.toml` lists under `clones`. [Computer](../Installation/Computer.md) installs Python and Git and makes the clone.
- The branch your work goes on, checked out. Developer Work on [Development](../User-Guide/cm-kit/Development.md) says under Branch Checkout how you learn its name, and gives the commands.
- A terminal at the top of the clone.
- The wheel folder on your computer or on a drive it reaches, made for your computer's system and Python version. `<atc-wheel-folder>` is that folder. The pipeline engineer makes it and gives you the path, or you make it yourself. See [Kits](../Installation/Kits.md), under ATC Wheel Folder.

ATC Files on [Development](../User-Guide/cm-kit/Development.md) is the page for the work itself. Refused Commit and Failed Run on [Change Control](../Troubleshooting/Change-Control.md) list the messages.

The install itself is the one [Kits](../Installation/Kits.md) gives under ATC. The steps below add what a developer needs beside it.

Do this on Bravo.

The pipeline engineer puts ATC's wheel folder on a share the developers reach, and tells them its path.

### ATC Install

Install ATC and your additions in `<atc-env>`, once for the computer. First see whether the computer has them. Run this command in a terminal with the kits' commands. See New Terminal on [Workspaces](../Installation/Workspaces.md).

PowerShell:

```powershell
atc-lab version
```

Git Bash:

```bash
atc-lab version
```

It shows the letters ATC and the version drawn large, then a line that ends with `ATC Version: <atc-build>`, the version of your build. Where it does, go on to Account Path. Where the command is not found, or the version is another, install ATC, then run the command again. See ATC on [Kits](../Installation/Kits.md).

### Account Path

Put the `Scripts` folder of `<atc-env>` on your account's path, once for the computer. Git runs the check at each commit, also a commit made from a program outside the terminal, such as an editor. Such a program reads your account's path, and skips the PowerShell profile. The command adds the folder only where the path lacks it.

PowerShell:

```powershell
$scripts = "<atc-env>\Scripts"
$user = [Environment]::GetEnvironmentVariable('Path', 'User')
if (($user -split ';') -notcontains $scripts) { [Environment]::SetEnvironmentVariable('Path', "$scripts;$user", 'User') }
```

Git Bash:

```bash
grep -qs '<atc-env>/Scripts' ~/.bashrc || echo 'export PATH="<atc-env>/Scripts:$PATH"' >> ~/.bashrc
```

The next prompt appears when the commands end. Each terminal and program you open after it has the folder on its path, and the terminal you are in stays as it was. Restart the editor you commit from. Run the command again and the path still has the folder once. A program started by another that was open before the command, such as a terminal inside an editor, keeps the path it started with until you restart the editor.

Windows puts your account's path after the computer's. So a program finds the environment's `python` only when the computer's path lacks a `python` of its own.

### ATC Output Kept Out Of Git

Open `.gitignore` at the top of the clone. Where it lacks the line `atc_output/`, add it, since ATC writes its output to that folder. Go to the clone first.

PowerShell:

```powershell
cd <clone-folder>
Add-Content .gitignore "atc_output/"
```

Git Bash:

```bash
cd <clone-folder>
echo "atc_output/" >> .gitignore
```

The next prompt appears when the command ends. `git status --short` then lists `.gitignore` as changed. Commit the file with your next change, so the other clones get the line.

### Hook File

Look for the file `.pre-commit-config.yaml` at the top of the clone, and open it where it is there.

| The file | What to do |
| --- | --- |
| Each entry under `repos` reads `repo: local`, and each hook under it `language: system` | Go on to install the commit check. Such a hook runs `atc-lab` from your environment, and works from the files on your computer |
| An entry names another repository, such as ATC's own hooks | Have the file replaced by one written as below, by a pull request. Such a hook clones that repository at the first commit, and needs a network that reaches it |
| The repository lacks the file | Make the file as below. You are the first developer to set up the check in this repository |

First see which types of file your repository has. Open `atc_config.yaml` and read the names under `adaption`. The file you make has one entry for each of these names that is there.

| Name under `adaption` | Entry |
| --- | --- |
| `requirements` | `validate requirements` |
| `test_cases` | `validate test cases` |
| `test_procedures` | `validate test procedures` |
| `source_code` | `validate source code traces` |
| `design_elements` | `validate design elements` |
| `manual_verifications` | `validate manual verifications` |
| `code_coverage_by_analysis` | `validate code coverage by analysis` |
| `interface_control_documents` | `validate interface control documents` |

Then make the file with these lines, and leave out the entry of each name that `atc_config.yaml` lacks. An entry is the lines from `- id` down to `always_run`. Its `entry` line ends with the name from the table. Commit the file with your next change, so each clone gets it.

```yaml
repos:
  - repo: local
    hooks:
      - id: atc-validate-requirements
        name: validate requirements
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type requirements
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-test-cases
        name: validate test cases
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type test_cases
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-test-procedures
        name: validate test procedures
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type test_procedures
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-source-code
        name: validate source code traces
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type source_code
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-design-elements
        name: validate design elements
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type design_elements
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-manual-verifications
        name: validate manual verifications
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type manual_verifications
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-coverage-by-analysis
        name: validate code coverage by analysis
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type code_coverage_by_analysis
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-interface-control-documents
        name: validate interface control documents
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type interface_control_documents
        language: system
        pass_filenames: false
        always_run: true
```

An entry for a name that `atc_config.yaml` lacks reads 0 files of that type, and ATC exits 0, so the check shows `Passed` all the same. Leave `test_results` and `code_coverage` under `adaption` out of the entries, since a build writes those files.

### Commit Check

Install the check in the clone. Git calls a program it runs before a commit a hook, and this command writes that hook.

PowerShell:

```powershell
pre-commit install
```

Git Bash:

```bash
pre-commit install
```

It shows `pre-commit installed at .git\hooks\pre-commit`.

### First Check Run

Run the checks once, ahead of a commit.

PowerShell:

```powershell
pre-commit run --all-files
```

Git Bash:

```bash
pre-commit run --all-files
```

It shows one line for each entry of the file, in the file's order, so count the lines against the entries. In a repository whose files are right, each line ends in `Passed`, and the command exits 0. A file with each entry that Hook File shows gives these lines, and a file with fewer entries gives fewer.

```text
validate requirements....................................................Passed
validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
validate design elements.................................................Passed
validate manual verifications............................................Passed
validate code coverage by analysis.......................................Passed
validate interface control documents.....................................Passed
```

## Pipeline Variables

ATC's own pipeline definition, with a single settings file, declares these variables. Change one in the file. A pipeline that extends the compliance stage takes these values from elsewhere. The stage takes the evidence store from the `evidence_store` line of the app's settings file. It takes ATC's wheel folder and the export folder from the `atcWheels` and `changeRequestExport` parameters of the repository's `cm-pipeline.yml`. See Compliance Stage on [Pipelines](Pipelines.md).

| Variable | Form | Value |
| --- | --- | --- |
| `agentPool` | Each form | The agent pool |
| `evidenceRoot` | Each form | The evidence store's folder, as the agent reaches it |
| `atcConfiguration` | Each form | The configuration file, `atc_config.yaml` |
| `atcOutput` | Each form | The folder the `output_directory` line of the configuration names, `atc_output` |
| `fetchLfs` | Each form | `true` to fetch the files kept with Git Large File Storage |
| `atcVenv` | Each form | The folder on the agent the build installs ATC into |
| `changeRequestExport` | Each form | Leave it `''` until the repository has an export folder, and the step that reads it then reads `skipped`. Once the requirements developer has put the folder in the repository, which is `requirements/cr-exports`, set the variable to that folder, and each build runs the conversion. A pipeline that extends the compliance stage sets the `changeRequestExport` parameter in `cm-pipeline.yml` in its place. See Requirement Files on [Change Requests](../User-Guide/cm-kit/Change-Requests.md). |
| `PYTHONPATH` | Each form | The checkout folder, so ATC finds a plugin the repository keeps of its own |
| `PYTHONUTF8` | Windows form | `1`, so ATC writes the check mark of its summary to the build's log |
| `CM_WORKSPACE` | Each form | The kit's workspace folder |
| `CM_ENV` | Wheel form | The folder the build installs the kit into. The Windows form installs the kit into `atcVenv` |

## Run Identity

The definition gives each ATC command the same identity, and ATC writes it into each export file.

| ATC option | Value in the build |
| --- | --- |
| `--branch` | `Build.SourceBranch` with `refs/heads/` taken off its start. A pull request's build has a branch of the form `refs/pull/<id>/merge` |
| `--build_id` | `Build.BuildId` |
| `--pipeline_id` | `System.DefinitionId`. The variable `Build.DefinitionId` is blank on Azure DevOps Server, and ATC needs a whole number |
| `--is_protected_branch` | Present when the branch has a policy that is enabled and blocks a merge |

The step named `Determine branch protection` reads the branch's policies from the server with the build's own token. A pull request's build records the branch as unprotected, since the branch policies apply to the branch, apart from the pull request's merge commit. A build of the integration branch records it as protected once the branch has a blocking policy. When the server refuses the request, the step fails the build, so each run records a value the step read.

## Store By Hand

To try the store before a pipeline exists, run the store script on the output of a run by hand, such as the one Run By Hand makes. Run it from the top of the clone, with the ATC environment active.

| Placeholder | Value |
| --- | --- |
| `<atc-package-folder>` | The folder your additions are installed in, which `<atc-env>\Scripts\python -c "import lab, os; print(os.path.dirname(lab.__file__))"` shows. See Pipeline File under ATC Pipeline |
| `<pipeline-name>` | A name you make up for the pipeline |
| `<branch>` | The branch you are on |

The script is a Bash script. On Windows, run it with the Bash that Git for Windows installs, by its full path, since the name `bash` alone can start another program there. Its Python steps run the Python that the `ATC_PYTHON` variable names, and `python3` when the variable is unset. A Windows environment names its Python `python.exe`, so in PowerShell set the variable to the environment's Python first, with `$env:ATC_PYTHON = (Get-Command python).Source -replace '\\', '/'`.

PowerShell:

```powershell
& 'C:\Program Files\Git\bin\bash.exe' <atc-package-folder>\evidence\store_evidence.sh --evidence-root <evidence-store> --evidence-output atc_output --source-repository <repository> --team-project <project> --definition-id 1 --definition-name <pipeline-name> --build-id hand-1 --build-number hand-1 --job-attempt 1 --job-status Succeeded --branch <branch> --commit-hash <sha> --is-protected-branch false --branch-protection unmeasured --atc-version <atc-build>
```

Git Bash:

```bash
bash <atc-package-folder>/evidence/store_evidence.sh --evidence-root <evidence-store> --evidence-output atc_output --source-repository <repository> --team-project <project> --definition-id 1 --definition-name <pipeline-name> --build-id hand-1 --build-number hand-1 --job-attempt 1 --job-status Succeeded --branch <branch> --commit-hash <sha> --is-protected-branch false --branch-protection unmeasured --atc-version <atc-build>
```

`--build-id` and `--definition-id` are the values the ATC run had after `-i` and `-p`. `<repository>` and `<project>` are the names on the server. `<sha>` is the commit's id, which `git rev-parse HEAD` shows, and `<atc-build>` is the version `atc-lab version` shows. On Windows, write `<evidence-store>` with forward slashes. The script shows lines like these, with your paths and counts.

```text
evidence root: <evidence-store>
evidence storage: ntfs on C:, local to this build agent, so it is backed up only if this agent disk is backed up
run record written: <evidence-store>/<repository>/<project>/1/hand-1\run.json
files recorded: 29
bytes recorded: 426177
job status: Succeeded
job attempt: 1
address: <project>/1/hand-1
files stored: 29
```

A collect then loads the run as a build named `hand-1`, and `cm pipeline runs --verify` reads it `intact`.

The additions also have a script that works out each stored file's checksum again and compares the build and the pipeline in each export file with the folder's path. Run it with the Python of ATC's environment too.

PowerShell:

```powershell
<atc-env>\Scripts\python -m lab.verify.verify_evidence_set <evidence-store>\<repository>\<project>\1\hand-1
```

Git Bash:

```bash
<atc-env>/Scripts/python -m lab.verify.verify_evidence_set <evidence-store>/<repository>/<project>/1/hand-1
```

It exits 0 for a run that matches its record. It exits 1 and shows a line that starts `disagrees:` for an export file whose build differs from the folder's, which is what a stored set of mixed runs gives.

On Windows, the script exits 1 for a run that matches its record. It compares the folder's paths, written with backslashes, with the record's, written with forward slashes. So it lists each file twice, as matching and as `unlisted`, under `digests`. A `digests` line whose two counts are the same, as the only fault listed, is a run that matches its record. `cm pipeline runs --verify` checks the same checksums and reads the run `intact`.

```text
digests    29 of 29 files match, 29 unlisted
           unlisted: <project>\hand-1\artifacts\DESIGN_ELEMENTS\DESIGN_ELEMENTS.sdd.json
identity   pipeline_id 1 and build_id hand-1 match the address in 16 of 16 exports, 4 empty, 0 disagree
artifact   not checked, no build artifact supplied
```

To compare a build's artifact with the stored run, download the artifact from the build's page on the server, and give its folder after `--artifact`. `<artifact-folder>` is the folder you saved the artifact in. This is the one check that shows the files a person downloaded from the build are the files the store has.

PowerShell:

```powershell
<atc-env>\Scripts\python -m lab.verify.verify_evidence_set <evidence-store>\<repository>\<project>\1\hand-1 --artifact <artifact-folder>
```

Git Bash:

```bash
<atc-env>/Scripts/python -m lab.verify.verify_evidence_set <evidence-store>/<repository>/<project>/1/hand-1 --artifact <artifact-folder>
```

The `artifact` line then compares each file of the artifact with the checksum the run recorded, in place of `not checked`. The check finds a file changed by accident, a damaged file, and a copy that stopped part way. The permissions on the store's root are what guard against a change made on purpose.

ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) lists the store script's exit codes and its messages.

## Log Of A Good Build

Read the build's log step by step. `<id>` is the pull request's id, and `<work-item>` is the Feature's id.

| Step | Form | Log of a good build |
| --- | --- | --- |
| `Assert git is present` | Each form | `git version` and the version. In the Windows form, then `bash:` and the path of the `bash.exe` Git for Windows installs |
| `Assert the wheel folder is named` | Each form | The names of the wheel files |
| `Install ATC and the additions package` | Each form | `additions package:` and `ATC build:` with each wheel's filename, then `installed, and listed the wheels` where the step installed, or `installed already` where the wheels match the last install. Then a line that ends with `ATC Version:` and the version of your build, such as `6.14.0+local.1`, then the last line of your additions' install, which in this page's example reads `additions scripts:` and a folder |
| `Determine branch protection` | Each form | `policy lookup HTTP status: 200` |
| `Link the pull request to its change` | Each form | `Pull request <id> linked to <work-item> (Feature)`, or `Pull request <id> is linked to <work-item> already` where a person or a build before it linked it first |
| `Validate the configuration` | Each form | `Issues to address: 0` |
| `Adapt artifacts` | Each form | One `discovered` line for a plugin, with the count of files it found |
| `Build trace metrics, reports, and quality gates` | Each form | A line that ends `quality gate passed!` for each gate, then `Added the commit to` and a count of CSV reports |
| `Post the gate outcome to the pull request` | Each form | The pull request shows a status named `atc/quality-gates` |
| `Store the evidence in a directory` | Each form | `run record written:` and a path, then `job status:`, `address:`, and `files stored:` |
| `Publish the evidence set` | Each form | The build has an artifact named `atc-evidence` |

The steps from the status post to the publish step also run when a quality gate fails, so a failed run's evidence is stored too.

## Hook Configuration

The file `.pre-commit-config.yaml` is a file of the repository. Once a developer committed it, each clone has the same checks. A repository that ATC was added to can still lack the file, and the first developer to set up the check makes it. See Developer Computers.

Each entry is one check. Its `entry` line is the command the check runs, which is `atc-lab adapt` for one type of file. ATC's word for reading one type of file and checking it is adapt. `language: system` makes `pre-commit` run the `atc-lab` on your computer, so it works from the packages already there. `always_run: true` and `pass_filenames: false` make each check read the whole repository on each commit, because ATC checks a file against the others. `pre-commit run --all-files` reads the files as they are in your folder.

The checks run with `PYTHONPATH` unset, also in a repository whose `atc_config.yaml` names report plugins of its own, since `adapt` skips the report plugins. The `validate` and `post_build` commands need the variable. See Failed Run on [Change Control](../Troubleshooting/Change-Control.md).

The `id` and the `name` are yours to word. The `id` is the name you give `pre-commit run` to run one check, and the `name` is the text at the start of the check's line. The text after `--artifact_type` is ATC's name for the type, which [ATC Artifacts](../Reference/ATC-Artifacts.md) lists under File Types with what each type is.

When your repository gets a type of file it did not have, such as its first design element, add the type's entry to the hook file in the change that adds the type to `atc_config.yaml`. For a type that `atc_config.yaml` lacks, ATC shows `There appear to be no plugins configured for` and the type's name, and exits 0.

## After A Restart

Each terminal you open after Account Path has ATC through your account's path, and the profile functions give it too. See Kit Commands on [Kits](../Installation/Kits.md). Also set `PYTHONUTF8`, so that `validate` can show the check mark in its summary.

PowerShell:

```powershell
$env:PYTHONUTF8 = '1'
atc-lab version
```

Git Bash:

```bash
export PYTHONUTF8=1
atc-lab version
```

The last line ends with `ATC Version:` and your `<atc-build>`. Where `atc-lab` is not found, or the version is the release's, install ATC again. See Developer Computers, under ATC Install.

## Examples

On the development computer, the steps ran in the system's clone, `C:\cm\projects\CM-System`, on `DevMaster`, with `<atc-env>` as `C:\cm\env\atc-env`. That clone is the one the settings file's `clone` line names, and it had the commit check installed already. `git status --short` ended at the next prompt after each step.

`atc-lab version` ended with `ATC Version: 6.13.0+local.2`. `validate` ended with `Issues to address: 0` and `Plugins configured: 13`. `pre_build` found the repository's files, and skipped the design elements folder, which held 0 files.

```text
INFO: Plugin 'Markdown design elements' discovered 0 DESIGN_ELEMENTS artifact file(s) in ['./design_elements'].
WARNING: The 'Markdown design elements' plugin did not extract any artifacts. Skipping it
INFO: Plugin 'Markdown high level requirements' discovered 2 REQUIREMENTS artifact file(s) in ['./high_level_requirements'].
INFO: Plugin 'Markdown low level requirements' discovered 1 REQUIREMENTS artifact file(s) in ['./low_level_requirements'].
INFO: Plugin 'Python trace comments' discovered 3 SOURCE_CODE artifact file(s) in ['./src'].
INFO: Plugin 'Markdown test cases' discovered 1 TEST_CASES artifact file(s) in ['./test_cases'].
INFO: Plugin 'JSON test procedures' discovered 1 TEST_PROCEDURES artifact file(s) in ['./test_procedures'].
```

`post_build` passed each gate, with 0 files in `test_results`, and exited 0. The LFS check with `python` alone stopped with `No module named 'lab'`, since the kits' path line of that time put cm-kit's Python first. With the Python of ATC's environment it showed `lfs pointers   0 of 28 files are Git LFS pointers` and exited 0. The clone had an `atc_output` folder from a run by hand before this one, which ATC added to, so the folder was deleted after the run. See Run By Hand.

The clone's hook file has entries for `requirements`, `test_cases`, `test_procedures`, `source_code`, and `design_elements`, the types under `adaption` that developers write. `pre-commit run --all-files` showed a line for each, and exited 0.

```text
validate requirements....................................................Passed
validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
validate design elements.................................................Passed
```

For Check, the line `` - `Verification Method` Test `` was deleted from `high_level_requirements\TST-0001.req.md`, and the file was staged and committed. The check refused the commit, `git commit` exited 1, and the last commit stayed as it was. `git restore --staged --worktree` put the file back.

```text
validate requirements....................................................Failed
- hook id: atc-validate-requirements
- exit code: 1
ERROR:   - Requirement TST-0001 => ATCVR-REQ-0011: Missing or Invalid Verification Method.
ERROR:   - Requirement TST-0001 => ATCVR-REQ-0012: Missing Verification Method Rationale.
CRITICAL: One or more plugins had validation failures that were not skipped. Exiting.
```

ATC Runs ran in the system workspace. The dry run and the collect each read 70 runs, 15 of them absent from the store, and counted 52 of another project. `cm pipeline runs --verify` listed 70 runs, each `intact`, and exited 0.

```text
Collect ATC runs, 2026-11-14T16:17:41Z
Dry run: nothing written
Read: 70
New: 15
Already loaded: 55
Another project's: 52
Skipped: none
```

Account Path ran on the development computer's account, with `<atc-env>` as `C:\cm\env\atc-env`. The account's path then began with `C:\cm\env\atc-env\Scripts`. Run a second time, the command left the path as it was, with the folder in it once.

Before the command, a commit in the `Proto` clone from a terminal whose path lacked the environment showed ``Executable `atc-lab` not found`` under each check. After it, Windows Explorer started a command file, as a program started outside the terminal. `where atc-lab` in it found `C:\cm\env\atc-env\Scripts\atc-lab.exe`, and `where python` found `C:\Python314\python.exe` first, from the computer's path. The command file staged a requirement file with its `Verification Method` line deleted and committed it. The check refused the commit, and `git commit` exited 1.

```text
validate requirements....................................................Failed
- hook id: atc-validate-requirements
- exit code: 1
ERROR:   - Requirement d2d-hlr-1 => ATCVR-REQ-0011: Missing or Invalid Verification Method.
ERROR:   - Requirement d2d-hlr-1 => ATCVR-REQ-0012: Missing Verification Method Rationale.
CRITICAL: One or more plugins had validation failures that were not skipped. Exiting.
validate test cases......................................................Passed
```

Store By Hand ran in the `Proto` clone, on a branch at commit `fbb1ac5d`, into the system's evidence store, `C:/cm/evidence`. The clone had an `atc_output` folder from a run before this one, so it was deleted first, and `pre_build` and `post_build` ran again. The store script wrote the run under `Proto/Proto/1/hand-1` and showed `files stored: 29`. The check script showed `29 of 29 files match, 29 unlisted` and exited 1, in Windows PowerShell and in Git Bash. A collect in the `Proto` project's workspace loaded the run as a build named `hand-1`, and `cm pipeline runs --verify` read it `intact` and exited 0.

```text
Stored at             Repository  Build   Branch               Commit    Result  ATC version     Files  Evidence
2026-11-14T21:23:28Z  Proto       hand-1  deploy-note          fbb1ac5d  passed  6.13.0+local.2  29     intact
```

### First Setup Of A Repository

The steps from Feature Branch through Settings File ran on the repository `legacy-converted` of the project `Proto`, which had an `atc_config.yaml` from its import, and whose ATC pipeline was still to make. The work was in Git Bash, with `validate` also in PowerShell, in the clone `C:\cm\projects\legacy-converted`.

Feature 3872 and its branch came first. `mkdir -p` ended at the next prompt, since each folder was there, and `test_results` was made. The ignore line went into a `.gitignore` the step made. The configuration got the example's `metadata` and `command_data` lines, with `branch` and `is_protected_branch` taken out, and the `generic.custom` section. In Git Bash, `validate` stopped with a traceback that ended in `encodings\cp1252.py`, and with `PYTHONUTF8` set it passed.

```text
  [generic.custom]
    ... Plugin 'ADO gate status' configured

  Issues to address: 0
  Plugins configured: 10
```

`git status --short` listed `A  .gitignore` and `M  atc_config.yaml`. Pull request 1535 passed its build and was completed.

For the ATC pipeline, Feature 3873 and its branch came from the integration branch after that merge. The copy of the definition ended at the next prompt. The trigger was set to `master`, `atcVenv` to the repository's own folder, and `evidenceRoot` to `C:\cm\evidence`. The kit's steps, the gate, and the evidence step went in where the page puts them. The settings file's line for the repository's build named `legacy-converted ATC build`, and its copy went to the clone with the path lines taken out. `cm pipeline create` with `--file azure-pipelines-atc-windows.yml` read each row `absent`, then with `--write` each row `added`. `cm-token` was set as a secret and `atcWheels` as `C:\cm\kits\atc-wheels`. `cm pipeline policies --write` added the ATC build's requirement, and read the pull request build's requirement as `not stated`.

```text
legacy-converted  Build legacy-converted ATC build           added
legacy-converted  Build legacy-converted pull request build  not stated  policy 966
legacy-converted  Gate step                                     absent      no /azure-pipelines-atc-windows.yml on master
```

The pull request's first build, 2179, installed ATC and the kit, then failed at `Link the pull request to its change`. The settings file names `ADO_PAT` on its `token_variable` line, and the `env` blocks still set `CM_TOKEN`.

```text
Environment variable ADO_PAT is not set
##[error]PowerShell exited with code '1'.
```

With `ADO_PAT` in place of `CM_TOKEN` in each `env` block, build 2181 passed. Its link step showed `Pull request 1536 is linked to 3873 already`, since the pull request was opened with the Feature linked, and `validate` showed `Issues to address: 0`. The pull request was completed, and the policy check then read the `Gate step` row `present`. Once the pull request build's requirement was deleted, the check showed the ATC build alone and exited 0.

The first build of the integration branch after the merge, 2183, stopped at the gate. The two commits of the repository's import lacked an approved change, and the project's control change for the repository was still to record. See Control Change on [Governance](../User-Guide/cm-kit/Governance.md).

The workspace's settings file had an `[atc]` line with `evidence_store` and `requirements` under it already, so Settings File left it as it was. `cat settings.toml` and `Get-Content settings.toml` each showed the section.

## Check

`validate` ends with `Issues to address: 0`, each `discovered` line counts the files of its folder, and `post_build` passes each gate with exit code 0.

On Bravo, open the pull request of the ATC pipeline. Its build's log has these lines.

| Step | Line |
| --- | --- |
| `Install ATC and the additions package` | `ATC Version:` with your build's version |
| `Determine branch protection` | `policy lookup HTTP status: 200` |
| The link step | `Pull request <id> linked to <work-item> (Feature)` |
| `Validate the configuration` | `Issues to address: 0` |
| Each quality gate | `quality gate passed!` |
| `Store the evidence in a directory` | `run record written:` with `files stored:` |

The pull request shows a status named `atc/quality-gates`, and the build has an artifact named `atc-evidence`. Complete the pull request. The build of the integration branch runs the gate step with the commit's row `authorized`, and has the artifact `cm-evidence` too. `cm pipeline runs --verify` lists both builds with `intact`.

Prove that the check refuses a bad commit. `<requirement-file>` is the path of a requirement file in your repository, which is a file whose name ends in `.req.md`.

Open `<requirement-file>` in an editor, delete one line that starts with `` - `Verification Method` ``, and save the file. Then stage the file and commit. Name `.gitignore` and `.pre-commit-config.yaml` in the same `git add` when the setup changed them, so that each change in your folder is staged. The paragraphs after the output say what `pre-commit` does with a change you did not stage.

PowerShell:

```powershell
git add <requirement-file>
git commit -m "Try the commit check"
```

Git Bash:

```bash
git add <requirement-file>
git commit -m "Try the commit check"
```

Git shows the check that failed, then ATC's lines, and stops before the commit. The lines that matter are these. ATC shows the date and the time before each of its lines, and the whole path of your file. It also shows lines marked `DEBUG` and many marked `INFO`, which describe its work. The requirement it names is the one whose line you deleted.

```text
validate requirements....................................................Failed
- hook id: atc-validate-requirements
- exit code: 1

ERROR: Validation Error(s) in Requirements File at <requirement-file>:
ERROR:   - Requirement CR1001-HLR-1 => ATCVR-REQ-0011: Missing or Invalid Verification Method.
ERROR:   - Requirement CR1001-HLR-1 => ATCVR-REQ-0012: Missing Verification Method Rationale.
CRITICAL: One or more plugins had validation failures that were not skipped. Exiting.

validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
```

Your output has a line for each other entry of your hook file too, under these.

`git commit` exits 1, and the newest commit in `git log` is the one before `Try the commit check`. Your change is still staged.

The checks read what you staged. Where your folder also has changes you did not stage, `pre-commit` sets them aside while the checks run and puts them back after. It shows `[WARNING] Unstaged files detected.` and `[INFO] Stashing unstaged files to`, then a file's path, above the checks. Below them it shows `[INFO] Restored changes from` and the same path. The file is a patch with your changes in it. `pre-commit` writes it to the folder `.cache\pre-commit` in your home folder. `git status --short` then lists the files you had not staged as it did before the commit.

Where `pre-commit` shows `[WARNING] Stashed changes conflicted with hook auto-fixes... Rolling back fixes...` in place of `Restored changes from`, it could not read the patch file back, and its `pre-commit.log` in the same folder reads `can't open patch`. The changes you did not stage are then gone from your folder. Make them again, the `.gitignore` line of the setup among them. The Troubleshooting table has the row. Staging each changed file before a commit keeps the changes out of the stash. See the start of this section.

Once `pre-commit` showed `Restored changes from`, it is done with the patch file. Delete the files whose names start with `patch` that the folder still has. Leave the folder's other files, which `pre-commit` uses.

Put the requirement file back as it was.

PowerShell:

```powershell
git restore --staged --worktree <requirement-file>
```

Git Bash:

```bash
git restore --staged --worktree <requirement-file>
```

`git status --short` does not list the file. Your next commit shows `Passed` for each check, and Git records it.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `atc-lab: command not found`, or `atc-lab is not recognized` | ATC's environment is not on your account's path, and the terminal lacks the profile functions | Do Account Path, or load your profile. See Kit Commands on [Kits](../Installation/Kits.md). |
| `UnicodeEncodeError`, then `charmap`, from `validate` in Windows PowerShell | The output goes through a pipe or into a file with `PYTHONUTF8` unset | Set `$env:PYTHONUTF8 = '1'` and run it again |
| A traceback that ends in `encodings\cp1252.py`, from `validate` in Git Bash | Git Bash has `PYTHONUTF8` unset | Run `export PYTHONUTF8=1` and run it again |
| A name, then `is not set, and Credential Manager has no`, from the step `Link the pull request to its change` | The settings file's `token_variable` line names another variable than the `env` blocks set | Write the line's name in place of `CM_TOKEN` in each `env` block |
| `Configuration file not found:` and a path | The terminal is in another folder than the top of the clone | Run from the top of the clone |
| `unrecognized plugin_id` and a name that starts with `lab.` | The additions are missing from ATC's environment | Install them. See [Kits](../Installation/Kits.md). |
| `did not extract any artifacts. Skipping it` for a folder that has files | The folder in `directory_paths` is mistyped, or the terminal is below the top of the clone | Correct the folder, and run from the top |
| `is less than the configured threshold`, then `One or more quality gates failed their checks` | A quality gate failed | Failed Run on [Change Control](../Troubleshooting/Change-Control.md) says what each gate asks for |
| `FAIL: the pipeline variable atcWheels does not name a folder on this agent` | The pipeline's `atcWheels` value is blank, or the path is wrong | For a pipeline that extends the compliance stage, correct the `atcWheels` parameter in the repository's `cm-pipeline.yml`. With a single settings file, set the variable on the pipeline |
| `No matching distribution found for` and a package's name, in `Install ATC and the additions package` | A wheel is missing from ATC's wheel folder on the agent | Copy the whole folder to the agent again |
| `No matching distribution found for python-tds`, in `Install the kit from the wheel folder` | cm-kit's wheel folder on the agent lacks the wheel of `python-tds` | Download it into that folder. See [Kits](../Installation/Kits.md). |
| `The build identity was refused by the policy API, HTTP 401`, or `HTTP 403` | The build service cannot read the repository's policies | Give the project's build service Read on the repository |
| `Could not record the quality gate outcome` with `403` and `TF401027` | The build service lacks `Contribute to pull requests` | Run `cm project setup --write`, then queue the build again. See [Server Project](Server-Project.md). |
| `The evidence root does not exist:` and a path | The evidence store's folder is not on the agent, or is a path that leaves out the drive | Make the folder. For a pipeline that extends the compliance stage, correct the `evidence_store` line of the app's settings file to a full path, and write the stage again. With a single settings file, correct `evidenceRoot` |
| `The evidence root is not writable by this account:` and a path | The agent's service account cannot write to the folder | Give the account Modify on the folder |
| `The stored set holds 2 exports folders, so it mixes runs` | The agent kept `atc_output` from an earlier build | Add `clean: true` to the checkout step |
| `Flagged commits beneath it:` at the gate, in the first build of the integration branch, with a row that reads `unauthorized` | The branch has commits pushed outside a pull request, and the decisions file is still to come | Record the control day, and bring the decisions to the builds. See [Pipelines](Pipelines.md). |
| The integration branch's build stays idle after a merge | The pipeline lacks a `trigger` line, or the line does not name the integration branch as the server spells it | Run `cm pipeline create --branch <integration-branch> --file azure-pipelines-atc-windows.yml`, and with `--write` where `Trigger from the file` reads `absent` |
| `No matching distribution found for` and a package's name | A wheel is missing from `<atc-wheel-folder>`, or the folder was made for another operating system or Python version | Use the folder made for this computer, and check it. See ATC Wheel Folder on [Kits](../Installation/Kits.md). |
| `git is not installed or not on the path` | ATC reads the commit with Git | Install Git, or open a terminal that finds it |
| `The pipeline ID 'abc' is not a whole number` | The value after `-p` is not a whole number | Type `-p 1` for a run by hand |
| `the filter` and an expression, then `does not parse` | ATC cannot read a report's `applied_filter` | Write the filter. See Reports on [ATC Configuration](../Reference/ATC-Configuration.md). |
| A message from `atc-lab` about a file, before ATC starts, such as a test procedure named apart from its test method | The repository has ATC files already, and one of them breaks a rule the additions check | A developer puts the file right. See Refused Commit on [Change Control](../Troubleshooting/Change-Control.md). The first build passes once the files are right |
| `FAIL: git is not on PATH` | Git is off the path of the agent's account | Install Git for the account the agent runs as |
| `has no atc-` and a wheel's name, in the step `Install ATC and the additions package` | The wheel folder lacks the build of ATC the additions name in `lab/ATC_BUILD` | Copy your build's wheel into the folder. See Put The New Build On The Agent. |
| `The policy configuration route is absent on this server, HTTP 404` | The server does not answer the request for branch policies | Tell the people who keep the server. The build fails until the server answers |
| `The run address is already occupied:` and an address | The evidence store has a run of this build already | Leave the stored run as it is. A build has an identifier of its own, so look for a run that was copied into the store by hand under this build's address |
| `The set states an identifier ATC invents when no pipeline supplies one` | An ATC command ran with `--build_id` or `--pipeline_id` left off | Restore the options in the definition from the copy the additions install |
| `Issues to address:` with a count above 0 | The configuration has an issue | Run `validate` on your own computer. See ATC Configuration. |
| `One or more quality gates failed their checks` | A quality gate failed | The developer fixes the finding. Failed Run on [Change Control](../Troubleshooting/Change-Control.md) says how |
| `is not on <integration-branch> in the store` at the gate's step, in a build you queued by hand | The build is on another branch than the integration branch, apart from any pull request. Its ATC run is stored all the same. The gate stopped before its evidence, so the step that keeps the evidence is skipped | Queue the build on the integration branch |
| A message of the kit's install, link, or gate step | The kit's wheel is missing from `<wheel-folder>`, `settings.toml` is missing from the top of the repository, or the token in `cm-token` is refused | [Pipelines](Pipelines.md) lists these messages |
| A message of the install, from `pip` or `py` | The install did not finish | [Kits](../Installation/Kits.md) lists its messages under Troubleshooting |
| `ModuleNotFoundError: No module named 'atc'`, under the `atc` program of another folder | Another environment's `atc` is ahead of ATC's on your account's path, and the terminal lacks the profile functions | Load your profile, so `atc` runs from `<atc-env>`. See Kit Commands on [Kits](../Installation/Kits.md). For a commit from an editor, put `<atc-env>\Scripts` first on your account's path. See Account Path. |
| `atc-lab: command not found`, or `The term 'atc-lab' is not recognized` | The terminal lacks the profile functions, and ATC's folder is not on your account's path | Load your profile. See Kit Commands on [Kits](../Installation/Kits.md). |
| `WARNING: GitCommandError: Unable to extract author information`, then `has only` and a count of lines, during a check | The requirement's lines are not committed yet, so Git lacks an author for them | Leave it. The check goes on and reports the file's own faults |
| ``Executable `atc-lab` not found``, under each check of a commit | Git ran the hook in a terminal or a program whose path lacks the environment's folder | In a terminal, run the commands under After A Restart. For an editor, run the command under Account Path and restart the editor |
| `git is not installed or not on the path` | Git is off the terminal's path | Install Git, or open a terminal that has it |
| `.pre-commit-config.yaml is not a file` | You ran `pre-commit` outside the top of the clone, or the repository lacks the hook configuration | Go to the top of the clone, or make the file. See Developer Computers. |
| `No .pre-commit-config.yaml file was found`, at a commit | The hook is installed and the branch you are on lacks the hook configuration | Make the file, or bring it from the integration branch. See Developer Computers. |
| The commit in the Check section is recorded | The hook is not installed in this clone | Take the commit back with `git reset --soft HEAD~1`, put the file back, and run `pre-commit install`. See the Check section. |
| `[WARNING] Stashed changes conflicted with hook auto-fixes... Rolling back fixes...`, after a refused commit, and a change you did not stage is gone from your folder | `pre-commit` set the changes you did not stage aside in a patch file and could not read the file back when the checks ended | Make the changes again. Before the next commit, stage every changed file, so each change goes into the commit |
