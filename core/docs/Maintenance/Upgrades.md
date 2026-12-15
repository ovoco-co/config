# Upgrades

Move the system to cm-kit `<target-version>`: your computer, each workspace, the pipelines on the server, and Bravo. A release of cm-kit includes the CMDB module, `kit-core`, and the platform module, so they move together. The configuration management lead does the upgrade, with the team for the pipelines, and with the pipeline engineer for ATC's part.

`<current-version>` is the release your workspaces run, such as `0.19.1`. `<target-version>` is the release you move to, such as `0.22.0`. Filled Manuals, under Kit Install, puts both into your filled copy of this page. Until then, your copy shows the last upgrade's numbers: read `<target-version>` as the version in `VERSION` at the top of the kit's repository, after the pull under Wheels, and `<current-version>` as the version `cm --version` shows.

The upgrade comes in passes, which Order lists. Everything keeps working between passes, so you can stop after any one. ATC's additions have releases of their own, and ATC, near the end of the page, upgrades them.

## Before You Begin

For every pass:

- The clones from [Computer](../Installation/Computer.md), and a terminal with the kit's commands. See Terminal.
- The system's wheel folders, which the agent installs from. `<wheel-folder>` is cm-kit's, which has the CMDB module's wheel too, and `<atc-wheel-folder>` is ATC's.
- The line `kit.wheels` in `cm-local.toml` of each workspace folder, naming `<wheel-folder>`. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).

For the Builds pass, and for ATC:

- A Feature for the upgrade, approved by a product owner. `<work-item-id>` is its id. Pin Commit makes one where there is none. See Feature Branch on [Pipelines](../Configuration/Pipelines.md).
- A second account to approve each Feature and each pull request the upgrade opens. The product owner approves the Feature from an account other than the one that made it. A member of each required reviewer group other than you approves each pull request. The server counts the votes of reviewers other than the pull request's author.
- The last build of each repository's integration branch passed. See Integration Branch Check on [Development](../User-Guide/cm-kit/Development.md).

## Order

An upgrade of cm-kit comes in passes, in this order. Each pass ends at a stop point, where everything works as it is, so you can stop there and take up the next pass another day. cm-kit, `kit-core`, the platform module, and the CMDB module have one version, so they move together.

### Lead's Computer

The configuration management lead does this pass alone, on the computer the lead runs the kits on, on Alpha. Do these sections in order:

- Terminal.
- Wheels. Its Packages part has a check that tells you whether to skip it.
- Wheel Folders.
- Kit Install, then Filled Manuals.
- Workspace Upgrade, in each workspace folder: cm-kit's, and each other one its `cm-local.toml` names.
- CMDB Model, then CM Tables, in cm-kit's workspace. CMDB Model starts with the check that tells you whether to skip CMDB Model and CM Tables.

Stop point: `cm --version` shows `<target-version>`, and the lead's commands run it. The pipelines on the server install the version `workspace.toml` pins on `<settings-branch>` until Pin Commit, and keep working as they did.

### Builds

The lead does this pass with the team, since the pull request needs a product owner's approval of the Feature and a reviewer's approval of the pull request. Do Settings Branch: Pin Commit, then Build Check.

Stop point: each build installs `<target-version>`, and Build Check's builds pass. Where the system has no Bravo, close the upgrade's Feature. See Build Check.

### Bravo

After Build Check. Do the sections of Bravo: Unused Wheels, Transfer, and Arrival. Then, on Bravo, do Lead's Computer from Kit Install on, then Builds, then Unused Wheels. Bravo's Builds use a Feature of their own, on Bravo's server.

Stop point: Bravo's commands and builds run `<target-version>`.

### ATC

ATC's own upgrade, at the end of the page, where ATC's build or the additions changed. The pipeline engineer does it with you. It has an order of its own, since each pipeline names the additions version it installs. Where it comes with an upgrade of cm-kit, do ATC on Alpha before Bravo's Transfer, so the transfer takes the `<target-additions>` wheel. Then do ATC on Bravo after Arrival.

### Going Back

Kit Rollback, at the end of the page, takes a workspace back to `<current-version>` where its upgrade went wrong. Its last section takes back your environment, the CMDB model, and the CM database.

## Terminal

Do this first, in the terminal you upgrade from.

1. Load your profile, which gives the terminal the `cm` command, and see which version runs.

   PowerShell:

   ```powershell
   . $PROFILE.CurrentUserAllHosts
   cm --version
   ```

   Git Bash:

   ```bash
   . ~/.bashrc
   cm --version
   ```

   The kit shows `cm` and `<current-version>`.

Where PowerShell shows `The term 'cm' is not recognized`, or Git Bash shows `cm: command not found`, the profile lacks the kit's commands. Add them, then do step 1 again. See Kit Commands on [Kits](../Installation/Kits.md).

## Wheels

Do this on Alpha. An Alpha that reaches its own package index, and not the internet, needs `--index-url <index-address>` on each `pip` command.

### cm-kit Wheels

Build the release's wheels from cm-kit's clone: cm-kit, `kit-core`, the platform module, and the CMDB module.

1. Bring the clone's `main` branch to `<target-version>`, and see its version.

   PowerShell:

   ```powershell
   git -C <kit-repository> switch main
   git -C <kit-repository> pull --ff-only
   Get-Content <kit-repository>\VERSION
   ```

   Git Bash:

   ```bash
   git -C <kit-repository> switch main
   git -C <kit-repository> pull --ff-only
   cat <kit-repository>/VERSION
   ```

   Git shows `Already on 'main'` or `Switched to branch 'main'`, then the files it changed, or `Already up to date.` The last line shows `<target-version>`.

   Where it shows a lower version, the release is not on the clone's server yet. Stop, and pull again once it is. Where it shows a higher version, the server has a release past the one you planned. Upgrade to the version it shows, and type it as `<target-version>` from here on.

2. Go to the clone, and delete what the last build left. Windows refuses to let a build write over those files.

   PowerShell:

   ```powershell
   cd <kit-repository>
   Remove-Item -Recurse -Force build, cm_kit.egg-info, core\build, core\kit_core.egg-info, platform\build, platform\cm_kit_platform.egg-info, cmdb\build, cmdb\cmdb_kit.egg-info -ErrorAction SilentlyContinue
   Remove-Item dist\cm_kit-*.whl, dist\kit_core-*.whl, dist\cm_kit_platform-*.whl, dist\cmdb_kit-*.whl -ErrorAction SilentlyContinue
   ```

   Git Bash:

   ```bash
   cd <kit-repository>
   rm -rf build cm_kit.egg-info core/build core/kit_core.egg-info platform/build platform/cm_kit_platform.egg-info cmdb/build cmdb/cmdb_kit.egg-info
   rm -f dist/cm_kit-*.whl dist/kit_core-*.whl dist/cm_kit_platform-*.whl dist/cmdb_kit-*.whl
   ```

   The next prompt follows. Nothing shows.

3. Build the wheels.

   PowerShell:

   ```powershell
   py -m pip wheel . --no-deps --wheel-dir dist
   py -m pip wheel .\core --no-deps --wheel-dir dist
   py -m pip wheel .\platform --no-deps --wheel-dir dist
   py -m pip wheel .\cmdb --no-deps --wheel-dir dist
   ```

   Git Bash:

   ```bash
   py -m pip wheel . --no-deps --wheel-dir dist
   py -m pip wheel ./core --no-deps --wheel-dir dist
   py -m pip wheel ./platform --no-deps --wheel-dir dist
   py -m pip wheel ./cmdb --no-deps --wheel-dir dist
   ```

   Each build shows `Successfully built` and the package's name. A line that starts `[notice] A new release of pip is available` does no harm.

Check the wheels.

PowerShell:

```powershell
Get-ChildItem dist\*.whl | Select-Object -ExpandProperty Name
```

Git Bash:

```bash
ls dist/*.whl
```

The list has a wheel of each package with `<target-version>` in its name, such as `cm_kit-0.22.0-py3-none-any.whl`.

### Packages

The kits install with two packages, `python-tds` and `pyOpenSSL`, from the wheel folder.

1. See whether the wheel folder has them.

   PowerShell:

   ```powershell
   Get-ChildItem <wheel-folder>\python_tds-*, <wheel-folder>\pyopenssl-* | Select-Object -ExpandProperty Name
   ```

   Git Bash:

   ```bash
   ls <wheel-folder>/python_tds-* <wheel-folder>/pyopenssl-*
   ```

   Where it lists a wheel of each, skip the next step.

2. Download them into the wheel folder.

   PowerShell:

   ```powershell
   py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
   ```

   Git Bash:

   ```bash
   py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
   ```

   The download ends with a line that starts `Successfully downloaded`. The `cffi` wheel it fetches is for this computer's Python version, so each computer that installs from the folder needs that version. See Kit Wheel Folders And Manuals on [Closed Network](../Installation/Closed-Network.md) for Bravo's version.

## Wheel Folders

Copy the `<target-version>` wheels into the system's wheel folder, which the agent and your environments install from. The `<current-version>` wheels stay until Unused Wheels, under Bravo, since a workspace or a pipeline can still pin them.

### cm-kit Folder

1. Copy the wheels.

   PowerShell:

   ```powershell
   Copy-Item <kit-repository>\dist\cm_kit-*.whl, <kit-repository>\dist\kit_core-*.whl, <kit-repository>\dist\cm_kit_platform-*.whl, <kit-repository>\dist\cmdb_kit-*.whl <wheel-folder> -Force
   ```

   Git Bash:

   ```bash
   cp -f <kit-repository>/dist/cm_kit-*.whl <kit-repository>/dist/kit_core-*.whl <kit-repository>/dist/cm_kit_platform-*.whl <kit-repository>/dist/cmdb_kit-*.whl <wheel-folder>/
   ```

   The next prompt follows. Nothing shows.

Check the folder.

PowerShell:

```powershell
Get-ChildItem <wheel-folder>\*-<target-version>-*.whl | Select-Object -ExpandProperty Name
```

Git Bash:

```bash
ls <wheel-folder>/*-<target-version>-*.whl
```

The list has the `<target-version>` wheel of each package.

## Kit Install

Install cm-kit `<target-version>` in your own environment, `<kit-env>`, which runs the `cm` you type. On a computer with cm-kit alone, leave out `cmdb-kit`, `cm-kit-platform`, and `[cmdb]`.

### cm-kit Install

1. Put the four `<target-version>` packages in place of the `<current-version>` ones, in one install, so none is left at the other version. cm-kit needs `kit-core` at its own version.

   PowerShell:

   ```powershell
   <kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit kit-core cmdb-kit cm-kit-platform
   ```

   Git Bash:

   ```bash
   <kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit kit-core cmdb-kit cm-kit-platform
   ```

   The install ends with `Successfully installed`, and `cm-kit`, `kit-core`, `cmdb-kit`, and `cm-kit-platform` with `<target-version>`.

2. Add each package the release needs and the environment lacks.

   PowerShell:

   ```powershell
   <kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> "cm-kit[cmdb]"
   ```

   Git Bash:

   ```bash
   <kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> "cm-kit[cmdb]"
   ```

   The install ends with `Successfully installed` and the packages it added, or shows `Requirement already satisfied` for each one.

Check the versions.

PowerShell:

```powershell
cm --version
cm cmdb --version
```

Git Bash:

```bash
cm --version
cm cmdb --version
```

The kit shows `cm <target-version>` and `cmdb <target-version>`. A line above them that names a module and another version, such as `cm-kit-platform 0.19.1 works with cm-kit ==0.19.1`, means that module stayed at `<current-version>`. Do step 1 again with that package's name.

Check that `kit-core` is at cm-kit's version.

PowerShell:

```powershell
<kit-env>\Scripts\pip check
```

Git Bash:

```bash
<kit-env>/Scripts/pip check
```

pip shows `No broken requirements found.` Where it names `kit-core` and another version, do step 1 again.

### Filled Manuals

Fill the manual from the `<target-version>` pages, with this upgrade's versions, so the rest of this page has your values.

1. Open `cm-local.toml` in your workspace folder.

   PowerShell:

   ```powershell
   notepad <workspace-folder>\cm-local.toml
   ```

   Git Bash:

   ```bash
   notepad <workspace-folder>/cm-local.toml
   ```

   Notepad opens the file.

2. Find the line `[manual]`. Under it, put the `target-version` and `current-version` lines, or change the ones the last upgrade put there. Save the file, and close Notepad.

   ```toml
   [manual]
   target-version = "<target-version>"
   current-version = "<current-version>"
   ```

   A workspace with no `cm-local.toml` keeps the `[manual]` line in `settings.toml`, in the same folder.

3. Fill the manual.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> record manual <kit-repository>\docs
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> record manual <kit-repository>/docs
   ```

   The kit shows `Manual filled:` and the count of pages and blocks, then what it left unfilled. The workspace still pins `<current-version>`, so that kit fills the `<target-version>` pages. Workspace Upgrade fills them again with `<target-version>`.

4. Open the filled copy of this page again, `<workspace-folder>\output\manual\Maintenance\Upgrades.md`, and go on at Workspace Upgrade. The fill replaced the copy you had open.

### Settings Lines

cm-kit `<target-version>` can read settings lines `<current-version>` did not. List the changes to the settings page between the two releases.

PowerShell:

```powershell
git -C <kit-repository> diff Release-cm-kit-<current-version>-ER-B1 HEAD -- docs/Reference/Settings-File.md
```

Git Bash:

```bash
git -C <kit-repository> diff Release-cm-kit-<current-version>-ER-B1 HEAD -- docs/Reference/Settings-File.md
```

Git shows the page's changes. A line starting `+` is in the `<target-version>` page alone. Where `<current-version>` is 0.18.0 or lower, its tag is `v<current-version>`. Add each line your work needs. See [Settings File](../Reference/Settings-File.md) in the filled copy. On Bravo, add the lines you added on Alpha.

## Workspace Upgrade

Upgrade each workspace on this computer: cm-kit's, `<workspace-folder>`, and each other one `cm-local.toml` names under `workspaces`, `<other-workspace-folder>`. Each workspace runs the version its `workspace.toml` pins, from an environment of its own, so Kit Install left it on `<current-version>`. The clones of the code repositories are not workspaces, and Settings Branch moves their pipelines.

List your workspace folders first. They are the folder you work in, and each folder the `workspaces` section of its `cm-local.toml` names. Do steps 1 to 3 in every one. The steps show the first folder as `<workspace-folder>`, and step 4 shows another as `<other-workspace-folder>`.

The other sections of this pass are for these.

- Wheels, Wheel Folders, and Kit Install are for the computer. Do them once.
- Filled Manuals is for a workspace folder whose filled manual you read.
- CMDB Model and CM Tables are for cm-kit's workspace folder, which has the CMDB model.

1. See what the upgrade changes in `<workspace-folder>`.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> workspace upgrade --kit <target-version> --dry-run
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> workspace upgrade --kit <target-version> --dry-run
   ```

   The kit shows the store's format, such as `record.db is format 2; cm-kit writes format 3`, a line for each change it would make, then `Would pin cm-kit` and the version. It ends with `Dry run: nothing changed`. Where it shows `nothing to upgrade` alone, the workspace runs `<target-version>` already: skip steps 2 and 3.

2. Upgrade it.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> workspace upgrade --kit <target-version>
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> workspace upgrade --kit <target-version>
   ```

   The kit shows `Built` and the environment's folder, `envs\cm-kit-<target-version>`, then `Backed up to` and the backup's folder, such as `<workspace-folder>\backups\20261116-192757`. Note that folder as `<upgrade-backup>`. CMDB Model copies the model into it, and Kit Rollback puts it back. The last line is `Pinned cm-kit <target-version> in workspace.toml`.

3. Read its status.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> record status
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> record status
   ```

   The kit shows a row for each record type, with its count of rows. A type the upgrade added shows `0`.

4. Do steps 1 to 3 for `<other-workspace-folder>`.

   PowerShell:

   ```powershell
   cm --workspace <other-workspace-folder> workspace upgrade --kit <target-version> --dry-run
   cm --workspace <other-workspace-folder> workspace upgrade --kit <target-version>
   cm --workspace <other-workspace-folder> record status
   ```

   Git Bash:

   ```bash
   cm --workspace <other-workspace-folder> workspace upgrade --kit <target-version> --dry-run
   cm --workspace <other-workspace-folder> workspace upgrade --kit <target-version>
   cm --workspace <other-workspace-folder> record status
   ```

   The kit shows the same lines. Where `cm-local.toml` names several other workspace folders, do this step for each one.

Check that each workspace runs `<target-version>`.

PowerShell:

```powershell
cm --workspace <workspace-folder> workspace environment
cm --workspace <other-workspace-folder> workspace environment
```

Git Bash:

```bash
cm --workspace <workspace-folder> workspace environment
cm --workspace <other-workspace-folder> workspace environment
```

Each shows its `envs\cm-kit-<target-version>` folder and `is built with cm-kit <target-version>`, then `Each installed wheel matches its copy in` and `<wheel-folder>`.

Fill the manual again, so the `<target-version>` kit fills it. Run step 3 of Filled Manuals.

Step 2 changed the workspace folder's `workspace.toml`, which pins the version. The builds read a `workspace.toml` of their own.

- With the split layout, cm-kit's workspace folder is a clone of the settings repository, so the changed file is the one the pipelines read. Pin Commit, under Settings Branch, takes that change to the server.
- With a single settings file, a build reads the `workspace.toml` at the top of its repository. Copy the changed file there by a pull request, in a repository that has one. A build of a repository with no such file installs the highest cm-kit version in the wheel folder. See Gate Steps on [Pipelines](../Configuration/Pipelines.md).

## CMDB Model

Bring the CMDB module's model in cm-kit's workspace to `<target-version>`. The upgrade replaces the model's files with the kit's, and adds the kit's list values the workspace lacks. It keeps every record and list value the workspace has.

1. See what the upgrade changes.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> cmdb model upgrade --dry-run
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> cmdb model upgrade --dry-run
   ```

   The kit shows `Would add:`, a line for each type, attribute, and list value it adds, and a line ending `replaced` for each model file the kit changed, such as `uaf-names.json: replaced`. A line ending `removed by the kit` names each type or attribute a release of the kit removed, and a line ending `moved to removed` names the data file of a removed type, which the upgrade moves into the model's `removed` folder, so its records are kept. A line ending `blank filled` names a list value your model has and an attribute the kit's same value fills and yours leaves blank, such as a state's `next` values. The upgrade fills it, and leaves each value your model gives as it is. The last line gives the counts. Where it is `types 0, attributes 0, values 0, files 0, removed 0, filled 0`, the model matches the kit's: skip the rest of this section and CM Tables.

   Where the kit shows the model folder, then `has what the kit's model lacks, which an upgrade would lose`, and the names, the model stays as it was. Skip the rest of this section and CM Tables. The other sections work with the model at `<current-version>`. A name alone is a type or an attribute your workspace added: bring it into cm-kit's model by a change to cm-kit, then do this section again with the release that has it. A removed attribute followed by `a value in` and record Names is one a release removed while your records still give it a value: move each value to the record the release keeps it on, then do this section again.

2. Copy the model folder into the upgrade's backup, so Kit Rollback can put it back. The folder is `<workspace-folder>\cmdb\model`, unless the `model` line of the `cmdb` section names another.

   PowerShell:

   ```powershell
   Copy-Item -Recurse <workspace-folder>\cmdb\model <upgrade-backup>\model
   ```

   Git Bash:

   ```bash
   cp -r <workspace-folder>/cmdb/model <upgrade-backup>/model
   ```

   The next prompt follows.

3. Upgrade the model.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> cmdb model upgrade
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> cmdb model upgrade
   ```

   The kit shows the same lines and counts.

Check the model.

PowerShell:

```powershell
cm --workspace <workspace-folder> cmdb model check
```

Git Bash:

```bash
cm --workspace <workspace-folder> cmdb model check
```

The first line starts `UAF names read from`, and the last line is `no fault`.

## CM Tables

Do this where CMDB Model's dry run named a type or an attribute. The lead runs it on the lead's computer, in cm-kit's workspace. The commands reach the CM database over the network, at the server the `cmdb` section names. They sign in to the CM database with the passwords in Credential Manager: `CMDB_PASSWORD`, and `CMDB_REBUILD_PASSWORD` for the backup. See CMDB Password on [Tokens](../Installation/Tokens.md).

1. Back up the CM database, so a change that goes wrong can be undone from the copy. The cutover is the day the CM database becomes the master record in place of the CMDB module's data files. After it, the apply refuses without this backup.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> cmdb backup
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> cmdb backup
   ```

   The kit shows the database's name, `backed up to`, the backup's path, and `verified`.

2. Plan the tables from the model.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> cmdb tables plan
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> cmdb tables plan
   ```

   The kit shows the database and the count of its tables, such as `CM: 263 tables and 40 link tables in cm`.

3. See the statements the database lacks.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> cmdb tables apply --dry-run
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> cmdb tables apply --dry-run
   ```

   The kit shows each statement. Where it shows `The database is ready`, skip the next step.

4. Run the statements. Where your login may not change tables, write them to a file for a DBA with `cm --workspace <workspace-folder> cmdb tables script` in place of this command, and give the DBA the file it names.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> cmdb tables apply
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> cmdb tables apply
   ```

   The kit shows `ran` and the count of statements. For a table or a column of a type or an attribute the release removed, it shows `dropped, the kit removed it`. After the cutover, it keeps one that has rows, shows the count, and exits 1: do the steps of Removals, under Model Change After Cutover on Round Trip, in the CMDB module's User Guide. A required column on a table with rows comes in allowing empty values, and shows `required, not yet enforced`. A later apply makes it required once each row has its value. See Model Change After Cutover on Round Trip, in the CMDB module's User Guide.

Check the tables.

PowerShell:

```powershell
cm --workspace <workspace-folder> cmdb tables check
cm --workspace <workspace-folder> warehouse tables check
```

Git Bash:

```bash
cm --workspace <workspace-folder> cmdb tables check
cm --workspace <workspace-folder> warehouse tables check
```

Each shows the database's name and `ready`, such as `CM: ready`. Where the second names what the warehouse lacks, see Warehouse Tables on [Warehouse](../Configuration/Warehouse.md).

## Settings Branch

The pipelines on the server, such as Mission-Planning's, take their cm-kit version from one file: `workspace.toml` in the `<settings-repository>` repository, on its branch `<settings-branch>`. Pin Commit puts `<target-version>` in that file. Build Check runs each pipeline once, to see that it installs `<target-version>`.

### Pin Commit

Put cm-kit `<target-version>` in `workspace.toml` on `<settings-branch>`, so the pipelines install it. Workspace Upgrade already wrote `<target-version>` in your clone's `workspace.toml`. These steps take that file to the server by a pull request, with the compliance stage written again by cm-kit `<target-version>`, since the stage's install step comes from the kit.

Before you start, you need these.

- The id of the upgrade's Feature, `<work-item-id>`. Where there is none, make one in the `<settings-repository>` repository's project: open Boards, then Work items, select New Work Item, then Feature, and type the title `cm-kit <target-version>`. A product owner approves it.

  ![The New Feature form of the CM-System project, with the title cm-kit 0.24.1 typed and Save not yet selected](../../src/setup/examples/screenshots/new-feature-form.png)

- A member of the configuration management group other than you, to approve the pull request. Your own approval does not count on `<settings-branch>`.

1. Go to your clone, and see that the pin waits to be committed.

   PowerShell:

   ```powershell
   cd <workspace-folder>
   git status --short
   ```

   Git Bash:

   ```bash
   cd <workspace-folder>
   git status --short
   ```

   Git shows ` M workspace.toml`. In a settings repository whose `.gitignore` leaves `workspace.toml` out, Git lists no file here, and step 3 brings the file in.

2. Make a branch named for the Feature, from `<settings-branch>` as the server has it.

   PowerShell:

   ```powershell
   git fetch origin
   git checkout --no-track -b <work-item-id> origin/<settings-branch>
   ```

   Git Bash:

   ```bash
   git fetch origin
   git checkout --no-track -b <work-item-id> origin/<settings-branch>
   ```

   Git shows `Switched to a new branch` and `<work-item-id>`. The changed `workspace.toml` comes onto the branch with you. Where Git refuses with `Your local changes to the following files would be overwritten`, another pull request changed `workspace.toml` on `<settings-branch>` since your last pull. Find its author on the branch's Commits page on the server, and agree that your pin follows their change. Then take the server's file, make the branch, and pin again.

   PowerShell:

   ```powershell
   git checkout -- workspace.toml
   git checkout --no-track -b <work-item-id> origin/<settings-branch>
   cm --workspace <workspace-folder> workspace upgrade --kit <target-version>
   ```

   Git Bash:

   ```bash
   git checkout -- workspace.toml
   git checkout --no-track -b <work-item-id> origin/<settings-branch>
   cm --workspace <workspace-folder> workspace upgrade --kit <target-version>
   ```

   The last line is `Pinned cm-kit <target-version> in workspace.toml`. Where the kit shows `is earlier than the pin`, the other change pins a version past `<target-version>`. Stop, and upgrade to that version.

3. Make sure `workspace.toml` goes into the commit. In a settings repository made before the kit wrote that file, the `.gitignore` file tells Git to leave it out of commits. The command adds the line `!/workspace.toml` to `.gitignore`, which tells Git to put it in. Where the line is there already, the command changes nothing.

   PowerShell:

   ```powershell
   if (-not (Select-String -Path .gitignore -Pattern '^!/workspace\.toml$' -Quiet)) { Add-Content .gitignore "!/workspace.toml" }
   ```

   Git Bash:

   ```bash
   grep -qx '!/workspace.toml' .gitignore || printf '!/workspace.toml\n' >> .gitignore
   ```

   The next prompt follows. Nothing shows.

4. Write the compliance stage again with cm-kit `<target-version>`, and look at what changed.

   PowerShell:

   ```powershell
   cm pipeline template --compliance | Out-File -Encoding ascii compliance\pipeline.yml
   git diff compliance/pipeline.yml
   ```

   Git Bash:

   ```bash
   cm pipeline template --compliance > compliance/pipeline.yml
   git diff compliance/pipeline.yml
   ```

   Under `- name: atcAdditions`, Git shows a removed line with the ATC additions version the builds install, such as `-    default: '0.2.14'`, and the added line `+    default: ''`.

5. Keep the builds on their ATC additions. Open `compliance\pipeline.yml` in a text editor. Under `parameters`, find `atcAdditions`, set its `default` back to the version step 4 showed, such as `'0.2.14'`, and save the file. The kit's empty default would install the highest additions version on the agent, and ATC moves by the steps under ATC alone.

6. Commit the change, bring in what `<settings-branch>` gained since step 2, check the settings, and push the branch.

   PowerShell:

   ```powershell
   git add .gitignore workspace.toml compliance
   git commit -m "The kit pinned at <target-version> (<work-item-id>)"
   git fetch origin
   git merge origin/<settings-branch>
   cm --workspace <workspace-folder> settings check
   git push -u origin <work-item-id>
   ```

   Git Bash:

   ```bash
   git add .gitignore workspace.toml compliance
   git commit -m "The kit pinned at <target-version> (<work-item-id>)"
   git fetch origin
   git merge origin/<settings-branch>
   cm --workspace <workspace-folder> settings check
   git push -u origin <work-item-id>
   ```

   The merge shows `Already up to date.`, or the files it brought. The check shows `No fault`, or its table of faults. Fix a `Bad pin` row before you push. Build Check deals with the other rows. Git shows `* [new branch]` and `<work-item-id>`.

7. Open the pull request. On the server, open the `<settings-repository>` repository's project, then select Repos, then Pull requests, then New pull request. In the first box, choose `<work-item-id>`. In the box after `into`, choose `<settings-branch>`. In Title, type `The kit pinned at <target-version> (<work-item-id>)`. In Work items to link, type `<work-item-id>`, and select the Feature. Select Create.

   ![The New pull request form of CM-Settings, from a work item's branch into release/1, ready for its title and the work item to link](../../src/setup/examples/screenshots/new-pull-request-form.png)

   The server shows the pull request, with the configuration management group as a required reviewer.

8. Ask the other member of the configuration management group to approve the pull request.

   The pull request shows their approval.

9. Complete the pull request. Select Complete. In the box that opens, choose Squash commit as the merge type, check Delete `<work-item-id>` after merging, and clear Complete associated work items after merging, since the Feature goes on to Build Check. Select Complete merge.

   The pull request shows Completed.

10. Bring the merge into your clone.

    PowerShell:

    ```powershell
    git checkout <settings-branch>
    git pull --ff-only
    ```

    Git Bash:

    ```bash
    git checkout <settings-branch>
    git pull --ff-only
    ```

    Git shows `Fast-forward` and `workspace.toml`, with `compliance/pipeline.yml` where step 4 changed more than the additions version that step 5 put back.

Check that the pin is on `<settings-branch>`.

PowerShell:

```powershell
git log -1 --oneline -- workspace.toml
```

Git Bash:

```bash
git log -1 --oneline -- workspace.toml
```

Git shows the merge, with `The kit pinned at <target-version>`. From the merge on, each pipeline installs cm-kit `<target-version>`.

### Build Check

See that each pipeline installs cm-kit `<target-version>` from the pin, then mark the settings release with a tag. The audit reads the server with your token, `cm-kit/CM_TOKEN` in Credential Manager. See Scopes on [Tokens](../Installation/Tokens.md).

1. List the product repositories and their pipelines.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> pipeline policies
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> pipeline policies
   ```

   The `Repository` column names each repository the settings list. A product repository's `Build` row names its pipeline. The settings repository has no `Build` row.

2. Run one build of each product repository's integration branch. On the server, open the repository's project, select Pipelines, then the repository's pipeline, then Run pipeline. In Branch/tag, choose the integration branch, since the box can show a feature branch. Select Run.

   ![The Run pipeline panel of Mission-Planning pull request build, with DevMaster, the integration branch, in Branch/tag, and Run at the bottom](../../src/setup/examples/screenshots/run-pipeline-panel.png)

   In the run, the step `Install the kit from the wheel folder` shows `Looking in links:` with `<wheel-folder>`, and the `<target-version>` wheel, such as `cm_kit-<target-version>-py3-none-any.whl`. The build passes. To make the integration branch the box's choice, see Default Branch on [Pipelines](../Configuration/Pipelines.md).

3. Run the settings audit.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> settings check
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> settings check
   ```

   The audit shows `No fault`, or its table of faults. These rows stop the upgrade until you fix them. See Settings Audit on [Monitoring](Monitoring.md) for each fix.

   - An `Other settings ref` row means the repository's pipeline file reads the settings at a tag or another branch, so its builds skip the pin. Change its `ref:` line to `refs/heads/<settings-branch>`. See Pipeline Files under Settings Branch Setup on [Workspaces](../Installation/Workspaces.md).
   - A `No environment`, `Changed wheel`, or `Not in wheel folder` row means a workspace's environment does not match `<wheel-folder>`.

   The other rows came before the upgrade, and the upgrade goes on with them. A `Changed pipeline` row after the pin is the pin's change, and Pin Commit's pull request approved it. Run the audit again after each fix.

4. Bring the settings branch up to date in your clone.

   PowerShell:

   ```powershell
   cd <workspace-folder>
   git checkout <settings-branch>
   git pull --ff-only
   ```

   Git Bash:

   ```bash
   cd <workspace-folder>
   git checkout <settings-branch>
   git pull --ff-only
   ```

   Git shows `Switched to branch` and `<settings-branch>`, then the files it brought, or `Already up to date.`

5. Find the pin's commit. It can be older than the branch's newest commit.

   PowerShell:

   ```powershell
   git log -1 --oneline -- workspace.toml
   ```

   Git Bash:

   ```bash
   git log -1 --oneline -- workspace.toml
   ```

   Git shows the commit's id, then `The kit pinned at <target-version>`. That id is `<pin-commit>`. Where the line names another change, a later pull request changed `workspace.toml`. Open the file. Where it still pins cm-kit `<target-version>`, that line's id is `<pin-commit>`. Where it pins another version, ask the change's author why, on the branch's Commits page on the server, and do Pin Commit again.

6. List the settings tags made at `<target-version>`. A settings tag takes the form of the products' tags. `ER` marks an engineering release, and `B` and a number mark its build. In place of a product's name, the tag has the settings repository's name.

   PowerShell:

   ```powershell
   git tag --list "Release-<settings-repository>-<target-version>-*"
   ```

   Git Bash:

   ```bash
   git tag --list "Release-<settings-repository>-<target-version>-*"
   ```

   Git lists each one, or nothing. `<settings-build>` is `1` where it lists nothing, and otherwise one more than the highest build number it lists.

7. Tag the pin's commit, and push the tag.

   PowerShell:

   ```powershell
   git tag -a Release-<settings-repository>-<target-version>-ER-B<settings-build> <pin-commit> -m "The kit pinned at <target-version>"
   git push origin Release-<settings-repository>-<target-version>-ER-B<settings-build>
   ```

   Git Bash:

   ```bash
   git tag -a Release-<settings-repository>-<target-version>-ER-B<settings-build> <pin-commit> -m "The kit pinned at <target-version>"
   git push origin Release-<settings-repository>-<target-version>-ER-B<settings-build>
   ```

   Git shows `* [new tag]` and the tag's name.

Check the tag on the server.

PowerShell:

```powershell
git ls-remote --tags origin "Release-<settings-repository>-<target-version>-*"
```

Git Bash:

```bash
git ls-remote --tags origin "Release-<settings-repository>-<target-version>-*"
```

Git shows the tag's name. The settings repository's Tags page on the server lists it too. See Settings Releases on [Concepts](../User-Guide/cm-kit/Concepts.md).

Where the system has no Bravo, close the upgrade's Feature now. Open it, set State to Closed, and select Save. With Bravo, Transfer closes it.

![The Tags page of CM-Settings, listing the settings tags with the commit each one marks](../../src/setup/examples/screenshots/settings-repository-tags.png)

## Bravo

Take the upgrade to Bravo as a transfer. Do this after Build Check, once `cm settings check` shows no `Other settings ref` row, since a pipeline that reads a tag builds with the kit that tag pins.

### Unused Wheels

Delete the wheels out of use, so the transfer has only the wheels in use. A wheel is in use where it is the highest version of its package, where a workspace or the pipelines pin its version, or where such a wheel needs it. The command reads each workspace `cm-local.toml` names, and the pin on `<settings-branch>`. It leaves ATC's wheel folder alone.

1. List the wheels.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> workspace wheels
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> workspace wheels
   ```

   The kit shows `Folder:`, then a line for each wheel. A wheel to delete reads `unused`, and one to keep reads `kept` with its reason, such as `newest` or `pinned by` and the workspace. The last line is `Would delete` and the count.

2. Delete the unused wheels.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> workspace wheels --delete
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> workspace wheels --delete
   ```

   The kit ends with `Deleted` and the count.

### Transfer

1. Make the transfer's folder of files: `cm-wheels`, with `atc-wheels` where ATC on Alpha built the `<target-additions>` wheel, and the manual's folders, `cm-kit-docs`, `cm-kit-core-docs`, `cm-kit-platform-docs`, and `cm-kit-cmdb-docs`. See Files Folder on [Closed Network](../Installation/Closed-Network.md).
2. Send the transfer. See Transfer on [Transfers](../User-Guide/cm-kit/Transfers.md).
3. On Bravo, receive it.

   `cm transfer receive` shows `Result: intact`.

4. Close the upgrade's Feature on Alpha's server. Open it, set State to Closed, and select Save. Bravo's upgrade has a Feature of its own, on Bravo's server. Close it after Bravo's Build Check.

### Arrival

Do this on Bravo. Bravo's wheel folders are in `C:\cm\kits`. Where Bravo keeps another layout, type its folder in place of `C:\cm\kits`. See Wheel Folders On Bravo on [Kits](../Installation/Kits.md).

1. Copy the wheels that arrived into Bravo's wheel folder.

   PowerShell:

   ```powershell
   Copy-Item -Recurse -Force <arrival-folder>\cm-wheels C:\cm\kits\
   ```

   Git Bash:

   ```bash
   cp -rf <arrival-folder>/cm-wheels /c/cm/kits/
   ```

   The next prompt follows. Where `atc-wheels` arrived too, copy it into `C:\cm\kits` the same way.

2. Put the manual's folders that arrived in place of the ones from the release before. Removing each folder first takes away a page the release dropped.

   PowerShell:

   ```powershell
   Remove-Item -Recurse -Force <kit-repository>\docs, <kit-repository>\core\docs, <kit-repository>\platform\docs, <kit-repository>\cmdb\docs
   Copy-Item -Recurse <arrival-folder>\cm-kit-docs <kit-repository>\docs
   Copy-Item -Recurse <arrival-folder>\cm-kit-core-docs <kit-repository>\core\docs
   Copy-Item -Recurse <arrival-folder>\cm-kit-platform-docs <kit-repository>\platform\docs
   Copy-Item -Recurse <arrival-folder>\cm-kit-cmdb-docs <kit-repository>\cmdb\docs
   ```

   Git Bash:

   ```bash
   rm -rf <kit-repository>/docs <kit-repository>/core/docs <kit-repository>/platform/docs <kit-repository>/cmdb/docs
   cp -r <arrival-folder>/cm-kit-docs <kit-repository>/docs
   cp -r <arrival-folder>/cm-kit-core-docs <kit-repository>/core/docs
   cp -r <arrival-folder>/cm-kit-platform-docs <kit-repository>/platform/docs
   cp -r <arrival-folder>/cm-kit-cmdb-docs <kit-repository>/cmdb/docs
   ```

   The next prompt follows. The arrival folder keeps its copy.

3. On Bravo, do Lead's Computer from Kit Install on, then Builds, then Unused Wheels, with Bravo's folders and repositories. See Order.

Check the wheels and the manual on Bravo.

PowerShell:

```powershell
Get-ChildItem C:\cm\kits\cm-wheels\*-<target-version>-*.whl | Select-Object -ExpandProperty Name
Test-Path <kit-repository>\core\docs\Manual.md, <kit-repository>\cmdb\docs\Manual.md
```

Git Bash:

```bash
ls /c/cm/kits/cm-wheels/*-<target-version>-*.whl
ls <kit-repository>/core/docs/Manual.md <kit-repository>/cmdb/docs/Manual.md
```

The list has the `<target-version>` wheel of each package, and `Test-Path` shows `True` for each page.

## Kit Rollback

Do this only to take a workspace back to cm-kit `<current-version>` after its upgrade. The upgrade copied the store and the pin before it changed them, to the folder it named after `Backed up to`, `<upgrade-backup>`. The environment needs the `<current-version>` wheels in `<wheel-folder>`, so go back before Unused Wheels deletes them.

1. Put back the store and the pin.

   PowerShell:

   ```powershell
   Copy-Item -Force <upgrade-backup>\record.db, <upgrade-backup>\workspace.toml <workspace-folder>
   ```

   Git Bash:

   ```bash
   cp -f <upgrade-backup>/record.db <upgrade-backup>/workspace.toml <workspace-folder>/
   ```

   The next prompt follows. Where the backup has no `workspace.toml`, the workspace ran without a pin: see Workspace With No Pin.

2. See which version the workspace runs, and build its environment where it lacks one.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> workspace environment
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> workspace environment
   ```

   The kit shows the `envs\cm-kit-<current-version>` folder and `is built with cm-kit <current-version>`.

3. Read the store's status.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> record status
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> record status
   ```

   The counts are the ones the store had before the upgrade. A decision recorded after the upgrade is not in the copy, so the person who made it records it again.

To take the pipelines back too, revert the pin. On the server, open Pin Commit's completed pull request, select Revert, and complete the pull request it opens, as Pin Commit's steps 7 to 9 do.

### Workspace With No Pin

1. Put back the store, and delete the pin the upgrade wrote.

   PowerShell:

   ```powershell
   Copy-Item -Force <upgrade-backup>\record.db <workspace-folder>
   Remove-Item <workspace-folder>\workspace.toml
   ```

   Git Bash:

   ```bash
   cp -f <upgrade-backup>/record.db <workspace-folder>/
   rm <workspace-folder>/workspace.toml
   ```

   The next prompt follows. Nothing shows.

2. Install the `<current-version>` kit in your own environment, which such a workspace runs.

   PowerShell:

   ```powershell
   <kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall cm-kit==<current-version>
   ```

   Git Bash:

   ```bash
   <kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall cm-kit==<current-version>
   ```

   The install ends with `Successfully installed` and `cm-kit-<current-version>`.

### Parts Outside The Workspace

The steps above take back a workspace's store and pin. Take back the other parts the upgrade changed, each where its section ran.

1. Where Kit Install ran, put the `<current-version>` packages back in your own environment. On a computer with cm-kit alone, leave out `cmdb-kit` and `cm-kit-platform`.

   PowerShell:

   ```powershell
   <kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit==<current-version> kit-core==<current-version> cmdb-kit==<current-version> cm-kit-platform==<current-version>
   ```

   Git Bash:

   ```bash
   <kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit==<current-version> kit-core==<current-version> cmdb-kit==<current-version> cm-kit-platform==<current-version>
   ```

   The install ends with `Successfully installed`, and each package with `<current-version>`.

2. Where CMDB Model ran, put back the model folder its step 2 copied.

   PowerShell:

   ```powershell
   Remove-Item -Recurse -Force <workspace-folder>\cmdb\model
   Copy-Item -Recurse <upgrade-backup>\model <workspace-folder>\cmdb\model
   ```

   Git Bash:

   ```bash
   rm -rf <workspace-folder>/cmdb/model
   cp -r <upgrade-backup>/model <workspace-folder>/cmdb/model
   ```

   The next prompt follows.

3. Where CM Tables ran, have the DBA group restore the CM database from the backup its step 1 made. See Database Restore on [Restores](Restores.md).

## ATC

Do this where ATC's build or the additions changed. The pipeline engineer does it with you. `<current-additions>` is the additions version the pipelines install, such as `0.2.12`, and `<target-additions>` is the version you move them to, such as `0.2.13`. Each pipeline names the additions version it installs, so `<atc-wheel-folder>` can hold both wheels together. A pipeline that extends the compliance stage installs the version the stage's `atcAdditions` parameter names, unless its file passes its own. A pipeline with its own full definition installs the version its `atcAdditions` variable names.

Do the sections in this order: Upgrade Feature, Pipeline Listing, then Repository Onto The Stage and Pull Request Pipeline where the listing calls for them, ATC Clones, Additions Wheel, Additions Install, ATC Folder, Step Template, and Definition.

### Upgrade Feature

1. Make one Feature for ATC's upgrade in the `<settings-repository>` repository's project. A product owner approves it. Its id is the `<work-item-id>` of Step Template, and Definition's check closes it. See Feature Branch on [Pipelines](../Configuration/Pipelines.md).
2. Under it, make a User Story for each product repository whose pipeline file changes. Each Story links that repository's pull request. See Change In Several Repositories on [Development](../User-Guide/cm-kit/Development.md).

### Pipeline Listing

List each pipeline on the server that runs ATC. The command reads each project your token can read, and changes nothing.

1. List the pipelines.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> pipeline definitions
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> pipeline definitions
   ```

   The kit shows a row for each pipeline that runs ATC.

   ```text
   Project      Definition  Repository     File                              Pin            Stage  Listed  Note
   <project>    <id>        <repository>   /azure-pipelines-atc-windows.yml  stage default  yes    yes
   <project>    <id>        <repository>   /azure-pipelines-atc-windows.yml  0.2.12         no     yes
   <project>    <id>        <repository>   /azure-pipelines-atc-windows.yml  highest        no     no
   ```

2. Read each row's `Pin` and `Stage` columns, and do what the table says.

   | Pin | Stage | What the row means | What to do |
   | --- | --- | --- | --- |
   | `stage default` | `yes` | The file extends the stage and takes the stage's version | Leave it. Step Template moves it |
   | A version | `yes` | The file extends the stage and passes its own version | Leave it until Definition, where you move its version |
   | A version | `no` | The file has its own full definition and names its version | Leave it until Definition |
   | `highest` | `no` | The file has its own full definition and leaves the version out, so it installs the highest wheel in the folder | Before ATC Folder, move the file onto the stage. See Repository Onto The Stage |
   | Blank | `no` | The note says why the file could not be read | Open the file on the server, and treat it as the row it would be |

A row whose note reads `disabled` is a pipeline turned off on the server. Leave it. A row whose `Listed` column reads `no` is a repository your workspaces' settings leave out. Add it before its file extends the stage. See Repository In Another Project on [Workspaces](../Installation/Workspaces.md). A repository outside the team's work stays out of the settings: turn its pipeline off, as Pull Request Pipeline's steps do.

### Pipeline File Change

The steps for a change to a product repository's pipeline file, which Repository Onto The Stage and Definition use. `<repository-clone>` is the repository's clone, `<integration-branch>` its integration branch, and `<work-item-id>` its Story's id.

1. Make a branch named for the Story, from the integration branch as the server has it.

   PowerShell:

   ```powershell
   cd <repository-clone>
   git fetch origin
   git checkout --no-track -b <work-item-id> origin/<integration-branch>
   ```

   Git Bash:

   ```bash
   cd <repository-clone>
   git fetch origin
   git checkout --no-track -b <work-item-id> origin/<integration-branch>
   ```

   Git shows `Switched to a new branch` and `<work-item-id>`.

2. Make the change the section gives, on this branch.
3. Commit it, bring in what the integration branch gained, and push the branch. `<message>` is the one the section gives.

   PowerShell:

   ```powershell
   git add <pipeline-file>
   git commit -m "<message> (<work-item-id>)"
   git fetch origin
   git merge origin/<integration-branch>
   git push -u origin <work-item-id>
   ```

   Git Bash:

   ```bash
   git add <pipeline-file>
   git commit -m "<message> (<work-item-id>)"
   git fetch origin
   git merge origin/<integration-branch>
   git push -u origin <work-item-id>
   ```

   The merge shows `Already up to date.`, or the files it brought. Git shows `* [new branch]` and `<work-item-id>`.

4. Open the pull request. On the server, open the repository's project, then select Repos, then Pull requests, then New pull request. Choose `<work-item-id>` into `<integration-branch>`. In Title, type the commit's message. In Work items to link, type `<work-item-id>`, and select the Story. Select Create.

   The pull request's build starts.

5. Wait for the build to pass, and for a member of the repository's reviewer groups other than you to approve. Where the build waits and its page says the pipeline needs permission to access a resource, select View, then Permit, then Permit again. The build then runs.
6. Complete the pull request: choose Squash commit, check Delete `<work-item-id>` after merging, and select Complete merge.

   The pull request shows Completed.

### Repository Onto The Stage

Do this for each row of Pipeline Listing whose `Pin` reads `highest`. Its file has its own full definition and leaves the version out, so it would install the highest wheel in the folder.

1. Start Pipeline File Change, steps 1 and 2. `<pipeline-file>` is the file the row names, such as `azure-pipelines-atc-windows.yml`.
2. Replace the file's contents with a short file that extends the stage and passes the repository's own values.

   ```yaml
   trigger:
     - <integration-branch>

   resources:
     repositories:
       - repository: settings
         type: git
         name: <settings-project>/<settings-repository>
         ref: refs/heads/<settings-branch>

   extends:
     template: compliance/pipeline.yml@settings
     parameters:
       pool: <agent-pool>
       wheelFolder: <wheel-folder>
       atcWheels: <atc-wheel-folder>
       atcVenv: $(Agent.HomeDirectory)\<repository>-atc-venv
   ```


   `<settings-project>` is the settings repository's project. Add a line under `parameters` for each value that differs from its default, from the file you replaced.

   | Parameter | Default | Repository That Sets It |
   | --- | --- | --- |
   | `fetchLfs` | `false` | The repository keeps files with Git Large File Storage |
   | `evidenceRoot` | `C:\cm\evidence` | The repository's evidence store is another folder |
   | `changeRequestExport` | `''` | The repository keeps change request exports, such as `requirements/cr-exports` |
   | `atcAdditions` | The stage's version | The repository stays on another additions version |
   | `steps` | `[]` | The repository has its own test step. Copy the step under `steps`, with four more spaces of indent |


3. Finish Pipeline File Change, steps 3 to 6, with the message `The ATC build extends the compliance stage`. The first build waits for permission to read the settings repository, and step 5 gives it.

   The build shows the stage's steps, with the repository's test step after `Adapt artifacts`.

Where the repository also has a pull request pipeline, with `cm-pipeline.yml`, turn it off after the pull request completes. See Pull Request Pipeline.

### Pull Request Pipeline

Some repositories also have the pull request pipeline of [Pipelines](../Configuration/Pipelines.md), with the file `cm-pipeline.yml`. The stage does its work, and its builds fail on the app's decisions file, so turn it off. The server refuses to queue a build of a turned-off pipeline, so a branch policy that requires it would stop every pull request.

1. Read the branch policies.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> pipeline policies
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> pipeline policies
   ```

   The kit shows a row `Build <pipeline>` for each pipeline a policy requires. Where a row names the pull request pipeline, ask the pipeline engineer to remove that policy before the next step.

2. Turn the pipeline off. On the server, open Pipelines, and select the pull request pipeline. Select the three dots beside Edit, then Settings. Under Processing of new run requests, choose `Disabled`. Select Save.

   The pipeline's page lacks the Run pipeline button, and lists its runs as before.

### ATC Clones

1. Pull the additions' clone and its patches.

   PowerShell:

   ```powershell
   git -C <additions-clone> pull --ff-only
   git -C <additions-clone>\patches pull --ff-only
   ```

   Git Bash:

   ```bash
   git -C <additions-clone> pull --ff-only
   git -C <additions-clone>/patches pull --ff-only
   ```

   Git shows the files each pull changed, or `Already up to date.`

2. Read the ATC build the additions need, and list the ATC wheels in the folder.

   PowerShell:

   ```powershell
   Get-Content <additions-clone>\lab\ATC_BUILD
   Get-ChildItem <atc-wheel-folder>\atc-*.whl | Select-Object -ExpandProperty Name
   ```

   Git Bash:

   ```bash
   cat <additions-clone>/lab/ATC_BUILD
   ls <atc-wheel-folder>/atc-*.whl
   ```

   The first line shows the build, such as `6.14.0+local.1`, then the names of ATC's wheels. Where no wheel's name has that build, ATC's build changed: build that wheel into the folder, see ATC Build Wheel on [Kits](../Installation/Kits.md), then set `atc-build` under `[manual]` in `cm-local.toml` to the build, and fill the manual again as Filled Manuals does.

### Additions Wheel

The build writes the commit it was built from into the wheel. It needs the clone clean, with its branch at the tip of the server's.

1. Build the additions' wheel into the clone's `dist` folder.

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

   The build ends with `built atc_additions-<target-additions>-py3-none-any.whl with lab/BUILD_COMMIT` and the commit. Where its first line says the clone has a change, or is behind the server, commit or put away the change, pull, and build again.

### Additions Install

Where ATC's build changed, install ATC again in `<atc-env>` first. See ATC on [Kits](../Installation/Kits.md). On Bravo, install the additions from the arrival folder's `atc-wheels` in place of `<additions-clone>\dist`.

1. Install the `<target-additions>` additions in your ATC environment. The command names that environment's Python, since `python` alone is your own.

   PowerShell:

   ```powershell
   <atc-env>\Scripts\python -m pip install --no-index --no-deps --force-reinstall (Get-ChildItem <additions-clone>\dist\atc_additions-<target-additions>-*.whl).FullName
   ```

   Git Bash:

   ```bash
   <atc-env>/Scripts/python -m pip install --no-index --no-deps --force-reinstall <additions-clone>/dist/atc_additions-<target-additions>-*.whl
   ```

   The install ends with `Successfully installed` and `atc_additions-<target-additions>`.

2. Find the folder the additions are installed in. Step Template and Definition copy files from it.

   PowerShell:

   ```powershell
   $lab = <atc-env>\Scripts\python -c "import lab, os; print(os.path.dirname(lab.__file__))"
   $lab
   ```

   Git Bash:

   ```bash
   lab=$(<atc-env>/Scripts/python -c "import lab, os; print(os.path.dirname(lab.__file__))")
   echo "$lab"
   ```

   The second line shows the folder. Its `pipeline` folder has the `<target-additions>` step template and pipeline definition. Step Template and Definition need `$lab` set. Where you open a new terminal before them, run both lines in it first.

### ATC Folder

Do this once each row of Pipeline Listing names a version or reads `stage default`.

1. Copy ATC's wheel folder to a backup folder, `<wheel-backup-folder>`.

   PowerShell:

   ```powershell
   robocopy <atc-wheel-folder> <wheel-backup-folder> /E
   ```

   Git Bash:

   ```bash
   mkdir -p <wheel-backup-folder>
   cp -r <atc-wheel-folder>/. <wheel-backup-folder>/
   diff -r <atc-wheel-folder> <wheel-backup-folder>
   ```

   `robocopy` ends with a table whose `Failed` column reads 0. In Git Bash, the next prompt follows `diff -r` at once when the copy matches.

2. Copy the `<target-additions>` wheel into the folder. On Bravo, copy it from the arrival folder's `atc-wheels` in place of `<additions-clone>\dist`.

   PowerShell:

   ```powershell
   Copy-Item <additions-clone>\dist\atc_additions-<target-additions>-py3-none-any.whl <atc-wheel-folder>
   ```

   Git Bash:

   ```bash
   cp <additions-clone>/dist/atc_additions-<target-additions>-py3-none-any.whl <atc-wheel-folder>/
   ```

   The next prompt follows.

Check that the pipelines install the version they did before the copy: run one build of a pipeline that extends the stage, as Build Check's step 2 does.

The build's step `Install ATC and the additions package` names the `<current-additions>` wheel, such as `additions package: atc_additions-0.2.12-py3-none-any.whl`, and the build passes.

### Step Template

Move the stage's additions version and its step template together, by one pull request into `<settings-branch>`. You need the id of ATC's Feature, from Upgrade Feature, as `<work-item-id>`, and a member of the configuration management group other than you to approve.

1. Make a branch in your clone of the settings repository, from `<settings-branch>` as the server has it.

   PowerShell:

   ```powershell
   cd <workspace-folder>
   git fetch origin
   git checkout --no-track -b <work-item-id> origin/<settings-branch>
   ```

   Git Bash:

   ```bash
   cd <workspace-folder>
   git fetch origin
   git checkout --no-track -b <work-item-id> origin/<settings-branch>
   ```

   Git shows `Switched to a new branch` and `<work-item-id>`.

2. Copy the `<target-additions>` step template, and look at what changed.

   PowerShell:

   ```powershell
   Copy-Item "$lab\pipeline\steps\atc-windows.yml" steps\atc-windows.yml -Force
   git diff steps
   ```

   Git Bash:

   ```bash
   cp "$lab/pipeline/steps/atc-windows.yml" steps/atc-windows.yml
   git diff steps
   ```

   Lines starting `-` are the `<current-additions>` template's, and lines starting `+` the `<target-additions>` template's. Where the next prompt follows at once, the template did not change, and the version alone moves.

3. Open `compliance\pipeline.yml` in a text editor. Under `parameters`, find `atcAdditions`, set its `default` to `<target-additions>`, such as `'0.2.13'`, and save the file.
4. Commit, bring in what `<settings-branch>` gained, check the settings, and push.

   PowerShell:

   ```powershell
   git add steps compliance
   git commit -m "Additions <target-additions> and their step template (<work-item-id>)"
   git fetch origin
   git merge origin/<settings-branch>
   cm --workspace <workspace-folder> settings check
   git push -u origin <work-item-id>
   ```

   Git Bash:

   ```bash
   git add steps compliance
   git commit -m "Additions <target-additions> and their step template (<work-item-id>)"
   git fetch origin
   git merge origin/<settings-branch>
   cm --workspace <workspace-folder> settings check
   git push -u origin <work-item-id>
   ```

   Git shows `* [new branch]` and `<work-item-id>`.

5. Open the pull request into `<settings-branch>`, as Pin Commit's step 7 does. In its Description, write `<target-additions>` and what the step template changes.
6. Have the other member approve it, then complete it as Pin Commit's step 9 does.
7. Bring the merge into your clone.

   PowerShell:

   ```powershell
   git checkout <settings-branch>
   git pull --ff-only
   ```

   Git Bash:

   ```bash
   git checkout <settings-branch>
   git pull --ff-only
   ```

   Git shows `Fast-forward`, `compliance/pipeline.yml`, and the step template.

Check a pipeline that extends the stage: run one build of it, as Build Check's step 2 does. Its step `Install ATC and the additions package` names the `<target-additions>` wheel, such as `additions package: atc_additions-0.2.13-py3-none-any.whl`, and its step `Store the evidence in a directory` shows `address:` and `files stored:`.

A pull request whose build ran before this change completed needs its build queued again. Open the pull request, find the build in the checks list at the top of Overview, select the three dots beside it, then Queue build again. The check reads `Build in progress`, then `Build succeeded` or `Build failed`.

### Definition

Do this for each repository whose row in Pipeline Listing reads a version and `no` under `Stage`: it keeps its own full definition. A repository that extends the stage skips this, since Step Template moved it.

1. Start Pipeline File Change, steps 1 and 2. `<pipeline-file>` is the file the row names.
2. Copy the `<target-additions>` definition over the file, keeping the file's name, and look at what changed.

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

   A line starting `-` is in the repository's file and not in the copy: a change of the repository's to make again, or part of a step the `<target-additions>` additions leave out. A line starting `+` is the `<target-additions>` definition's. Where the next prompt follows at once, the definition did not change: leave the repository as it is. A line `warning: in the working copy of` about CRLF line ends does no harm.

3. Make the repository's changes again in the copy, from the lines step 2 marked with `-`, keeping the repository's own value for each. See Pipeline Values and Test Step under ATC Pipeline on [ATC](../Configuration/ATC.md).

   - Set `atcAdditions` under `variables` to `<target-additions>`.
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


4. Leave out a step the `<target-additions>` definition lacks, and run `git diff <pipeline-file>` again.

   Each line it marks is a change of the additions, or part of a step you left out.

5. Finish Pipeline File Change, steps 3 to 6, with the message `The pipeline of additions <target-additions>`.

   The pull request's build installs the `<target-additions>` wheel. Its step `Install ATC and the additions package` names the wheel, and a line ends with `ATC Version:` and your build's version.

Check the pipelines: run Pipeline Listing's step 1 again. Each row reads `<target-additions>` or `stage default`. Then close ATC's Feature. Open it, set State to Closed, and select Save.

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

On Nov 20, 2026 Settings Branch Setup, on [Workspaces](../Installation/Workspaces.md), ran on the evaluation server's settings repository, with the line `release/1`. Pull request 1990 set the `branch` line under `[settings]` to `release/1`. `cm pipeline policies --write` then protected the line.

```text
CM-Settings       Required reviewers Configuration Management     added
CM-Settings       Required template                               added    compliance/pipeline.yml at refs/heads/release/1
```

`cm settings check` showed Data-Viewer and Route-Planner on `refs/tags/settings-10`, a settings tag made before the settings branch. Pull requests 1991 and 1992 changed each one's `ref:` line to `refs/heads/release/1`, and both builds passed. Data-Viewer's build read the pin on the line and installed the pinned kit.

```text
Successfully installed cffi-2.1.1 cm-kit-0.13.0 cm-kit-platform-0.2.0 cryptography-50.0.2 kit-core-0.5.0 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
Pull request 1991 is linked to 5230 already
```

After the merges, the `Other settings ref` rows were gone from `cm settings check`.

On Nov 19, 2026 Unused Wheels ran on the development computer, with `cm-workspace` pinned at 0.13.0, `proto-workspace` at 0.12.5, and the builds at 0.13.0. It deleted 32 wheels from `C:\cm\kits\cm-wheels` and `C:\cm\kits\cmdb-wheels`. A second run listed each wheel left as kept.

```text
Folder: C:\cm\kits\cm-wheels
  cm_kit-0.12.5-py3-none-any.whl                kept, pinned by proto-workspace
  cm_kit-0.13.0-py3-none-any.whl                kept, pinned by cm-workspace, builds
  kit_core-0.5.0-py3-none-any.whl               kept, newest
Folder: C:\cm\kits\cmdb-wheels
  cmdb_kit-0.3.5-py3-none-any.whl               kept, newest
Would delete 0 wheels. Run with --delete to delete them
```

On Nov 26, 2026 the sections from Wheels to Workspace Upgrade brought the development computer from cm-kit 0.17.0 to 0.18.0. The wheels of cm-kit, `kit-core`, the platform module, and the CMDB module built from cm-kit's clone into `C:\cm\kits\cm-wheels`. The installs put cm-kit, the CMDB module, the platform module, and `kit-core` at 0.18.0 in `C:\cm\env\kit-env`. The upgrade of `cm-workspace` showed `Built C:\cm\projects\cm-workspace\envs\cm-kit-0.18.0 with cm-kit 0.18.0, cm-kit-platform 0.18.0, cmdb-kit 0.18.0 from C:\cm\kits\cm-wheels`, and pinned cm-kit 0.18.0 from 0.17.0. Unused Wheels then listed two wheels to delete, and `--delete` ended with `Deleted 2 wheels`.

```text
Folder: C:\cm\kits\cm-wheels
  cm_kit-0.17.2-py3-none-any.whl                unused
  kit_core-0.8.0-py3-none-any.whl               unused
Would delete 2 wheels. Run with --delete to delete them
```

## Check

`cm --version` and `cm cmdb --version` show `<target-version>`. Each workspace folder's `workspace.toml` names `<target-version>`, and `cm workspace environment` shows `Each installed wheel matches its copy`. `pip check` in `<kit-env>` shows `No broken requirements found.` The `Other settings ref` rows are gone from `cm settings check`, and one build of each product repository installed the `<target-version>` wheels and passed. `cm workspace wheels` shows `Would delete 0 wheels`. After an ATC upgrade, the settings repository's step template and each product repository's own ATC pipeline file are those of `<target-additions>`. On Bravo, the transfer shows `intact`, and the same checks pass.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `[WinError 5] Access is denied`, naming `cm_kit.egg-info` | The last build left the folder | Run the build step from its first line, which deletes it |
| `invalid choice` and a command the manual names | The installed kit's version is lower than the manual's | Install the `<target-version>` wheel again. See Kit Install |
| `Could not find a version that satisfies the requirement cm-kit` | The `<target-version>` wheel is missing from the wheel folder | Copy the wheel there, and run the install again. See Wheel Folders |
| `No matching distribution found for pyOpenSSL`, or for `cryptography` or `cffi`, in a build's install step or in the second install command | The wheel folder lacks that package's wheel, or has it for another Python version | Download the packages into the folder on a computer with the agent's Python version. See Packages under Wheels |
| `You are trying to use encryption but pyOpenSSL does not work` | The kit was installed with the first install command alone | Run the second install command. See Kit Install |
| The workspace folder, then `runs cm-kit`, the version, and `whose environment is not built` | The workspace pins a version whose environment is not in `envs` | Run `cm workspace environment` |
| The version, then `is earlier than the pin` | `--kit` names a lower version than the workspace pins | Go back with Kit Rollback |
| `cm.lock is in use by another run`, from `cm workspace upgrade` | A command ran in the workspace for 30 seconds or more, such as a load or the scheduled checks | Wait for it to finish, and run the upgrade again |
| `record.db is format`, then `reads`, the formats, and `Install the cm-kit release that wrote it` | cm-kit `<current-version>` opened a store `<target-version>` upgraded | Run the command in the workspace's pinned kit, or go back with Kit Rollback |
| `ALTER TABLE only allows columns to be added that can contain nulls` | The `<target-version>` model requires an attribute, and the table has rows | See Troubleshooting on [CM Tables](../Configuration/CM-Tables.md) |
| `CMDB_PASSWORD is not set, and Credential Manager has no cm-kit/CMDB_PASSWORD`, from `cm cmdb tables script` or `cm cmdb tables check` | Credential Manager has no CMDB password for your account | Store it. See CMDB Password on [Tokens](../Installation/Tokens.md). |
| `No workspace folder`, then a folder and `which cm-local.toml names`, from `cm workspace wheels` | A line under `workspaces` in `cm-local.toml` names a folder that is not there | Correct the line, and run the command again. The command deletes wheels only once each folder is there |
| `Could not get the latest source version for repository` and `using ref refs/heads/<branch>`, in the Run pipeline panel | The pipeline's default branch is a branch deleted from the repository | Choose the integration branch in Branch/tag, and select Run. Then set the default branch. See Default Branch on [Pipelines](../Configuration/Pipelines.md) |
| `git push` leaves the cursor under the command and keeps running | The repository's Git Large File Storage hook asks to sign in, and the terminal hides the sign-in prompt | Press Ctrl+C, and push with the token in a header. See Token For Git on [Server Connection](../Troubleshooting/Server-Connection.md) |
| The integration branch's build fails at `Stop the build when the change is not approved`, after a pull request completed | The Feature's approval did not take, as when the server refuses the state from the account that set it | Have an account the project lets approve a Feature set the state, then queue the build again |
| The pull request does not complete, and the reviewers' policy waits though a reviewer approved | A push to the branch after the approval reset the vote. The timeline shows `Vote of`, the reviewer, and `was reset: Changes pushed to source branch` | Have the reviewer approve again |
| `Other settings ref`, from `cm settings check` | The product repository's pipeline file reads the settings repository at a tag or another branch than `<settings-branch>` | Change its `ref:` line to `refs/heads/<settings-branch>`. See Pipeline Files under Settings Branch Setup on [Workspaces](../Installation/Workspaces.md) |
| `ModuleNotFoundError: No module named 'lab'`, from the line that sets `$lab` | `python` alone is another environment's, ahead of ATC's on the path | Run the line with `<atc-env>\Scripts\python`. See Additions Install under ATC |
| `Cannot find path`, naming `steps\atc-windows.yml`, from the copy in Step Template | `$lab` is not set in this terminal, or the additions predate the step template | Run the second line of Additions Install again. An error that stays means the additions predate the step template, and the settings repository stays as it is |
| A build fails at a step that additions `<target-additions>` leave out | The pipeline's ATC steps are those of additions `<current-additions>`, and the folder has additions `<target-additions>` | Bring the `<target-additions>` steps in. See ATC |
| `ERROR: You must give at least one requirement to install`, from the additions install | The `dist` folder lacks the additions wheel | Build the wheel again. See Additions Wheel under ATC |
| `fatal: could not read Username for`, then the remote's address and `terminal prompts disabled` | The clone's `origin` asks for a sign-in the terminal cannot give | Pull from a remote Git opens with your Windows sign-in, such as a folder on this computer, and name that remote and its branch after `pull` |
| `Result: differs` on Bravo | A file changed on the way | Stop, and report it to the data transfer agent |
| A folder named `cm-kit-docs`, `cm-kit-core-docs`, `cm-kit-platform-docs`, or `cm-kit-cmdb-docs` inside a `docs` folder on Bravo | The manual's folder was copied in place of its contents | Delete that folder, and copy the contents. See Arrival under Bravo |
