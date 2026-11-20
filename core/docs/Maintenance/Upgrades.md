# Upgrades

Bring the kits and ATC to a later version. The configuration management lead does this, with the pipeline engineer where the additions to ATC changed. After this page, each workspace runs the later cm-kit, each build installs it, and Bravo has the same wheels as Alpha.

Do the sections in order. ATC Pipeline is only for an upgrade whose additions changed. Earlier Kit is only for going back after an upgrade.

## Before You Begin

- The clones from [Computer](../Installation/Computer.md), and a terminal set up for the kits. See New Terminal on [Workspaces](../Installation/Workspaces.md).
- `<wheel-folder>`, `<cmdb-wheel-folder>`, and `<atc-wheel-folder>`, the system's wheel folders, which the agent installs from. Read this page in the system's filled copy, which has your folders in place. See [Filled Manuals](../Installation/Filled-Manuals.md).
- The line `kit.wheels` in `cm-local.toml` of each workspace folder, naming `<wheel-folder>`. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).
- A clone of each product repository, which the next section explains. `<repository-clone>` is the folder of one of them.
- A product owner to approve a Feature for each product repository, and a second person to approve its pull request. See [Pipelines](../Configuration/Pipelines.md).

### Repository Kinds

The page changes two kinds of repository. Keep them apart as you read.

| Repository | What it is | What the upgrade changes in it |
| --- | --- | --- |
| The settings repository | The repository your workspace folder is a clone of. Its `workspace.toml` pins the kit a build installs. Its `compliance` folder has the stage each build runs, and its `steps` folder has ATC's steps | `workspace.toml`, the stage, and ATC's steps, by a pull request. Then a tag |
| A product repository | A repository whose builds run the kit | The line of its pipeline file that names the settings repository's tag, by a pull request |

A product repository's pipeline file reads the settings repository at a tag. The lines look like this.

```yaml
resources:
  repositories:
    - repository: settings
      type: git
      name: <project>/<settings-repository>
      ref: refs/tags/<settings-tag>

extends:
  template: compliance/pipeline.yml@settings
```

A change to the settings repository reaches a product repository's builds only when its `ref:` line names a tag that has the change. So one pull request cannot change each build at once. The upgrade changes the settings repository, tags it, and then moves each product repository's `ref:` line to the tag.

A product repository with the line `template: compliance/pipeline.yml@settings` takes its ATC steps from the settings repository. A product repository without it keeps the ATC steps in its own pipeline file, such as `azure-pipelines-atc-windows.yml`. ATC Pipeline treats the two kinds apart.

## Clones

Do this on Alpha.

Pull each clone, and fetch the tags of ATC's source. `<atc-source>` is your copy of ATC's source, from Clones on [Computer](../Installation/Computer.md). `<atc-mirror>` is the address of the repository with ATC's source and the tags of your build, which the README of your additions names under ATC. The last two commands show the build of ATC the additions need, and the ATC wheels in `<atc-wheel-folder>`.

PowerShell:

```powershell
git -C <kit-repository> pull --ff-only
git -C <cmdb-kit-folder> pull --ff-only
git -C <additions-clone> pull --ff-only
git -C <atc-source> fetch <atc-mirror> --tags
Get-Content <additions-clone>\lab\ATC_BUILD
Get-ChildItem <atc-wheel-folder>\atc-*.whl | Select-Object Name
```

Git Bash:

```bash
git -C <kit-repository> pull --ff-only
git -C <cmdb-kit-folder> pull --ff-only
git -C <additions-clone> pull --ff-only
git -C <atc-source> fetch <atc-mirror> --tags
cat <additions-clone>/lab/ATC_BUILD
ls <atc-wheel-folder>/atc-*.whl
```

Git shows the files each pull changed, or `Already up to date.` The fetch shows `[new tag]` and the tag for each tag your copy lacked. Then comes the build, such as `6.13.0+local.2`, and the names of ATC's wheels. Where no wheel's name has that build in it, ATC's build changed, and Wheels makes its wheel.

## Wheels

Do this on Alpha.

Build cm-kit's wheel, the wheel of `kit-core`, the core the kits share, and the wheel of the platform module into cm-kit's `dist` folder. Build CMDB-kit's wheel into its own `dist` folder, and the additions' wheel into the additions clone's `dist` folder. Each build first deletes what an earlier build left, since Windows refuses to let a build write over it. Then download the packages the kits install with into `<wheel-folder>`. The download skips a wheel the folder has, and fetches one it lacks. Where Alpha reaches its own package index and not the internet, add `--index-url <index-address>` to each build and to the download.

PowerShell:

```powershell
cd <kit-repository>
Remove-Item -Recurse -Force build, cm_kit.egg-info, core\build, core\kit_core.egg-info, platform\build, platform\cm_kit_platform.egg-info -ErrorAction SilentlyContinue
Remove-Item dist\cm_kit-*.whl, dist\kit_core-*.whl, dist\cm_kit_platform-*.whl -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel .\core --no-deps --wheel-dir dist
py -m pip wheel .\platform --no-deps --wheel-dir dist
cd <cmdb-kit-folder>
Remove-Item -Recurse -Force build, dist, cmdb_kit.egg-info -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
cd <additions-clone>
Remove-Item -Recurse -Force lab\build, lab\atc_additions.egg-info, dist -ErrorAction SilentlyContinue
py -m pip wheel --no-deps -w dist .\lab
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
```

Git Bash:

```bash
cd <kit-repository>
rm -rf build cm_kit.egg-info core/build core/kit_core.egg-info platform/build platform/cm_kit_platform.egg-info
rm -f dist/cm_kit-*.whl dist/kit_core-*.whl dist/cm_kit_platform-*.whl
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel ./core --no-deps --wheel-dir dist
py -m pip wheel ./platform --no-deps --wheel-dir dist
cd <cmdb-kit-folder>
rm -rf build dist cmdb_kit.egg-info
py -m pip wheel . --no-deps --wheel-dir dist
cd <additions-clone>
rm -rf lab/build lab/atc_additions.egg-info dist
py -m pip wheel --no-deps -w dist ./lab
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
```

Each build shows `Successfully built` and the package's name. The name of each wheel in a `dist` folder has its version, such as `cmdb_kit-0.3.3-py3-none-any.whl`. Where that version is earlier than the highest of the same package in the system's folder, the clone was not pulled to the later version. Do Clones again, then this section. pip can add a line that starts `[notice] A new release of pip is available`, and the build is good with it. The download ends with a line that starts `Successfully downloaded`, and shows `File was already downloaded` for each wheel the folder had. The `cffi` wheel it fetches is for this computer's Python version, so each computer that installs from the folder needs the same version. For Bravo's version, see Kit Wheel Folders And Manuals on [Closed Network](../Installation/Closed-Network.md).

Where ATC's build changed, make ATC's wheel folder again. See ATC Wheel Folder on [Kits](../Installation/Kits.md).

## ATC Pipeline

Do this where the additions changed, before System Install. A build installs the highest additions wheel in `<atc-wheel-folder>`. A pipeline with a step the later additions lack fails once that folder has the later wheel. So the pipelines take the later steps first, while their builds still install the earlier wheel. System Install then puts the later wheel in the folder.

The later steps reach a product repository in one of two ways, from Repository Kinds under Before You Begin.

- A product repository that extends the compliance stage takes them from the step template in the settings repository. See Step Template.
- A product repository with its own ATC pipeline file takes them in that file. See Repository Files.

### Later Additions

Install the later additions in your ATC environment from the clone's `dist` folder. Then read the folder the additions are installed in. Name the environment's own Python, since `python` alone is cm-kit's, which has no additions.

PowerShell:

```powershell
<atc-env>\Scripts\python -m pip install --no-index --no-deps --force-reinstall (Get-ChildItem <additions-clone>\dist\atc_additions-*.whl).FullName
$lab = <atc-env>\Scripts\python -c "import lab, os; print(os.path.dirname(lab.__file__))"
```

Git Bash:

```bash
<atc-env>/Scripts/python -m pip install --no-index --no-deps --force-reinstall <additions-clone>/dist/atc_additions-*.whl
lab=$(<atc-env>/Scripts/python -c "import lab, os; print(os.path.dirname(lab.__file__))")
```

The install ends with `Successfully installed` and the additions' name with the later version. The second line shows no line. The later step template and pipeline definitions are in the `pipeline` folder of `$lab`. In a terminal opened later, run the second line again.

### Step Template

Do this in your workspace folder, the settings repository's clone. Copy the later step template over the one the repository has, and compare the two. `<id>` is the id of the Feature for the upgrade.

PowerShell:

```powershell
cd <workspace-folder>
git checkout main
git pull
git checkout -b <id>-atc
Copy-Item "$lab\pipeline\steps\atc-windows.yml" steps\atc-windows.yml -Force
git diff steps
```

Git Bash:

```bash
cd <workspace-folder>
git checkout main
git pull
git checkout -b <id>-atc
cp "$lab/pipeline/steps/atc-windows.yml" steps/atc-windows.yml
git diff steps
```

Where `git diff` shows no line, the step template did not change. Go back to `main` with `git checkout main`, delete the branch with `git branch -D <id>-atc`, and go on to Repository Files.

Where `git diff` shows lines, the template changed. A line that starts with `-` is in the repository's template and not in the later one. A line that starts with `+` is the later template's. Commit and push the template.

PowerShell:

```powershell
git add steps
git commit -m "The ATC step template of the later additions"
git push -u origin <id>-atc
```

Git Bash:

```bash
git add steps
git commit -m "The ATC step template of the later additions"
git push -u origin <id>-atc
```

Git shows `* [new branch]` and the branch's name. Bring it in by a pull request a member of the configuration management group approves. Then tag the merge, and move each product repository that extends the compliance stage to the tag. See Tag and Tag Move under Settings Tag. Their builds then run the later template with the earlier wheel, and pass.

### Repository Files

Find each product repository with its own ATC pipeline file. `cm pipeline policies` lists each repository of the settings file with its pipeline and the pipeline's file. The command reads the server, so set the token in the terminal first. See Scopes on [Tokens](../Installation/Tokens.md).

PowerShell:

```powershell
cm pipeline policies
```

Git Bash:

```bash
cm pipeline policies
```

Read the rows named `Gate step`. The `Detail` column names the pipeline of the repository's build policy, then the pipeline's file.

```text
Repository    Policy     Result   Detail
<repository>  Gate step  present  <repository> ATC build, /azure-pipelines-atc-windows.yml
<repository>  Gate step  present  <repository> pull request build, /cm-pipeline.yml
```

Open each file the rows name on the server. Open the project, then Repos, then Files. Choose the repository and its integration branch, and select the file. A file with the line `template: compliance/pipeline.yml@settings` extends the compliance stage, and Step Template covered it. A file named `cm-pipeline.yml` runs the kit alone and has no ATC step. Leave both. A file with the ATC steps written out, such as `azure-pipelines-atc-windows.yml`, is its own ATC pipeline file. Move each such file with the next steps.

The command finds a pipeline through the Build policy of a repository's integration branch. So also open each project's Pipelines page, and select All, which lists each pipeline. Open a pipeline that runs ATC, and select Edit. The page shows the repository and the file's name above the file's text. A file named `azure-pipelines-atc.yml` came from the definition for a Linux agent.

A branch made before the move keeps the earlier file until it takes the integration branch in. Tell the developers to merge the integration branch into a branch they build by itself.

### Definition

Do this in `<repository-clone>`. Make a Feature and a branch named by its id. See Feature Branch on [Pipelines](../Configuration/Pipelines.md). Then copy the later definition over the pipeline's file, keeping the file's name. `<pipeline-file>` is that file, such as `azure-pipelines-atc-windows.yml`.

PowerShell:

```powershell
cd <repository-clone>
Copy-Item "$lab\pipeline\azure-pipelines-atc-windows.yml" <pipeline-file> -Force
git diff <pipeline-file>
```

Git Bash:

```bash
cd <repository-clone>
cp "$lab/pipeline/azure-pipelines-atc-windows.yml" <pipeline-file>
git diff <pipeline-file>
```

The copy shows no line. Where `git diff` shows no line, the definition did not change, and the repository needs no move. In a clone where Git turns line ends into CRLF, `git diff` first shows `warning: in the working copy of`, the file's name, and `LF will be replaced by CRLF the next time Git touches it`. The warning changes no line of the comparison. For a file that came from the Linux definition, type `azure-pipelines-atc.yml` in place of `azure-pipelines-atc-windows.yml` in the copy.

`git diff` compares the copy with the file the branch had. A line that starts with `-` is in the repository's file and not in the copy. Each such line is a change of yours to make again, or part of a step the later additions lack. A line that starts with `+` is the later definition's.

### Changes Made Again

Make your changes to the copy again, from the lines `git diff` marks with `-`. Keep the repository's own value for each. See Pipeline Values and Test Step under ATC Pipeline on [ATC](../Configuration/ATC.md).

| Part of the file | Change to make again |
| --- | --- |
| The branch names under `trigger` | The repository's integration branch alone, and the comment above them where it names the branch |
| `agentPool` | The agent pool's name |
| `evidenceRoot` | The evidence store's path |
| `atcVenv` | The repository's own folder on the agent |
| `fetchLfs` | `true` where the repository keeps files with Git Large File Storage |
| `changeRequestExport` | The repository's folder of change request exports, where its file names one |
| `CM_WORKSPACE` | The line `CM_WORKSPACE: $(Build.SourcesDirectory)` under `variables` |
| The `checkout` step | `clean: true`, where the copy lacks it |
| The kit's install step and link step | Both, before `Validate the configuration`, with the repository's own wheel folder |
| The gate | Before `Store the evidence in a directory` |
| The gate's evidence step | At the end of the file |
| The token variable's name | In each `env` block, where the repository's file names another than `CM_TOKEN` |
| The test step | The repository's own, before `Build trace metrics, reports, and quality gates` |

Leave out a step the later definition lacks. Run `git diff <pipeline-file>` again. Each line it marks is a change of the additions, or part of a step you left out.

### Definition Pull Request

Commit the file with a message that says what moved, such as `Move the pipeline to the later additions (<id>)`. Push the branch, and open a pull request into the integration branch. See Push under Settings Tag for a push that does not end. Before you complete the pull request, read the Feature and the policies. See Feature Approval and Pull Request Policies under Settings Tag.

The pull request's build installs the earlier additions wheel, since the folder does not have the later one yet. It passes on the later definition. Its log of `Install ATC and the additions package` names the wheel, and ends a line with `ATC Version:` and your build's version.

## System Install

Do this on Alpha. Where the additions changed, do it after ATC Pipeline, once each product repository runs the later ATC steps.

Copy the built wheels into the system's folders, which the agent installs from. Then install the kits in your environments. For each kit, the first install puts the later wheel in place of the earlier one and leaves the other packages alone. The second reads what the later kit needs and installs each package the environment lacks, from the same folder.

PowerShell:

```powershell
Copy-Item <kit-repository>\dist\cm_kit-*.whl, <kit-repository>\dist\kit_core-*.whl, <kit-repository>\dist\cm_kit_platform-*.whl <wheel-folder> -Force
Copy-Item <cmdb-kit-folder>\dist\cmdb_kit-*.whl <cmdb-wheel-folder> -Force
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <cmdb-wheel-folder>
Copy-Item <additions-clone>\dist\atc_additions-*.whl <atc-wheel-folder> -Force
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Git Bash:

```bash
cp -f <kit-repository>/dist/cm_kit-*.whl <kit-repository>/dist/kit_core-*.whl <kit-repository>/dist/cm_kit_platform-*.whl <wheel-folder>/
cp -f <cmdb-kit-folder>/dist/cmdb_kit-*.whl <cmdb-wheel-folder>/
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <cmdb-wheel-folder>
cp -f <additions-clone>/dist/atc_additions-*.whl <atc-wheel-folder>/
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> cm-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Each first install ends with `Successfully installed` and the kit's name with its version. Each second install ends with `Successfully installed` and the packages it added, or shows `Requirement already satisfied` for each one. `cm --version` and `cmdb --version` show the later versions. Where ATC's build changed, install ATC again in `<atc-env>`. See ATC on [Kits](../Installation/Kits.md).

Where the platform module is installed in `<kit-env>`, install its later wheel there too.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit-platform
```

Git Bash:

```bash
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit-platform
```

The install ends with `Successfully installed` and `cm-kit-platform` with its version. Workspace Upgrade pins that version for each workspace, and the builds install it.

Keep the earlier wheels in the folders. A workspace runs the cm-kit version it pins until Workspace Upgrade moves it, from an environment built from those wheels. A build installs the version the settings repository pins at its tag until Settings Tag moves it. A build's additions install takes the highest additions wheel of its folder.

Fill the manuals again, so your filled copies have the later pages. See cm-kit Manual and CMDB-kit Manual on [Filled Manuals](../Installation/Filled-Manuals.md). A later kit can read settings lines the earlier one did not. Read [Settings File](../Reference/Settings-File.md) in the later manual against your settings files, and add each line your work needs.

## Workspace Upgrade

Do this in each workspace folder. `<kit-version>` is the later cm-kit version, such as `0.12.0`. See first what the upgrade changes, then upgrade the workspace and read the status.

PowerShell:

```powershell
cm --workspace <workspace-folder> workspace upgrade --kit <kit-version> --dry-run
cm --workspace <workspace-folder> workspace upgrade --kit <kit-version>
cm --workspace <workspace-folder> record status
```

Git Bash:

```bash
cm --workspace <workspace-folder> workspace upgrade --kit <kit-version> --dry-run
cm --workspace <workspace-folder> workspace upgrade --kit <kit-version>
cm --workspace <workspace-folder> record status
```

The first command builds the later version's environment, `envs\cm-kit-<kit-version>` in the workspace folder, where the workspace has none. It shows `Built` and the folder. The dry run then shows the store's format and the kit's, such as `record.db is format 2; cm-kit writes format 2`. A line follows for each migration it would run and each table and column it would add. Then comes `Would pin cm-kit` and the version, with each module package and its version after `with`. It ends with `Dry run: nothing changed`.

The upgrade waits for the commands running in the workspace to finish. It shows `Backed up to` and the folder of the copy, such as `<workspace-folder>\backups\20261116-192757`. Then it shows each migration it ran, each table and column it added, and the store's format. The last line is `Pinned cm-kit`, the version, and `in workspace.toml`, with the version before. Keep the backup folder's name with your records until the next backup. Earlier Kit puts it back.

The status shows a row for each record type, with `0` in the `Rows` column of each one added. The rows the store had keep their counts. See Store Format on [Records](../User-Guide/cm-kit/Records.md) and Workspace Pin on [Workspaces](../Installation/Workspaces.md).

## CMDB-kit Model

Do this in CMDB-kit's workspace folder, where its settings file names the workspace's own `model` folder. A workspace that reads the installed kit's model has the later model already, so go on to CM Tables. The upgrade replaces the workspace's model files with the kit's, and adds the values of the kit's lists that the workspace lacks. It keeps each record and each list value the workspace has. See first what it adds, then upgrade the model and check it.

PowerShell:

```powershell
cmdb model upgrade --dry-run
cmdb model upgrade
cmdb model check
```

Git Bash:

```bash
cmdb model upgrade --dry-run
cmdb model upgrade
cmdb model check
```

The dry run shows `Would add:`, then a line for each type, attribute, and list value the later model adds. The last line gives their counts. The upgrade shows the same lines without `Would add:`. The check shows `no fault`. Where the workspace's model has a type or an attribute the kit's lacks, the upgrade stops, names each one, and changes no file. Ask the CM Lead whether the kit's model should have it.

## CM Tables

Do this where CMDB-kit's later model adds CM tables. Plan them, then write the script of what the database lacks. Leave `--empty` off the script, so it reads the database's tables and creates only the missing ones. The script and the check sign in to the database. Where CMDB-kit's workspace signs in with a SQL login, set its password in this terminal first, in `CMDB_PASSWORD`. See CMDB-kit Password on [Tokens](../Installation/Tokens.md).

PowerShell:

```powershell
cmdb tables plan
cmdb tables script
```

Git Bash:

```bash
cmdb tables plan
cmdb tables script
```

The plan shows the database with the count of its tables. The script command shows `Wrote`, the path of `output/scripts/<cm-database>.sql` in CMDB-kit's workspace, and the count of its statements. A count of `0 statements` means the database has each table of the later model. Otherwise give the file to a DBA to run in `<cm-database>`, or apply the statements yourself where the kit's sign-in can create tables. See CM Tables on [CM Tables](../Configuration/CM-Tables.md). Then check the tables.

PowerShell:

```powershell
cmdb tables check
```

Git Bash:

```bash
cmdb tables check
```

The check shows the database's name and `ready`. Then check the warehouse's tables against the plan, and create what they lack. See Warehouse Tables on [Warehouse](../Configuration/Warehouse.md).

## Settings Tag

Move the builds to the later kit. A build installs the cm-kit version that `workspace.toml` pins in the settings repository, at the tag its `ref:` line names. Workspace Upgrade changed `workspace.toml` in your workspace folder. This section brings that change into the settings repository, tags it, and moves each product repository's `ref:` line to the tag.

### Pin Commit

Do this in your workspace folder. Write the compliance stage again with the later kit, since the stage's install step comes from the kit. A settings repository made before the kit wrote `workspace.toml` has no line `!/workspace.toml` in its `.gitignore`, so Git leaves the pin out. The commands add that line where it is missing.

PowerShell:

```powershell
cd <workspace-folder>
git checkout main
git pull
git checkout -b <id>
if (-not (Select-String -Path .gitignore -Pattern '^!/workspace\.toml$' -Quiet)) { Add-Content .gitignore "!/workspace.toml" }
cm pipeline template --compliance | Out-File -Encoding ascii compliance\pipeline.yml
git add .gitignore workspace.toml compliance
git commit -m "The kit pinned at <kit-version>"
git push -u origin <id>
```

Git Bash:

```bash
cd <workspace-folder>
git checkout main
git pull
git checkout -b <id>
grep -qx '!/workspace.toml' .gitignore || printf '!/workspace.toml\n' >> .gitignore
cm pipeline template --compliance > compliance/pipeline.yml
git add .gitignore workspace.toml compliance
git commit -m "The kit pinned at <kit-version>"
git push -u origin <id>
```

Git shows `* [new branch]` and the branch's name. Open a pull request into `main`, and have a member of the configuration management group approve it. Complete it.

### Tag

Tag the merge in your workspace folder. `<settings-tag>` is the next tag, such as `settings-10` where the newest is `settings-9`. `git tag --list "settings-*"` shows the tags the clone has.

PowerShell:

```powershell
cd <workspace-folder>
git checkout main
git pull
git tag -a <settings-tag> -m "The kit pinned at <kit-version>"
git push origin <settings-tag>
cm pipeline policies --write
```

Git Bash:

```bash
cd <workspace-folder>
git checkout main
git pull
git tag -a <settings-tag> -m "The kit pinned at <kit-version>"
git push origin <settings-tag>
cm pipeline policies --write
```

Git shows `* [new tag]` and the tag. The last command lets pipelines extend the compliance stage at the tag. Its row `<settings-repository>  Required template` reads `added`, with the stage and the tag.

### Tag Move

Find the product repositories still on an earlier tag. The check reads the server, so the token is set in the terminal.

PowerShell:

```powershell
cm --workspace <workspace-folder> settings check
```

Git Bash:

```bash
cm --workspace <workspace-folder> settings check
```

The check shows a row for each product repository whose `ref:` line names an earlier tag. The `Fault` column reads `Earlier tag`, and the `Detail` column names its tag and the newest, such as `settings-9, newest settings-10`. It can show other faults too. See Settings Audit on [Monitoring](Monitoring.md).

Move each repository the rows name. In `<repository-clone>`, make a Feature and a branch named by its id. See Feature Branch on [Pipelines](../Configuration/Pipelines.md). Then change the tag on the `ref:` line. `<pipeline-file>` is the file with the `ref:` line, such as `cm-pipeline.yml`.

PowerShell:

```powershell
cd <repository-clone>
$file = (Resolve-Path <pipeline-file>).ProviderPath
[IO.File]::WriteAllText($file, ([IO.File]::ReadAllText($file) -replace 'ref: refs/tags/\S+', 'ref: refs/tags/<settings-tag>'))
git diff <pipeline-file>
```

Git Bash:

```bash
cd <repository-clone>
sed -i 's#ref: refs/tags/[^ ]*#ref: refs/tags/<settings-tag>#' <pipeline-file>
git diff <pipeline-file>
```

The change commands show no line. They keep the file's line ends, so `git diff` shows only the `ref:` line. The line that starts with `-` names the earlier tag, and the line that starts with `+` names `<settings-tag>`. Commit the file with a message such as `The settings at <settings-tag> (<id>)`, and push the branch.

PowerShell:

```powershell
git commit -am "The settings at <settings-tag> (<id>)"
git push -u origin <id>
```

Git Bash:

```bash
git commit -am "The settings at <settings-tag> (<id>)"
git push -u origin <id>
```

Git shows `* [new branch]` and the branch's name. Open a pull request into the integration branch. Its build reads the settings repository at `<settings-tag>`, and installs the kit version pinned there.

### Push

Where `git push` shows no line and does not end, press Ctrl+C. The repository's Git Large File Storage hook is waiting to sign in, and the terminal shows no prompt. Push with the token in a header, and with no credential helper. See Token For Git on [Server Connection](../Troubleshooting/Server-Connection.md) for the line that makes `$pair`.

PowerShell:

```powershell
git -c http.extraHeader="Authorization: Basic $pair" -c credential.helper= push origin <id>
```

Git Bash:

```bash
git -c http.extraHeader="Authorization: Basic $pair" -c credential.helper= push origin <id>
```

Git shows the branch it pushed.

### Feature Approval

Before you complete a product repository's pull request, open its Feature and read the State box. It reads the approved state once the approval took. Where it reads another state, such as `New`, the approval did not take, as when the server refuses that state from the account that set it. Have an account the project lets approve a Feature set the state, and read the box again.

A pull request completed before the approval took still merges. The build of the integration branch that follows then fails at `Stop the build when the change is not approved`. Approve the Feature, then queue that build again, and it passes.

### Pull Request Policies

Before you complete the pull request, also read its policies. Its Overview page has a box at the top with a line for each kind of policy. A line `All required checks succeeded` covers the build and the linked work item, and View checks lists each one with its state. A line such as `2 required reviewers must approve` names the reviewers the branch still waits for. Complete the pull request once each line has a green mark.

A reviewer's approval can go back to no vote before you complete. Where the branch's policy resets votes on a push, a commit you push after the approval takes the vote away. The timeline then has the line `Vote of`, the reviewer, and `was reset: Changes pushed to source branch`. Have the reviewer approve again, and read the policies once more.

![The Overview page of a pull request after a push, with 1 of 2 required checks failed for its work item, 2 required reviewers must approve, each reviewer at No review yet, and the line that the reviewer's vote was reset](../../src/setup/examples/screenshots/pull-request-overview-after-a-vote-reset.png)

### Build Check

Once each product repository's pull request completes, queue one build of it on its integration branch. Open the project, then Pipelines, the repository's pipeline, Run pipeline, and Run. The build's step `Install the kit from the wheel folder` shows `Looking in links:` with `<wheel-folder>`. It names the later kit wheel and the wheel of each module package the pin names. For a repository with ATC, the step `Install ATC and the additions package` names the additions wheel. Each build passes.

Run `cm settings check` again. It shows no row with `Earlier tag`.

## Bravo

Move the wheels and each kit's manual to Bravo as a transfer, with a folder of files that has `cm-wheels`, `cmdb-wheels`, `atc-wheels`, `cm-kit-docs`, `cm-kit-core-docs`, and `cmdb-kit-docs`. See Files Folder on [Closed Network](../Installation/Closed-Network.md) and Transfer on [Transfers](../User-Guide/cm-kit/Transfers.md). On Bravo, wait for `cm transfer receive` to show `Result: intact`.

Where the additions changed, do ATC Pipeline for Bravo's repositories first. In Later Additions, type the `atc-wheels` folder of the arrival folder in place of `<additions-clone>\dist`. Then copy the wheel folders into place. See Wheel Folders On Bravo on [Kits](../Installation/Kits.md). Copy the contents of each manual folder into the folder it came from on Alpha.

PowerShell:

```powershell
Copy-Item -Recurse -Force <arrival-folder>\cm-kit-docs\* <kit-repository>\docs
Copy-Item -Recurse -Force <arrival-folder>\cm-kit-core-docs\* <kit-repository>\core\docs
Copy-Item -Recurse -Force <arrival-folder>\cmdb-kit-docs\* <cmdb-kit-folder>\docs
```

Git Bash:

```bash
cp -r <arrival-folder>/cm-kit-docs/. <kit-repository>/docs
cp -r <arrival-folder>/cm-kit-core-docs/. <kit-repository>/core/docs
cp -r <arrival-folder>/cmdb-kit-docs/. <cmdb-kit-folder>/docs
```

The commands show no line. `<kit-repository>\core\docs` and `<cmdb-kit-folder>\docs` each have `Manual.md` at their top. Then do the install commands of System Install with Bravo's folders, and Workspace Upgrade in each of Bravo's workspace folders. Do CM Tables where the model changed, and Settings Tag with Bravo's settings repository.

## Earlier Kit

Do this only to go back to the earlier kit after an upgrade. Put back the store and the pin the upgrade copied, then build the earlier version's environment where the workspace has none. `<upgrade-backup>` is the folder the upgrade named after `Backed up to`.

PowerShell:

```powershell
Copy-Item -Force <upgrade-backup>\record.db, <upgrade-backup>\workspace.toml <workspace-folder>
cm --workspace <workspace-folder> workspace environment
cm --workspace <workspace-folder> record status
```

Git Bash:

```bash
cp <upgrade-backup>/record.db <upgrade-backup>/workspace.toml <workspace-folder>
cm --workspace <workspace-folder> workspace environment
cm --workspace <workspace-folder> record status
```

The copy shows no line. The environment command shows the earlier version, and the status shows the row counts the store had before the upgrade. A decision recorded with a command after the upgrade is not in the copy, so the person who made it records it again.

Where the backup has no `workspace.toml`, the workspace had no pin before the upgrade. Put back `record.db`, delete `workspace.toml` from the workspace folder, and install the earlier wheel into `<kit-env>`. `<earlier-version>` is the earlier kit's version, such as `0.11.0`.

PowerShell:

```powershell
Copy-Item -Force <upgrade-backup>\record.db <workspace-folder>
Remove-Item <workspace-folder>\workspace.toml
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall cm-kit==<earlier-version>
```

Git Bash:

```bash
cp <upgrade-backup>/record.db <workspace-folder>
rm <workspace-folder>/workspace.toml
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall cm-kit==<earlier-version>
```

The install ends with `Successfully installed` and the earlier kit's version.

A product repository builds the kit its `ref:` line's tag pins. To take its builds back too, move its `ref:` line to the tag before the upgrade. See Tag Move under Settings Tag.

## Examples

On Nov 16, 2026 the system on the development computer went from cm-kit 0.12.1 to 0.12.2, in PowerShell, with the platform module installed beside the kit. Wheels built cm-kit 0.12.2, `kit-core` 0.5.0, and `cm-kit-platform` 0.1.0 from the clone. System Install put them in `C:\cm\kits\cm-wheels` and in the kit's environment.

```text
Successfully installed cm-kit-platform-0.1.0
cm 0.12.2
```

In `C:\cm\projects\proto-workspace`, pinned at 0.12.1, Workspace Upgrade built the workspace's 0.12.2 environment and pinned the platform module with the kit.

```text
record.db is format 2; cm-kit writes format 2
Would pin cm-kit 0.12.2 with cm-kit-platform 0.1.0 in workspace.toml, from 0.12.1
Dry run: nothing changed. Run cm workspace upgrade to make these changes
Built C:\cm\projects\proto-workspace\envs\cm-kit-0.12.2 with cm-kit 0.12.2, cm-kit-platform 0.1.0 from C:\cm\kits\cm-wheels
Backed up to C:\cm\projects\proto-workspace\backups\20261116-233146
record.db is format 2
Pinned cm-kit 0.12.2 with cm-kit-platform 0.1.0 in workspace.toml, from 0.12.1
```

`C:\cm\projects\cm-workspace` gave the same lines with its own backup folder. In Settings Tag, the settings repository took the pin and the compliance stage by a pull request, and the merge was tagged `settings-9`. Data-Viewer's pull request then moved its `ref:` line to `settings-9`. Its build installed the pinned versions and linked the pull request to its change.

```text
Successfully installed cffi-2.1.1 cm-kit-0.12.2 cm-kit-platform-0.1.0 cryptography-50.0.2 kit-core-0.5.0 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
Pull request 1769 is linked to 4555 by hand; its change is 4555
```

Route-Planner moved to the tag the same way, and the builds of both integration branches after the merges passed. `cm settings check` then listed both workspaces at `cm-kit 0.12.2` with their environments built.

## Check

`cm --version` and `cmdb --version` show the later versions. Each workspace folder's `workspace.toml` names the later cm-kit version, and `cm workspace environment` shows `Each installed wheel matches its copy`. `cm settings check` shows no row with `Earlier tag`. Where the additions changed, the settings repository's step template and each product repository's own ATC pipeline file are the later ones. One build of each product repository installed the later wheels and passed. On Bravo, the transfer shows `intact`, and the same checks pass.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `[WinError 5] Access is denied`, naming `cm_kit.egg-info` | An earlier build left the folder | Run the build step from its first line, which deletes it |
| `invalid choice` and a command the manual names | The installed kit is older than the manual | Install the later wheel again with `--force-reinstall` |
| `Could not find a version that satisfies the requirement cm-kit` | The later wheel is missing from the wheel folder | Copy the wheel there, and run the install again |
| `No matching distribution found for pyOpenSSL`, or for `cryptography` or `cffi`, in a build's install step or in the second install command | The wheel folder lacks that package's wheel, or has it for another Python version | Download the packages into the folder on a computer with the agent's Python version. See Wheels |
| `You are trying to use encryption but pyOpenSSL does not work` | The kit was installed with the first install command alone | Run the second install command of System Install |
| `ERROR: You must give at least one requirement to install`, from the additions install | The `dist` folder has no additions wheel | Build the wheel again. See Wheels |
| The workspace folder, then `runs cm-kit`, the version, and `whose environment is not built` | The workspace pins a version whose environment is not in `envs` | Run `cm workspace environment` |
| The version, then `is earlier than the pin` | `--kit` names an earlier version than the workspace pins | Go back with Earlier Kit |
| `cm.lock is in use by another run`, from `cm workspace upgrade` | A command ran in the workspace for 30 seconds or more, such as a load or the scheduled checks | Wait for it to finish, and run the upgrade again |
| `record.db is format`, then `reads`, the formats, and `Install the cm-kit release that wrote it` | An earlier kit opened a store a later kit upgraded | Run the command in the workspace's pinned kit, or go back with Earlier Kit |
| `ALTER TABLE only allows columns to be added that can contain nulls` | The later model requires an attribute, and the table has rows | See Troubleshooting on [CM Tables](../Configuration/CM-Tables.md) |
| `CMDB_PASSWORD is not set`, from `cmdb tables script` or `cmdb tables check` | CMDB-kit's workspace signs in with a SQL login, and the terminal has no password | Set it. See CMDB-kit Password on [Tokens](../Installation/Tokens.md) |
| `ModuleNotFoundError: No module named 'lab'`, from the line that sets `$lab` | `python` alone is cm-kit's, which is first on the path | Run the line with `<atc-env>\Scripts\python`. See Later Additions |
| `Cannot find path`, naming `steps\atc-windows.yml`, from the copy in Step Template | `$lab` is not set in this terminal, or the additions have no step template | Run the second line of Later Additions again. Where the error stays, the additions predate the step template, and the settings repository has none to change |
| A build fails at a step the later additions lack | The pipeline's ATC steps are the earlier ones, and the folder has the later additions | Bring the later steps in. See ATC Pipeline |
| `Earlier tag`, from `cm settings check` | The product repository's `ref:` line names an earlier tag than the newest | Move it. See Tag Move |
| `git push` shows no line and does not end | The repository's Git Large File Storage hook asks to sign in, and the terminal shows no prompt | Press Ctrl+C, and push with the token in a header. See Push |
| The integration branch's build fails at `Stop the build when the change is not approved`, after a pull request completed | The Feature's approval did not take | Have an account the project lets approve a Feature set the state, then queue the build again. See Feature Approval |
| The pull request does not complete, and the reviewers' policy waits though a reviewer approved | A push to the branch after the approval reset the vote | Have the reviewer approve again. See Pull Request Policies |
| `couldn't find remote ref HEAD`, from the fetch of ATC's tags | `<atc-mirror>` is a bundle file or a repository with no `HEAD` | Run `git -C <atc-source> fetch <atc-mirror> "refs/tags/*:refs/tags/*"` |
| `fatal: could not read Username for`, then the remote's address and `terminal prompts disabled` | The clone's `origin` asks for a sign-in the terminal cannot give | Pull from a remote your account reads with no sign-in, and name that remote and its branch after `pull` |
| `Result: differs` on Bravo | A file changed on the way | Stop, and report it to the data transfer agent |
| A folder named `cm-kit-docs`, `cm-kit-core-docs`, or `cmdb-kit-docs` inside a `docs` folder on Bravo | The manual's folder was copied in place of its contents | Delete that folder, and copy the contents. See Bravo |
