# Upgrades

Move the system to a new release of cm-kit. A release of cm-kit includes the CMDB module, `kit-core`, and the platform module, so they move together. The configuration management lead does the upgrade, for each release the lead takes. The lead does part of it with the team, and does ATC's part with the pipeline engineer. After this page, the lead's computer, the workspaces, the builds, and Bravo all run the new release.

`<current-version>` is the release the workspaces run now, the version each workspace's `workspace.toml` names, such as `0.19.1`. `<target-version>` is the release you move to, such as `0.22.0`. Filled Manuals, under Kit Install, writes `<current-version>` and `<target-version>` into your filled copy, so from Workspace Upgrade on its commands have your versions.

The upgrade comes in passes, which Order lists with the sections each one takes. Between passes, everything keeps working, so you can stop after any pass. Where a section applies to some computers alone, its first lines say how to tell.

ATC's additions have releases of their own, apart from cm-kit's. ATC, at the end of the page, upgrades them.

## Before You Begin

For every pass:

- The clones from [Computer](../Installation/Computer.md), and a terminal with the kit's commands. See Terminal.
- The system's wheel folders, which the agent installs from. `<wheel-folder>` is cm-kit's, which has the CMDB module's wheel too, and `<atc-wheel-folder>` is ATC's.
- The line `kit.wheels` in `cm-local.toml` of each workspace folder, naming `<wheel-folder>`. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).

For the Builds pass, and for ATC:

- A Feature for the upgrade, approved by a product owner. `<id>` is its id. See Feature Branch on [Pipelines](../Configuration/Pipelines.md).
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
- CMDB Model, then CM Tables, where the computer keeps the CM database. CMDB Model starts with the check that tells you whether to skip CMDB Model and CM Tables.

Stop point: `cm --version` shows `<target-version>`, and the lead's commands run it. The builds still install `<current-version>`, since they read the version the settings repository's integration branch pins, not the lead's computer. They keep working as they did.

### Builds

The lead does this pass with the team, since the pull request needs a product owner's approval of the Feature and a reviewer's approval of the pull request. Do Settings Branch: Pin Commit, then Build Check.

Stop point: each build installs `<target-version>`, and Build Check's builds pass.

### Bravo

After Build Check. Do the sections of Bravo: Unused Wheels, Transfer, and Arrival. Then do Lead's Computer on Bravo, from Kit Install on.

Stop point: Bravo's commands and builds run `<target-version>`.

### ATC

ATC's own upgrade, at the end of the page, where ATC's build or the additions changed. The pipeline engineer does it with you. It has an order of its own, since each pipeline names the additions version it installs.

### Going Back

Kit Rollback, at the end of the page, undoes Lead's Computer where a workspace upgrade went wrong.

## Terminal

Do this first, in the terminal you upgrade from. The kit's commands come from your profile, which runs `cm` from `<kit-env>` by its full path. See Kit Commands on [Kits](../Installation/Kits.md). Load the profile in a window that was open before you added it, and check the version.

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

`cm --version` shows the version installed now, `<current-version>` before Kit Install. `The term 'cm' is not recognized`, in PowerShell, or `cm: command not found`, in Git Bash, means the profile lacks the kit's commands: add them, then load the profile again. See Kit Commands on [Kits](../Installation/Kits.md).

## Wheels

Do this on Alpha. Pull the kit's clone, and build its wheel into the clone's `dist` folder. Each build first deletes the files the last build left. Windows refuses to let a build write over them. An Alpha that reaches its own package index, and not the internet, needs `--index-url <index-address>` on each `pip` command.

### cm-kit Wheels

Build the wheels of the release from cm-kit's clone: cm-kit's, that of `kit-core`, the core the kits share, that of the platform module, and that of the CMDB module, each from its own folder of the clone.

PowerShell:

```powershell
git -C <kit-repository> pull --ff-only
cd <kit-repository>
Remove-Item -Recurse -Force build, cm_kit.egg-info, core\build, core\kit_core.egg-info, platform\build, platform\cm_kit_platform.egg-info, cmdb\build, cmdb\cmdb_kit.egg-info -ErrorAction SilentlyContinue
Remove-Item dist\cm_kit-*.whl, dist\kit_core-*.whl, dist\cm_kit_platform-*.whl, dist\cmdb_kit-*.whl -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel .\core --no-deps --wheel-dir dist
py -m pip wheel .\platform --no-deps --wheel-dir dist
py -m pip wheel .\cmdb --no-deps --wheel-dir dist
```

Git Bash:

```bash
git -C <kit-repository> pull --ff-only
cd <kit-repository>
rm -rf build cm_kit.egg-info core/build core/kit_core.egg-info platform/build platform/cm_kit_platform.egg-info cmdb/build cmdb/cmdb_kit.egg-info
rm -f dist/cm_kit-*.whl dist/kit_core-*.whl dist/cm_kit_platform-*.whl dist/cmdb_kit-*.whl
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel ./core --no-deps --wheel-dir dist
py -m pip wheel ./platform --no-deps --wheel-dir dist
py -m pip wheel ./cmdb --no-deps --wheel-dir dist
```

The pull shows the files it changed, or `Already up to date.` Each build shows `Successfully built` and the package's name. The name of each wheel in `dist` has `<target-version>`, such as `cm_kit-0.18.0-py3-none-any.whl`. A wheel with a lower version means the pull did not reach `<target-version>`. Pull again, then build again. `pip` can add a line that starts `[notice] A new release of pip is available`, and the build is good with it.

### Packages

Skip this part where `<wheel-folder>` has the packages already: `Get-ChildItem <wheel-folder>\python_tds-*, <wheel-folder>\pyopenssl-*` in PowerShell, or `ls <wheel-folder>/python_tds-* <wheel-folder>/pyopenssl-*` in Git Bash, lists a wheel of each. Otherwise, download the packages the kits install with into the wheel folder. The download skips a wheel the folder has, and fetches one it lacks.

PowerShell:

```powershell
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
```

Git Bash:

```bash
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
```

The download ends with a line that starts `Successfully downloaded`, and shows `File was already downloaded` for each wheel the folder had. The `cffi` wheel it fetches is for this computer's Python version. So each computer that installs from the folder needs the same version. See Kit Wheel Folders And Manuals on [Closed Network](../Installation/Closed-Network.md) for Bravo's version.

## Wheel Folders

Copy the `<target-version>` wheels into the system's folders. The agent installs from these folders, and so do your environments. The `<current-version>` wheels stay until Unused Wheels under Bravo, since a workspace or a build can still pin them.

### cm-kit Folder

PowerShell:

```powershell
Copy-Item <kit-repository>\dist\cm_kit-*.whl, <kit-repository>\dist\kit_core-*.whl, <kit-repository>\dist\cm_kit_platform-*.whl, <kit-repository>\dist\cmdb_kit-*.whl <wheel-folder> -Force
```

Git Bash:

```bash
cp -f <kit-repository>/dist/cm_kit-*.whl <kit-repository>/dist/kit_core-*.whl <kit-repository>/dist/cm_kit_platform-*.whl <kit-repository>/dist/cmdb_kit-*.whl <wheel-folder>/
```

The next prompt appears when the copy ends.

## Kit Install

Install cm-kit `<target-version>` in your own environment, which runs the `cm` you type. The `pip` lines name `<kit-env>` in full, so they run in any terminal. `cm --version` runs in a terminal with the kit's commands. See Terminal. Leave out `cmdb-kit` and `[cmdb]` on a computer with cm-kit alone.

### cm-kit Install

The first line puts the `<target-version>` wheels of cm-kit, the CMDB module, and the platform module in place of the `<current-version>` ones, in one install, so no package is left at the other version. Leave out `cm-kit-platform` on a computer without the platform module. The second line adds each package `<target-version>` needs and the environment lacks.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit cmdb-kit cm-kit-platform
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> "cm-kit[cmdb]"
cm --version
cm cmdb --version
```

Git Bash:

```bash
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit cmdb-kit cm-kit-platform
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> "cm-kit[cmdb]"
cm --version
cm cmdb --version
```

The first install ends with `Successfully installed` and `cm-kit`, `cmdb-kit`, and `cm-kit-platform` with their versions. The second ends with `Successfully installed` and the packages it added, or shows `Requirement already satisfied` for each one. `cm --version` and `cm cmdb --version` show `<target-version>`, each on a line of its own. A line before it that names a module and another version, such as `cm-kit-platform 0.19.1 works with cm-kit ==0.19.1`, means that module's wheel stayed at `<current-version>`: run the first line again with that package's name.

### Filled Manuals

Fill the manual again from the `<target-version>` pages, with this upgrade's versions, so the rest of this page has them in its commands. The versions go in `cm-local.toml` in your workspace folder. Open it in Notepad.

PowerShell:

```powershell
notepad <workspace-folder>\cm-local.toml
```

Git Bash:

```bash
notepad <workspace-folder>/cm-local.toml
```

Find the line `[manual]`. Put the `target-version` and `current-version` lines right under it, or change the ones the last upgrade put there. Save the file, and close Notepad.

```toml
[manual]
target-version = "<target-version>"
current-version = "<current-version>"
```

A workspace with one settings file, and no `cm-local.toml`, keeps the `[manual]` line in `settings.toml` in the same folder.

Then fill the manual.

PowerShell:

```powershell
cm --workspace <workspace-folder> record manual <kit-repository>\docs
```

Git Bash:

```bash
cm --workspace <workspace-folder> record manual <kit-repository>/docs
```

The kit shows `Manual filled:` with the count of pages and of blocks it filled, then the lines that say what it did not fill, and last the folder it wrote, `output\manual` in the workspace folder. A fill first deletes what the folder had, so a copy of this page you have open is out of date. Open the filled copy again, `<workspace-folder>\output\manual\Maintenance\Upgrades.md`, and go on at Workspace Upgrade. Its commands now have your versions.

cm-kit `<target-version>` can read settings lines `<current-version>` did not. Read [Settings File](../Reference/Settings-File.md) in the filled copy, and add each line your work needs.

## Workspace Upgrade

Do this once for each workspace folder on this computer. A workspace folder is a folder with a `workspace.toml` file in it. One workspace can serve repositories in several server projects. See Several Projects on [Workspaces](../Installation/Workspaces.md). Your computer has cm-kit's workspace, `<workspace-folder>`, and each other workspace folder its `cm-local.toml` names under `workspaces`. The clones of the code repositories have no `workspace.toml`, so they are not workspace folders, and this section leaves them alone: Settings Branch, under Builds, brings them the new version.

Each workspace runs the cm-kit version its `workspace.toml` pins, from an environment of its own, so the install in `<kit-env>` leaves it on `<current-version>`. The upgrade builds the `<target-version>` environment, moves the store to that version's format, and pins `<target-version>`.

Run the commands for `<workspace-folder>` first, then for each other workspace folder, `<other-workspace-folder>`. In each one, see first what the upgrade changes, then upgrade the workspace and read the status.

PowerShell:

```powershell
cm --workspace <workspace-folder> workspace upgrade --kit <target-version> --dry-run
cm --workspace <workspace-folder> workspace upgrade --kit <target-version>
cm --workspace <workspace-folder> record status
```

Git Bash:

```bash
cm --workspace <workspace-folder> workspace upgrade --kit <target-version> --dry-run
cm --workspace <workspace-folder> workspace upgrade --kit <target-version>
cm --workspace <workspace-folder> record status
```

Then the other workspace folder.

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

Where `cm-local.toml` names several other workspace folders, run these three commands for each one.

The dry run shows the store's format and the kit's, such as `record.db is format 2; cm-kit writes format 2`. A line follows for each migration it would run and each table and column it would add. Then comes `Would pin cm-kit` and the version, with each module package and its version after `with`. It ends with `Dry run: nothing changed`.

The upgrade first builds the environment `envs\cm-kit-<target-version>` in the workspace folder, where the workspace lacks it. It shows `Built`, the folder, and each module package built into it, with the wheel folder. Then it waits for the commands running in the workspace to finish, and shows `Backed up to` and the folder of the copy, such as `<workspace-folder>\backups\20261116-192757`. Keep that folder's name until the next backup, since Kit Rollback puts it back. Then it shows each migration it ran, each table and column it added, and the store's format. The last line is `Pinned cm-kit`, the version, and `in workspace.toml`, with the version before.

The status shows a row for each record type, with `0` in the `Rows` column of each one added. The rows the store had keep their counts. See Store Format on [Concepts](../User-Guide/cm-kit/Concepts.md).

cm-kit's workspace folder is a clone of the settings repository. So its upgrade changed the `workspace.toml` the builds read too, and Settings Branch brings that change to them. Another workspace folder that is not a clone changes on this computer alone.

## CMDB Model

Do this for cm-kit's workspace, `<workspace-folder>`, which keeps the CMDB module's model in `cmdb\model`. Each command names the workspace with `--workspace`, so it runs from any folder. The upgrade brings the `<target-version>` model into it: it replaces the model's files with the kit's, and adds the values of the kit's lists that the workspace lacks. It keeps each record and each list value the workspace has. Run the dry run first. Where its last line is `types 0, attributes 0, values 0, files 0`, the model is up to date: skip the rest of this section and CM Tables.

PowerShell:

```powershell
cm --workspace <workspace-folder> cmdb model upgrade --dry-run
cm --workspace <workspace-folder> cmdb model upgrade
cm --workspace <workspace-folder> cmdb model check
```

Git Bash:

```bash
cm --workspace <workspace-folder> cmdb model upgrade --dry-run
cm --workspace <workspace-folder> cmdb model upgrade
cm --workspace <workspace-folder> cmdb model check
```

The dry run shows `Would add:`, then a line for each type, attribute, and list value the `<target-version>` model adds, and a line ending `replaced` for each model file the kit changed, such as `uaf-names.json: replaced`. The last line gives their counts. The upgrade shows the same lines and counts, starting at the first type's line. The check's first line names the UAF sources it checks the model against, starting `UAF names read from`, and its last line is `no fault`. The upgrade stops on a type or an attribute that the workspace's model has and the kit's lacks. It names each one and leaves the workspace's files as they were. Ask the CM Lead whether the kit's model should have it.

## CM Tables

Do this where the `<target-version>` model adds CM tables or columns. Back up the CM database first, so a change that goes wrong can be undone from a copy. After the cutover, the apply refuses without a full backup since the database's last write.

PowerShell:

```powershell
cm --workspace <workspace-folder> cmdb backup
```

Git Bash:

```bash
cm --workspace <workspace-folder> cmdb backup
```

The command shows the database's name, `backed up to`, the file's path, and `verified`. See Database Backup on [Backups](Backups.md).

Plan the tables, then write the script of what the database lacks. Leave `--empty` off the script, so it reads the database's tables and creates only the missing ones. The script and the check sign in to the database. Where the `cmdb` section signs in with a SQL login, its password must be in Credential Manager first. The section signs in with a SQL login unless its `authentication` line says `windows`. See CMDB Password on [Tokens](../Installation/Tokens.md).

PowerShell:

```powershell
cm --workspace <workspace-folder> cmdb tables plan
cm --workspace <workspace-folder> cmdb tables script
```

Git Bash:

```bash
cm --workspace <workspace-folder> cmdb tables plan
cm --workspace <workspace-folder> cmdb tables script
```

The plan shows the database with the count of its tables. The script command shows `Wrote`, the path of `cmdb/output/scripts/<cm-database>.sql` in cm-kit's workspace, and the count of its statements. A count of `0 statements` means the database has each table of the `<target-version>` model. Otherwise give the file to a DBA to run in `<cm-database>`, or apply the statements yourself where the kit's sign-in can create tables. See CM Tables on [CM Tables](../Configuration/CM-Tables.md). Then check the tables.

PowerShell:

```powershell
cm --workspace <workspace-folder> cmdb tables check
```

Git Bash:

```bash
cm --workspace <workspace-folder> cmdb tables check
```

A required column on a table that has rows comes in two steps: the first apply adds it allowing empty values, and shows `required, not yet enforced`, and a later apply makes it required once each row has its value. Model Change After Cutover, on Round Trip in the CMDB module's manual, gives the steps. The check shows the database's name and `ready`. Then check the warehouse's tables against the plan, and create what they lack. See Warehouse Tables on [Warehouse](../Configuration/Warehouse.md).

## Settings Branch

Move the builds to cm-kit `<target-version>`. Every build reads `workspace.toml` from the settings branch, `<settings-branch>`, so one pull request there moves them all. Do Pin Commit, then Build Check. Do First Line before them only where the settings repository has no settings branch yet, or when you choose to give the branch a new name.

### First Line

Skip this section in an upgrade, unless the settings repository has no settings branch yet, or you choose to give the branch a new name in the team's pattern, as `release/1` reads as a release branch. The app's `settings.toml` names the settings branch on the `branch` line under `[settings]`. `<new-settings-branch>` is the name you give the new branch, in the team's pattern, such as `CM-Settings-Dev`. Make it from the server's copy of the settings branch, `origin/<settings-branch>`, in your workspace folder, the settings repository's clone, and push it. Where the settings repository has no settings branch yet, make it from `origin/main` in place of `origin/<settings-branch>`. The new branch is the one branch of the settings repository made without a pull request, since each change after it goes into it.

PowerShell:

```powershell
cd <workspace-folder>
git fetch origin
git checkout --no-track -b <new-settings-branch> origin/<settings-branch>
git push -u origin <new-settings-branch>
```

Git Bash:

```bash
cd <workspace-folder>
git fetch origin
git checkout --no-track -b <new-settings-branch> origin/<settings-branch>
git push -u origin <new-settings-branch>
```

Git shows `* [new branch]` and `<new-settings-branch>`. Then name the branch in the app's settings, by a Configuration Change on [Workspaces](../Installation/Workspaces.md), with `<new-settings-branch>` as `<target-branch>`: open the app's `settings.toml` in a text editor, and under `[settings]`, set the `branch` line to `branch = "<new-settings-branch>"`. Add the line where it is missing. Where the settings repository has a table under `repositories`, such as `[repositories."CM-Settings"]`, set its `integration_branch` line to `"<new-settings-branch>"` in the same change, since the settings load refuses a `branch` line and an `integration_branch` line that differ. `<files>` is `settings.toml`, and `<message>` is `The builds read <new-settings-branch>`. From the merge on, `<new-settings-branch>` is the settings branch, and the fill gives it as `<settings-branch>`. A member of the configuration management group approves the pull request. See Settings Section on [Settings File](../Reference/Settings-File.md).

Then protect the branch, and require the compliance stage on it.

PowerShell:

```powershell
cm --workspace <workspace-folder> pipeline policies --write
```

Git Bash:

```bash
cm --workspace <workspace-folder> pipeline policies --write
```

The settings repository's rows name `<new-settings-branch>`. Its required reviewer row reads `added`, with the configuration management group. Its row `Required template` reads `added`, with the stage at `refs/heads/<new-settings-branch>`.

Then change each product repository's pipeline file once, so it reads the new branch. Until each one does, its builds read `<old-settings-branch>`, the branch the builds read before, such as `release/1`. So merge no other change into the settings repository until the last of these pull requests is completed. `cm settings check` shows each one still on the old branch or a tag, with `Other settings ref` in the `Fault` column. Make the change by a Configuration Change on [Workspaces](../Installation/Workspaces.md) in `<repository-clone>`, with the repository's `<integration-branch>` as `<target-branch>` and the Feature's id as `<work-item-id>`: open the repository's pipeline file in a text editor, and type `refs/heads/<new-settings-branch>` in place of the ref after `ref:` in its `resources` section. `<pipeline-file>` is its name, such as `cm-pipeline.yml`. `<files>` is `<pipeline-file>`, and `<message>` is `The pipeline reads the settings branch <new-settings-branch>`. Complete the pull request after its build passes and a reviewer approves. From then on, an upgrade changes the settings repository alone, and the repository's pipeline file stays as it is.

Leave the old settings branch on the server until no pipeline file reads it, and `cm settings check` shows no `Other settings ref` row. Before you delete it, check that it has no commit the new branch lacks. In `<workspace-folder>`:

PowerShell:

```powershell
git fetch origin
git log --oneline origin/<new-settings-branch>..origin/<old-settings-branch>
```

Git Bash:

```bash
git fetch origin
git log --oneline origin/<new-settings-branch>..origin/<old-settings-branch>
```

The next prompt follows the command at once when every commit of the old branch is in the new one. A line between them is a commit that reached the old branch after you made the new one: bring it to the new branch by a Configuration Change before you delete the old one.

### Pin Commit

Commit the pin, so the builds install cm-kit `<target-version>`. Workspace Upgrade wrote `<target-version>` in `workspace.toml` in your workspace folder, the settings repository's clone, and `git status --short` there shows ` M workspace.toml`. A build reads the pin from `<settings-branch>`, so the builds move when this commit reaches it. The commit also takes the compliance stage written again with cm-kit `<target-version>`, since the stage's install step comes from the kit.

Make the change by a Configuration Change on [Workspaces](../Installation/Workspaces.md) in `<workspace-folder>`, with `<settings-branch>` as `<target-branch>`. The pin that Workspace Upgrade wrote comes onto the new branch with you, since Git keeps a change to a file the branch has the same. Where Git refuses with `Your local changes to the following files would be overwritten` and `workspace.toml`, another pin reached `<settings-branch>` on the server since your last pull. Ask who made it before you go on. On the branch, write the stage again. A settings repository made before the kit wrote `workspace.toml` lacks the line `!/workspace.toml` in its `.gitignore`, so Git leaves the pin out. The commands add that line where it is missing.

PowerShell:

```powershell
if (-not (Select-String -Path .gitignore -Pattern '^!/workspace\.toml$' -Quiet)) { Add-Content .gitignore "!/workspace.toml" }
cm pipeline template --compliance | Out-File -Encoding ascii compliance\pipeline.yml
git diff compliance/pipeline.yml
```

Git Bash:

```bash
grep -qx '!/workspace.toml' .gitignore || printf '!/workspace.toml\n' >> .gitignore
cm pipeline template --compliance > compliance/pipeline.yml
git diff compliance/pipeline.yml
```

The kit's stage leaves the `atcAdditions` default as `''`, and that default installs the highest additions version in the agent's wheel folder. Under `- name: atcAdditions`, Git shows the removed line with the version the builds install, such as `-    default: '0.2.14'`, and the added line `+    default: ''`. Open `compliance\pipeline.yml` in a text editor. Under `parameters`, find the parameter `atcAdditions`, set its `default` to that version, such as `'0.2.14'`, and save the file. The builds then stay on their additions, and ATC moves by the steps under ATC alone.

`<files>` are `.gitignore workspace.toml compliance`, and `<message>` is `The kit pinned at <target-version>`. When you complete the pull request, clear Complete associated work items after merging, since the upgrade's Feature goes on to Build Check and Bravo. From the merge on, each build installs cm-kit `<target-version>`. After the step After The Merge under Configuration Change, Git shows `Fast-forward`, `compliance/pipeline.yml`, and `workspace.toml`.

### Build Check

Run one build of each product repository's integration branch. Open the project, then Pipelines, the repository's pipeline, and Run pipeline. The panel's Branch/tag box shows the pipeline's default branch, which can be a feature branch. Choose the repository's integration branch there, and select Run. See Default Branch on [Pipelines](../Configuration/Pipelines.md) to make the integration branch the default. The step `Install the kit from the wheel folder` shows `Looking in links:` with `<wheel-folder>`, and names the `<target-version>` wheel, such as `cm_kit-0.18.0-py3-none-any.whl`. Each build passes.

Then run the audit. It reads the server, so set the token in the terminal first. See Scopes on [Tokens](../Installation/Tokens.md).

PowerShell:

```powershell
cm --workspace <workspace-folder> settings check
```

Git Bash:

```bash
cm --workspace <workspace-folder> settings check
```

The `Other settings ref` rows are gone from the audit. It can show other faults. See Settings Audit on [Monitoring](Monitoring.md).

Then tag the settings release, since a product build passed on the pin. The tag marks the settings each build checks against from now on. It goes on the pin's merge commit, which may no longer be the newest commit of the settings branch. In `<workspace-folder>`, bring the branch up to date, find the pin's commit, and list the settings tags already made at `<target-version>`.

PowerShell:

```powershell
cd <workspace-folder>
git checkout <settings-branch>
git pull
git log -1 --oneline -- workspace.toml
git tag --list "Release-CM-Settings-<target-version>-*"
```

Git Bash:

```bash
cd <workspace-folder>
git checkout <settings-branch>
git pull
git log -1 --oneline -- workspace.toml
git tag --list "Release-CM-Settings-<target-version>-*"
```

The `git log` line shows the pin's commit: its id, then its message, with `The kit pinned at <target-version>`. That id is `<pin-commit>`. Where the line names another change, a later pull request changed `workspace.toml` after the pin. Find its author on the server before you go on. The `git tag --list` lines name the settings tags at `<target-version>`. `<settings-build>` is `1` where it shows none, and one more than the highest build number it shows otherwise. Then tag the commit, and push the tag.

PowerShell:

```powershell
git tag -a Release-CM-Settings-<target-version>-ER-B<settings-build> <pin-commit> -m "The kit pinned at <target-version>"
git push origin Release-CM-Settings-<target-version>-ER-B<settings-build>
```

Git Bash:

```bash
git tag -a Release-CM-Settings-<target-version>-ER-B<settings-build> <pin-commit> -m "The kit pinned at <target-version>"
git push origin Release-CM-Settings-<target-version>-ER-B<settings-build>
```

Git shows `* [new tag]` and the tag's name. The settings repository's Tags page on the server lists it. See Settings Releases on [Concepts](../User-Guide/cm-kit/Concepts.md).

## Bravo

Move the upgrade to Bravo as a transfer. Do Unused Wheels first, so the transfer has only the wheels in use. Do it after Build Check, once the `Other settings ref` rows are gone from `cm settings check`. A product repository that still reads a tag builds with the kit that tag pins.

### Unused Wheels

Delete the wheels that are out of use. A wheel is in use where it is the newest of its package, where a workspace or the builds pin its version, or where such a wheel requires its version. The command reads each workspace the line `workspaces` in `cm-local.toml` names, and the pin on `<settings-branch>`. It leaves ATC's folder alone. List first, then delete.

PowerShell:

```powershell
cm --workspace <workspace-folder> workspace wheels
cm --workspace <workspace-folder> workspace wheels --delete
```

Git Bash:

```bash
cm --workspace <workspace-folder> workspace wheels
cm --workspace <workspace-folder> workspace wheels --delete
```

The first command shows `Folder:` and each folder, with a line for each wheel. A wheel to delete reads `unused`. A wheel to keep reads `kept` with its reason, such as `newest` or `pinned by` and the workspace. The last line is `Would delete`, the count, and `Run with --delete to delete them`. The second command deletes those wheels and ends with `Deleted` and the count.

### Transfer

Move the wheel folders and the manual as a transfer. Its folder of files has `cm-wheels`, with `atc-wheels` where ATC changed. It also has the manual, in `cm-kit-docs`, `cm-kit-core-docs`, `cm-kit-platform-docs`, and `cm-kit-cmdb-docs`. See Files Folder on [Closed Network](../Installation/Closed-Network.md) and Transfer on [Transfers](../User-Guide/cm-kit/Transfers.md). On Bravo, wait for `cm transfer receive` to show `Result: intact`.

The upgrade's work on Alpha ends with the transfer. Open the upgrade's Feature, set State to Closed, and select Save. Bravo's upgrade has a Feature of its own on Bravo's server.

### Arrival

Copy the wheel folder into place on Bravo. Bravo's `C:\cm\kits` has the wheel folders from the first transfer, and the copy adds this transfer's wheels to `cm-wheels`. Where Bravo keeps another layout, type its folder in place of `C:\cm\kits`. See Wheel Folders On Bravo on [Kits](../Installation/Kits.md).

PowerShell:

```powershell
Copy-Item -Recurse -Force <arrival-folder>\cm-wheels C:\cm\kits\
```

Git Bash:

```bash
cp -r <arrival-folder>/cm-wheels /c/cm/kits/
```

The next prompt appears when the command ends. `C:\cm\kits\cm-wheels` then has the `<target-version>` wheels, such as `cm_kit-0.18.0-py3-none-any.whl`. The transfer has `atc-wheels` where ATC changed. Copy it into `C:\cm\kits` the same way.

Then put the manual's folders in place of the ones from the release before. Remove each folder, and copy the folder that arrived, so a page the release dropped goes too. The arrival folder keeps the copy.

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

The next prompt appears when the commands end. `<kit-repository>\core\docs` and `<kit-repository>\cmdb\docs` each have `Manual.md` at their top. Then follow the sections from Kit Install to Settings Branch on Bravo, with Bravo's folders and repositories, and Unused Wheels after them.

## Kit Rollback

Do this only to go back to cm-kit `<current-version>` after an upgrade. Put back the store and the pin the upgrade copied, then build the `<current-version>` environment where the workspace lacks it. `<upgrade-backup>` is the folder the upgrade named after `Backed up to`.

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

The next prompt appears when the copy ends. The environment command shows `<current-version>`, and the status shows the row counts the store had before the upgrade. A decision recorded with a command after the upgrade is not in the copy, so the person who made it records it again. The environment needs the `<current-version>` wheel in `<wheel-folder>`, so go back before Unused Wheels deletes it.

A backup that lacks `workspace.toml` means the workspace ran unpinned before the upgrade. Put back `record.db`, delete `workspace.toml` from the workspace folder, and install the `<current-version>` wheel into `<kit-env>`.

PowerShell:

```powershell
Copy-Item -Force <upgrade-backup>\record.db <workspace-folder>
Remove-Item <workspace-folder>\workspace.toml
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall cm-kit==<current-version>
```

Git Bash:

```bash
cp <upgrade-backup>/record.db <workspace-folder>
rm <workspace-folder>/workspace.toml
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall cm-kit==<current-version>
```

The install ends with `Successfully installed` and `<current-version>`.

The builds keep the kit the line pins. Revert the pin commit on the line to take them back too. On the server, open the pin commit's completed pull request, select Revert, and complete the pull request it opens. See Pin Commit under Settings Branch.

## ATC

Do this where ATC's build or the additions changed. The pipeline engineer does it with you. `<current-additions>` is the additions version the builds install, such as `0.2.12`. `<target-additions>` is the version you move them to, such as `0.2.13`. Each pipeline names the additions version it installs, so the `<current-additions>` and the `<target-additions>` wheels can be in `<atc-wheel-folder>` together. A pipeline that extends the compliance stage installs the version the stage's `atcAdditions` parameter names, unless its file passes its own. A pipeline with its own full definition installs the version its `atcAdditions` variable names, and the highest version in the folder where that variable is `''`.

The work goes in this order.

- Pipeline Listing checks that each pipeline that runs ATC names its version or extends the stage.
- ATC Folder copies the `<target-additions>` wheel in. Each build still installs the version it names.
- Step Template moves the stage's version and its steps in one pull request of the settings repository. Each build that extends the stage then installs additions `<target-additions>`.
- Definition moves each repository that keeps its own full definition.

### Upgrade Feature

Make one Feature for the upgrade in the settings repository's project, with a Story under it for each repository whose file changes. The step template's pull request is in that project, and each Story links one repository's pull request. See Feature Branch on [Pipelines](../Configuration/Pipelines.md), and Change In Several Repositories on [Development](../User-Guide/cm-kit/Development.md).

### Pipeline Listing

List each pipeline on the collection that runs ATC. The command reads each project your token can read, and leaves the server as it was.

PowerShell:

```powershell
cm --workspace <workspace-folder> pipeline definitions
```

Git Bash:

```bash
cm --workspace <workspace-folder> pipeline definitions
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
| `highest` | `no` | The file has its own full definition and leaves the version out, so it installs the highest wheel in the folder | Before ATC Folder, move the file onto the stage. See Repository Onto The Stage |
| Blank | `no` | The note says why the file could not be read | Open the file on the server, and treat it as the row it would be |

A row whose note reads `disabled` is a pipeline turned off on the server, which refuses to queue its builds, so leave it as it is. A row whose `Listed` column reads `no` is a repository that the settings files of your workspaces leave out. Add it before its file extends the stage. See Repository In Another Project on [Workspaces](../Installation/Workspaces.md). A repository outside the team's work stays out of the settings files. Turn its pipeline off instead, as under Pull Request Pipeline. Its row then reads `disabled`.

### Repository Onto The Stage

Do this for each row whose `Pin` reads `highest`. Make the change by a Configuration Change on [Workspaces](../Installation/Workspaces.md) in `<repository-clone>`, with the repository's `<integration-branch>` as `<target-branch>` and the repository's Story's id as `<work-item-id>`.

Replace the pipeline's file with a short file that extends the stage and passes the repository's own values. `<pipeline-file>` is the file the row names, such as `azure-pipelines-atc-windows.yml`.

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

`<settings-project>` and `<settings-repository>` are the settings repository's project and name. `<settings-branch>` is the settings repository's integration branch, such as `release/1`. Add a line for each parameter whose value differs from its default. The file you replaced gives the values.

| Parameter | Default | Repository That Sets It |
| --- | --- | --- |
| `fetchLfs` | `false` | The repository keeps files with Git Large File Storage |
| `evidenceRoot` | `C:\cm\evidence` | The repository's evidence store is another folder |
| `changeRequestExport` | `''` | The repository keeps change request exports, such as `requirements/cr-exports` |
| `atcAdditions` | The stage's version | The repository stays on another additions version |
| `steps` | `[]` | The repository has its own test step. Copy the step under `steps`, with four more spaces of indent |

`<files>` is `<pipeline-file>`, and `<message>` is `The ATC build extends the compliance stage`.

The first build of the pipeline waits for the right to read the settings repository. The build's page shows that the pipeline needs permission to access a resource. Select View, then Permit, then Permit again. The build shows the steps of the stage, with the repository's test step after `Adapt artifacts`.

Some repositories also have a pull request pipeline with `cm-pipeline.yml`. Turn it off after the pull request completes. See Pull Request Pipeline.

### Pull Request Pipeline

Some repositories also have the pull request pipeline of [Pipelines](../Configuration/Pipelines.md). Its file is `cm-pipeline.yml`, and the repository has a `settings.toml` of its own. The stage's link step and gate do that pipeline's work. Its builds read the repository's own settings. They refuse the decisions file of the app's workspace and fail. `cm pipeline definitions` lists the pipelines that run ATC, and leaves this one out.

Read the branch policies first.

PowerShell:

```powershell
cm --workspace <workspace-folder> pipeline policies
```

Git Bash:

```bash
cm --workspace <workspace-folder> pipeline policies
```

The command shows a row `Build <pipeline>` for each pipeline a branch policy requires. The server refuses to queue a build of a turned-off pipeline, so a policy that requires it stops each pull request from completing. Ask the pipeline engineer about a row for the pull request pipeline. Then turn the pipeline off.

Open Pipelines, and select the pull request pipeline. Select the three dots beside Edit, then Settings. The Pipeline settings panel opens, and its YAML box shows `/cm-pipeline.yml`. Under Processing of new run requests, choose `Disabled`. Select Save.

The pipeline's page then lacks the Run pipeline button, and lists its runs as before.

### ATC Clones

Pull the additions' clone and its patches. Then read `ATC_BUILD`, which names the build of ATC the additions need, and list the ATC wheels in `<atc-wheel-folder>`.

PowerShell:

```powershell
git -C <additions-clone> pull --ff-only
git -C <additions-clone>\patches pull --ff-only
Get-Content <additions-clone>\lab\ATC_BUILD
Get-ChildItem <atc-wheel-folder>\atc-*.whl | Select-Object Name
```

Git Bash:

```bash
git -C <additions-clone> pull --ff-only
git -C <additions-clone>/patches pull --ff-only
cat <additions-clone>/lab/ATC_BUILD
ls <atc-wheel-folder>/atc-*.whl
```

The pull shows the files it changed. Then comes the build, such as `6.14.0+local.1`, and the names of ATC's wheels. A list where each wheel's name has another build means ATC's build changed. Build that build's wheel into ATC's wheel folder. See ATC Build Wheel on [Kits](../Installation/Kits.md). Then set `atc-build` in the `manual` section to that build. Fill the manual again, so its pages name the build. See Lines To Add and cm-kit Manual on [Filled Manuals](../Installation/Filled-Manuals.md).

### Additions Wheel

Build the additions' wheel into the clone's `dist` folder. The build writes the commit it was built from into the wheel, so a build's log names the additions' commit. The clone needs a clean working tree, and its branch at the tip of the remote's.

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

The build ends with `built atc_additions-<target-additions>-py3-none-any.whl with lab/BUILD_COMMIT` and the commit. The build stops on a clone with a change of its own, or with its branch behind the remote's, and its first line says which. Commit or put away the change, pull, and build again.

### Additions Install

Install additions `<target-additions>` in your ATC environment from the clone's `dist` folder. Then read the folder the additions are installed in. Name the environment's own Python, since `python` alone is cm-kit's, and the additions are installed in ATC's environment.

PowerShell:

```powershell
<atc-env>\Scripts\python -m pip install --no-index --no-deps --force-reinstall (Get-ChildItem <additions-clone>\dist\atc_additions-<target-additions>-*.whl).FullName
$lab = <atc-env>\Scripts\python -c "import lab, os; print(os.path.dirname(lab.__file__))"
```

Git Bash:

```bash
<atc-env>/Scripts/python -m pip install --no-index --no-deps --force-reinstall <additions-clone>/dist/atc_additions-<target-additions>-*.whl
lab=$(<atc-env>/Scripts/python -c "import lab, os; print(os.path.dirname(lab.__file__))")
```

The install ends with `Successfully installed` and the additions' name with `<target-additions>`. The next prompt appears when the second line ends. The `<target-additions>` step template and pipeline definition are in the `pipeline` folder of `$lab`. In another terminal, run the second line again.

### ATC Folder

Copy the `<target-additions>` wheel into ATC's folder once each row of Pipeline Listing names a version or extends the stage. First copy the folder to a backup folder, `<wheel-backup-folder>`, and compare the copy. Install ATC again in `<atc-env>` when ATC's build changed. See ATC on [Kits](../Installation/Kits.md).

PowerShell:

```powershell
robocopy <atc-wheel-folder> <wheel-backup-folder> /E
Copy-Item <additions-clone>\dist\atc_additions-<target-additions>-py3-none-any.whl <atc-wheel-folder>
Get-ChildItem <atc-wheel-folder>\atc_additions-*.whl | Select-Object Name
```

Git Bash:

```bash
cp -r <atc-wheel-folder>/. <wheel-backup-folder>/
diff -r <atc-wheel-folder> <wheel-backup-folder>
cp <additions-clone>/dist/atc_additions-<target-additions>-py3-none-any.whl <atc-wheel-folder>/
ls <atc-wheel-folder>/atc_additions-*.whl
```

`robocopy` ends with a table whose `Failed` column reads 0. The next prompt appears when `diff -r` ends, straight away when the copy matches. The last command shows the `<current-additions>` and the `<target-additions>` wheels. Queue a build of a pipeline that extends the stage. See Build Queued Again. Its step `Install ATC and the additions package` still names the `<current-additions>` wheel, such as `additions package: atc_additions-0.2.12-py3-none-any.whl`, and the build passes. On Bravo, follow this section with the `atc-wheels` folder of the arrival folder in place of `<additions-clone>\dist`.

### Step Template

Move the stage's version and the step template together, by a Configuration Change on [Workspaces](../Installation/Workspaces.md) in the settings repository's clone, `<workspace-folder>`, with `<settings-branch>` as `<target-branch>`. On its branch, copy the step template, and compare it.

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

A line of `git diff` that starts with `-` is the `<current-additions>` template's, and a line that starts with `+` is the `<target-additions>` template's. A `git diff` followed straight away by the next prompt means the step template did not change, and only the version moves.

Open `compliance\pipeline.yml`. Under `parameters`, find the parameter `atcAdditions`, and set its `default` to `<target-additions>`, such as `'0.2.13'`. `<files>` are `steps compliance`, and `<message>` is `Additions <target-additions> and their step template`. In the pull request's Description, write `<target-additions>` and what the step template changes. A member of the configuration management group other than you approves it. See Review on [Development](../User-Guide/cm-kit/Development.md). The pull request then completes. The next build of each repository that extends the stage and takes the stage's version names the `<target-additions>` wheel in its step `Install ATC and the additions package`, such as `additions package: atc_additions-0.2.13-py3-none-any.whl`. Its step `Store the evidence in a directory` shows `address:` and `files stored:`.

### Build Queued Again

A pull request's build ran before the change it needs completed. Queue it again.

Open the pull request. In the checks list at the top of Overview, find the build. Select the three dots beside it, then Queue build again. The check reads `Build in progress`, then `Build succeeded` or `Build failed`.

To build the integration branch, open Pipelines, select the pipeline, and select Run pipeline. In Branch/tag, choose the integration branch, and select Run.

### Definition

Do this for each repository that keeps its own full definition, whose row in Pipeline Listing reads a version and `no` under `Stage`. A repository that extends the stage skips this section, since Step Template moved it. Make the change by a Configuration Change on [Workspaces](../Installation/Workspaces.md) in `<repository-clone>`, with the repository's `<integration-branch>` as `<target-branch>` and the repository's Story's id as `<work-item-id>`. On its branch:

Copy the `<target-additions>` definition over the pipeline's file, keeping the file's name.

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

The next prompt appears when the copy ends. A `git diff` followed straight away by the next prompt means the definition did not change, and the repository stays as it is. A clone where Git turns line ends into CRLF makes `git diff` first show `warning: in the working copy of`, the file's name, and `LF will be replaced by CRLF the next time Git touches it`. The comparison under the warning matches the one a clone that keeps LF line ends shows.

A line that starts with `-` is in the repository's file and not in the copy. Each such line is a change of yours to make again, or part of a step that additions `<target-additions>` leave out. A line that starts with `+` is the `<target-additions>` definition's.

### Changes Made Again

Make your changes to the copy again, from the lines `git diff` marks with `-`. Keep the repository's own value for each. See Pipeline Values and Test Step under ATC Pipeline on [ATC](../Configuration/ATC.md).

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

Leave out a step the `<target-additions>` definition lacks. Run `git diff <pipeline-file>` again. Each line it marks is a change of the additions, or part of a step you left out.

### Definition Pull Request

Commit the file by Commit and Pull Request under Configuration Change. `<files>` is `<pipeline-file>`, and `<message>` is `The pipeline of additions <target-additions>`, with the Story's id in Work items to link.

The pull request's build installs the `<target-additions>` wheel, since the file names it and the folder has it. Its log of `Install ATC and the additions package` names the wheel, and ends a line with `ATC Version:` and your build's version. Run Pipeline Listing again. Each row names `<target-additions>` or `stage default`.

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

`cm --version` and `cm cmdb --version` show `<target-version>`. Each workspace folder's `workspace.toml` names `<target-version>`, and `cm workspace environment` shows `Each installed wheel matches its copy`. Your account's variables keep no kit's secret, and `cmdkey /list` names each as `cm-kit/` and its name. The `Other settings ref` rows are gone from `cm settings check`, and one build of each product repository installed the `<target-version>` wheels and passed. `cm workspace wheels` shows `Would delete 0 wheels`. After an ATC upgrade, the settings repository's step template and each product repository's own ATC pipeline file are those of `<target-additions>`. On Bravo, the transfer shows `intact`, and the same checks pass.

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
| `Other settings ref`, from `cm settings check` | The product repository's pipeline file reads the settings repository at a tag or another branch than `<settings-branch>` | Change its `ref:` line to `refs/heads/<settings-branch>`. See First Line under Settings Branch |
| `ModuleNotFoundError: No module named 'lab'`, from the line that sets `$lab` | `python` alone is another environment's, ahead of ATC's on the path | Run the line with `<atc-env>\Scripts\python`. See Additions Install under ATC |
| `Cannot find path`, naming `steps\atc-windows.yml`, from the copy in Step Template | `$lab` is not set in this terminal, or the additions predate the step template | Run the second line of Additions Install again. An error that stays means the additions predate the step template, and the settings repository stays as it is |
| A build fails at a step that additions `<target-additions>` leave out | The pipeline's ATC steps are those of additions `<current-additions>`, and the folder has additions `<target-additions>` | Bring the `<target-additions>` steps in. See ATC |
| `ERROR: You must give at least one requirement to install`, from the additions install | The `dist` folder lacks the additions wheel | Build the wheel again. See Additions Wheel under ATC |
| `fatal: could not read Username for`, then the remote's address and `terminal prompts disabled` | The clone's `origin` asks for a sign-in the terminal cannot give | Pull from a remote Git opens with your Windows sign-in, such as a folder on this computer, and name that remote and its branch after `pull` |
| `Result: differs` on Bravo | A file changed on the way | Stop, and report it to the data transfer agent |
| A folder named `cm-kit-docs`, `cm-kit-core-docs`, `cm-kit-platform-docs`, or `cm-kit-cmdb-docs` inside a `docs` folder on Bravo | The manual's folder was copied in place of its contents | Delete that folder, and copy the contents. See Arrival under Bravo |
