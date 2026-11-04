# ATC

Set ATC up in each domain. ATC reads a repository's requirement files, design files, code, tests, and test results, and checks the trace between them against quality gates. The additions are this program's own commands and plugins around ATC, such as `atc-lab`, which runs ATC, and the store step, which keeps each run in the evidence store. On Bravo, the pull request build runs ATC with the kit's steps, and the configuration management lead collects the runs. On Alpha, ATC's change request converter turns the customer's change request export into requirement files. The pipeline engineer does this, with the lead, after [Pipelines](Pipelines.md), with ATC installed as [Kit Installs](Kit-Installs.md) gives.

## Prerequisites

- A terminal opened as [Workspaces](Workspaces.md) gives, with ATC's environment on the path. In PowerShell, also set `$env:PYTHONUTF8 = '1'`, so ATC can write the check mark of its summary.
- The code repository's clone, `<clone-folder>`, with `Contribute` and `Create branch` on the repository.
- The names of the folders the developers keep, or plan to keep, their requirement files, design files, code, and test files in.
- On Bravo, the pull request build from [Pipelines](Pipelines.md), and the evidence store's path, `<evidence-store>`, as the agent reaches it.

## Steps

### Make A Feature And A Branch For ATC (A/B)

Make a Feature for this work and a branch named by its id from the integration branch, as [Pipelines](Pipelines.md) gives under Make A Feature And A Branch. Run each later command from the top of the clone, since ATC reads its folders and the commit from the folder it runs in.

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

`pre_build` prints one `discovered` line for a plugin, with the count of files it found, and ends with `Finished adapting pre-build artifacts.` For a folder that is empty, missing, or mistyped, it prints `did not extract any artifacts. Skipping it` and still exits 0, so compare each count with the files the folder has. `post_build` prints a line that ends `quality gate passed!` for each gate, then `Added the commit to 1 CSV reports.`, then `0`. The run's output is under `atc_output`. Delete that folder before another run by hand, since ATC adds a run and removes no earlier one.

### Bring The Configuration In By A Pull Request (A/B)

Commit `atc_config.yaml`, `.gitignore`, and the folders that have files, push the branch, and open a pull request into the integration branch, as [Pipelines](Pipelines.md) gives under Send The Branch To The Server and Open And Complete The Pull Request, with these files in place of the pipeline file. The ATC pipeline below starts from a branch made after this pull request completes, so it has `atc_config.yaml` to validate.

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

Bring the change in by a pull request as above. The requirements developer then runs the converter for each export, as [Write Requirement Files From A Change Request Export](../Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md) gives. The requirement tracing is on Bravo, and the way the requirement files reach Bravo's repository is the configuration management lead's to name.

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

Make a Feature and a branch for the ATC pipeline once the configuration's pull request has completed, as above. Then print the folder the additions are installed in, and copy the Windows pipeline definition from its `pipeline` folder to the top of the clone.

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

The ATC pipeline runs the kit's steps too, so it takes the place of the pull request build. Write its name, such as `<repository> ATC build`, on the `build` line of the `policies` section, in your settings file and in the clone's copy. Copy your settings file to the top of the clone, and delete the path lines as [Pipelines](Pipelines.md) gives under Copy The Settings File To The Clone.

PowerShell:

```powershell
Copy-Item <workspace-folder>\settings.toml .
```

Bash:

```bash
cp <workspace-folder>/settings.toml .
```

Then bring the definition and `settings.toml` in, make the pipeline, give it the `cm-token` variable, and require it on the branch, as [Pipelines](Pipelines.md) gives from Send The Branch To The Server to Set The Pipeline's Default Branch, with `azure-pipelines-atc-windows.yml` in place of `cm-pipeline.yml`. Beside `cm-token`, add the variable `atcWheels`, not secret, with ATC's wheel folder's path on the agent. `cm pipeline policies` then reads the earlier pipeline's requirement as `not stated`, with its policy number. Once the ATC pipeline's `Build` row reads `present`, have the project administrator delete the earlier requirement on the integration branch's Policies page, so a pull request runs one build.

### Set The Quality Gate Thresholds (B)

Set each quality gate's starting threshold from the first build's figures. No kit has these commands yet.

### Add The ATC Section (B)

Name the evidence store in cm-kit's settings file, so the kit reads ATC's runs. The kit reads a path with no drive from the workspace folder, and a Windows path written with forward slashes, as in `"C:/cm/evidence"`. Open `<workspace-folder>\settings.toml`, and add the section at the end, where the file has no `[atc]` line.

```toml
[atc]
evidence_store = "<evidence-store>"
```

Where the team has a folder of ATC's requirement files, add `requirements = "<requirements-folder>"` under it, the folder in a clone on your computer, which gives `cm intake list` its `Requirement file` column. Where the trace reports of a release are to be made, set their lines too, as [Produce The Trace Reports Of A Release](../Tasks/Produce-The-Trace-Reports-Of-A-Release.md) gives, before the first collect.

### Collect ATC's Runs (B)

Once a build has stored a run, collect the run records, first as a dry run, then for real, and check their evidence.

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

The dry run's first line reads `Collect ATC runs` and the time, its second `Dry run: nothing written`, and its `New` line counts the runs a collect would write. The collect prints the same without the dry run line, with a block that starts `Evidence of` for each run whose evidence it loaded, and keeps its report in `output/reports`, in a file named `collect-` and the time. `runs --verify` prints one row for a run, newest first, with `intact` in the `Evidence` column. The lead collects again after later builds, as [Use ATC With The Kit](../Tasks/Use-ATC-With-The-Kit.md) gives.

### Set Up ATC On The Developers' Workstations (B)

Each developer installs ATC in a clone, from ATC's wheel folder, with the check Git runs before each commit, as [Set Up ATC On Your Workstation](../Tasks/Set-Up-ATC-On-Your-Workstation.md) gives. Put ATC's wheel folder on a share the developers reach, and tell them its path.

## Check

`validate` ends with `Issues to address: 0`, each `discovered` line counts the files of its folder, and `post_build` passes each gate with exit code 0.

On Bravo, open the pull request of the ATC pipeline. Its build's log has `ATC Version:` with your build's version in the step `Install ATC and the additions package`, `policy lookup HTTP status: 200` in `Determine branch protection`, `Pull request <id> linked to <work-item> (Feature)` in the link step, `Issues to address: 0` in `Validate the configuration`, a `quality gate passed!` line for each gate, and `run record written:` with `files stored:` in `Store the evidence in a directory`. The pull request shows a status named `atc/quality-gates`, and the build has an artifact named `atc-evidence`. Complete the pull request. The build of the integration branch runs the gate step with the commit's row `authorized`, and has the artifact `cm-evidence` too. `cm pipeline runs --verify` lists both builds with `intact`.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `atc-lab: command not found`, or `atc-lab is not recognized` | ATC's environment is not on the terminal's path | Put it on the path, as [Workspaces](Workspaces.md) gives |
| `UnicodeEncodeError`, then `charmap`, from `validate` in Windows PowerShell | The output goes through a pipe or into a file without `PYTHONUTF8` | Set `$env:PYTHONUTF8 = '1'` and run it again |
| `Configuration file not found:` and a path | The terminal is in another folder than the top of the clone | Run from the top of the clone |
| `unrecognized plugin_id` and a name that starts with `lab.` | The additions are missing from ATC's environment | Install them, as [Kit Installs](Kit-Installs.md) gives |
| `did not extract any artifacts. Skipping it` for a folder that has files | The folder in `directory_paths` is mistyped, or the terminal is below the top of the clone | Correct the folder, and run from the top |
| `is less than the configured threshold`, then `One or more quality gates failed their checks` | A quality gate failed | [Fix A Refused Commit Or A Failed ATC Run](../Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) says what each gate asks for |
| `FAIL: the pipeline variable atcWheels does not name a folder on this agent` | The pipeline has no `atcWheels` variable, or the path is wrong | Set the variable on the pipeline |
| `No matching distribution found for` and a package's name, in `Install ATC and the additions package` | A wheel is missing from ATC's wheel folder on the agent | Copy the whole folder to the agent again |
| `No matching distribution found for python-tds`, in `Install the kit from the wheel folder` | cm-kit's wheel folder on the agent lacks the wheel of `python-tds` | Download it into that folder, as [Kit Installs](Kit-Installs.md) gives |
| `The build identity was refused by the policy API, HTTP 401`, or `HTTP 403` | The build service cannot read the repository's policies | Give the project's build service Read on the repository |
| `Could not record the quality gate outcome` with `403` and `TF401027` | The build service lacks `Contribute to pull requests` | Run `cm project setup --write`, as [Server Project](Server-Project.md) gives, then queue the build again |
| `The evidence root does not exist:` and a path | `evidenceRoot` names a folder that is not on the agent | Make the folder, or correct `evidenceRoot` |
| `The evidence root is not writable by this account:` and a path | The agent's service account cannot write to the folder | Give the account Modify on the folder |
| `The stored set holds 2 exports folders, so it mixes runs` | The agent kept `atc_output` from an earlier build | Add `clean: true` to the checkout step |
| `Flagged commits beneath it:` at the gate, in the first build of the integration branch, with a row that reads `unauthorized` | The branch has commits no pull request brought, and no decisions file yet | Record the control day, and bring the decisions to the builds, as [Pipelines](Pipelines.md) gives |
| No build of the integration branch starts after a merge | The pipeline reads no `trigger` line, or the line does not name the integration branch as the server spells it | Run `cm pipeline create --branch <integration-branch> --file azure-pipelines-atc-windows.yml`, and with `--write` where `Trigger from the file` reads `absent` |
