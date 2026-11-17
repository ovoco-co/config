# Upgrades

Bring the kits and ATC up to a later version. On Alpha you build the new wheels from the clones, try them in the test project's builds, and then give them to the system's wheel folders, which the agent installs from, and to your own environments. Bravo takes the wheels once Alpha's test builds pass with them, in a transfer. The configuration management lead does this when a kit or the additions have a later version, such as one with a command your copy lacks, with the pipeline engineer for ATC.

A later version of a kit has a later number, so `cm --version` and `cmdb --version` tell an earlier install from a later one. A wheel built again at the same number keeps that number, so each install forces the wheel in the folder in place of the one installed. A later kit can also need a package the earlier one did not, as cm-kit and CMDB-kit came to need `pyOpenSSL` for the encrypted connection to SQL Server. So each wheel folder gets the packages downloaded again, and each install is two commands: the first puts the new kit in, and the second adds each package the environment lacks.

Later additions can also have a pipeline definition with other steps. A build installs the newest additions wheel its folder has, and runs the steps of the pipeline file in its repository. A file with a step the later additions lack fails each build from the moment the later wheel is in the agent's folder. So a repository gets the later definition first, and its wheel folder gets the later wheel after. ATC Pipeline, at the end of this page, has the steps, and Test Area Trial, System Install, and Bravo each say when to do them.

## Before You Begin

- The clones from [Computer](../Installation/Computer.md), the test area from [Test Area](../Installation/Test-Area.md), and a terminal set up for the kits. See [Workspaces](../Installation/Workspaces.md).
- `<test-wheel-folder>` and `<test-atc-wheel-folder>` are the test area's wheel folders, and `<wheel-folder>`, `<cmdb-wheel-folder>`, and `<atc-wheel-folder>` the system's. Read this page in the system's filled copy, since the test area's copy names the test folders under the system's names.
- A product owner to approve a Feature for each repository with ATC, and a second person to approve its pull request, where the additions changed. See [Pipelines](../Configuration/Pipelines.md).

## Clones

Do this on Alpha.

Pull each clone, and fetch the tags of ATC's source. `<atc-source>` is your copy of ATC's source, from Clones on [Computer](../Installation/Computer.md). `<atc-mirror>` is the address of the repository with ATC's source and the tags of your build, which the README of your additions names under ATC. The last two commands print the build of ATC the additions need, and list the ATC wheels in `<atc-wheel-folder>`, the system's folder of ATC's wheels.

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

Git prints the files each pull changed, or `Already up to date.` Where a clone names its remote another way than `origin`, name the remote and its branch after `pull`. Git then first prints `From` with the remote, and a line that ends `-> FETCH_HEAD`. The fetch prints `[new tag]` and the tag for each tag your copy lacked. Where it lacked none, it prints `From` with the address, and a `FETCH_HEAD` line alone. Then comes the build, such as `6.13.0+local.2`, and the names of ATC's wheels. Where no wheel's name has that build in it, ATC's build changed, and ATC And Additions, below, makes its wheel.

## Wheels

### Kit Wheels

Do this on Alpha.

Build cm-kit's wheel and the wheel of `kit-core`, the core the kits share, into cm-kit's `dist` folder, and CMDB-kit's into a folder of its own, deleting what an earlier build left, which Windows refuses to let a new build write over. Then download the packages the kits install with into the test area's wheel folder. The download skips a wheel the folder has, and fetches one it lacks. Where Alpha reaches its own package index and not the internet, add `--index-url <index-address>` to each build and to the download.

PowerShell:

```powershell
cd <kit-repository>
Remove-Item -Recurse -Force build, cm_kit.egg-info, core\build, core\kit_core.egg-info -ErrorAction SilentlyContinue
Remove-Item dist\cm_kit-*.whl, dist\kit_core-*.whl -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel .\core --no-deps --wheel-dir dist
cd <cmdb-kit-folder>
Remove-Item -Recurse -Force build, dist, cmdb_kit.egg-info -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <test-wheel-folder>
```

Git Bash:

```bash
cd <kit-repository>
rm -rf build cm_kit.egg-info core/build core/kit_core.egg-info
rm -f dist/cm_kit-*.whl dist/kit_core-*.whl
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel ./core --no-deps --wheel-dir dist
cd <cmdb-kit-folder>
rm -rf build dist cmdb_kit.egg-info
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <test-wheel-folder>
```

Each build shows `Successfully built`, and the kit's name. pip can add a line that starts `[notice] A new release of pip is available`. The build is good with that line. The download ends with a line that starts `Successfully downloaded`, and prints `File was already downloaded` for each wheel the folder had. The test area's folder then has the wheels of `python-tds` and `pyOpenSSL`, and of `cryptography`, `cffi`, and `pycparser`, which `pyOpenSSL` brings. The `cffi` wheel is for this computer's Python version, so the agent and each computer that installs from the folder have the same Python version. For a computer with another version, such as Bravo's, download again with that version. See Kit Wheel Folders And Manuals on [Closed Network](../Installation/Closed-Network.md).

### ATC And Additions

Where ATC's build changed, which Clones shows, make ATC's wheel folder again, into `<test-atc-wheel-folder>`. See [Kits](../Installation/Kits.md), under ATC Wheel Folder. Where only the additions changed, build the later additions wheel into the test folder, in place of the earlier one.

The first delete takes out what an earlier build left in the clone, the folders `lab\build` and `lab\atc_additions.egg-info`. Git ignores both, so a pull leaves them as they were. A build that finds them puts their files into the wheel, a module the later source no longer has among them. The second delete takes the earlier additions wheel out of the test folder.

PowerShell:

```powershell
cd <additions-clone>
Remove-Item -Recurse -Force lab\build, lab\atc_additions.egg-info -ErrorAction SilentlyContinue
Remove-Item <test-atc-wheel-folder>\atc_additions-*.whl
py -m pip wheel --no-deps -w <test-atc-wheel-folder> ./lab
```

Git Bash:

```bash
cd <additions-clone>
rm -rf lab/build lab/atc_additions.egg-info
rm <test-atc-wheel-folder>/atc_additions-*.whl
py -m pip wheel --no-deps -w <test-atc-wheel-folder> ./lab
```

The deletes show no line. The last line starts with `Successfully built`, then the additions' name. The test folder then has one additions wheel, the later one.

## Test Area Trial

Do this on Alpha.

Put the later kit wheel and its `kit-core` wheel in the test area's folder. The later additions wheel is there since ATC And Additions.

PowerShell:

```powershell
Copy-Item <kit-repository>\dist\cm_kit-*.whl, <kit-repository>\dist\kit_core-*.whl <test-wheel-folder> -Force
```

Git Bash:

```bash
cp -f <kit-repository>/dist/cm_kit-*.whl <kit-repository>/dist/kit_core-*.whl <test-wheel-folder>/
```

The command shows no line.

### Test Project's ATC Pipeline

Do this where the additions changed, before a test build runs. First do Definition Comparison under ATC Pipeline, below. It installs the later additions in your ATC environment, and shows whether their pipeline definition changed. Where it did not, go on to Test Builds. Where it did, bring the later definition into each repository whose ATC pipeline installs from `<test-atc-wheel-folder>`. That is the test project's repository, and each repository of another project that names the test area's folders. See ATC Pipeline below. Its install command reads `<test-atc-wheel-folder>`, since the later wheel is in that folder alone.

The pull request's build is the trial of the later wheels with the later definition. Read its log under Test Builds before you complete the pull request. Until the pull request completes, a build of that repository on the earlier definition can fail at a step the later additions lack. That is a fault of the definition, which the pull request corrects.

### Test Builds

Run each other pipeline of the test project that builds its integration branch, such as a second repository's pull request pipeline. Open the test project, then Pipelines, a pipeline, Run pipeline, and Run. Leave a pipeline that runs on a release tag, such as a media build, and leave a deployment gate. Neither builds the integration branch, so a run of it here tries no wheel. Read the wheel folder its file names instead, which in the test project is `<test-wheel-folder>`. See the `Looking in links:` row under Troubleshooting. After the ATC pipeline's pull request completes, the server starts a build of the integration branch by itself.

Open each run's step `Install the kit from the wheel folder`, and for ATC also `Install ATC and the additions package`. Its log starts `Looking in links:` with the test area's folder, and names the later wheel. The ATC step's log also has a line that ends with `ATC Version:` and your build's version. A build makes a new environment each time, so it installs the kit with each package the kit needs from that folder, and a folder that lacks one stops the build at this step. Each run passes.

Where a run fails, the step it failed at says whose fault it is.

| The run failed at | Fault | What to do |
| --- | --- | --- |
| `Stop the build when the change is not approved` | None of the wheels. The gate judged the commit, after the later wheel installed | Read the gate's log. For the build after the definition's pull request, see Feature Approval under ATC Pipeline |
| A step the later definition lacks, such as `Link the pull request to its Feature` | The repository's pipeline file is the earlier definition | Bring the later definition into the repository. See ATC Pipeline. The wheels are not at fault |
| An install step, or a step of ATC that the later definition has, in a repository on the later definition | The later wheels | Keep them out of the system's folders, and take the log to the pipeline engineer |

To tell the second row from the third, look for the failed step's name in the later definition, the file `pipeline\azure-pipelines-atc-windows.yml` of the installed additions. Definition Comparison under ATC Pipeline sets `$lab` to its folder.

## System Install

Do this on Alpha.

Where the additions' definition changed, which Definition Comparison under ATC Pipeline shows, first bring the later definition into each of the system's repositories that Alpha's agent builds with ATC. See Repositories To Move under ATC Pipeline, below. Those pull requests build with the earlier additions, which the system's folder still has, and each passes on the later definition. Copy the wheels only after each such repository's integration branch has the later definition.

After the test builds pass, copy the tried wheels to the system's wheel folders, which the agent installs from, and install the kits over the earlier ones in your environments. The first line copies the kit's wheel and the packages' wheels together. CMDB-kit's folder gets the same packages by a download. For each kit, the first install command puts the new wheel in place of the earlier one and leaves the other packages alone. The second reads what the new kit needs and installs each package the environment lacks, from the same folder.

PowerShell:

```powershell
Copy-Item <test-wheel-folder>\*.whl <wheel-folder> -Force
Copy-Item <cmdb-kit-folder>\dist\cmdb_kit-*.whl <cmdb-wheel-folder> -Force
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <cmdb-wheel-folder>
Copy-Item <test-atc-wheel-folder>\*.whl <atc-wheel-folder> -Force
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Git Bash:

```bash
cp -f <test-wheel-folder>/*.whl <wheel-folder>/
cp -f <cmdb-kit-folder>/dist/cmdb_kit-*.whl <cmdb-wheel-folder>/
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <cmdb-wheel-folder>
cp -f <test-atc-wheel-folder>/*.whl <atc-wheel-folder>/
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> cm-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Each first install ends with `Successfully installed` and the kit's name with its version. Each second install ends with `Successfully installed` and the packages it added, or prints `Requirement already satisfied` for each one where the environment lacked none. Where ATC's build changed, install ATC again in `<atc-env>`. See ATC on [Kits](../Installation/Kits.md). Where only the additions changed, `<atc-env>` has the later additions since Definition Comparison under ATC Pipeline.

The system's folders keep the earlier wheels beside the later ones. Leave them there. A workspace keeps running the cm-kit version its `workspace.toml` pins, from its own environment, which needs that version's wheels. A build installs the cm-kit version the settings repository's `workspace.toml` pins. An install by the kit's name takes the wheel with the highest version, and a build's install step does the same for the additions. Store And Tables, below, moves each workspace and the builds to the later kit.

### System Builds

Do this after Store Tables, below, moves the workspace folder's pin, and the settings repository has a tag with that pin. See Settings Tag on [Agent And Pipeline Changes](Agent-And-Pipeline-Changes.md). Queue one build of each of the system's repositories on its integration branch. Open the project, then Pipelines, the repository's pipeline, Run pipeline, and Run. Each build's step `Install the kit from the wheel folder` reads `Looking in links:` with `<wheel-folder>` and names the kit wheel of the version the tag pins. For a repository with ATC, the step `Install ATC and the additions package` names the later additions wheel. Each build passes.

### Filled Manual

Fill the manuals again, so your filled copies have the later pages. See cm-kit Manual and CMDB-kit Manual on [Filled Manuals](../Installation/Filled-Manuals.md). Each fill shows a line that starts `Manual filled:`, with the count of pages and the count of blocks it filled with your values. It then shows what it did not fill, and the folder it wrote.

### Later Settings Lines

A later kit can read settings lines the earlier one did not. Until your settings file has such a line, the kit does what it did before, and no command reports the line as missing. So read [Settings File](../Reference/Settings-File.md) in the later manual against your `settings.toml`, and add each line your work needs.

cm-kit 0.4.0 has two such sets of lines.

| Lines | What the kit does with them | Without them |
| --- | --- | --- |
| The `branching` section, or a repository's `release_branches` and `protected_branches` lines | The gate covers each release branch and protected branch they name. See Branching Scheme on [Repositories](../Configuration/Repositories.md) | The gate covers the integration branch alone |
| A repository's `area` line | With `--iteration`, the release audit names a planned change no release delivers only where it is of that area or an area under it | The audit names such a change of any area |

After a change to the branching lines, check the policies. Set the token in the terminal first.

PowerShell:

```powershell
cm pipeline policies
```

Git Bash:

```bash
cm pipeline policies
```

The command then shows a row named `Gate step on` and a branch, for each release branch and protected branch the server has. `<branch>` is that branch's name.

```text
Repository    Policy                 Result   Detail
<repository>  Gate step on <branch>  present  <repository> pull request build, /cm-pipeline.yml
<repository>  Gate step on <branch>  absent   no /cm-pipeline.yml on <branch>
```

A row reads `absent` where the branch lacks the pipeline file, and the command then exits 1. Bring the pipeline file to that branch. See Branching Scheme on Repositories. With no branching line in the settings file, the command shows no such row, and exits as it did before the upgrade.

## Bravo

### Transfer

Move the tried wheels and each kit's manual to Bravo as a transfer, with a folder of files that has `cm-wheels`, `cmdb-wheels`, `atc-wheels`, `cm-kit-docs`, and `cmdb-kit-docs`. See Files Folder on [Closed Network](../Installation/Closed-Network.md) for how to lay the folder out. See Transfer on [Transfers](../User-Guide/Transfers.md). On Bravo, wait for `cm transfer receive` to read `Result: intact`. Where the additions changed, do Definition Comparison under ATC Pipeline, below. Where their definition changed, bring the later definition into each of Bravo's repositories with ATC before the wheels go into the agent's folders. In the comparison's install command, type the `atc-wheels` folder of the arrival folder in place of `<test-atc-wheel-folder>`. Where that folder has more than one additions wheel, type the name of the later wheel's file in place of `atc_additions-*.whl`.

Then copy the wheel folders into place. See Wheel Folders On Bravo on [Kits](../Installation/Kits.md). Its copies of the manuals are for a first install. On an upgrade each `docs` folder is there already, and the same command puts the later manual into a folder inside it. So copy the contents of each manual's folder.

PowerShell:

```powershell
Copy-Item -Recurse -Force <arrival-folder>\cm-kit-docs\* <kit-repository>\docs
Copy-Item -Recurse -Force <arrival-folder>\cmdb-kit-docs\* <cmdb-kit-folder>\docs
```

Git Bash:

```bash
cp -r <arrival-folder>/cm-kit-docs/. <kit-repository>/docs
cp -r <arrival-folder>/cmdb-kit-docs/. <cmdb-kit-folder>/docs
```

The commands show no line, and each `docs` folder has `Manual.md` at its top and no `cm-kit-docs` or `cmdb-kit-docs` folder. Then fill the manuals again. See [Filled Manuals](../Installation/Filled-Manuals.md).

### Install

Do this on Bravo.

Install the kits over the earlier ones, from the wheel folders that arrived. The second command for each kit adds each package the environment lacks, as on Alpha.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Git Bash:

```bash
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> cm-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Each first install ends with `Successfully installed` and the kit's name with its version. Where ATC's build or the additions changed, install ATC again in `<atc-env>`. See ATC on [Kits](../Installation/Kits.md). The agent's next build installs them for the pipeline, since its install step finds wheels it has not installed. Queue one build of each repository on its integration branch, as System Builds above does on Alpha. Then read the later kit's settings lines against Bravo's settings file. See Later Settings Lines above.

## Store And Tables

### Store Tables

Do this in each workspace folder, after the install.

A later kit can change the store's tables. See first what the upgrade changes, then upgrade the workspace and read the status. `<kit-version>` is the later cm-kit version, such as `0.12.0`. The upgrade builds that version's environment in the workspace folder, from the wheel folder. Then that version waits for the commands running in the workspace to finish, and copies the store before its first change. Last, it pins its version in `workspace.toml`. See Pinned Kit, below.

PowerShell:

```powershell
cm workspace upgrade --kit <kit-version> --dry-run
cm workspace upgrade --kit <kit-version>
cm record status
```

Git Bash:

```bash
cm workspace upgrade --kit <kit-version> --dry-run
cm workspace upgrade --kit <kit-version>
cm record status
```

Where the kit built the environment, the first line starts with `Built`. It names the environment's folder, `envs\cm-kit-<kit-version>`. The dry run then shows the store's format and the kit's, such as `record.db is format 1; cm-kit writes format 2`. A line for each change follows, such as `Would run migration 2, later keys, which changes tables`. Then comes `Would pin cm-kit` with the version, and it ends with `Dry run: nothing changed`. It leaves the workspace as it was.

The upgrade shows `Backed up to` and the folder of the copy, such as `<workspace-folder>\backups\20261116-093005`. Then it shows each migration it ran, each table and column it added, and `record.db is format 2`. The last line is `Pinned cm-kit`, the version, and `in workspace.toml`, with the version before. Where the store and the pin need no change, it shows `nothing to upgrade`, and the command makes no copy. Keep the folder's name with your records until the next backup. Earlier Kit, below, puts it back.

The status shows a row for each record type, with `0` in the `Rows` column of each one added. The rows the store had keep their counts.

Then run `cm record create`. Where a record type of a branch's decisions gained the repository in its key, each row takes the repository whose integration branch it names in the settings. Where two repositories have that branch, the row takes the one whose commits the store has on it. A row neither places keeps no repository. Run `cm record create` again after the settings name its repository.

In the workspace folder that is the settings repository's clone, bring the changed `workspace.toml` to the settings repository by a pull request, and tag it. The builds then install the later kit once their pipeline files name the tag. See Settings Tag on [Agent And Pipeline Changes](Agent-And-Pipeline-Changes.md).

### Store Format

The store has a format number, the number of the last migration it had. A migration is one numbered change to the store's tables. Migration 1 makes the tables. Migration 2 gives a record type whose key changed its later key, with its rows kept.

A later kit reads a store of an earlier format, so reports run before the upgrade too. A command first adds the tables and columns the store lacks, and copies the store into `backups` before it does. It also runs the migrations, where none of them would change a key the store has. Where one would, the migrations wait for `cm workspace upgrade`. Until then `cm record create` and `cm record resume` name the upgrade. A command that writes a record type whose key changes stops and names it too, and leaves the store as it was. Those record types are the governance decisions, the gate's flags, and the problem declarations.

An earlier kit refuses a store of a later format and leaves the store as it was. cm-kit 0.10.0 shows `record.db is not a record store`. A kit from 0.11.0 on shows the store's format, its own version, and the formats it reads. To use the earlier kit, put back the copy from before the upgrade. See Earlier Kit.

### Pinned Kit

A workspace runs the cm-kit version its `workspace.toml` names. The file is at the top of the workspace folder, and the kit writes it. A workspace's pin is its own, so upgrading the kit for one workspace changes no other.

```toml
format = 1

[kit]
name = "cm-kit"
version = "0.12.0"
```

The version runs from an environment of the workspace's own, the folder `envs\cm-kit-<version>` in the workspace folder. When you type a `cm` command, the kit reads the pin. Where the pin names another version, the kit runs the command with the `cm` of that environment. A workspace with no `workspace.toml` runs the kit you typed. `cm record create` writes the pin in a folder it makes the store in, and `cm workspace upgrade` writes it in a workspace that has none.

The kit builds an environment from the wheel folder alone, and from no package index. The wheel folder is the line `kit.wheels` in `cm-local.toml`. Keep the earlier wheels in it, since a workspace pinned to an earlier version builds from them. The environments are not in the settings repository and not in the backups. Build them again after a new clone or a restore.

PowerShell:

```powershell
cm workspace environment
```

Git Bash:

```bash
cm workspace environment
```

The command shows `Built`, the environment's folder, and the version, or that the environment is built. Then it shows `Each installed wheel matches its copy in` and the wheel folder. `cm settings check` checks the installed wheels the same way, and lists each workspace's pin. See Settings Audit on [Monitoring](Monitoring.md).

### Earlier Kit

To go back to the earlier kit after an upgrade, put back the store and the pin the upgrade copied. Then build the earlier version's environment, where the workspace has none. `<upgrade-backup>` is the folder the upgrade named after `Backed up to`.

PowerShell:

```powershell
Copy-Item -Force <upgrade-backup>\record.db, <upgrade-backup>\workspace.toml <workspace-folder>
cm workspace environment
cm record status
```

Git Bash:

```bash
cp <upgrade-backup>/record.db <upgrade-backup>/workspace.toml <workspace-folder>
cm workspace environment
cm record status
```

The copy shows no line. The environment command shows the earlier version, and the status shows the row counts the store had before the upgrade. A decision recorded with a command after the upgrade is not in the copy, so the person who made it records it again.

A backup with no `workspace.toml` is from a kit before 0.12.0, which reads no pin. Put back its `record.db`, delete `workspace.toml` from the workspace folder, and install the earlier wheel into `<kit-env>`. `<earlier-version>` is the earlier kit's version, such as `0.11.0`. The install takes the `kit-core` wheel that version names from the same folder.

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

To see the record types and their fields, list them. [Records](../Reference/Records.md) is the same list as a page.

PowerShell:

```powershell
cm record types
```

Git Bash:

```bash
cm record types
```

### CM Tables

A later CMDB-kit can have a model that adds CM tables. Plan them, then write the script of what the database lacks. Leave `--empty` off the script, so it reads the database's tables and creates only the missing ones.

The plan reads the model alone. The script and the check sign in to the database. Where CMDB-kit's workspace signs in with a SQL login, set its password in this terminal first, in `CMDB_PASSWORD`. See CMDB-kit Password on [Tokens](../Installation/Tokens.md).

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

The plan prints the database with the count of its tables. The script command prints `Wrote`, the path of `output/scripts/<cm-database>.sql` in CMDB-kit's workspace, and the count of its statements. A count of `0 statements` means the database has each table of the later model, and the file has no statement to run. Otherwise give the file to a DBA to run in `<cm-database>`, or apply the statements yourself where the kit's sign-in can create tables. See CM Tables on [CM Database](../Configuration/CM-Database.md). Then check the tables.

PowerShell:

```powershell
cmdb tables check
```

Git Bash:

```bash
cmdb tables check
```

The check prints the database's name and `ready`. Then check the warehouse's tables against the plan, and create what they lack. See Warehouse Tables on CM Database. Where the warehouse signs in with a SQL login, its commands read the password from `CM_WAREHOUSE_PASSWORD`. See Warehouse Settings on CM Database.

## ATC Pipeline

Do this where the additions changed. Do it on Alpha before the test project's builds, and on Bravo after the transfer arrives.

### Definition Comparison

See first whether the later additions have another pipeline definition than the earlier ones. Install the later additions in your ATC environment, and read the hash of each definition file before the install and after it. The additions have two definitions for a repository's builds. `azure-pipelines-atc-windows.yml` is for a Windows agent, and `azure-pipelines-atc.yml` is for a Linux agent.

The install reads `<test-atc-wheel-folder>`, the one folder on Alpha that has the later additions wheel before System Install, and has it alone. On Bravo, type the folder Transfer above names in its place. Name the environment's own Python in the first line. With the kits' path line, `python` alone is cm-kit's, which has no additions.

PowerShell:

```powershell
$lab = <atc-env>\Scripts\python -c "import lab, os; print(os.path.dirname(lab.__file__))"
(Get-FileHash "$lab\pipeline\azure-pipelines-atc*.yml").Hash
<atc-env>\Scripts\python -m pip install --no-index --no-deps --force-reinstall (Get-ChildItem <test-atc-wheel-folder>\atc_additions-*.whl).FullName
(Get-FileHash "$lab\pipeline\azure-pipelines-atc*.yml").Hash
```

Git Bash:

```bash
lab=$(<atc-env>/Scripts/python -c "import lab, os; print(os.path.dirname(lab.__file__))")
sha256sum "$lab"/pipeline/azure-pipelines-atc*.yml
<atc-env>/Scripts/python -m pip install --no-index --no-deps --force-reinstall <test-atc-wheel-folder>/atc_additions-*.whl
sha256sum "$lab"/pipeline/azure-pipelines-atc*.yml
```

In PowerShell each hash command shows a line for the Windows definition's hash, then a line for the Linux definition's. In Bash a line has the hash, then `*` and the file's path, and the Linux definition's line comes first. A line starts with `\` where the path has backslashes. The install ends with `Successfully installed` and the additions' name with the later version.

Where the two hashes read the same after the install as before, the definition did not change. No repository needs a later definition, so leave the rest of ATC Pipeline and go on with the page. The install was still needed, since System Install counts on `<atc-env>` having the later additions.

Where a hash changed, that definition changed. Each repository whose pipeline file came from it needs the later one, by the sections below.

The comparison is with the additions your ATC environment had. Where that environment was not on the version the repositories' files came from, compare a repository's file itself. `git diff` under Definition shows the difference after the copy.

Put the later definition in a repository by a pull request. The pipeline on the server, its variables, and its branch policy stay as they are.

### Order

Do the work in this order for the repositories of one wheel folder.

| Order | Work | Reason |
| --- | --- | --- |
| First | The later definition, in each repository whose builds install from the folder | A definition that only lacks a step runs with the earlier additions too. The pull request's build shows that it does, before the merge |
| Second | The later wheels, into the folder | No repository's file has a step the later additions lack |
| Third | One build of each repository on its integration branch | The build installs the later wheels and shows they run |

The test area's folder is the exception. Its later wheel is built into it first, since the pull request's build of the later definition is the trial of that wheel. See Test Area Trial.

### Repositories To Move

Find each repository whose ATC pipeline file is the earlier definition. The kit has no command that reads a pipeline file for the additions' steps. `cm pipeline policies` lists each repository of the settings file with its pipeline and the pipeline's file, so run it to see which repositories have an ATC pipeline. Run it in the system's workspace, and again in the test workspace. The command reads the server, so set the token in the terminal first. See Scopes on [Tokens](../Installation/Tokens.md) for the scopes it needs.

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

A repository whose file is `cm-pipeline.yml` runs the kit alone and has no step of the additions, so leave it. For each repository with an ATC pipeline file, open the file on the server. Open the project, then Repos, then Files. Select the repository's name at the top of the page, and choose the repository from the list. Choose the integration branch in the branch box above the list of files, and select the file. The file's text shows under Contents. Look through it for a step the later definition lacks. The definition of additions before 0.2.7 has the step `Link the pull request to its Feature`, which runs `lab.links`, and the later definitions lack it. A file with that step is one to move.

The command finds a pipeline through the Build policy of a repository's integration branch, in the repositories its settings file names. A pipeline with no Build policy is in no row, and neither is a pipeline of a project no workspace names. So also open each project's Pipelines page, and select All, which lists each pipeline. Open a pipeline that runs ATC, and select Edit. The page shows the repository and the file's name above the file's text. A file named `azure-pipelines-atc.yml` came from the definition for a Linux agent. Read the file for the step the same way.

A branch made before the move keeps the earlier file until it takes the integration branch in. So tell the developers to merge the integration branch into a branch they build by itself.

### Definition

Make a Feature and a branch named by its id. See Feature And Branch on [Pipelines](../Configuration/Pipelines.md). Then copy the later definition over the pipeline's file, keeping the file's name. `<pipeline-file>` is that file, such as `azure-pipelines-atc-windows.yml`. The copy reads `$lab` from Definition Comparison. In a terminal opened since, run that section's first line again.

PowerShell:

```powershell
Copy-Item "$lab\pipeline\azure-pipelines-atc-windows.yml" <pipeline-file> -Force
git diff <pipeline-file>
```

Git Bash:

```bash
cp "$lab/pipeline/azure-pipelines-atc-windows.yml" <pipeline-file>
git diff <pipeline-file>
```

The copy shows no line. On Windows, in a clone where Git turns line ends into CRLF, `git diff` first prints `warning: in the working copy of`, the file's name, and `LF will be replaced by CRLF the next time Git touches it`. The warning changes no line of the comparison, and it comes with each `git diff` of the file. Do the copy in each repository's clone. For a repository whose file came from the Linux definition, type `azure-pipelines-atc.yml` in place of `azure-pipelines-atc-windows.yml` in the copy.

`git diff` then compares the copy with the file the branch had. A line that starts with `-` is in the repository's file and not in the copy. Each such line is a change of yours to make again, or part of a step the later additions lack. A line that starts with `+` is the later definition's. `git show HEAD:<pipeline-file>` shows the file the branch had, whole.

### Changes Made Again

Make your changes to the copy again, from the lines `git diff` marks with `-`. Pipeline Values and Test Step under ATC Pipeline on [ATC](../Configuration/ATC.md) give each change. Keep the repository's own value for each.

| Part of the file | Change to make again |
| --- | --- |
| The branch names under `trigger` | The repository's integration branch alone, and the comment above them where it names the branch |
| `agentPool` | The agent pool's name |
| `evidenceRoot` | The evidence store's path |
| `atcVenv` | The repository's own folder on the agent |
| `fetchLfs` | `true` where the repository keeps files with Git Large File Storage |
| `changeRequestExport` | The repository's folder of change request exports, where its file names one |
| `CM_WORKSPACE` | The line `CM_WORKSPACE: $(Build.SourcesDirectory)` under `variables` |
| The `checkout` step | `clean: true`, only where the copy lacks it. The definition of additions 0.2.10 and later has the line |
| The kit's install step and link step | Both, before `Validate the configuration`, with the repository's own wheel folder |
| The gate | Before `Store the evidence in a directory` |
| The gate's evidence step | At the end of the file |
| The token variable's name | In each `env` block, where the repository's file names another than `CM_TOKEN` |
| The test step | The repository's own, before `Build trace metrics, reports, and quality gates` |

Leave out a step the later definition lacks, such as `Link the pull request to its Feature`. Run `git diff <pipeline-file>` again. Each line it now marks is a change of the additions, or part of a step you left out.

### Pull Request

Commit the file with a message that says what moved, such as `Move the pipeline to additions 0.2.8 (<id>)`. Push the branch, and open a pull request into the integration branch. See Pushed Branch and Pull Request on Pipelines.

Where the push prints no line and does not end, press Ctrl+C. The repository's Git Large File Storage hook is waiting to sign in, and the terminal shows no prompt. Push with the token in a header, and with no credential helper. See Token For Git on [Server Connection](../Troubleshooting/Server-Connection.md) for the line that makes `$pair`.

PowerShell:

```powershell
git -c http.extraHeader="Authorization: Basic $pair" -c credential.helper= push origin <id>
```

Git Bash:

```bash
git -c http.extraHeader="Authorization: Basic $pair" -c credential.helper= push origin <id>
```

Git prints the branch it pushed.

The pull request's build log of `Install ATC and the additions package` names the additions wheel it installed, and ends a line with `ATC Version:` and your build's version. In the test area the wheel is the later one. In a system repository moved before its folder has the later wheel, it is the earlier one.

### Feature Approval

Before you complete the pull request, open the Feature and read its State box. It reads the approved state once the approval took. Where it reads another state, such as `New`, the approval did not take, as when the server refuses that state from the account that set it. Have an account the project lets approve a Feature set the state, and read the box again.

A pull request completed before the approval took still merges. The build of the integration branch that follows then fails at `Stop the build when the change is not approved`. Approve the Feature, then queue that build again, and it passes.

### Pull Request Policies

Before you complete the pull request, also read its policies. Open the pull request. Its Overview page has a box at the top with a line for each kind of policy. A line `All required checks succeeded` covers the build and the linked work item, and View checks lists each one with its state. Where one is not met, the line reads such as `1 of 2 required checks failed`, and lists each check under it, such as `Work items must be linked`. A line such as `2 required reviewers must approve` names the reviewers the branch still waits for, and the Reviewers list on the right shows each with `No review yet` or its vote. Complete the pull request once each line has a green mark.

A reviewer's approval can go back to no vote before you complete. Where the branch's policy resets votes on a push, a commit you push after the approval takes the vote away. The page's timeline then has the line `Vote of`, the reviewer, and `was reset: Changes pushed to source branch`. The reviewers' line waits again, though the reviewer approved. Have the reviewer approve again, and read the policies once more.

![The Overview page of a pull request after a push, with 1 of 2 required checks failed for its work item, 2 required reviewers must approve, each reviewer at No review yet, and the line that the reviewer's vote was reset](../../src/setup/examples/screenshots/pull-request-overview-after-a-vote-reset.png)

## Examples

On the development computer, cm-kit went from a build that needed `python-tds` alone to one that also needs `pyOpenSSL`, on Python 3.14, with the clones under the lead's own folder and an internet connection. The build of cm-kit's wheel and the download took 13 seconds. The first install command printed `Successfully installed cm-kit` and the kit's version. The second printed `Successfully installed cffi-2.1.1 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12`, the packages the earlier environment lacked. The fill then printed `Manual filled: 80 pages`.

In a later run the same computer went from cm-kit 0.1.0 to 0.2.0 and from additions 0.2.6 to 0.2.8. The definition of additions 0.2.8 lacks the step `Link the pull request to its Feature`, so each repository with ATC got the later definition.

The first build of the additions wheel in that run was without the two deletes of `lab\build` and `lab\atc_additions.egg-info`. Its wheel had `lab/links/__init__.py` and `lab/links/link_change_request.py`, which the source of 0.2.8 lacks. The wheel built after the deletes has no `lab/links`.

The build of the test project's integration branch after the merge, 1903, failed at `Stop the build when the change is not approved`, since the Feature's state was still `New`. The server refused the approved state from the account that set it. Another account approved the Feature, and the build queued again, 1904, passed.

A push of the definition's branch in the test project printed no line for about 4 minutes, until it was stopped. The push with the header went through.

Definition Comparison ran in an environment made for it, in PowerShell and in Git Bash. From additions 0.2.6 to 0.2.9 both hashes changed. From 0.2.8 to 0.2.9 both stayed the same, so that upgrade moved no repository.

The path to a pipeline file under Repositories To Move was followed in a browser that a script drove, signed in with a personal access token. The test project's Pipelines page listed six pipelines under All. One of them has no Build policy, and its Edit page named the file `azure-pipelines-atc.yml`.

In a third run the computer went from cm-kit 0.2.1 to 0.4.0, from CMDB-kit 0.2.2 to 0.3.0, and from additions 0.2.9 to 0.2.10. ATC's build stayed `6.13.0+local.2`, so no ATC wheel was made. Both hashes of Definition Comparison changed, so the four repositories whose file came from the Windows definition got the later one. The run was in PowerShell, in the page's order.

| Section | What ran | Time |
| --- | --- | --- |
| Clones | The three pulls, the fetch of ATC's tags, and the two prints | 14 seconds |
| Kit Wheels | Both builds and the download | 19 seconds |
| ATC And Additions | The two deletes and the build of the additions wheel | 6 seconds |
| Definition Comparison | The two hash lines and the install into `C:\cm\env\atc-env` | 2 seconds |
| Test Project's ATC Pipeline | From the pull request opened to the integration branch's build done | 153 seconds |
| Test Project's ATC Pipeline | The same for a repository of a second project that installs from the test area's folders | 147 seconds |
| Test Builds | One build of a second repository's pull request pipeline | 29 seconds |
| Repositories To Move | `cm pipeline policies` in the system's workspace | 1 second |
| ATC Pipeline, before System Install | The pull requests of the system's two repositories with ATC, to the builds after their merges, 1949 to 1952 | 280 seconds |
| System Install | The three copies, the download, and the four install commands | 9 seconds |
| Store Tables | `cm record create` twice in each of three workspaces | 3 seconds |
| Filled Manual | Both fills | 3 seconds |
| Store And Tables, Later Settings Lines, Check | The record types, the CM tables' plan, script, and check, the warehouse's plan and script, `cm pipeline policies`, and the hash and version lines | 7 seconds |
| System Builds | Builds 1953 to 1956 of the system's four repositories, on one agent | 238 seconds |

The commands and the builds took a little over 15 minutes together, without the reading and the typing. The run made 13 builds, 1944 to 1956, and each passed.

In each of the four repositories, `git diff` after the copy printed the CRLF warning, then marked the repository's own values and steps with `-`. After the changes were made again, the lines it still marked were the additions' own change: a comment, and the conditions of three steps. The copy had `clean: true` already.

The test project's pull request build, 1944, installed additions 0.2.10 and cm-kit 0.4.0 from the test area's wheel folders, and printed `ATC Version: 6.13.0+local.2`. In the second project's repository the reviewer approved seconds after the pull request opened. The vote read as no vote later, and the policy for the minimum number of reviewers waited. The reviewer approved again, and the vote stayed.

The system's two repositories with ATC got the later definition while their folder had additions 0.2.9. Builds 1949 to 1952 passed with 0.2.9, and their install step printed `installed already`. After System Install, builds 1953 and 1954 installed additions 0.2.10 from `c:\cm\kits\atc-wheels` and cm-kit 0.4.0 from `c:\cm\kits\cm-wheels`. That folder still had the additions wheels 0.2.2 to 0.2.9. Builds 1955 and 1956, of the two repositories that run the kit alone, installed cm-kit 0.4.0.

`cm --version` printed `cm 0.2.1` before the install and `cm 0.4.0` after, and `cmdb --version` printed `cmdb 0.3.0`. In the system's workspace, the first `cm record create` printed `record.db exists; added 2 record types and 9 columns and 3 keys`, and the second `record.db exists; nothing changed`. Each table's row count was read from the store's file before the install and after the second command, and none changed. The record types the store gained had no row. A second workspace's store gained the same record types and keys, and no table's count changed there either. The test workspace's store had the later tables already, printed `nothing changed` both times, and kept each table's count.

`cmdb tables plan` printed `CM: 250 tables and 40 link tables in cm`. `cmdb tables script` wrote a file with `0 statements`, and `cmdb tables check` printed `CM: ready`. The fill of cm-kit's manual printed `Manual filled: 85 pages, 394 blocks with your values`, and CMDB-kit's `Manual filled: 22 pages, 29 blocks with your values`.

The system's settings file named no release branch and no protected branch. `cm pipeline policies` printed the same rows after the install as before, each `present`, with no `Gate step on` row, and exited 0. In a copy of that workspace whose settings file gives one repository `release_branches` and `protected_branches` lines, the command of cm-kit 0.4.0 printed six `Gate step on` rows for that repository. Two read `absent`, for release branches with no pipeline file, and the command exited 1.

In a fourth run the computer installed cm-kit 0.4.0 and CMDB-kit 0.3.0 again over the same versions, on the system's install in `C:\cm`, in PowerShell. No kit had a later version, so the run proved the commands and what they print. The three pulls of Clones stopped with `fatal: could not read Username for 'https://github.com': terminal prompts disabled`, since each clone's `origin` asks for a sign-in. The clones were already on the commits the install came from. `lab\ATC_BUILD` read `6.13.0+local.2`, and `C:\cm\kits\atc-wheels` had a wheel of that build, so no ATC wheel was made. The additions were at 0.2.10 in the clone and in the folder, so no additions wheel was made either.

The builds of both kits ended with `Successfully built`. The download into `C:\cm\kits\cm-wheels` printed `File was already downloaded` for each package, then `Successfully downloaded python-tds pyOpenSSL cryptography cffi pycparser`. The builds and the download took 45 seconds. The copies, the second download, and the four installs took 20 seconds.

```text
Successfully installed cm-kit-0.4.0
Requirement already satisfied: cffi>=2.0.0 in c:\cm\env\kit-env\lib\site-packages (from cryptography<51,>=49.0.0->pyOpenSSL->cm-kit) (2.1.1)
Requirement already satisfied: pycparser in c:\cm\env\kit-env\lib\site-packages (from cffi>=2.0.0->cryptography<51,>=49.0.0->pyOpenSSL->cm-kit) (3.12)
Successfully installed cmdb-kit-0.3.0
```

`cm --version` printed `cm 0.4.0`, and `cmdb --version` printed `cmdb 0.3.0`. Definition Comparison installed `atc_additions-0.2.10-py3-none-any.whl` from `C:\cm\kits\atc-wheels`, named in full, since that folder has the additions wheels 0.2.2 to 0.2.10. The two hashes read the same before and after, so no repository needed a later definition. Git Bash's `sha256sum` printed the Linux definition's line first.

```text
01D88D0337C7CE3B5344F3093BED5C6878FDE27C2F70D204C4AAFF0FF7F01828
D35CA7DC09C5FC4C82692642DCBF3EC3DEB0EE604B694A9516324931954CB740
Successfully installed atc-additions-0.2.10
01D88D0337C7CE3B5344F3093BED5C6878FDE27C2F70D204C4AAFF0FF7F01828
D35CA7DC09C5FC4C82692642DCBF3EC3DEB0EE604B694A9516324931954CB740
```

In `C:\cm\projects\cm-workspace`, `cm record create` printed `record.db exists; nothing changed` twice, and no row count changed. `cm pipeline policies` read each row of the four repositories `present`, with no `Gate step on` row, and exited 0. The fill of cm-kit's manual printed `Manual filled: 85 pages, 396 blocks with your values`, and CMDB-kit's `Manual filled: 22 pages, 29 blocks with your values`. `cmdb tables plan` printed `CM: 250 tables and 40 link tables in cm`, `cmdb tables script` wrote `C:\cm\projects\cmdb-workspace\output\scripts\CM.sql: 0 statements`, and `cmdb tables check` printed `CM: ready`.

System Builds ran from the server's REST interface, one build of each repository on its integration branch. Builds 2086 to 2089 passed. The ATC builds, 2086 and 2087, installed the wheel built again, since its file changed.

```text
additions package: atc_additions-0.2.10-py3-none-any.whl
Looking in links: c:\cm\kits\atc-wheels
Successfully installed atc-6.13.0+local.2 atc-additions-0.2.10
Looking in links: c:\cm\kits\cm-wheels
Processing c:\cm\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
Successfully installed cm-kit-0.4.0
```

To see what a pipeline file of earlier additions does with the later wheel, a branch `earlier-definition` of `Route-Planner` got the repository's first pipeline file, from before its move to additions 0.2.8. That file has the step `Link the pull request to its Feature`. Its build, 2090, installed the highest additions wheel of `C:\cm\kits\atc-wheels` and failed at that step.

```text
additions package: atc_additions-0.2.10-py3-none-any.whl
...ATC Version: 6.13.0+local.2
C:\cm\agent\Route-Planner-atc-venv\Scripts\python.exe: Error while finding module specification for 'lab.links.link_change_request' (ModuleNotFoundError: No module named 'lab.links')
```

![The steps of build 2090, each passed or skipped but Link the pull request to its Feature, which failed](../../src/setup/examples/screenshots/earlier-definition-failed-at-the-link-step.png)

The branch was then deleted. The policies of a pull request were read on its Overview page, in a pull request of `Data-Viewer`, 1489, that linked no work item. The project lead approved, then a commit was pushed to the branch, and the vote was reset. The pull request was then abandoned, and its branch deleted.

### Fifth Run In Git Bash

A fifth run did the upgrade over the same versions again, cm-kit 0.4.0, CMDB-kit 0.3.0, and additions 0.2.10, in Git Bash, on the system's install and the test area under `C:\cm-test`. Each clone's `origin` asks for a sign-in, so Clones pulled each one from a copy of its repository the account reads with no sign-in, named after `pull` with its branch `main`. Each pull printed `From` and the copy's path, then these lines.

```text
 * branch            main       -> FETCH_HEAD
Already up to date.
```

The fetch of ATC's tags read a copy of ATC's source that has the build's tags. It printed `From`, the copy's path, and `* branch HEAD -> FETCH_HEAD`, and no `[new tag]` line, since the copy had each tag. `lab/ATC_BUILD` read `6.13.0+local.2`, and `C:\cm\kits\atc-wheels` had that build's wheel.

The builds of Kit Wheels showed `Successfully built cm-kit`, then pip's `[notice] A new release of pip is available`. The download into `C:\cm-test\kits\cm-wheels` printed `File was already downloaded` for each package. Both builds and the download took 40 seconds. ATC And Additions deleted each additions wheel of the test folder and built `atc_additions-0.2.10` into it, in 16 seconds. The test folder then had that one additions wheel.

Definition Comparison read the same two hashes before and after the install from the test folder, so no repository moved. `cm pipeline policies` in the test workspace named `/azure-pipelines-atc-windows.yml` for the test project's ATC build, and in the second workspace for `Proto ATC build`. The copy of the later definition over that file in the `Proto` clone, with `git diff`, printed the CRLF warning and marked the repository's own lines, such as `evidenceRoot`, with `-`. The file was then put back with `git checkout`.

Test Builds ran the test project's ATC build on `DevMaster`, 2142, and the second repository's pull request build, 2143. Both passed, and each read the test area's folders.

```text
additions package: atc_additions-0.2.10-py3-none-any.whl
Looking in links: c:\cm-test\kits\atc-wheels
Successfully installed atc-6.13.0+local.2 atc-additions-0.2.10
Looking in links: c:\cm-test\kits\cm-wheels
Processing c:\cm-test\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
Successfully installed cffi-2.1.1 cm-kit-0.4.0 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
```

System Install took 31 seconds. Each first install printed `Successfully installed` with the kit's version, and each second install printed `Requirement already satisfied` for each package. The Check's `sha256sum` printed the same hash for the kit wheel in both folders. System Builds 2145 to 2148 passed, and each installed from `c:\cm\kits`. `cm record create` printed `record.db exists; nothing changed`, `cmdb tables script` wrote `0 statements`, and both checks printed `ready`. The fills printed `Manual filled: 85 pages` and `Manual filled: 22 pages`.

For Bravo, the system's three wheel folders and both manuals went into `C:\cm\transfer\upgrade-121`. Transfer `local-1` was requested and approved in the workspace of the project `Proto`, the folder and its manifest were copied to `C:\cm\transfer\bravo\upgrade-121`, and `sha256sum -c` printed `OK` for the manifest. The receive read each file `intact`, and printed `Result: intact`. Definition Comparison from the arrival folder's `atc-wheels`, with the later wheel's file named, read the same hashes again.

The copies of Wheel Folders On Bravo put each manual into a folder inside its `docs` folder, `docs/cm-kit-docs` and `docs/cmdb-kit-docs`, in Git Bash and in PowerShell. Those folders were deleted, and the copies of the contents, under Transfer above, left each `docs` folder with `Manual.md` at its top and `git status` clean. The four installs printed `Successfully installed` for each kit, and `cm --version` and `cmdb --version` read `cm 0.4.0` and `cmdb 0.3.0`.

For the media build, a tag `Release-2.1.0-FR-B3` was made on the test project's integration branch, and the media build was run on the tag, 2162. Its install step read the test area's folder and installed the later kit wheel. The release check then stopped the build, since the tag's range had a commit with no approved change. That is the gate's judgment of the commit, not a fault of the wheels.

```text
Looking in links: c:\cm-test\kits\cm-wheels
Processing c:\cm-test\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
...
Successfully installed cffi-2.1.1 cm-kit-0.4.0 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
Release check of Release-2.1.0-FR-B3, since Release-2.1.0-FR-B2
...
The release may not ship: 1 open or overdue
```

The deploying pipeline of the project `Proto` installs from the system's folder. Run on its integration branch after System Install, build 2184 installed the later kit wheel, the gate read the newest commit `authorized`, and the deploy step ran.

```text
Looking in links: c:\cm\kits\cm-wheels
Successfully installed cffi-2.1.1 cm-kit-0.4.0 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
```

### Store Format Run

A later run went from cm-kit 0.10.0 to 0.11.0, the first kit whose store has a format number and migrations. The install took the kit wheel and the `kit-core` wheel from `C:\cm\kits\cm-wheels` with no package index.

```text
Successfully installed cm-kit-0.11.0 kit-core-0.2.0
cm 0.11.0
```

Both workspaces' stores were of format 1, as cm-kit 0.10.0 made them. In `C:\cm\projects\cm-workspace`, Store Tables ran in PowerShell, with the token set, since that workspace reads its repositories' settings from the server.

```text
record.db is format 1; cm-kit writes format 2
Would run migration 2, later keys, which changes tables
Dry run: nothing changed. Run cm workspace upgrade to make these changes
Backed up to C:\cm\projects\cm-workspace\backups\20261116-085240
Ran migration 2, later keys
record.db is format 2
```

The store's keys were the later ones already, so migration 2 changed no key, and the upgrade printed no count of keys. In `C:\cm\projects\proto-workspace` no upgrade was run first. The first `cm record create` brought the store forward itself, since no migration would change a key.

```text
record.db exists; brought forward
Backed up to C:\cm\projects\proto-workspace\backups\20261116-085300
record.db exists; nothing changed
record.db is format 2, the latest; nothing to upgrade
```

Each table's row count was read from the store's file before the install and after the upgrade, and none changed. The one table more is `kit_migration`, with a row for each migration. Migration 1 has no kit and no time, since an earlier kit made the tables. `cm change list` in the second workspace read as before.

## Check

The newest run of each test pipeline passed with the later wheels. `Get-FileHash <test-wheel-folder>\cm_kit-*.whl, <wheel-folder>\cm_kit-*.whl` in PowerShell, or `sha256sum <test-wheel-folder>/cm_kit-*.whl <wheel-folder>/cm_kit-*.whl` in Bash, prints a line for each kit wheel. The later wheel's line has the same hash in both folders. A folder that keeps an earlier wheel prints a line for that one too.

`cm --version` and `cmdb --version` each print the kit's later version. Your settings file has each line of the later kit that your work needs. Where the additions changed, each repository with ATC has the later definition on its integration branch. One build of each of the system's repositories installed the later wheels and passed. On Bravo, the transfer reads `intact`, and one build of each repository passed after the install.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `[WinError 5] Access is denied`, naming `cm_kit.egg-info` | An earlier build left the folder | Run the build step from its first line, which deletes it |
| `Looking in links:` names `C:\cm\kits` in a test build | The test project's pipeline file installs from the system's folder | Change the file by a pull request to name `<test-wheel-folder>` |
| `invalid choice` and a command the manual names | The installed kit is older than the manual | Install the later wheel again with `--force-reinstall` |
| `ERROR: You must give at least one requirement to install`, from the additions install | The folder has no additions wheel, such as after the earlier one was deleted and before the new one was built | Build the new wheel, then run the install again |
| `ALTER TABLE only allows columns to be added that can contain nulls` | The later model requires an attribute, and the table has rows | See Troubleshooting on [CM Database](../Configuration/CM-Database.md) |
| `Result: differs` on Bravo | A file changed on the way | Stop, and report it to the data transfer agent |
| `No record store`, from `cm record status` | The workspace folder has no store yet | Run `cm record create`, which makes one |
| `record.db is format 1; cm-kit`, then the version, `writes format 2` | The command writes a record type whose key a waiting migration changes | Run `cm workspace upgrade --dry-run`, then `cm workspace upgrade`. See Store Tables |
| `record.db is not a record store`, from cm-kit 0.10.0 after the upgrade | The earlier kit was installed again, and the store is of the later format | Put back the copy from before the upgrade. See Earlier Kit |
| `record.db is format`, then `reads`, the formats, and `Install the cm-kit release that wrote it` | A later kit upgraded the store | Install that kit again, or put back the copy from before the upgrade. See Earlier Kit |
| `cm.lock is in use by another run`, from `cm workspace upgrade` | A command ran in the workspace for 30 seconds or more, such as a load or the scheduled checks | Wait for it to finish, and run the upgrade again |
| `No module named lab.links`, from the step `Link the pull request to its Feature` | The repository's pipeline file is from additions before 0.2.7, which had a link step of their own | Put the later definition in the repository. See ATC Pipeline above. The wheels are not at fault |
| `ModuleNotFoundError: No module named 'lab'`, from the line that sets `$lab`, and the copy then looks for `\pipeline\azure-pipelines-atc-windows.yml` at the top of the drive | `python` alone is cm-kit's, which is first on the path | Run the line with `<atc-env>\Scripts\python`. See Definition Comparison under ATC Pipeline |
| `git push` prints no line and does not end | The repository's Git Large File Storage hook asks the credential manager to sign in, and the terminal shows no prompt | Press Ctrl+C, and push with the token in a header. See Pull Request under ATC Pipeline |
| The integration branch's build fails at `Stop the build when the change is not approved`, after the definition's pull request completed | The Feature's approval did not take, and its State box reads another state | Have an account the project lets approve a Feature set the state, then queue the build again. See Feature Approval |
| The pull request does not complete, and the policy for the minimum number of reviewers waits though a reviewer approved | A push to the branch after the approval reset the vote | Have the reviewer approve again. See Pull Request Policies |
| `cm pipeline policies` exits 1 after the upgrade, with a row `Gate step on` and a branch that reads `absent` | The settings file names a release branch or a protected branch, and that branch lacks the pipeline file | Bring the pipeline file to the branch. See Later Settings Lines |
| `CMDB_PASSWORD is not set`, from `cmdb tables script` or `cmdb tables check` | CMDB-kit's workspace signs in with a SQL login, and the terminal has no password | Set it. See CMDB-kit Password on [Tokens](../Installation/Tokens.md). `cmdb tables plan` needs none |
| `CM_WAREHOUSE_PASSWORD is not set`, from a `cm warehouse tables` command | The warehouse signs in with a SQL login, and the terminal has no password | Set it. See Warehouse Settings on [CM Database](../Configuration/CM-Database.md) |
| `couldn't find remote ref HEAD`, from the fetch of ATC's tags | `<atc-mirror>` is a bundle file or a repository with no `HEAD` | Run `git -C <atc-source> fetch <atc-mirror> "refs/tags/*:refs/tags/*"` |
| `Could not find a version that satisfies the requirement cm-kit` | The later wheel is missing from the wheel folder | Copy the wheel there, and run the install again |
| `No matching distribution found for pyOpenSSL`, or for `cryptography` or `cffi`, in a build's install step or in the second install command | The wheel folder lacks that package's wheel, or has it for another Python version | Download the packages into the folder on a computer with the agent's Python version, and run the build or the install again. See Kit Wheels. |
| `You are trying to use encryption but pyOpenSSL does not work`, from a command that reaches SQL Server with the settings file's `certificate` line | The kit was installed with the first install command alone, so the environment lacks `pyOpenSSL` | Run the second install command of System Install |
| `fatal: could not read Username for`, then the remote's address and `terminal prompts disabled` | The clone's `origin` asks for a sign-in the terminal cannot give | Pull from a remote your account reads with no sign-in, and name that remote and its branch after `pull` |
| A folder named `cm-kit-docs` or `cmdb-kit-docs` inside `docs` on Bravo | The manual was copied as a folder into a `docs` folder that was there already | Delete that folder, and copy the contents of the manual's folder. See Transfer under Bravo |
