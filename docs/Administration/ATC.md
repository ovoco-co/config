# ATC

Set ATC up in each domain. ATC reads a repository's requirement files, design files, code, tests, and test results, and checks the trace between them against quality gates. The additions are this program's own commands and plugins around ATC, such as `atc-lab`, which runs ATC, and the store step, which keeps each run in the evidence store. On Bravo, the pull request build runs ATC with the kit's steps, and the configuration management lead collects the runs. On Alpha, ATC's change request converter turns the customer's change request export into requirement files. The pipeline engineer does this, with the lead, after [Pipelines](Pipelines.md), with ATC installed. See [Kit Installs](Kit-Installs.md).

## Each Repository

Each repository that runs ATC has its own `atc_config.yaml`, its own ATC pipeline, and its own ATC environment on the agent. Do the Bravo steps once for each such repository, in its filled copy of this page. The evidence store serves each repository, and keeps each one's runs apart. See [Filled Manuals](Filled-Manuals.md).

## Prerequisites

- A terminal set up for the kits, with ATC's environment on the path. See [Workspaces](Workspaces.md). In PowerShell, also set `$env:PYTHONUTF8 = '1'`, so ATC can write the check mark of its summary.
- The repository's clone, `<clone-folder>`, with `Contribute` and `Create branch` on the repository.
- The names of the folders the developers keep, or plan to keep, their requirement files, design files, code, and test files in.
- On Bravo, the pull request build from [Pipelines](Pipelines.md), and the evidence store's path, `<evidence-store>`, as the agent reaches it.

## Steps

### Make A Feature And A Branch For ATC (A/B)

Make a Feature for this work and a branch named by its id from the integration branch. See Make A Feature And A Branch on [Pipelines](Pipelines.md). Run each later command from the top of the clone, since ATC reads its folders and the commit from the folder it runs in.

### Make The ATC Folders (A/B)

Make the folders that are missing. These are the folders the example configuration reads. Keep the names your repository has, and write them in the configuration. Git keeps no empty folder, so a folder reaches the server with its first file.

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

Bash:

```bash
mkdir -p high_level_requirements low_level_requirements design_elements source_code test_cases test_procedures test_results
```

PowerShell lists the folders it made. Bash prints no line.

### Write The ATC Configuration (A/B)

Make `atc_config.yaml` at the top of the clone. Copy the example under Complete Example on [ATC Configuration](../Reference/ATC-Configuration.md) into it, and change these lines. Keep the entry of each artifact type the developers keep files of, and remove the entry of a type they will not write. Where the repository has an `atc_config.yaml` already, bring its `metadata`, `command_data`, and `generic.custom` sections to the example's form, and leave `build_id`, `pipeline_id`, and `branch` out of `command_data`, since the command line gives them.

| Line | Value to type |
| --- | --- |
| `project` | The project's name. ATC writes each run under a folder of this name |
| `team` | A short name for the team. ATC starts each export file's name with it, so choose it once |
| Each `directory_paths` | The folder in your repository, written from the top of the clone, as in `./source_code` |
| `filename_regex` and `function_regex` under `source_code` | The patterns for your language. The example's are for C# |
| `allowable_tags` | The tags your developers write in their trace comments and test files |

### Add The Output Folder To The Ignore File (A/B)

Add ATC's output folder to `.gitignore`, so a run's output stays out of a commit.

PowerShell:

```powershell
Add-Content .gitignore 'atc_output/'
```

Bash:

```bash
echo 'atc_output/' >> .gitignore
```

The command prints no line.

### Check The Configuration (A/B)

Check the configuration with `validate`, which runs first in each build. `<branch>` is the branch you are on, `hand-1` a build identifier you make up for a run by hand, and `1` the pipeline's identifier, a whole number. `PYTHONPATH` lets ATC find a report plugin the repository keeps of its own.

PowerShell:

```powershell
$env:PYTHONPATH = "$PWD"
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 validate
```

Bash:

```bash
export PYTHONPATH="$PWD"
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 validate
```

ATC prints a summary with a check mark beside each quality gate and each plugin, and ends with `Issues to address: 0`. `validate` reads the file and does not look for the folders, so a mistyped folder passes here and shows under Run ATC By Hand.

### Run ATC By Hand (A/B)

Read the files that are there, then work out the trace measures, write the reports, and check the quality gates. `--skip_publish` keeps the measures off a metrics service.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 pre_build
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 post_build --skip_publish
$LASTEXITCODE
```

Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 pre_build
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 post_build --skip_publish
echo $?
```

`pre_build` prints one `discovered` line for a plugin, with the count of files it found. The lines read like these, with your folders and counts.

```text
INFO: Plugin 'Markdown design elements' discovered 1 DESIGN_ELEMENTS artifact file(s) in ['./design_elements'].
INFO: Plugin 'Markdown high level requirements' discovered 1 REQUIREMENTS artifact file(s) in ['./high_level_requirements'].
INFO: Plugin 'CSharp trace comments' discovered 1 SOURCE_CODE artifact file(s) in ['./source_code'].
INFO: Plugin 'Markdown test cases' discovered 2 TEST_CASES artifact file(s) in ['./test_cases'].
```

`pre_build` ends with `Finished adapting pre-build artifacts.` The warnings that start `There appear to be no plugins configured for` name the artifact types the configuration leaves out, and ATC goes on past them. For a folder that is empty, missing, or mistyped, it prints `did not extract any artifacts. Skipping it` and still exits 0, so compare each count with the files the folder has. `post_build` prints a line that ends `quality gate passed!` for each gate, then a line from `atc-lab`, then the exit code.

```text
INFO: The unique ID quality gate passed!
INFO: The orphan count quality gate passed!
INFO: The ALL tests passing percentage quality gate passed!
Added the commit to 1 CSV reports.
0
```

With no file in `test_results`, ATC prints `found zero total tests for specified type ALL` above the last gate's line, and the gate passes. The run's output is under `atc_output`. Delete that folder before another run by hand, since ATC adds a run and removes no earlier one.

### Bring The Configuration In By A Pull Request (A/B)

Commit `atc_config.yaml`, `.gitignore`, and the folders that have files, push the branch, and open a pull request into the integration branch, with these files in place of the pipeline file. See Send The Branch To The Server and Open And Complete The Pull Request on [Pipelines](Pipelines.md). The ATC pipeline below starts from a branch made after this pull request completes, so it has `atc_config.yaml` to validate.

Add `atc_config.yaml` and `.gitignore`, then list what Git sees, and add each folder the list names, since a folder with a file shows there and an empty one does not.

PowerShell:

```powershell
git add atc_config.yaml .gitignore
git status --short
```

Bash:

```bash
git add atc_config.yaml .gitignore
git status --short
```

Git lists `atc_config.yaml` and `.gitignore` with `A`, and each folder with a file with `??`. Add those folders by name with `git add`, then commit and push.

PowerShell:

```powershell
git commit -m "Add the ATC configuration (<id>)"
git push -u origin <id>
```

Bash:

```bash
git commit -m "Add the ATC configuration (<id>)"
git push -u origin <id>
```

Git prints the branch it pushed.

### Add The Converter To The Configuration (A)

On Alpha, the requirements developer turns each change request export into requirement files with ATC's converter. Add it to `atc_config.yaml` of the repository the conversion runs in, at the end of the file. Where the file has a `generic:` line with `custom:` under it, add the lines from `- name` on under that `custom:` line instead. `<requirement-id-pattern>` is a regular expression for the identifiers of the requirement files the change requests trace to, such as `SRS-\\d{4}`, and `<unallocated-id-pattern>` one for a reference that has no number yet, such as `SRS-NEW\\b`.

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

Bring the change in by a pull request as above. The requirements developer then runs the converter for each export. See [Write Requirement Files From A Change Request Export](../Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md). The requirement tracing is on Bravo, and the way the requirement files reach Bravo's repository is the configuration management lead's to name.

### Run The Model Pull (A)

Pull the solution model ATC reads. No kit has these commands yet.

### Make The Evidence Store's Folder (B)

On the agent, make the evidence store's folder, and give the agent's service account write access to it. ATC's store step makes no folder, so a mistyped path fails the build.

PowerShell:

```powershell
New-Item -ItemType Directory -Path <evidence-store> -Force
```

Bash:

```bash
mkdir -p <evidence-store>
```

PowerShell lists the folder. Bash prints no line. Give the service account Modify on the folder's Properties, Security tab.

### Copy The ATC Pipeline (B)

Make a Feature and a branch for the ATC pipeline once the configuration's pull request completed, as above. Then print the folder the additions are installed in, and copy the Windows pipeline definition from its `pipeline` folder to the top of the clone.

PowerShell:

```powershell
$lab = python -c "import lab, os; print(os.path.dirname(lab.__file__))"
Copy-Item "$lab\pipeline\azure-pipelines-atc-windows.yml" .
```

Bash:

```bash
lab=$(python -c "import lab, os; print(os.path.dirname(lab.__file__))")
cp "$lab/pipeline/azure-pipelines-atc-windows.yml" .
```

The commands print no line.

### Edit The ATC Pipeline (B)

Open `azure-pipelines-atc-windows.yml` and change these lines. A variable the file declares wins over one of the same name set on the server, so change them in the file.

| Line | Change |
| --- | --- |
| The branch names under `trigger` | Keep the integration branch alone. A merge into it then starts a build of it, which runs the kit's gate |
| `agentPool` under `variables` | The agent pool's name |
| `evidenceRoot` under `variables` | `<evidence-store>`, as a full path, so each agent stores the runs in one place |
| `atcVenv` under `variables` | `$(Agent.HomeDirectory)\<repository>-atc-venv`, a folder of its own for the repository, so two pipelines on one agent do not install over each other |
| `fetchLfs` under `variables` | `true` for a repository that keeps files with Git Large File Storage |
| The `checkout` step | Add `clean: true` under `- checkout: self`, so a build starts with an empty `atc_output` folder |

Add `CM_WORKSPACE: $(Build.SourcesDirectory)` under `variables`. Then add the kit's install step and link step after the step named `Determine branch protection` and before the step named `Validate the configuration`. `<wheel-folder>` is cm-kit's wheel folder on the agent. The install step puts the kit into ATC's environment, writes the wheel's name and hash to `installed-kit.txt` there, and installs again only when the wheel changes.

```yaml
  - powershell: |
      $ErrorActionPreference = 'Stop'
      $wheel = Get-ChildItem "<wheel-folder>\cm_kit-*.whl" |
          Sort-Object { [version]($_.Name -replace '^cm_kit-([0-9.]+)-.*$', '$1') } |
          Select-Object -Last 1
      if (-not $wheel) { Write-Host "##[error]<wheel-folder> has no cm_kit wheel."; exit 1 }
      $installed = "$(atcVenv)\installed-kit.txt"
      $chosen = "$($wheel.Name) $((Get-FileHash $wheel.FullName -Algorithm SHA256).Hash)"
      $listed = ''
      if (Test-Path $installed) { $listed = (Get-Content $installed -Raw).Trim() }
      if (($listed -eq $chosen) -and (Test-Path "$(atcVenv)\Scripts\cm.exe")) {
          Write-Host "installed already: $($wheel.Name) matches $installed, so the step installs nothing"
      } else {
          if (Test-Path $installed) { Remove-Item $installed }
          & "$(atcVenv)\Scripts\python.exe" -m pip install --no-index --find-links "<wheel-folder>" $wheel.FullName
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
          & "$(atcVenv)\Scripts\python.exe" -m pip install --no-index --no-deps --force-reinstall $wheel.FullName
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

Add the gate just before the step named `Store the evidence in a directory`. The store step runs when an earlier step failed, so a build the gate stopped stores its run with the job's status `Failed`.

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

Where the settings file has a `token_variable` line, write its name in place of `CM_TOKEN` in each `env` block. Leave the definition's own steps `Link the pull request to its Feature` and `Convert the change request export` where they are. The kit's step links the pull request first, and the convert step reads `skipped` while the `changeRequestExport` variable is empty.

### Add A Test Step (B)

Where the repository has tests, add a step that runs them and writes the results as JUnit XML into the folder the `test_results` entry of `atc_config.yaml` names. Put it before the step named `Build trace metrics, reports, and quality gates`, with the line `continueOnError: true`, so a failing test leaves the build running and ATC's gate reports the failure. Where the developers commit the test results as files, the gates judge those files and not a run, so the pull request template's evidence item says the committed files are the evidence.

### Replace The Pull Request Build With The ATC Pipeline (B)

The ATC pipeline runs the kit's steps too, so it takes the place of the pull request build. Write its name, such as `<repository> ATC build`, on the `build` line of the `policies` section, in your settings file and in the clone's copy. Copy your settings file to the top of the clone, and delete the path lines. See Copy The Settings File To The Clone on [Pipelines](Pipelines.md).

PowerShell:

```powershell
Copy-Item <workspace-folder>\settings.toml .
```

Bash:

```bash
cp <workspace-folder>/settings.toml .
```

Then bring the definition and `settings.toml` in, make the pipeline, give it the `cm-token` variable, and require it on the branch, with `azure-pipelines-atc-windows.yml` in place of `cm-pipeline.yml`. See [Pipelines](Pipelines.md), from Send The Branch To The Server to Set The Pipeline's Default Branch. Beside `cm-token`, add the variable `atcWheels`, not secret, with ATC's wheel folder's path on the agent. `cm pipeline policies` then reads the earlier pipeline's requirement as `not stated`, with its policy number. Once the ATC pipeline's `Build` row reads `present`, have the project administrator delete the earlier requirement on the integration branch's Policies page, so a pull request runs one build.

### Set The Quality Gate Thresholds (B)

Set each quality gate's starting threshold from the first build's figures. No kit has these commands yet.

### Choose The Evidence Store's Path (B)

Choose the path cm-kit's settings file gives for the evidence store. `<evidence-store>` is that path, and it can be any folder the configuration management lead's computer can open.

| The folder ATC's store step writes to | Path to give | Copying |
| --- | --- | --- |
| This computer can open it, on its own disk or on a shared drive | That folder's path | None. The kit reads the runs where ATC stored them |
| It is on a computer or a network this computer cannot open | `atc-evidence`, a folder you make in the workspace folder beside `output` | Have the pipeline engineer bring you the contents of ATC's folder. Copy them into `atc-evidence` before each collect, with `Copy-Item -Recurse -Force` in PowerShell or `cp -r` in Bash. A collect loads the runs the store lacks, so a copy over the earlier one is fine |

The pipeline engineer can also have ATC's store step write to a folder named `atc-evidence` in the workspace folder, with the variable of ATC's pipeline that names the evidence root. That is the first row, and it keeps ATC's evidence beside the kit's own in `output`. The name `atc-evidence` is this manual's, and the kit accepts another.

ATC's store step writes each run in a folder for its project, then its repository, under the root the pipeline's `evidenceRoot` variable names. The collect reads the runs of the settings file's project under the path you give, and counts another project's runs on an `Another project's` line without writing them. So two workspace folders, one for each project, can both give the root.

The kit knows a run by its project, repository, build, and attempt. Where the line changes, such as from the root to the project's folder under it, a collect reads each stored run as already loaded and records it under its new folder.

The kit reads a path with no drive from the workspace folder, so a store in the workspace folder is written `evidence_store = "atc-evidence"`. Write another Windows path with forward slashes, as in `"C:/agent/atc-evidence"`, or in single quotation marks. A backslash inside double quotation marks is not read as part of a path.

### Add The ATC Section (B)

Name the evidence store in cm-kit's settings file, so the kit reads ATC's runs. Use a text editor, or a command where the file has no `[atc]` line. Run the commands in cm-kit's workspace folder.

#### Section In An Editor

Open `settings.toml` in a text editor and add the `atc` section at the end of the file, then save the file.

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

#### Requirements Line

Where you have a folder with ATC's requirement files, add the `requirements` line under the `evidence_store` line. `<requirements-folder>` is that folder in a clone on your computer. Its name in the repository differs from one repository to another, such as `high_level_requirements` or `requirements`, so ask the requirements developer for it. The line gives `cm intake list` its `Requirement file` column.

```toml
requirements = "<requirements-folder>"
```

Where you have no such folder, leave the `requirements` line out. The list then has no `Requirement file` column, and the collect works the same.

#### Section By A Command

You can add the section with a command in place of the editor. The command puts the lines at the end of the file, so use it only where the file has no `[atc]` line. Print the file to see.

PowerShell:

```powershell
Get-Content settings.toml
```

Bash:

```bash
cat settings.toml
```

The command shows the file. Where no line reads `[atc]`, add the section. Type your own value in place of `<evidence-store>`, and add the `requirements` line under it in the block where you have that folder.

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

The command shows no line, and the file ends with the lines of the block. The empty first line of the block puts `[atc]` on a line of its own where the file's last line has no line end. In PowerShell the line `'@` has to start at the left edge, with no space before it.

In Windows PowerShell use `Add-Content -Encoding UTF8` and not `>>` or `Out-File -Append`. Those two add the lines in another encoding, and the kit then refuses the file as not valid TOML.

### Set The Trace Report Lines (B)

Where you mean to produce the trace reports of a release, set their lines of the `atc` section before the first collect. The collect reads the `sources_folders` line and the `atc.specifications` section when it loads a run's evidence, and the work item load reads the `requirement_field` line. [Produce The Trace Reports Of A Release](../Tasks/Produce-The-Trace-Reports-Of-A-Release.md) says what each line is and how to find its value, from Find The Requirement Field to Add The Lines To The Settings File. Do those steps, then come back here.

A collect reads a run's evidence once. Where you add or change those lines after a collect, run `cm pipeline collect --reload`, which reads the evidence of each stored run again with the lines as they stand. Without the trace reports, the `evidence_store` line is enough. Where the pipeline engineer has not yet told you the agents' checkout folders for the `sources_folders` line, collect anyway, and run the reload once the line is in.

### Collect ATC's Runs (B)

Once a build stored a run, collect the run records, first as a dry run, then for real, and check their evidence.

PowerShell:

```powershell
cm pipeline collect --dry-run
cm pipeline collect
cm pipeline runs --verify
```

Bash:

```bash
cm pipeline collect --dry-run
cm pipeline collect
cm pipeline runs --verify
```

The dry run's first line reads `Collect ATC runs` and the time, its second `Dry run: nothing written`, and its `New` line counts the runs a collect would write. The collect prints the same without the dry run line, with a block that starts `Evidence of` for each run whose evidence it loaded, and keeps its report in `output/reports`, in a file named `collect-` and the time. `runs --verify` prints one row for a run, newest first, with `intact` in the `Evidence` column. The lead collects again after later builds. See [Use ATC With The Kit](../Tasks/Use-ATC-With-The-Kit.md).

### Set Up ATC On The Developers' Workstations (B)

Each developer installs ATC in a clone, from ATC's wheel folder, with the check Git runs before each commit. See [Developer Workstation](Developer-Workstation.md). Put ATC's wheel folder on a share the developers reach, and tell them its path.

## Linux Agent Form

The steps above use the Windows form of the pipeline, `azure-pipelines-atc-windows.yml`, which runs its steps in Windows PowerShell on a Windows agent. A Linux agent takes the wheel form, `azure-pipelines-atc.yml`, from the same `pipeline` folder, with ATC's wheel folder made for Linux. See Download ATC's Packages on [Kit Installs](Kit-Installs.md). Copy it in place of the Windows form, change the same lines, with `/` in place of `\` in `atcVenv`, and set `atcWheels` in the file. The agent needs Python 3.12 or later, Git, and `curl`, and Git LFS for a repository that keeps files that way.

The wheel form installs the kit into an environment of its own. Add these under `variables`.

```yaml
  CM_WORKSPACE: $(Build.SourcesDirectory)
  CM_ENV: $(Agent.TempDirectory)/cm-env
```

Add the kit's install and link steps after the step named `Determine branch protection`, and the gate before the step named `Store the evidence in a directory`. The gate's evidence step is the same as in the Windows form.

```yaml
  - script: |
      python3 -m venv $(CM_ENV)
      $(CM_ENV)/bin/pip install --no-index --find-links <wheel-folder> cm-kit
    displayName: Install the kit from the wheel folder

  - script: $(CM_ENV)/bin/cm pipeline link --pull-request $(System.PullRequest.PullRequestId)
    displayName: Link the pull request to its change
    condition: and(succeeded(), ne(variables['System.PullRequest.PullRequestId'], ''))
    env:
      CM_TOKEN: $(cm-token)

  - script: $(CM_ENV)/bin/cm pipeline gate --commit $(Build.SourceVersion)
    displayName: Stop the build when the change is not approved
    condition: and(succeeded(), eq(variables['System.PullRequest.PullRequestId'], ''))
    env:
      CM_TOKEN: $(cm-token)
```

## Pipeline Variables

The definition declares these variables. Change one in the file.

| Variable | Form | Value |
| --- | --- | --- |
| `agentPool` | Each form | The agent pool |
| `evidenceRoot` | Each form | The evidence store's folder, as the agent reaches it |
| `atcConfiguration` | Each form | The configuration file, `atc_config.yaml` |
| `atcOutput` | Each form | The folder the `output_directory` line of the configuration names, `atc_output` |
| `fetchLfs` | Each form | `true` to fetch the files kept with Git Large File Storage |
| `atcVenv` | Each form | The folder on the agent the build installs ATC into |
| `changeRequestExport` | Each form | Leave it empty while the repository has no export folder, and the step that reads it then reads `skipped`. Once the requirements developer has put the folder in the repository, which is `requirements/cr-exports`, set the variable to that folder, and each build runs the conversion. See [Write Requirement Files From A Change Request Export](../Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md). |
| `PYTHONPATH` | Each form | The checkout folder, so ATC finds a plugin the repository keeps of its own |
| `PYTHONUTF8` | Windows form | `1`, so ATC writes the check mark of its summary to the build's log |
| `CM_WORKSPACE` | Each form | The kit's workspace folder |
| `CM_ENV` | Wheel form | The folder the build installs the kit into. The Windows form installs the kit into `atcVenv` |

## Run Identity

The definition gives each ATC command the same identity, and ATC writes it into each export file.

| ATC option | Value in the build |
| --- | --- |
| `--branch` | `Build.SourceBranch` without `refs/heads/` at its start. A pull request's build has a branch of the form `refs/pull/<id>/merge` |
| `--build_id` | `Build.BuildId` |
| `--pipeline_id` | `System.DefinitionId`. The variable `Build.DefinitionId` is empty on Azure DevOps Server, and ATC needs a whole number |
| `--is_protected_branch` | Present when the branch has a policy that is enabled and blocks a merge |

The step named `Determine branch protection` reads the branch's policies from the server with the build's own token. A pull request's build records the branch as unprotected, since no policy applies to the pull request's merge commit. A build of the integration branch records it as protected once the branch has a blocking policy. When the server refuses the request, the step fails the build, so each run records a value the step read.

## Store By Hand

To try the store before a pipeline exists, run the store script on the output of a run by hand, such as the one the step Run ATC By Hand makes. Run it from the top of the clone, with the ATC environment active.

| Placeholder | Value |
| --- | --- |
| `<atc-package-folder>` | The folder your additions are installed in, which `python -c "import lab, os; print(os.path.dirname(lab.__file__))"` shows under Copy The ATC Pipeline |
| `<pipeline-name>` | A name you make up for the pipeline |
| `<branch>` | The branch you are on |

The script is a Bash script. On Windows, run it with the Bash that Git for Windows installs, by its full path, since the name `bash` alone can start another program there. Its Python steps run the Python that the `ATC_PYTHON` variable names, and `python3` without it. A Windows environment has `python.exe` and no `python3`, so in PowerShell set the variable to the environment's Python first, with `$env:ATC_PYTHON = (Get-Command python).Source -replace '\\', '/'`.

PowerShell:

```powershell
& 'C:\Program Files\Git\bin\bash.exe' <atc-package-folder>\evidence\store_evidence.sh --evidence-root <evidence-store> --evidence-output atc_output --source-repository <repository> --team-project <project> --definition-id 1 --definition-name <pipeline-name> --build-id hand-1 --build-number hand-1 --job-attempt 1 --job-status Succeeded --branch <branch> --commit-hash <sha> --is-protected-branch false --branch-protection unmeasured --atc-version <atc-build>
```

Bash:

```bash
bash <atc-package-folder>/evidence/store_evidence.sh --evidence-root <evidence-store> --evidence-output atc_output --source-repository <repository> --team-project <project> --definition-id 1 --definition-name <pipeline-name> --build-id hand-1 --build-number hand-1 --job-attempt 1 --job-status Succeeded --branch <branch> --commit-hash <sha> --is-protected-branch false --branch-protection unmeasured --atc-version <atc-build>
```

`--build-id` and `--definition-id` are the values the ATC run had after `-i` and `-p`. `<repository>` and `<project>` are the names on the server. `<sha>` is the commit's id, which `git rev-parse HEAD` prints, and `<atc-build>` is the version `atc-lab version` prints. On Windows, write `<evidence-store>` with forward slashes. The script prints lines like these, with your paths and counts.

```text
evidence root: <evidence-store>
evidence storage: ext4 on /dev/sdd, local to this build agent, so it is backed up only if this agent disk is backed up
run record written: <evidence-store>/new-repo/Example/1/hand-1/run.json
files recorded: 30
bytes recorded: 126846
job status: Succeeded
job attempt: 1
address: Example/1/hand-1
files stored: 30
```

The additions also have a script that works out each stored file's checksum again and compares the build and the pipeline in each export file with the folder's path.

PowerShell:

```powershell
python -m lab.verify.verify_evidence_set <evidence-store>\<repository>\<project>\1\hand-1
```

Bash:

```bash
python -m lab.verify.verify_evidence_set <evidence-store>/<repository>/<project>/1/hand-1
```

It exits 0 and prints these lines for a run that matches its record.

```text
digests    30 of 30 files match, 0 unlisted
identity   pipeline_id 1 and build_id hand-1 match the address in 16 of 16 exports, 4 empty, 0 disagree
artifact   not checked, no build artifact supplied
```

It exits 1 and prints a line that starts `disagrees:` for an export file whose build differs from the folder's, which is what a stored set of mixed runs gives. The Evidence Store section of [ATC](../Overviews/ATC.md) lists the store script's exit codes and its messages.

## Log Of A Good Build

Read the build's log step by step. `<id>` is the pull request's id, and `<work-item>` is the Feature's id.

| Step | Form | Log of a good build |
| --- | --- | --- |
| `Assert git is present` | Each form | `git version` and the version. In the Windows form, then `bash:` and the path of the `bash.exe` Git for Windows installs |
| `Assert the wheel folder is named` | Each form | The names of the wheel files |
| `Install ATC and the additions package` | Each form | `additions package:` and `ATC build:` with each wheel's filename, then `installed, and listed the wheels` where the step installed, or `installed already` where the wheels match the last install. Then a line that ends with `ATC Version:` and the version of your build, such as `6.13.0+local.2`, then the last line of your additions' install, which in this page's example reads `additions scripts:` and a folder |
| `Determine branch protection` | Each form | `policy lookup HTTP status: 200` |
| `Link the pull request to its change` | Each form | `Pull request <id> linked to <work-item> (Feature)`, or `Pull request <id> is linked to <work-item> already` where a person or an earlier build linked it first |
| `Validate the configuration` | Each form | `Issues to address: 0` |
| `Adapt artifacts` | Each form | One `discovered` line for a plugin, with the count of files it found |
| `Build trace metrics, reports, and quality gates` | Each form | A line that ends `quality gate passed!` for each gate, then `Added the commit to` and a count of CSV reports |
| `Post the gate outcome to the pull request` | Each form | The pull request shows a status named `atc/quality-gates` |
| `Store the evidence in a directory` | Each form | `run record written:` and a path, then `job status:`, `address:`, and `files stored:` |
| `Publish the evidence set` | Each form | The build has an artifact named `atc-evidence` |

The steps from the status post to the publish step also run when a quality gate fails, so a failed run's evidence is stored too.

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

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `atc-lab: command not found`, or `atc-lab is not recognized` | ATC's environment is not on the terminal's path | Put it on the path. See [Workspaces](Workspaces.md). |
| `UnicodeEncodeError`, then `charmap`, from `validate` in Windows PowerShell | The output goes through a pipe or into a file without `PYTHONUTF8` | Set `$env:PYTHONUTF8 = '1'` and run it again |
| `Configuration file not found:` and a path | The terminal is in another folder than the top of the clone | Run from the top of the clone |
| `unrecognized plugin_id` and a name that starts with `lab.` | The additions are missing from ATC's environment | Install them. See [Kit Installs](Kit-Installs.md). |
| `did not extract any artifacts. Skipping it` for a folder that has files | The folder in `directory_paths` is mistyped, or the terminal is below the top of the clone | Correct the folder, and run from the top |
| `is less than the configured threshold`, then `One or more quality gates failed their checks` | A quality gate failed | [Fix A Refused Commit Or A Failed ATC Run](../Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) says what each gate asks for |
| `FAIL: the pipeline variable atcWheels does not name a folder on this agent` | The pipeline has no `atcWheels` variable, or the path is wrong | Set the variable on the pipeline |
| `No matching distribution found for` and a package's name, in `Install ATC and the additions package` | A wheel is missing from ATC's wheel folder on the agent | Copy the whole folder to the agent again |
| `No matching distribution found for python-tds`, in `Install the kit from the wheel folder` | cm-kit's wheel folder on the agent lacks the wheel of `python-tds` | Download it into that folder. See [Kit Installs](Kit-Installs.md). |
| `The build identity was refused by the policy API, HTTP 401`, or `HTTP 403` | The build service cannot read the repository's policies | Give the project's build service Read on the repository |
| `Could not record the quality gate outcome` with `403` and `TF401027` | The build service lacks `Contribute to pull requests` | Run `cm project setup --write`, then queue the build again. See [Server Project](Server-Project.md). |
| `The evidence root does not exist:` and a path | `evidenceRoot` names a folder that is not on the agent | Make the folder, or correct `evidenceRoot` |
| `The evidence root is not writable by this account:` and a path | The agent's service account cannot write to the folder | Give the account Modify on the folder |
| `The stored set holds 2 exports folders, so it mixes runs` | The agent kept `atc_output` from an earlier build | Add `clean: true` to the checkout step |
| `Flagged commits beneath it:` at the gate, in the first build of the integration branch, with a row that reads `unauthorized` | The branch has commits no pull request brought, and no decisions file yet | Record the control day, and bring the decisions to the builds. See [Pipelines](Pipelines.md). |
| No build of the integration branch starts after a merge | The pipeline reads no `trigger` line, or the line does not name the integration branch as the server spells it | Run `cm pipeline create --branch <integration-branch> --file azure-pipelines-atc-windows.yml`, and with `--write` where `Trigger from the file` reads `absent` |
| `No matching distribution found for` and a package's name | A wheel is missing from `<atc-wheel-folder>`, or the folder was made for another operating system or Python version | Use the folder made for this computer, and check it. See Try ATC's Folder Without An Index on [Kit Installs](Kit-Installs.md). |
| `git is not installed or not on the path` | ATC reads the commit with Git | Install Git, or open a terminal that finds it |
| `The pipeline ID 'abc' is not a whole number` | The value after `-p` is no whole number | Type `-p 1` for a run by hand |
| `the filter` and an expression, then `does not parse` | ATC cannot read a report's `applied_filter` | Write the filter. See Reports on [ATC Configuration](../Reference/ATC-Configuration.md). |
| A message from `atc-lab` about a file, before ATC starts, such as a test procedure named apart from its test method | The repository has ATC files already, and one of them breaks a rule the additions check | A developer puts the file right. See [Fix A Refused Commit Or A Failed ATC Run](../Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md). The first build passes once the files are right |
| `FAIL: git is not on PATH` | The agent's account finds no Git | Install Git for the account the agent runs as |
| `has no atc-` and a wheel's name, in the step `Install ATC and the additions package` | The wheel folder lacks the build of ATC the additions name in `lab/ATC_BUILD` | Copy your build's wheel into the folder. See Put The New Build On The Agent. |
| `The policy configuration route is absent on this server, HTTP 404` | The server does not answer the request for branch policies | Tell the people who keep the server. The build fails until the server answers |
| `The run address is already occupied:` and an address | The evidence store has a run of this build already | Leave the stored run as it is. A build has an identifier of its own, so look for a run that was copied into the store by hand under this build's address |
| `The set states an identifier ATC invents when no pipeline supplies one` | An ATC command ran without `--build_id` or `--pipeline_id` | Restore the options in the definition from the copy the additions install |
| `Issues to address:` with a count above 0 | The configuration has an issue | Run `validate` on your own computer. See Check The Configuration. |
| `One or more quality gates failed their checks` | A quality gate failed | The developer fixes the finding. [Fix A Refused Commit Or A Failed ATC Run](../Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) says how |
| `is not on <integration-branch> in the store` at the gate's step, in a build you queued by hand | The build is on another branch than the integration branch and belongs to no pull request. Its ATC run is stored all the same, and the step that keeps the gate's evidence is skipped, since the gate wrote none | Queue the build on the integration branch |
| A message of the kit's install, link, or gate step | The kit's wheel is missing from `<wheel-folder>`, `settings.toml` is missing from the top of the repository, or the token in `cm-token` is refused | [Pipelines](../Administration/Pipelines.md) lists these messages |
