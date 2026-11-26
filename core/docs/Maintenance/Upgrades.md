# Upgrades

Bring cm-kit, CMDB-kit, or ATC to a later version. The configuration management lead does this, with the pipeline engineer where ATC changed. After this page, your computer, your workspaces, and the builds run the later kits, and Bravo has the same wheels as Alpha.

Kits To Upgrade says which sections each kit needs. Leave out the sections of a kit you are not upgrading.

## Before You Begin

- The clones from [Computer](../Installation/Computer.md), and a terminal set up for the kits. See New Terminal on [Workspaces](../Installation/Workspaces.md).
- The system's wheel folders, which the agent installs from. `<wheel-folder>` is cm-kit's, `<cmdb-wheel-folder>` is CMDB-kit's, and `<atc-wheel-folder>` is ATC's.
- The line `kit.wheels` in `cm-local.toml` of each workspace folder, naming `<wheel-folder>`. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).
- A Feature for the upgrade, approved by a product owner. `<id>` is its id. See Feature Branch on [Pipelines](../Configuration/Pipelines.md).
- A second account to approve each Feature and each pull request the upgrade opens. The product owner approves the Feature from an account other than the one that made it. A member of each required reviewer group other than you approves each pull request. The server counts no author's vote on their own pull request.
- The last build of each repository's integration branch passed. See Integration Branch Check on [Development](../User-Guide/cm-kit/Development.md).

## Kits To Upgrade

Each kit is upgraded on its own. Upgrade one, or more than one in the same pass.

### cm-kit

Follow each section from Wheels to Bravo, with the cm-kit part of each. Leave out CMDB-kit Model and CM Tables.

### CMDB-kit

Follow each section from Wheels to Bravo, with the CMDB-kit part of each. Leave out Workspace Upgrade and Version Line, which move cm-kit alone.

### ATC

Follow ATC alone, at the end of the page. It has an order of its own, since each pipeline names the additions version it installs.

## Wheels

Do this on Alpha. Pull the kit's clone, and build its wheel into the clone's `dist` folder. Each build first deletes what an earlier build left, since Windows refuses to let a build write over it. Where Alpha reaches its own package index and not the internet, add `--index-url <index-address>` to each `pip` command.

### cm-kit Wheels

Build cm-kit's wheel, the wheel of `kit-core`, the core the kits share, and the wheel of the platform module.

PowerShell:

```powershell
git -C <kit-repository> pull --ff-only
cd <kit-repository>
Remove-Item -Recurse -Force build, cm_kit.egg-info, core\build, core\kit_core.egg-info, platform\build, platform\cm_kit_platform.egg-info -ErrorAction SilentlyContinue
Remove-Item dist\cm_kit-*.whl, dist\kit_core-*.whl, dist\cm_kit_platform-*.whl -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel .\core --no-deps --wheel-dir dist
py -m pip wheel .\platform --no-deps --wheel-dir dist
```

Git Bash:

```bash
git -C <kit-repository> pull --ff-only
cd <kit-repository>
rm -rf build cm_kit.egg-info core/build core/kit_core.egg-info platform/build platform/cm_kit_platform.egg-info
rm -f dist/cm_kit-*.whl dist/kit_core-*.whl dist/cm_kit_platform-*.whl
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel ./core --no-deps --wheel-dir dist
py -m pip wheel ./platform --no-deps --wheel-dir dist
```

The pull shows the files it changed, or `Already up to date.` Each build shows `Successfully built` and the package's name. The name of each wheel in `dist` has its version, such as `cm_kit-0.13.0-py3-none-any.whl`. Where the version is earlier than the highest in `<wheel-folder>`, the pull did not reach the later version. Pull again, then build again. `pip` can add a line that starts `[notice] A new release of pip is available`, and the build is good with it.

### CMDB-kit Wheels

Build CMDB-kit's wheel.

PowerShell:

```powershell
git -C <cmdb-kit-folder> pull --ff-only
cd <cmdb-kit-folder>
Remove-Item -Recurse -Force build, dist, cmdb_kit.egg-info -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
```

Git Bash:

```bash
git -C <cmdb-kit-folder> pull --ff-only
cd <cmdb-kit-folder>
rm -rf build dist cmdb_kit.egg-info
py -m pip wheel . --no-deps --wheel-dir dist
```

The build shows `Successfully built cmdb-kit`, and `dist` has the wheel, such as `cmdb_kit-0.5.0-py3-none-any.whl`.

### Packages

Download the packages the kits install with into each wheel folder. The download skips a wheel the folder has, and fetches one it lacks.

PowerShell:

```powershell
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <cmdb-wheel-folder>
```

Git Bash:

```bash
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <cmdb-wheel-folder>
```

Each download ends with a line that starts `Successfully downloaded`, and shows `File was already downloaded` for each wheel the folder had. The `cffi` wheel it fetches is for this computer's Python version. So each computer that installs from the folder needs the same version. For Bravo's version, see Kit Wheel Folders And Manuals on [Closed Network](../Installation/Closed-Network.md).

## Wheel Folders

Copy the later wheels into the system's folders. The agent installs from these folders, and so do your environments. The earlier wheels stay until Earlier Wheels under Bravo, since a workspace or a build can still pin them.

### cm-kit Folder

PowerShell:

```powershell
Copy-Item <kit-repository>\dist\cm_kit-*.whl, <kit-repository>\dist\kit_core-*.whl, <kit-repository>\dist\cm_kit_platform-*.whl <wheel-folder> -Force
```

Git Bash:

```bash
cp -f <kit-repository>/dist/cm_kit-*.whl <kit-repository>/dist/kit_core-*.whl <kit-repository>/dist/cm_kit_platform-*.whl <wheel-folder>/
```

The copy shows no line.

### CMDB-kit Folder

PowerShell:

```powershell
Copy-Item <cmdb-kit-folder>\dist\cmdb_kit-*.whl <cmdb-wheel-folder> -Force
```

Git Bash:

```bash
cp -f <cmdb-kit-folder>/dist/cmdb_kit-*.whl <cmdb-wheel-folder>/
```

The copy shows no line.

## Kit Install

Install the later kit in your own environments, which run the `cm` and `cmdb` you type. Each kit takes two installs. The first puts the later wheel in place of the earlier one and leaves the other packages alone. The second installs each package the later kit needs and the environment lacks, from the same folder.

### cm-kit Install

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
cm --version
```

Git Bash:

```bash
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> cm-kit
cm --version
```

The first install ends with `Successfully installed` and `cm-kit` with its version. The second ends with `Successfully installed` and the packages it added, or shows `Requirement already satisfied` for each one. `cm --version` shows the later version.

Where the platform module is installed in `<kit-env>`, install its later wheel there too.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit-platform
```

Git Bash:

```bash
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit-platform
```

The install ends with `Successfully installed` and `cm-kit-platform` with its version.

### CMDB-kit Install

PowerShell:

```powershell
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
cmdb --version
```

Git Bash:

```bash
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
cmdb --version
```

The installs end as cm-kit's do, and `cmdb --version` shows the later version.

### Filled Manuals

Fill the manuals again, so your filled copies have the later pages. See cm-kit Manual and CMDB-kit Manual on [Filled Manuals](../Installation/Filled-Manuals.md). A later kit can read settings lines the earlier one did not. Read [Settings File](../Reference/Settings-File.md) in the later manual, and add each line your work needs.

## Workspace Upgrade

Do this in each of cm-kit's workspace folders. A workspace runs the cm-kit version its `workspace.toml` pins, from its own environment, so the install in `<kit-env>` leaves it on the earlier version. The upgrade builds the later version's environment, moves the store to the later format, and pins the later version. `<kit-version>` is the later cm-kit version, such as `0.13.0`. See first what the upgrade changes, then upgrade the workspace and read the status.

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

The first command builds the environment `envs\cm-kit-<kit-version>` in the workspace folder, where the workspace has none, and shows `Built` and the folder. The dry run then shows the store's format and the kit's, such as `record.db is format 2; cm-kit writes format 2`. A line follows for each migration it would run and each table and column it would add. Then comes `Would pin cm-kit` and the version, with each module package and its version after `with`. It ends with `Dry run: nothing changed`.

The upgrade waits for the commands running in the workspace to finish. It shows `Backed up to` and the folder of the copy, such as `<workspace-folder>\backups\20261116-192757`. Keep that folder's name until the next backup, since Earlier Kit puts it back. Then it shows each migration it ran, each table and column it added, and the store's format. The last line is `Pinned cm-kit`, the version, and `in workspace.toml`, with the version before.

The status shows a row for each record type, with `0` in the `Rows` column of each one added. The rows the store had keep their counts. See Store Format on [Records](../User-Guide/cm-kit/Records.md).

Your workspace folder is a clone of the settings repository. So the upgrade changed the `workspace.toml` the builds read too, and Version Line brings that change to them.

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

## Version Line

Move the builds to the later cm-kit. A build reads the settings repository on its version line, the branch the `branch` line of the app's `settings` section names. `<settings-line>` is that branch, such as `release/1`. The build installs the cm-kit version that `workspace.toml` pins on the line. So one pull request into the line moves each build to the later kit, and no product repository changes. A product repository is one whose builds run the kit. Where the settings repository has no line yet, do First Line once, then Pin Commit.

### First Line

Do this once, in your workspace folder, the settings repository's clone. `<line-name>` is the name you give the line, such as `release/1`. Make the line from `main`, and push it.

PowerShell:

```powershell
cd <workspace-folder>
git checkout main
git pull
git checkout -b <line-name>
git push -u origin <line-name>
```

Git Bash:

```bash
cd <workspace-folder>
git checkout main
git pull
git checkout -b <line-name>
git push -u origin <line-name>
```

Git shows `* [new branch]` and `<line-name>`. Then name the line in the app's settings. Make a branch named by the Feature's id from `<line-name>`. Open the app's `settings.toml` in a text editor. Under `[settings]`, set the `branch` line to `branch = "<line-name>"`, or add that line where the section has none. Commit it, push the branch, and bring it into `<line-name>` by a pull request a member of the configuration management group approves. See Settings Section on [Settings File](../Reference/Settings-File.md).

Once the pull request completes, work on the line in your workspace folder with `git checkout <line-name>`. Then protect the line, and require the compliance stage on it.

PowerShell:

```powershell
cm --workspace <workspace-folder> pipeline policies --write
```

Git Bash:

```bash
cm --workspace <workspace-folder> pipeline policies --write
```

The settings repository's rows name `<line-name>`. Its required reviewer row reads `added`, with the configuration management group. Its row `Required template` reads `added`, with the stage at `refs/heads/<line-name>`.

Then change each product repository's pipeline file once, so it reads the line. `cm settings check` shows each one still on a tag, with `Other settings ref` in the `Fault` column. In each, make a branch named by the Feature's id from its integration branch. See Feature Branch on [Pipelines](../Configuration/Pipelines.md). Open its pipeline file in a text editor, such as `cm-pipeline.yml`. Type `refs/heads/<line-name>` in place of the ref after `ref:` in its `resources` section, and save the file. Commit it, push the branch, and complete its pull request once its build passes and a reviewer approves. After that, the repository's pipeline file changes no more for an upgrade.

### Pin Commit

Do this in your workspace folder. Write the compliance stage again with the later kit, since the stage's install step comes from the kit. A settings repository made before the kit wrote `workspace.toml` has no line `!/workspace.toml` in its `.gitignore`, so Git leaves the pin out. The commands add that line where it is missing.

PowerShell:

```powershell
cd <workspace-folder>
git checkout <settings-line>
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
git checkout <settings-line>
git pull
git checkout -b <id>
grep -qx '!/workspace.toml' .gitignore || printf '!/workspace.toml\n' >> .gitignore
cm pipeline template --compliance > compliance/pipeline.yml
git add .gitignore workspace.toml compliance
git commit -m "The kit pinned at <kit-version>"
git push -u origin <id>
```

Git shows `* [new branch]` and the branch's name. Open a pull request into `<settings-line>`, have a member of the configuration management group approve it, and complete it. See Pull Request on [Pipelines](../Configuration/Pipelines.md). From the merge on, each build installs the later kit.

### Build Check

Run one build of each product repository's integration branch. Open the project, then Pipelines, the repository's pipeline, Run pipeline, and Run. The step `Install the kit from the wheel folder` shows `Looking in links:` with `<wheel-folder>`, and names the later kit wheel. Each build passes.

Then run the audit. It reads the server, so set the token in the terminal first. See Scopes on [Tokens](../Installation/Tokens.md).

PowerShell:

```powershell
cm --workspace <workspace-folder> settings check
```

Git Bash:

```bash
cm --workspace <workspace-folder> settings check
```

The audit shows no row with `Other settings ref`. It can show other faults. See Settings Audit on [Monitoring](Monitoring.md).

## Bravo

Move the upgrade to Bravo as a transfer. Do Earlier Wheels first, so the transfer has only the wheels in use. Do it after Build Check, once `cm settings check` shows no row with `Other settings ref`. A product repository that still reads a tag builds with the kit that tag pins.

### Earlier Wheels

Delete the wheels no workspace or build uses. A wheel is in use where it is the newest of its package, where a workspace or the builds pin its version, or where such a wheel requires its version. The command reads each workspace the line `workspaces` in `cm-local.toml` names, and the pin on `<settings-line>`. It leaves ATC's folder alone. List first, then delete.

PowerShell:

```powershell
cm --workspace <workspace-folder> workspace wheels --folder <cmdb-wheel-folder>
cm --workspace <workspace-folder> workspace wheels --folder <cmdb-wheel-folder> --delete
```

Git Bash:

```bash
cm --workspace <workspace-folder> workspace wheels --folder <cmdb-wheel-folder>
cm --workspace <workspace-folder> workspace wheels --folder <cmdb-wheel-folder> --delete
```

The first command shows `Folder:` and each folder, with a line for each wheel. A wheel to delete reads `unused`. A wheel to keep reads `kept` with its reason, such as `newest` or `pinned by` and the workspace. The last line is `Would delete`, the count, and `Run with --delete to delete them`. The second command deletes those wheels and ends with `Deleted` and the count.

### Transfer

Move the wheel folders and each kit's manual as a transfer. Its folder of files has `cm-wheels` and `cmdb-wheels`, with `atc-wheels` where ATC changed. It also has the manuals, in `cm-kit-docs`, `cm-kit-core-docs`, and `cmdb-kit-docs`. See Files Folder on [Closed Network](../Installation/Closed-Network.md) and Transfer on [Transfers](../User-Guide/cm-kit/Transfers.md). On Bravo, wait for `cm transfer receive` to show `Result: intact`.

### Arrival

Copy the wheel folders into place on Bravo. See Wheel Folders On Bravo on [Kits](../Installation/Kits.md). Then copy the contents of each manual folder into the folder it came from on Alpha.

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

The commands show no line. `<kit-repository>\core\docs` and `<cmdb-kit-folder>\docs` each have `Manual.md` at their top. Then follow the sections from Kit Install to Version Line on Bravo, with Bravo's folders and repositories, and Earlier Wheels after them.

## Earlier Kit

Do this only to go back to the earlier cm-kit after an upgrade. Put back the store and the pin the upgrade copied, then build the earlier version's environment where the workspace has none. `<upgrade-backup>` is the folder the upgrade named after `Backed up to`.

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

The copy shows no line. The environment command shows the earlier version, and the status shows the row counts the store had before the upgrade. A decision recorded with a command after the upgrade is not in the copy, so the person who made it records it again. The environment needs the earlier wheel in `<wheel-folder>`, so go back before Earlier Wheels deletes it.

Where the backup has no `workspace.toml`, the workspace had no pin before the upgrade. Put back `record.db`, delete `workspace.toml` from the workspace folder, and install the earlier wheel into `<kit-env>`. `<earlier-version>` is the earlier kit's version, such as `0.12.5`.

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

The builds keep the kit the line pins. To take them back too, revert the pin commit on the line. On the server, open the pin commit's completed pull request, select Revert, and complete the pull request it opens. See Pin Commit under Version Line.

## ATC

Do this where ATC's build or the additions changed. The pipeline engineer does it with you. Each pipeline names the additions version it installs, so the earlier and the later additions wheels can both be in `<atc-wheel-folder>`. A pipeline that extends the compliance stage installs the version the stage's `atcAdditions` parameter names, unless its file passes its own. A pipeline with its own full definition installs the version its `atcAdditions` variable names, and the highest version in the folder where that variable is empty.

The work goes in this order.

- Pipeline Listing checks that each pipeline that runs ATC names its version or extends the stage.
- ATC Folder copies the later wheel in. No build changes, since each build still installs the version it names.
- Step Template moves the stage's version and its steps in one pull request of the settings repository. Each build that extends the stage then installs the later additions.
- Definition moves each repository that keeps its own full definition.

### Upgrade Feature

Make one Feature for the upgrade in the settings repository's project, with a Story under it for each repository whose file changes. The step template's pull request is in that project, and each Story links one repository's pull request. See Feature Branch on [Pipelines](../Configuration/Pipelines.md), and Change In Several Repositories on [Development](../User-Guide/cm-kit/Development.md).

### Pipeline Listing

List each pipeline on the collection that runs ATC. The command reads each project your token can read, and leaves the server as it was.

PowerShell:

```powershell
cm pipeline definitions
```

Git Bash:

```bash
cm pipeline definitions
```

The command shows a row for each pipeline that runs ATC, and exits 0.

```text
Project      Definition  Repository     File                              Pin            Stage  Listed  Note
<project>    <id>        <repository>   /azure-pipelines-atc-windows.yml  stage default  yes    yes
<project>    <id>        <repository>   /azure-pipelines-atc-windows.yml  0.2.12         no     yes
<project>    <id>        <repository>   /azure-pipelines-atc-windows.yml  highest        no     no
```

Read each row's `Pin` and `Stage` columns.

| Pin | Stage | What the row means | What to do |
| --- | --- | --- | --- |
| `stage default` | `yes` | The file extends the stage and takes the stage's version | Leave it. Step Template moves it |
| A version | `yes` | The file extends the stage and passes its own version | Leave it until Definition, where you move its version |
| A version | `no` | The file has its own full definition and names its version | Leave it until Definition |
| `highest` | `no` | The file has its own full definition and names no version. It installs the highest wheel in the folder | Before ATC Folder, move the file onto the stage. See Repository Onto The Stage |
| Empty | `no` | The note says why the file could not be read | Open the file on the server, and treat it as the row it would be |

A row whose note reads `disabled` is a pipeline the server queues no build for. It runs no build, so leave it as it is. A row whose `Listed` column reads `no` is a repository no settings file of your workspaces lists. Add it before its file extends the stage. See Repository In Another Project on [Workspaces](../Installation/Workspaces.md).

### Repository Onto The Stage

Do this for each row whose `Pin` reads `highest`, in `<repository-clone>`, on a branch named by its Story's id from the integration branch. Replace the pipeline's file with a short file that extends the stage and passes the repository's own values. `<pipeline-file>` is the file the row names, such as `azure-pipelines-atc-windows.yml`.

```yaml
trigger:
  - <integration-branch>

resources:
  repositories:
    - repository: settings
      type: git
      name: <settings-project>/<settings-repository>
      ref: refs/heads/<settings-line>

extends:
  template: compliance/pipeline.yml@settings
  parameters:
    pool: <agent-pool>
    wheelFolder: <wheel-folder>
    atcWheels: <atc-wheel-folder>
    atcVenv: $(Agent.HomeDirectory)\<repository>-atc-venv
```

`<settings-project>` and `<settings-repository>` are the settings repository's project and name. `<settings-line>` is the line the product repositories read, which the `branch` line of the settings section on that line names. Add each line of the table whose value differs from the default, from the variables of the repository's earlier file.

| Parameter | Default | Set it where |
| --- | --- | --- |
| `fetchLfs` | `false` | The repository keeps files with Git Large File Storage |
| `evidenceRoot` | `C:\cm\evidence` | The repository's evidence store is another folder |
| `changeRequestExport` | Empty | The repository keeps change request exports, such as `requirements/cr-exports` |
| `atcAdditions` | The stage's version | The repository stays on another additions version |
| `steps` | None | The repository has its own test step. Copy the step under `steps`, with four more spaces of indent |

Commit the file with the message `The ATC build extends the compliance stage (<story-id>)`, push the branch, and open the pull request. See Pull Request on [Development](../User-Guide/cm-kit/Development.md).

The first build of the pipeline waits for the right to read the settings repository. The build's page shows that the pipeline needs permission to access a resource. Select View, then Permit, then Permit again. The build then shows the steps of the stage, with the repository's test step after `Adapt artifacts`.

### ATC Clones

Pull the additions' clone, and fetch the tags of ATC's source. `<atc-source>` is your copy of ATC's source, from Clones on [Computer](../Installation/Computer.md). `<atc-mirror>` is the address of the repository with ATC's source and the tags of your build, which the README of your additions names under ATC. The last two commands show the build of ATC the additions need, and the ATC wheels in `<atc-wheel-folder>`.

PowerShell:

```powershell
git -C <additions-clone> pull --ff-only
git -C <atc-source> fetch <atc-mirror> --tags
Get-Content <additions-clone>\lab\ATC_BUILD
Get-ChildItem <atc-wheel-folder>\atc-*.whl | Select-Object Name
```

Git Bash:

```bash
git -C <additions-clone> pull --ff-only
git -C <atc-source> fetch <atc-mirror> --tags
cat <additions-clone>/lab/ATC_BUILD
ls <atc-wheel-folder>/atc-*.whl
```

The fetch shows `[new tag]` and the tag for each tag your copy lacked. Then comes the build, such as `6.13.0+local.3`, and the names of ATC's wheels. Where no wheel's name has that build in it, ATC's build changed. Make ATC's wheel folder again. See ATC Wheel Folder on [Kits](../Installation/Kits.md).

### Additions Wheel

Build the additions' wheel into the clone's `dist` folder. The build writes the commit it was built from into the wheel, so a build's log names the additions' commit. The clone needs no change of its own, and its branch at the tip of the remote's.

PowerShell:

```powershell
cd <additions-clone>
py -m lab.assemble.build_additions --output dist
```

Git Bash:

```bash
cd <additions-clone>
py -m lab.assemble.build_additions --output dist
```

The build ends with `built atc_additions-<version>-py3-none-any.whl with lab/BUILD_COMMIT` and the commit. `<version>` is the later additions version. Where the clone has a change of its own, or its branch is behind the remote's, the first line says so and the build stops. Commit or put away the change, pull, and build again.

### Later Additions

Install the later additions in your ATC environment from the clone's `dist` folder. Then read the folder the additions are installed in. Name the environment's own Python, since `python` alone is cm-kit's, which has no additions.

PowerShell:

```powershell
<atc-env>\Scripts\python -m pip install --no-index --no-deps --force-reinstall (Get-ChildItem <additions-clone>\dist\atc_additions-<version>-*.whl).FullName
$lab = <atc-env>\Scripts\python -c "import lab, os; print(os.path.dirname(lab.__file__))"
```

Git Bash:

```bash
<atc-env>/Scripts/python -m pip install --no-index --no-deps --force-reinstall <additions-clone>/dist/atc_additions-<version>-*.whl
lab=$(<atc-env>/Scripts/python -c "import lab, os; print(os.path.dirname(lab.__file__))")
```

The install ends with `Successfully installed` and the additions' name with the later version. The second line shows no line. The later step template and pipeline definition are in the `pipeline` folder of `$lab`. In a terminal opened later, run the second line again.

### ATC Folder

Copy the later wheel into ATC's folder once each row of Pipeline Listing names a version or extends the stage. First copy the folder to a backup folder, `<wheel-backup-folder>`, and compare the copy. Where ATC's build changed, install ATC again in `<atc-env>`. See ATC on [Kits](../Installation/Kits.md).

PowerShell:

```powershell
robocopy <atc-wheel-folder> <wheel-backup-folder> /E
Copy-Item <additions-clone>\dist\atc_additions-<version>-py3-none-any.whl <atc-wheel-folder>
Get-ChildItem <atc-wheel-folder>\atc_additions-*.whl | Select-Object Name
```

Git Bash:

```bash
cp -r <atc-wheel-folder>/. <wheel-backup-folder>/
diff -r <atc-wheel-folder> <wheel-backup-folder>
cp <additions-clone>/dist/atc_additions-<version>-py3-none-any.whl <atc-wheel-folder>/
ls <atc-wheel-folder>/atc_additions-*.whl
```

`robocopy` ends with a table whose `Failed` column reads 0. `diff -r` shows no line. The last command shows the earlier and the later additions wheels. Queue a build of a pipeline that extends the stage. See Build Queued Again. Its step `Install ATC and the additions package` still names the earlier wheel, such as `additions package: atc_additions-0.2.12-py3-none-any.whl`, and the build passes. On Bravo, follow this section with the `atc-wheels` folder of the arrival folder in place of `<additions-clone>\dist`.

### Step Template

Move the stage's version and the step template together, in the settings repository's clone, `<workspace-folder>`, on a branch named by the Feature's id from `<settings-line>`.

PowerShell:

```powershell
cd <workspace-folder>
git fetch origin
git checkout -b <id>-atc origin/<settings-line>
Copy-Item "$lab\pipeline\steps\atc-windows.yml" steps\atc-windows.yml -Force
git diff steps
```

Git Bash:

```bash
cd <workspace-folder>
git fetch origin
git checkout -b <id>-atc origin/<settings-line>
cp "$lab/pipeline/steps/atc-windows.yml" steps/atc-windows.yml
git diff steps
```

Git shows `Switched to a new branch '<id>-atc'`. A line of `git diff` that starts with `-` is the earlier template's, and a line that starts with `+` is the later template's. Where `git diff` shows no line, the step template did not change, and only the version moves.

Open `compliance\pipeline.yml`. Under `parameters`, find the parameter `atcAdditions`, and set its `default` to the later version, such as `'0.2.13'`. Commit both files and push the branch.

PowerShell:

```powershell
git add steps compliance
git commit -m "The later additions and their step template (<id>)"
git push -u origin <id>-atc
```

Git Bash:

```bash
git add steps compliance
git commit -m "The later additions and their step template (<id>)"
git push -u origin <id>-atc
```

Git shows `* [new branch]` and the branch's name. Then open the pull request on the server.

- Open the settings repository's project. Select Repos, then Pull requests, then New pull request.
- In the first box, choose `<id>-atc`. In the box after `into`, choose `<settings-line>`.
- In Title, type `The later additions and their step template (<id>)`.
- In Description, write the later additions version and what the step template changes.
- In Work items to link, type `<id>`, and select the Feature when the list shows it.
- Select Create. The page shows the pull request's number, and the reviewer group of the settings repository under the policies.
- Select Set auto-complete. In Merge type, choose Squash commit, and select Set auto-complete.

A member of the configuration management group other than you approves it. See Review on [Development](../User-Guide/cm-kit/Development.md). The pull request then completes. The next build of each repository that extends the stage and passes no version of its own names the later wheel in its step `Install ATC and the additions package`, such as `additions package: atc_additions-0.2.13-py3-none-any.whl`. Its step `Store the evidence in a directory` shows `address:` and `files stored:`.

### Build Queued Again

A pull request's build ran before the change it needs completed. Queue it again.

- Open the pull request. In the checks list at the top of Overview, find the build.
- Select the three dots beside it, then Queue build again.
- The check reads `Build in progress`, then `Build succeeded` or `Build failed`.

To build the integration branch, open Pipelines, select the pipeline, and select Run pipeline. In Branch/tag, choose the integration branch, and select Run.

### Definition

Do this for each repository that keeps its own full definition, whose row in Pipeline Listing reads a version and `no` under `Stage`. A repository that extends the stage needs no Definition, since Step Template moved it. Do this in `<repository-clone>`, on a branch named by its Story's id from the integration branch. Copy the later definition over the pipeline's file, keeping the file's name.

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

The copy shows no line. Where `git diff` shows no line, the definition did not change, and the repository needs no change. In a clone where Git turns line ends into CRLF, `git diff` first shows `warning: in the working copy of`, the file's name, and `LF will be replaced by CRLF the next time Git touches it`. The warning changes no line of the comparison.

A line that starts with `-` is in the repository's file and not in the copy. Each such line is a change of yours to make again, or part of a step the later additions lack. A line that starts with `+` is the later definition's.

### Changes Made Again

Make your changes to the copy again, from the lines `git diff` marks with `-`. Keep the repository's own value for each. See Pipeline Values and Test Step under ATC Pipeline on [ATC](../Configuration/ATC.md).

- Set `atcAdditions` under `variables` to the later version.
- Under `trigger`, keep the repository's integration branch alone, and the comment above it where it names the branch.
- Give `agentPool` the agent pool's name, and `evidenceRoot` the evidence store's path.
- Give `atcVenv` the repository's own folder on the agent.
- Set `fetchLfs` to `true` where the repository keeps files with Git Large File Storage.
- Give `changeRequestExport` the repository's folder of change request exports, where its file names one.
- Keep the line `CM_WORKSPACE: $(Build.SourcesDirectory)` under `variables`.
- Keep `clean: true` on the `checkout` step, where the copy lacks it.
- Put the kit's install step and link step before `Validate the configuration`, with the repository's own wheel folder.
- Put the gate before `Store the evidence in a directory`, and the gate's evidence step at the end of the file.
- Keep the token variable's name in each `env` block, where the repository's file names another than `CM_TOKEN`.
- Put the repository's own test step before `Build trace metrics, reports, and quality gates`.

Leave out a step the later definition lacks. Run `git diff <pipeline-file>` again. Each line it marks is a change of the additions, or part of a step you left out.

### Definition Pull Request

Commit the file with a message that says what changed, such as `The pipeline of the later additions (<story-id>)`. Push the branch, and open a pull request into the integration branch, with the Story's id in Work items to link. See Pull Request on [Development](../User-Guide/cm-kit/Development.md).

The pull request's build installs the later additions wheel, since the file names it and the folder has it. Its log of `Install ATC and the additions package` names the wheel, and ends a line with `ATC Version:` and your build's version. Run Pipeline Listing again. Each row names the later version or `stage default`.

## Examples

On Nov 16, 2026 the system on the development computer went from cm-kit 0.12.1 to 0.12.2, in PowerShell, with the platform module installed beside the kit. Wheels built cm-kit 0.12.2, `kit-core` 0.5.0, and `cm-kit-platform` 0.1.0 from the clone. Wheel Folders put them in `C:\cm\kits\cm-wheels`, and Kit Install put them in the kit's environment.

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

`C:\cm\projects\cm-workspace` gave the same lines with its own backup folder.

On Nov 20, 2026 First Line ran on the evaluation server's settings repository, with the line `release/1`. Pull request 1990 set the `branch` line under `[settings]` to `release/1`. `cm pipeline policies --write` then protected the line.

```text
CM-Settings       Required reviewers Configuration Management     added
CM-Settings       Required template                               added    compliance/pipeline.yml at refs/heads/release/1
```

`cm settings check` showed Data-Viewer and Route-Planner on `refs/tags/settings-10`. Pull requests 1991 and 1992 changed each one's `ref:` line to `refs/heads/release/1`, and both builds passed. Data-Viewer's build read the pin on the line and installed the pinned kit.

```text
Successfully installed cffi-2.1.1 cm-kit-0.13.0 cm-kit-platform-0.2.0 cryptography-50.0.2 kit-core-0.5.0 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
Pull request 1991 is linked to 5230 already
```

After the merges, `cm settings check` showed no row with `Other settings ref`.

On Nov 19, 2026 Earlier Wheels ran on the development computer, with `cm-workspace` pinned at 0.13.0, `proto-workspace` at 0.12.5, and the builds at 0.13.0. It deleted 32 wheels from `C:\cm\kits\cm-wheels` and `C:\cm\kits\cmdb-wheels`. A second run listed each wheel left as kept.

```text
Folder: C:\cm\kits\cm-wheels
  cm_kit-0.12.5-py3-none-any.whl                kept, pinned by proto-workspace
  cm_kit-0.13.0-py3-none-any.whl                kept, pinned by cm-workspace, builds
  kit_core-0.5.0-py3-none-any.whl               kept, newest
Folder: C:\cm\kits\cmdb-wheels
  cmdb_kit-0.3.5-py3-none-any.whl               kept, newest
Would delete 0 wheels. Run with --delete to delete them
```

## Check

`cm --version` and `cmdb --version` show the later versions. Each workspace folder's `workspace.toml` names the later cm-kit version, and `cm workspace environment` shows `Each installed wheel matches its copy`. `cm settings check` shows no row with `Other settings ref`, and one build of each product repository installed the later wheels and passed. `cm workspace wheels` shows `Would delete 0 wheels`. Where ATC changed, the settings repository's step template and each product repository's own ATC pipeline file are the later ones. On Bravo, the transfer shows `intact`, and the same checks pass.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `[WinError 5] Access is denied`, naming `cm_kit.egg-info` | An earlier build left the folder | Run the build step from its first line, which deletes it |
| `invalid choice` and a command the manual names | The installed kit is older than the manual | Install the later wheel again. See Kit Install |
| `Could not find a version that satisfies the requirement cm-kit` | The later wheel is missing from the wheel folder | Copy the wheel there, and run the install again. See Wheel Folders |
| `No matching distribution found for pyOpenSSL`, or for `cryptography` or `cffi`, in a build's install step or in the second install command | The wheel folder lacks that package's wheel, or has it for another Python version | Download the packages into the folder on a computer with the agent's Python version. See Packages under Wheels |
| `You are trying to use encryption but pyOpenSSL does not work` | The kit was installed with the first install command alone | Run the second install command. See Kit Install |
| The workspace folder, then `runs cm-kit`, the version, and `whose environment is not built` | The workspace pins a version whose environment is not in `envs` | Run `cm workspace environment` |
| The version, then `is earlier than the pin` | `--kit` names an earlier version than the workspace pins | Go back with Earlier Kit |
| `cm.lock is in use by another run`, from `cm workspace upgrade` | A command ran in the workspace for 30 seconds or more, such as a load or the scheduled checks | Wait for it to finish, and run the upgrade again |
| `record.db is format`, then `reads`, the formats, and `Install the cm-kit release that wrote it` | An earlier kit opened a store a later kit upgraded | Run the command in the workspace's pinned kit, or go back with Earlier Kit |
| `ALTER TABLE only allows columns to be added that can contain nulls` | The later model requires an attribute, and the table has rows | See Troubleshooting on [CM Tables](../Configuration/CM-Tables.md) |
| `CMDB_PASSWORD is not set`, from `cmdb tables script` or `cmdb tables check` | CMDB-kit's workspace signs in with a SQL login, and the terminal has no password | Set it. See CMDB-kit Password on [Tokens](../Installation/Tokens.md) |
| `No workspace folder`, then a folder and `which cm-local.toml names`, from `cm workspace wheels` | A line under `workspaces` in `cm-local.toml` names a folder that is not there | Correct the line, and run the command again. The command deletes no wheel until each folder is there |
| `git push` shows no line and does not end | The repository's Git Large File Storage hook asks to sign in, and the terminal shows no prompt | Press Ctrl+C, and push with the token in a header. See Token For Git on [Server Connection](../Troubleshooting/Server-Connection.md) |
| The integration branch's build fails at `Stop the build when the change is not approved`, after a pull request completed | The Feature's approval did not take, as when the server refuses the state from the account that set it | Have an account the project lets approve a Feature set the state, then queue the build again |
| The pull request does not complete, and the reviewers' policy waits though a reviewer approved | A push to the branch after the approval reset the vote. The timeline shows `Vote of`, the reviewer, and `was reset: Changes pushed to source branch` | Have the reviewer approve again |
| `Other settings ref`, from `cm settings check` | The product repository's pipeline file reads the settings repository at a tag or another branch than `<settings-line>` | Change its `ref:` line to `refs/heads/<settings-line>`. See First Line under Version Line |
| `ModuleNotFoundError: No module named 'lab'`, from the line that sets `$lab` | `python` alone is cm-kit's, which is first on the path | Run the line with `<atc-env>\Scripts\python`. See Later Additions under ATC |
| `Cannot find path`, naming `steps\atc-windows.yml`, from the copy in Step Template | `$lab` is not set in this terminal, or the additions have no step template | Run the second line of Later Additions again. Where the error stays, the additions predate the step template, and the settings repository has none to change |
| A build fails at a step the later additions lack | The pipeline's ATC steps are the earlier ones, and the folder has the later additions | Bring the later steps in. See ATC |
| `ERROR: You must give at least one requirement to install`, from the additions install | The `dist` folder has no additions wheel | Build the wheel again. See Additions Wheel under ATC |
| `couldn't find remote ref HEAD`, from the fetch of ATC's tags | `<atc-mirror>` is a bundle file or a repository with no `HEAD` | Run `git -C <atc-source> fetch <atc-mirror> "refs/tags/*:refs/tags/*"` |
| `fatal: could not read Username for`, then the remote's address and `terminal prompts disabled` | The clone's `origin` asks for a sign-in the terminal cannot give | Pull from a remote your account reads with no sign-in, and name that remote and its branch after `pull` |
| `Result: differs` on Bravo | A file changed on the way | Stop, and report it to the data transfer agent |
| A folder named `cm-kit-docs`, `cm-kit-core-docs`, or `cmdb-kit-docs` inside a `docs` folder on Bravo | The manual's folder was copied in place of its contents | Delete that folder, and copy the contents. See Arrival under Bravo |
