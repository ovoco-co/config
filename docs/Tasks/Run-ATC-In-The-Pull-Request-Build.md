# Run ATC In The Pull Request Build

Put ATC's commands and the kit's steps in one pipeline, and require it on pull requests into the integration branch. From then on a build links the pull request to its change, runs ATC and its quality gates, stores the run in the evidence store, and, in a build of the integration branch, runs the kit's gate. The pipeline engineer does this once for a repository, after [Add ATC To A Repository](Add-ATC-To-A-Repository.md). [ATC](../Concepts/ATC.md) explains what each tool does and describes the evidence store.

The page has three forms of the pipeline. Use the wheel form on a Linux agent that installs ATC from a wheel folder in each build. Use the Windows form on a Windows agent that does the same in Windows PowerShell, from a wheel folder made for Windows. Use the container form on an agent with Docker that runs ATC from a container image.

## Prerequisites

- The repository with its `atc_config.yaml`, from [Add ATC To A Repository](Add-ATC-To-A-Repository.md), and ATC installed on your own computer as that page shows.
- For the wheel form, a build agent on Linux with Python 3.12 or later, Git, and `curl`, and the ATC wheel folder on that agent where the agent's account can read it. [Add ATC To A Repository](Add-ATC-To-A-Repository.md) says under Wheel Folder how the folder is built and checked. A repository that keeps files with Git Large File Storage needs Git LFS on the agent too.
- For the Windows form, a build agent on Windows with Python 3.12 or later, which the agent finds as `py`, and Git for Windows, and the ATC wheel folder made for Windows and for the agent's Python, where the agent's account can read it. [Install ATC With The Additions](Install-ATC-With-The-Additions.md) makes the folder under Make The Wheel Folder. The store step runs with the `bash.exe` that Git for Windows installs.
- For the container form, a build agent on Windows with Docker, and your ATC image on that agent. Container Image below says how the image is built and checked.
- The kit's wheel folder, as [Build The Kit Wheel Folder](Build-The-Kit-Wheel-Folder.md) makes it, with the kit's wheel and the wheel of `python-tds`, in a folder on the agent that the agent's account can read, and the agent's own Python for it. The kit's install step installs from that folder alone, so a folder with the kit's wheel and no other stops it.
- The settings file your team uses. [Set Up The Settings File](Set-Up-The-Settings-File.md) covers it.
- A personal access token for the kit's steps, with the scopes Work Items (Read and write) and Code (Read). [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) says which account's token to use.
- The path of the evidence store, as the agent reaches it. The Evidence Store section of [ATC](../Concepts/ATC.md) says how to choose the folder.
- `Edit build pipeline` and `Queue builds` on the pipelines, and `Edit policies` on the repository, which [Server Requirements](../Reference/Server-Requirements.md) lists under Permissions. [ATC Configuration](../Reference/ATC-Configuration.md) lists what the build itself needs permission for, under Access.

## Container Image

Your ATC image has the three parts of ATC in it, put there in the order [Add ATC To A Repository](Add-ATC-To-A-Repository.md) gives under ATC Parts. The image starts from the runtime image ATC's maker releases, which has ATC's release in it. The build then installs your build of ATC over the release and adds your additions. The image also has Git and a shell, so the agent needs Docker alone.

The recipe is the file `lab/container/Containerfile` in the repository of your additions. Build the image on a computer that has Docker, the runtime image, and a package index for the build's tools. Run the command at the top of a clone of that repository. `<atc-runtime-image>` is the name of the runtime image, `<atc-source>` is the folder of your copy of ATC's source code, checked out at the tag of your build, and `<atc-image>` is the name to give the image, such as `atc-additions:6.13.0-0.1.0`. `<atc-release>` and `<atc-build>` are the versions of ATC's release and of your build.

PowerShell:

```powershell
docker build -f lab\container\Containerfile --no-cache-filter atc-build --build-context atc-source=<atc-source> --build-arg ATC_BUILD=<atc-build> --build-arg ATC_IMAGE=<atc-runtime-image> --build-arg ATC_VERSION=<atc-release> -t <atc-image> .
```

Bash:

```bash
docker build -f lab/container/Containerfile --no-cache-filter atc-build --build-context atc-source=<atc-source> --build-arg ATC_BUILD=<atc-build> --build-arg ATC_IMAGE=<atc-runtime-image> --build-arg ATC_VERSION=<atc-release> -t <atc-image> .
```

A good build ends with `OK: ATC 6.13.0+local.1 with the additions package`, with your build's version. The build stops with a line that starts `FAIL: the image holds ATC` when the runtime image has another release, or when your build did not go in.

Take the image to the agent with `docker save` and `docker load`, then check it on the agent.

PowerShell:

```powershell
docker run --rm <atc-image> version
```

Bash:

```bash
docker run --rm <atc-image> version
```

The last line ends with `ATC Version:` and the version of your build, such as `6.13.0+local.1`. A version without the part after the plus sign means the image was built without your build.

## Steps

1. On the agent, make the evidence store's folder, and give the agent's account write access to it. `<evidence-store>` is the folder's path. The store step makes no folder of its own, so a mistyped path fails the build.

   PowerShell:

   ```powershell
   New-Item -ItemType Directory -Path <evidence-store> -Force
   ```

   Bash:

   ```bash
   mkdir -p <evidence-store>
   ```

   PowerShell lists the folder, whether it made it or the folder was there already. Bash prints no line.

2. On your own computer, with the ATC environment active, print the folder your additions are installed in. The pipeline definitions are in its `pipeline` folder.

   PowerShell:

   ```powershell
   python -c "import lab, os; print(os.path.dirname(lab.__file__))"
   ```

   Bash:

   ```bash
   python -c "import lab, os; print(os.path.dirname(lab.__file__))"
   ```

   The command prints one path, which ends in `site-packages/lab`. It is `<atc-package-folder>` in the next step.

3. Make a Feature for this work and a branch named by its id, as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives. Make the branch once the pull request of [Add ATC To A Repository](Add-ATC-To-A-Repository.md) has completed, so the branch starts with `atc_config.yaml` from the integration branch, and the pull request build has a configuration to validate. Then, in the clone's folder on that branch, copy one definition to the top of the clone. The first pair of commands copies the wheel form, the second pair the container form, and the third pair the Windows form. The file you copy is `<pipeline-file>` in the step that makes the pipeline.

   PowerShell:

   ```powershell
   Copy-Item <atc-package-folder>\pipeline\azure-pipelines-atc.yml .
   ```

   Bash:

   ```bash
   cp <atc-package-folder>/pipeline/azure-pipelines-atc.yml .
   ```

   PowerShell:

   ```powershell
   Copy-Item <atc-package-folder>\pipeline\azure-pipelines-atc-container.yml .
   ```

   Bash:

   ```bash
   cp <atc-package-folder>/pipeline/azure-pipelines-atc-container.yml .
   ```

   PowerShell:

   ```powershell
   Copy-Item <atc-package-folder>\pipeline\azure-pipelines-atc-windows.yml .
   ```

   Bash:

   ```bash
   cp <atc-package-folder>/pipeline/azure-pipelines-atc-windows.yml .
   ```

   The command prints no line.

4. Open the definition in a text editor and change these lines. A variable the file declares wins over a variable of the same name set on the server, so change these in the file.

   | Line | Change |
   | --- | --- |
   | The branch names under `trigger` | Keep one name, the integration branch, which pull requests complete into, and remove the other names. A merge into that branch then starts a build of it, and that build runs the kit's gate |
   | `agentPool` under `variables` | The name of the agent pool the agent is in |
   | `evidenceRoot` under `variables` | `<evidence-store>`, as a full path. The file's default is a folder under the agent's home folder, which is a different folder on each agent, so two agents would store the runs in two places |
   | `atcVenv` under `variables` | A folder of its own for the repository, under the agent's folder: `$(Agent.HomeDirectory)/<repository>-atc-venv` in the wheel form and `$(Agent.HomeDirectory)\<repository>-atc-venv` in the Windows form. Two definitions on one agent otherwise share one ATC environment and install over each other |
   | `atcImage` under `variables`, in the container form | `<atc-image>` |
   | `fetchLfs` under `variables` | `true` for a repository that keeps files with Git Large File Storage. The reports then have the images in them |
   | The `checkout` step | Add the line `clean: true` under `- checkout: self`. A build then starts with an empty `atc_output` folder. Without the line an agent keeps the folder between builds, and the store step stores the earlier runs with the build's own |

5. Add the kit's variables under `variables`. Use the first block in the wheel form, the second in the container form, and the third in the Windows form. The Windows form installs the kit into the ATC environment, `atcVenv`, so it needs no `CM_ENV`.

   ```yaml
     CM_WORKSPACE: $(Build.SourcesDirectory)
     CM_ENV: $(Agent.TempDirectory)/cm-env
   ```

   ```yaml
     CM_WORKSPACE: $(Build.SourcesDirectory)
     CM_ENV: $(Agent.TempDirectory)\cm-env
   ```

   ```yaml
     CM_WORKSPACE: $(Build.SourcesDirectory)
   ```

6. Add the kit's install step and link step after the step named `Determine branch protection` and before the step named `Validate the configuration`. `<wheel-folder>` is the folder on the agent that has the kit's wheel. Use the first block in the wheel form, the second in the container form, and the third in the Windows form. Where your settings file has a `token_variable` line with another name, write that name in place of `CM_TOKEN` in each `env` block of the kit's steps.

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
   ```

   ```yaml
     - script: |
         py -m venv $(CM_ENV)
         $(CM_ENV)\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
       displayName: Install the kit from the wheel folder

     - script: $(CM_ENV)\Scripts\cm pipeline link --pull-request $(System.PullRequest.PullRequestId)
       displayName: Link the pull request to its change
       condition: and(succeeded(), ne(variables['System.PullRequest.PullRequestId'], ''))
       env:
         CM_TOKEN: $(cm-token)
   ```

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

   In the Windows form, the agent keeps the ATC environment between builds, and the kit goes into it. The install step writes the name and SHA-256 of the kit's wheel to `installed-kit.txt` in that environment. A later build that finds the same wheel in `<wheel-folder>` prints `installed already` and skips the install. A new wheel, or the same version built again, changes the hash, and that build installs it. The first `pip install` brings in `python-tds` where the environment lacks it, and the second puts the wheel in place where the version number has not changed.

   Leave the definition's own steps named `Link the pull request to its Feature` and `Convert the change request export` where they are. The kit's step links the pull request first, and the additions' link step then prints that the link is there. The convert step reads `skipped` while the `changeRequestExport` variable is empty.

7. In the wheel form, change the step named `Install ATC and the additions package` so that it installs ATC's release, then your build, then the additions. The step has two commands that install `"atc==$ATC_VERSION"`. From a folder with both ATC wheels, those commands take your build and skip the release. Replace those commands with the lines below, and leave the lines above and below them as they are.

   ```yaml
         "$(atcVenv)/bin/python" -m pip install --no-index --find-links "$WHEELS" "$WHEELS/atc-<atc-release>-py3-none-any.whl"
         "$(atcVenv)/bin/python" -m pip install --no-deps --no-index --force-reinstall "$WHEELS/atc-<atc-build>-py3-none-any.whl"
   ```

   The command after them installs the wheel of your additions, and the one after that prints the version.

8. Add the kit's gate just before the step named `Store the evidence in a directory`, and its evidence step at the end of the file, after the step named `Publish the evidence set`. Use the first two blocks in the wheel form, the second and third in the container form, and the second and fourth in the Windows form. The store step runs when an earlier step failed, so a build the gate stopped stores its ATC run with the job's status `Failed`, and the run list and the release status read it as `failed`.

   The gate, before the store step, in the wheel form:

   ```yaml
     - script: $(CM_ENV)/bin/cm pipeline gate --commit $(Build.SourceVersion)
       displayName: Stop the build when the change is not approved
       condition: and(succeeded(), eq(variables['System.PullRequest.PullRequestId'], ''))
       env:
         CM_TOKEN: $(cm-token)
   ```

   The evidence step, at the end, in each form. The gate names the folder it wrote its evidence to in the pipeline variable `cmGateEvidence`, a build it stopped included, and the step runs where that variable is set. A build that stopped before the gate then ends with the one failure that stopped it.

   ```yaml
     - task: PublishBuildArtifacts@1
       displayName: Keep the gate's evidence with the build
       condition: and(always(), ne(variables['cmGateEvidence'], ''))
       inputs:
         PathtoPublish: $(Build.SourcesDirectory)/output/evidence
         ArtifactName: cm-evidence
   ```

   The gate, before the store step, in the container form:

   ```yaml
     - script: $(CM_ENV)\Scripts\cm pipeline gate --commit $(Build.SourceVersion)
       displayName: Stop the build when the change is not approved
       condition: and(succeeded(), eq(variables['System.PullRequest.PullRequestId'], ''))
       env:
         CM_TOKEN: $(cm-token)
   ```

   The gate, before the store step, in the Windows form:

   ```yaml
     - powershell: |
         & "$(atcVenv)\Scripts\cm.exe" pipeline gate --commit "$(Build.SourceVersion)"
       displayName: Stop the build when the change is not approved
       condition: and(succeeded(), eq(variables['System.PullRequest.PullRequestId'], ''))
       env:
         CM_TOKEN: $(cm-token)
   ```

9. Where the repository has tests, add a step of your own that runs them and writes the results as JUnit XML into the folder the `test_results` entry of `atc_config.yaml` names. Put it before the step named `Build trace metrics, reports, and quality gates`, and give it the line `continueOnError: true`. A failing test then leaves the build running, and ATC's gate reports the failure.

   Where the developers commit the test results and the coverage as files in the repository, the gates judge those files and not a run. Either add the step that makes the files in the build, or have the unit test evidence item of the pull request template say that the committed files are the evidence, as [Add The Pull Request Templates](Add-The-Pull-Request-Templates.md) gives it.

10. Copy your settings file to the top of the clone under the name `settings.toml`. The kit reads it in a build. [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) says how to keep this copy and the lead's copy the same.

    Where the repository has the pull request build of [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) already, the ATC pipeline takes its place, since it runs the kit's steps too. First write the name the ATC pipeline is to have, such as `<repository> ATC build`, on the `build` line of the settings file's `policies` section, in this copy and in the lead's. For a further repository, write it on that repository's line in the `policies.builds` section instead, as [Add The Pull Request Build Of A Further Repository](Add-The-Pull-Request-Build-Of-A-Further-Repository.md) gives. In the next step, `cm pipeline create` then makes the ATC pipeline, and `cm pipeline policies` reads the earlier pipeline's requirement as `not stated`, with its policy number. Once the ATC pipeline's `Build` row reads `added` or `present`, have the project administrator delete the earlier requirement on the integration branch's Policies page, so a pull request runs one build.

11. Bring the definition and `settings.toml` in by a pull request and make the pipeline, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives, with the definition's name as `<pipeline-file>`. Where that page adds the pipeline's variables, add these.

    | Variable | Form | Value | Secret |
    | --- | --- | --- | --- |
    | `atcWheels` | Wheel form and Windows form | The ATC wheel folder's path on the agent | No. A wrong path then shows in the log |
    | `cm-token` | Each form | The build's token, as that page gives under Two Tokens | Yes. Select Keep this value secret |

    Once the build validation is in place, a failed quality gate keeps a pull request from completing.

## Move The Pipeline To A New Build

Do this when the pipeline already runs on pull requests and you have a new build of ATC or a new version of your additions, such as the move from the additions package `atc_program_additions` to `atc_additions`. The pipeline on the server, its variables, and its branch policy stay as they are. You put the new wheels or the new image on the agent, and change the repository's copy of the definition by a pull request. In the wheel form and the Windows form, each build installs the newest additions wheel the folder has, so from the moment the new wheel is on the agent, a pull request still on the earlier definition builds with the new additions too. In the container form the definition names its image, so leave the earlier image on the agent until the pull request completes.

1. Bring your clone of the additions up to date, and build what changed.

   PowerShell:

   ```powershell
   cd <additions-clone>
   git pull --ff-only
   ```

   Bash:

   ```bash
   cd <additions-clone>
   git pull --ff-only
   ```

   Git prints the files the pull changed, or `Already up to date.` Where ATC's build changed too, make the whole wheel folder again, as [Install ATC With The Additions](Install-ATC-With-The-Additions.md) gives under Make The Wheel Folder, and go on to the next step. Where only the additions changed, delete the earlier additions wheel from the folder and build the new one in its place, since each build installs the newest additions wheel the folder has and needs no other.

   PowerShell:

   ```powershell
   Remove-Item <atc-wheel-folder>\atc_additions-*.whl
   py -m pip wheel --no-deps -w <atc-wheel-folder> ./lab
   ```

   Bash:

   ```bash
   rm <atc-wheel-folder>/atc_additions-*.whl
   python3 -m pip wheel --no-deps -w <atc-wheel-folder> ./lab
   ```

   The last line starts with `Successfully built`.

2. Install the new additions in the ATC environment on your own computer, so that the definitions you copy below are the new ones.

   PowerShell:

   ```powershell
   <atc-env>\Scripts\python -m pip install --no-index --no-deps --force-reinstall (Get-ChildItem <atc-wheel-folder>\atc_additions-*.whl).FullName
   ```

   Bash:

   ```bash
   <atc-env>/bin/python -m pip install --no-index --no-deps --force-reinstall <atc-wheel-folder>/atc_additions-*.whl
   ```

   It ends with `Successfully installed` and the additions' name. `<atc-package-folder>`, the folder the Steps section prints in its step that finds your additions, then has the new definitions in its `pipeline` folder.

3. Put the new build on the agent. `<agent-wheel-folder>` is the folder the pipeline's `atcWheels` variable names, as the agent reaches it. Where the agent runs on your own computer and `<agent-wheel-folder>` is `<atc-wheel-folder>`, the agent has the new build already. Skip the rest of this step and go on to the next one.

   In the wheel form and the Windows form, copy the new folder's wheels into `<agent-wheel-folder>`, beside the earlier ones. The definition names each ATC wheel by its filename, so the earlier wheels do no harm. The Windows form keeps ATC installed between builds and installs again only when a wheel it chooses differs from the last install, so the next build installs the new build. For an agent on another computer, write `<agent-wheel-folder>` as the share's path, such as `\\<agent-computer>\atc-wheels`.

   PowerShell:

   ```powershell
   Copy-Item <atc-wheel-folder>\*.whl <agent-wheel-folder> -Force
   ```

   Bash:

   ```bash
   cp -f <atc-wheel-folder>/*.whl <agent-wheel-folder>/
   ```

   The command prints no line. `Get-ChildItem <agent-wheel-folder> -Filter atc*` in PowerShell, or `ls <agent-wheel-folder>/atc*` in Bash, then lists the new wheels.

   In the container form, build the new image as Container Image gives, under a new name for `<atc-image>`, such as `atc-additions:6.13.0-0.1.0`. Save it to a file, take the file to the agent, load it there, and check it.

   PowerShell:

   ```powershell
   docker save -o atc-image.tar <atc-image>
   ```

   Bash:

   ```bash
   docker save -o atc-image.tar <atc-image>
   ```

   Then, on the agent, in the folder you took the file to:

   PowerShell:

   ```powershell
   docker load -i atc-image.tar
   docker run --rm <atc-image> version
   ```

   Bash:

   ```bash
   docker load -i atc-image.tar
   docker run --rm <atc-image> version
   ```

   `docker load` prints `Loaded image:` and the image's name. The last line of the second command ends with `ATC Version:` and the new build's version.

4. Make a Feature for the move and a branch named by its id, as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives, then come back here. Your terminal is then in the clone's folder, on the branch `<id>`.

5. Change the definition. Check first that the terminal is in the clone, on your branch, and find the definition's name.

   PowerShell:

   ```powershell
   cd <clone-folder>
   git branch --show-current
   Get-ChildItem *.yml
   ```

   Bash:

   ```bash
   cd <clone-folder>
   git branch --show-current
   ls *.yml
   ```

   The second command prints `<id>`. The third lists the pipeline files at the top of the clone. `<pipeline-file>` is the one your pipeline runs, which its page on the server names at the top when you open Pipelines, the pipeline, then Edit.

   In the Windows form, copy the new Windows form over the definition, keeping the name the pipeline on the server reads, and make your changes to it again. A new version of the additions can change the definition's steps, as 0.2.1 did for the build of a protected branch, so a definition left as it was keeps the earlier steps. Your changes are the lines in the table below, the `atcWheels` variable, and the kit's steps.

   PowerShell:

   ```powershell
   Copy-Item <atc-package-folder>\pipeline\azure-pipelines-atc-windows.yml <pipeline-file> -Force
   notepad <pipeline-file>
   ```

   Bash:

   ```bash
   cp <atc-package-folder>/pipeline/azure-pipelines-atc-windows.yml <pipeline-file>
   nano <pipeline-file>
   ```

   The second command opens the file. Change these lines, and save it.

   | Line | Change |
   | --- | --- |
   | The branch names under `trigger` | Keep one name, the integration branch, and remove the others |
   | `agentPool:` under `variables` | The name of the agent pool your agent is in, `<agent-pool>` |
   | `evidenceRoot:` under `variables` | `<evidence-store>`, as a full path on the agent |
   | `atcVenv:` under `variables` | A folder of its own for the repository, such as `$(Agent.HomeDirectory)\<repository>-atc-venv` |
   | `- checkout: self` | Add the line `clean: true` under it, at the same indent as `fetchDepth` |

   The Windows form reads `atcWheels` from the pipeline on the server. Where your earlier file set `atcWheels` under `variables`, set it on the server instead. Open Pipelines, the pipeline, Edit, then Variables, select New variable, type `atcWheels` as the name and `<agent-wheel-folder>` as the value, select OK, then Save. The kit's steps, which link each pull request to its change and run the gate, are not needed for ATC to run. Where your team uses them, add them as the Steps section gives them for the Windows form, in its steps that add the kit's variables, the kit's install and link steps, and the kit's gate.

   In the container form, open the file the same way, change the `atcImage` line under `variables` to the new image's name, and save it.

   In the wheel form, find the step named `Install ATC and the additions package`, or `Install ATC and the program's package` in a definition copied before the package was renamed. Replace the lines of its `script` from the line that starts `WHEELS=` to the line that starts `echo "program scripts` or `echo "additions scripts`, with these, where `<atc-release>` and `<atc-build>` are the versions of ATC's release and of your new build.

   ```yaml
         WHEELS="$(atcWheels)"
         ADDITIONS_WHEEL="$(ls "$WHEELS"/atc_additions-*.whl | sort -V | tail -1)"
         echo "additions package: $ADDITIONS_WHEEL"
         python3 -m venv "$(atcVenv)"
         "$(atcVenv)/bin/python" -m pip uninstall -y -q atc_program_additions || true
         "$(atcVenv)/bin/python" -m pip install --no-index --find-links "$WHEELS" "$WHEELS/atc-<atc-release>-py3-none-any.whl"
         "$(atcVenv)/bin/python" -m pip install --no-deps --no-index --force-reinstall "$WHEELS/atc-<atc-build>-py3-none-any.whl"
         "$(atcVenv)/bin/python" -m pip install --no-index --find-links "$WHEELS" \
             --force-reinstall --no-deps "$ADDITIONS_WHEEL"
         "$(atcVenv)/bin/atc-lab" version
         LAB_DIR="$("$(atcVenv)/bin/python" -c 'import lab, os; print(os.path.dirname(lab.__file__))')"
         echo "##vso[task.setvariable variable=labDir]$LAB_DIR"
         echo "additions scripts: $LAB_DIR"
   ```

   The `uninstall` line takes out the earlier package, which installs the same folder as the new one, and passes on an agent that does not have it. Set the step's `displayName` to `Install ATC and the additions package`. In the same file, change `atc_program_additions` to `atc_additions` wherever else it appears, such as in the message of the step named `Assert the wheel folder is named`, and save the file.

6. Bring the definition in by a pull request. Save it on your branch, send the branch to the server, and open the pull request, as the first step and the last step of [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) give, with the definition's name as `<pipeline-file>` and a commit message that says what moved, such as `Move the pipeline to additions 0.2.1`. The pipeline exists already, so skip that page's steps between them.

7. Read the pull request's build. In the Windows form, the log of `Install ATC and the additions package` has `additions package:` with the new additions wheel's name, `ATC release:` and `ATC build:` with each wheel's filename, then a line that ends with `ATC Version:` and your build's version. In the wheel form, the log of `Install ATC and the additions package` has `additions package:` with the new wheel's name, and a line that ends with `ATC Version:` and your new build's version, such as `6.13.0+local.1`. In the container form, `Assert the image is on the agent` reads `image present:` with the new image's name. Have the pull request reviewed and completed. After it completes, the earlier image can come off the agent in the container form.

## Pipeline Variables

The definition declares these variables. Change one in the file.

| Variable | Form | Value |
| --- | --- | --- |
| `agentPool` | Each form | The agent pool |
| `evidenceRoot` | Each form | The evidence store's folder, as the agent reaches it |
| `atcConfiguration` | Each form | The configuration file, `atc_config.yaml` |
| `atcOutput` | Each form | The folder the `output_directory` line of the configuration names, `atc_output` |
| `fetchLfs` | Each form | `true` to fetch the files kept with Git Large File Storage |
| `atcImage` | Container form | The name of your ATC image, `<atc-image>` |
| `atcVenv` | Wheel form and Windows form | The folder on the agent the build installs ATC into |
| `changeRequestExport` | Wheel form and Windows form | Leave it empty while the repository has no export folder, and the step that reads it then reads `skipped`. Once the requirements developer has put the folder in the repository, which is `requirements/cr-exports` as [Write Requirement Files From A Change Request Export](Write-Requirement-Files-From-A-Change-Request-Export.md) gives it, set the variable to that folder, and each build runs the conversion |
| `PYTHONPATH` | Wheel form and Windows form | The checkout folder, so ATC finds a plugin the repository keeps of its own |
| `PYTHONUTF8` | Windows form | `1`, so ATC writes the check mark of its summary to the build's log |
| `CM_WORKSPACE` | Each form | The kit's workspace folder |
| `CM_ENV` | Wheel form and container form | The folder the build installs the kit into. The Windows form installs the kit into `atcVenv` |

## Run Identity

The definition gives each ATC command the same identity, and ATC writes it into each export file.

| ATC option | Value in the build |
| --- | --- |
| `--branch` | `Build.SourceBranch` without `refs/heads/` at its start. A pull request's build has a branch of the form `refs/pull/<id>/merge` |
| `--build_id` | `Build.BuildId` |
| `--pipeline_id` | `System.DefinitionId`. The variable `Build.DefinitionId` is empty on Azure DevOps Server, and ATC needs a whole number |
| `--is_protected_branch` | Present when the branch has a policy that is enabled and blocks a merge |

The step named `Determine branch protection` reads the branch's policies from the server with the build's own token. A pull request's build records the branch as unprotected, since no policy applies to the pull request's merge commit. A build of the integration branch records it as protected once the branch has a blocking policy. When the server refuses the request, the step fails the build, so each run records a value the step read.

The run record of a build differs between the two forms in the fields this table gives.

| Field | Wheel form | Container form |
| --- | --- | --- |
| `atc_version` | The version alone, such as `6.13.0+local.1` | The whole line, such as `ATC Version: 6.13.0+local.1` |
| Branch protection | `measured` | `unknown` |
| Source paths | The checkout folder on the agent | `/project`, the folder the repository is mounted at in the container |

## Store By Hand

To try the store before a pipeline exists, run the store script on the output of a run by hand, such as the run [Add ATC To A Repository](Add-ATC-To-A-Repository.md) ends with. Run it from the top of the clone, with the ATC environment active. `<atc-package-folder>` is the folder your additions are installed in, which the step that prints that folder gives. `<pipeline-name>` is a name you make up for the pipeline, and `<branch>` is the branch you are on. The script is a Bash script. On Windows, run it with the Bash that Git for Windows installs, by its full path, since the name `bash` alone can start another program there. Its Python steps run the Python that the `ATC_PYTHON` variable names, and `python3` without it. A Windows environment has `python.exe` and no `python3`, so in PowerShell set the variable to the environment's Python first, with `$env:ATC_PYTHON = (Get-Command python).Source -replace '\\', '/'`.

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

It exits 1 and prints a line that starts `disagrees:` for an export file whose build differs from the folder's, which is what a stored set of mixed runs gives. The Evidence Store section of [ATC](../Concepts/ATC.md) lists the store script's exit codes and its messages.

## Check

Open the pull request from the steps. Once the build validation is in place, the server starts the pipeline for it, and the pull request's Overview page lists the build. Where no build appears, select Queue beside the build's row there.

Read the build's log step by step. `<id>` is the pull request's id, and `<work-item>` is the Feature's id.

| Step | Form | Log of a good build |
| --- | --- | --- |
| `Assert git is present` | Wheel form and Windows form | `git version` and the version. In the Windows form, then `bash:` and the path of the `bash.exe` Git for Windows installs |
| `Assert the wheel folder is named` | Wheel form and Windows form | The names of the wheel files |
| `Install ATC and the additions package` | Wheel form and Windows form | In the Windows form, `additions package:`, `ATC release:`, and `ATC build:` with each wheel's filename, then `installed, and listed the wheels` where the step installed, or `installed already` where the wheels match the last install. In each, a line that ends with `ATC Version:` and the version of your build, such as `6.13.0+local.1`, then the last line of your additions' install, which in this page's example reads `additions scripts:` and a folder |
| `Identify the agent and assert Docker` | Container form | The agent's name, the image's name, and the version of Docker |
| `Assert the image is on the agent` | Container form | `image present:` and the image's name |
| `Determine branch protection` | Each form | `policy lookup HTTP status: 200` |
| `Link the pull request to its change` | Each form | `Pull request <id> linked to <work-item> (Feature)`, or `Pull request <id> is linked to <work-item> already` where a person or an earlier build linked it first |
| `Validate the configuration` | Each form | `Issues to address: 0` |
| `Adapt artifacts` | Each form | One `discovered` line for a plugin, with the count of files it found |
| `Build trace metrics, reports, and quality gates` | Each form | A line that ends `quality gate passed!` for each gate, then `Added the commit to` and a count of CSV reports |
| `Post the gate outcome to the pull request` | Wheel form and Windows form | The pull request shows a status named `atc/quality-gates` |
| `Store the evidence in a directory` | Each form | `run record written:` and a path, then `job status:`, `address:`, and `files stored:` |
| `Publish the evidence set` | Each form | The build has an artifact named `atc-evidence` |

The steps from the status post to the publish step also run when a quality gate fails, so a failed run's evidence is stored too. The container form has no step that posts a status. The pull request shows the build itself as passed or failed.

Then complete the pull request. The merge starts a build of the integration branch, since the `trigger` lines name that branch. In that build the link step is skipped, ATC runs, the step named `Stop the build when the change is not approved` prints the commit's row with the status `authorized`, and the store step stores the run. The build has a second artifact, named `cm-evidence`. Set the pipeline's default branch to the integration branch as well, so a build you queue by hand builds that branch, as the Check of [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives at its end.

Have the configuration management lead collect the runs, as [Use ATC With The Kit](Use-ATC-With-The-Kit.md) shows. `cm pipeline runs --verify` lists both builds with `intact` in the `Evidence` column.

## Untested

The image build under Container Image needs a runtime image and a package index and has not been run. The wheel form and the container form, edited as the steps say, have not run on an agent, and the step that runs the repository's tests has not run. A pull request's build and a build of the integration branch on your agent prove them, with the log lines the Check section gives.

The Windows form, edited as the steps say with the kit's steps, ran on a Windows agent of the evaluation server at agent version 4.275.0, with Windows PowerShell 5.1, Python 3.14, and Git for Windows. A pull request's build passed each step, and its merge started a build of the integration branch, which passed each step on the protected branch, printed the commit's row with `authorized`, and kept both artifacts. The lead's `cm pipeline runs --verify` read both runs as `intact`.

Under Move The Pipeline To A New Build, the Windows form's move to a new version of the additions ran, from the pull request's build through the build of the integration branch. The wheel form's install lines with the earlier package's `uninstall` ran on the evaluation server's agent with ATC chosen by version. The wheel form's lines naming each ATC wheel by its filename have not run, and neither has the container form's move. The first pull request's build after the move proves them, with the log lines that section's last step gives.

## Failures

| Message in the build | Cause | Fix |
| --- | --- | --- |
| `ERROR: You must give at least one requirement to install`, from the install of the new additions in Move The Pipeline To A New Build | `<atc-wheel-folder>` has no `atc_additions` wheel, such as after the earlier one was deleted and before the new one was built | Build the new wheel, as the first step of that section gives after the pull, then run the install again |
| `Cannot overwrite the item`, a wheel's path, and `with itself`, from the copy in Move The Pipeline To A New Build | `<agent-wheel-folder>` is `<atc-wheel-folder>`, so the command tried to copy each wheel onto itself, and each file stays as it was | Go on, since the agent has the new wheels already. The next step is the one that makes the Feature |
| `FAIL: the pipeline variable atcWheels does not name a folder on this agent` | The pipeline has no `atcWheels` variable, or the path is wrong | Set the variable on the pipeline, as the steps show |
| `FAIL: git is not on PATH` | The agent's account finds no Git | Install Git for the account the agent runs as |
| `No matching distribution found for` and a package's name, in the step `Install ATC and the additions package` | A wheel is missing from the ATC wheel folder | Copy the whole folder to the agent again |
| `No matching distribution found for python-tds`, in the step `Install the kit from the wheel folder` | The agent's kit folder has the kit's wheel and not the wheel of `python-tds` | Download the wheel into that folder, as [Build The Kit Wheel Folder](Build-The-Kit-Wheel-Folder.md) gives, then queue the build again |
| `Docker did not answer on this agent` | Docker is stopped or missing on the agent | Start Docker, or use the wheel form on a Linux agent |
| `This agent does not hold` and an image's name | The image is missing on the agent, or `atcImage` has another name | Load the image on the agent, or correct `atcImage` in the file |
| The install step prints a version with no plus sign | The step installed ATC's release alone, or the wheel folder lacks your build | Change the install step as the steps show, and check the wheel folder |
| `The build identity was refused by the policy API, HTTP 401`, or `HTTP 403` | The build service cannot read the repository's policies | Give the project's build service Read on the repository |
| `Could not record the quality gate outcome` with `403` and `TF401027`, in the step `Post the gate outcome to the pull request`, which still passes, and the pull request has no `atc/quality-gates` status | The project's build service lacks `Contribute to pull requests` on the repository | Have the project administrator give it, as [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md) gives in its permissions step, then queue the build again |
| `The policy configuration route is absent on this server, HTTP 404` | The server does not answer the request for branch policies | Tell the people who keep the server. The build fails until the server answers |
| `The evidence root does not exist:` and a path | `evidenceRoot` names a folder that is not on the agent | Make the folder, or correct `evidenceRoot` in the file |
| `The evidence root is not writable by this account:` and a path | The agent's account cannot write to the folder | Give the agent's account write access |
| `The run address is already occupied:` and an address | The evidence store has a run of this build already | Leave the stored run as it is. A build has an identifier of its own, so look for a run that was copied into the store by hand under this build's address |
| `The stored set holds 2 exports folders, so it mixes runs` | The agent kept `atc_output` from an earlier build | Add `clean: true` to the checkout step |
| `The set states an identifier ATC invents when no pipeline supplies one` | An ATC command ran without `--build_id` or `--pipeline_id` | Restore the options in the definition from the copy the additions install |
| `Issues to address:` with a count above 0 | The configuration has an issue | Run `validate` on your own computer, as [Add ATC To A Repository](Add-ATC-To-A-Repository.md) shows |
| `One or more quality gates failed their checks` | A quality gate failed | The developer fixes the finding. [Fix A Refused Commit Or A Failed ATC Run](Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) says how |
| `is not on <integration-branch> in the store` at the gate's step, in a build you queued by hand | The build is on another branch than the integration branch and belongs to no pull request. Its ATC run is stored all the same, and the step that keeps the gate's evidence is skipped, since the gate wrote none | Queue the build on the integration branch |
| No build of the integration branch starts after a merge | The pipeline has no trigger that reads its file, so the server reads no `trigger` line, or the `trigger` lines do not name the integration branch as the server spells it | Run `cm pipeline create --branch <integration-branch> --file <pipeline-file>`. Where `Trigger from the file` reads `absent`, run it again with `--write`, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives. Otherwise correct the name under `trigger` by a pull request. For this merge, queue a build at the merge commit, as [Act On A Stopped Build](Act-On-A-Stopped-Build.md) gives under Queue A Build Of A Commit |
| A message of the kit's install, link, or gate step | The kit's wheel is missing from `<wheel-folder>`, `settings.toml` is missing from the top of the repository, or the token in `cm-token` is refused | [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) lists these messages |
