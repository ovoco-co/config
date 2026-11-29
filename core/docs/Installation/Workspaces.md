# Workspaces

Make each kit's workspace folder and write its settings file, then open a terminal for the work in both. A workspace folder is the folder a kit reads its settings file from and writes its records in. cm-kit's workspace has its settings file and its store, `record.db`. CMDB-kit's workspace has its settings file, its copy of the model, and the data files. The configuration management lead does this once on each computer that runs the kits, after [Kits](Kits.md), in a terminal with the commands on the path. After this page, each kit finds its workspace folder and settings file, and the next step of the setup. The path, the token, and the password last as long as the terminal window, so do New Terminal in each terminal you open.

## Values

| Placeholder | Value |
| --- | --- |
| `<network>` | A short name for the domain, `alpha` or `bravo`. The kits write it in their evidence files and reports, and cm-kit starts each transfer's reference with it, so each domain's folders take their own |
| `<sql-server>` | The SQL Server that has the CM database. On Alpha it is the shared SQL Server service, and on Bravo the lab's SQL Server |
| `<cm-database>` | The CM database on that server |
| `<sql-user>` | On Bravo, the SQL login CMDB-kit signs in with, where Bravo's SQL Server takes a SQL login |
| `<default-repository>` | The repository a cm-kit command reads when you leave out `--repository`, such as the one most of the work is in |
| `<repository>` | Each other repository of the team, one `--clone` for each |

## cm-kit Workspace

Write cm-kit's settings file and create its store with one command. Give `--clone` once for each of the team's repositories, with the folder of its clone. The kit reads the collection and the project from the clones, and each repository's name and integration branch from its clone's remote and default branch. The kit makes the workspace folder where it is absent.

Name the default repository's clone first. The default repository is the one a command reads when you leave out `--repository`, such as the one most of the work is in. `<default-repository>` is its name. Each clone is in the same project.

PowerShell:

```powershell
cm --workspace <workspace-folder> record start --network <network> --clone <projects-folder>\<default-repository>
```

Git Bash:

```bash
cm --workspace <workspace-folder> record start --network <network> --clone <projects-folder>/<default-repository>
```

Add `--clone <projects-folder>\<repository>` to the line for each other repository, with its name in place of `<repository>`. Add `--repository <repository>=<integration-branch>` for each clone whose default branch differs from its repository's integration branch. An integration branch is seldom the branch a clone starts on, so expect to give the option for each repository. The command stops at a clone whose default branch is unrecorded, as with a repository first pushed from it rather than cloned. A team with four repositories, `App`, `Tools`, `Docs`, and `Data`, with `App` the default and `App`'s clone on `main` while its integration branch is `develop`, gives this.

```text
cm --workspace C:\cm\projects\cm-workspace record start --network bravo --clone C:\cm\projects\App --clone C:\cm\projects\Tools --clone C:\cm\projects\Docs --clone C:\cm\projects\Data --repository App=develop
```

Where the kit made the workspace folder, it shows `Made` and the folder. The folder is there already where First Filled Manual on [Kits](Kits.md) wrote your copy into it. The kit then shows `Wrote settings.toml`, with a line under it for each value it wrote and where the value came from. A line `repository:` follows for each repository after the default, with its integration branch. Lines that start `manual.` follow, which are the folders the kit knows for the manual. Then come `Created record.db with` and the count of record types, `Run cm record resume to see the next step`, and last the command that fills the manual. See [Filled Manuals](Filled-Manuals.md).

### Workspace Pin

The kit also writes `workspace.toml` in the workspace folder. This file is the workspace's pin. It names the cm-kit version the workspace runs, and the version of each module package installed beside the kit, such as `cm-kit-platform`. The kit writes it again when an upgrade moves the workspace to another version. The `modules` section appears once a module package is installed beside the kit.

```toml
format = 1

[kit]
name = "cm-kit"
version = "0.12.2"

[modules]
"cm-kit-platform" = "0.1.0"
```

The pinned version runs from an environment of the workspace's own, the folder `envs\cm-kit-<version>` in the workspace folder. When you type a `cm` command, the kit reads the pin. Where the pin names another version than the one you typed, the kit runs the command with the `cm` of that environment. So upgrading the kit for one workspace leaves the others at their pins. A workspace yet to get a `workspace.toml` runs the kit you typed. The environments stay out of the settings repository and the backups, since the wheel folder builds them again.

Name the wheel folder in `cm-local.toml`, so the kit can build a workspace's environment from it. Name each other workspace folder of yours too, so `cm settings check` reports its pin. Open `cm-local.toml` in the workspace folder in a text editor, or make it there if the folder lacks it. Add these lines at the end, and save it. `<other-workspace>` is a short name for another workspace folder, and `<other-workspace-folder>` is its folder. Leave out the `workspaces` section where you have one workspace folder.

```toml
[kit]
wheels = "<wheel-folder>"

[workspaces]
<other-workspace> = "<other-workspace-folder>"
```

Write each folder with forward slashes, such as `C:/cm/kits/cm-wheels`. Git leaves `cm-local.toml` out of the settings repository, so it stays on this computer. Each computer that runs the kits has its own, with its own folders.

Then build the workspace's environment from the wheel folder alone, where pip finds each package the environment needs.

PowerShell:

```powershell
cm --workspace <workspace-folder> workspace environment
```

Git Bash:

```bash
cm --workspace <workspace-folder> workspace environment
```

The kit installs the pinned cm-kit version and each module package at the version the pin names. For a pin that names the kit alone, it installs each module package installed beside the kit you typed. It shows `Built`, the environment's folder, the version, and each module package. Then it shows `Each installed wheel matches its copy in` and the wheel folder. Build it again after you clone the workspace to another folder, or restore it. `cm settings check` checks the installed wheels the same way, and lists each workspace's pin. See Settings Audit on [Monitoring](../Maintenance/Monitoring.md).

### Repositories In The Settings File

`cm record start` writes one settings file, with a table for each repository under `code.repositories`, with the same lines for each. Settings Split, below, moves those lines into the split layout's files, and Settings File Tables on [Repositories](../Configuration/Repositories.md) shows where each goes. The `default` line names the default repository where there are two or more.

```toml
[code]
default = "<default-repository>"

[code.repositories."<default-repository>"]
integration_branch = "<integration-branch>"
clone = "<clone-folder>"

[code.repositories."<repository>"]
integration_branch = "<integration-branch>"
clone = "<clone-folder>"
```

A repository's table can also have a `release_branch` line, for a repository whose releases are tagged on another branch, and a `build` line, which [Server Project](../Configuration/Server-Project.md) adds. [Settings File](../Reference/Settings-File.md) gives each line under Code Repositories Section.

### Values You Give

Give a value yourself where the one the kit reads is not the one you want. A value you give wins.

| Option | Give it where |
| --- | --- |
| `--name "<workspace-name>"` | The workspace's name differs from the folder's. The kit writes the name in each evidence file and in the decisions file. Keep the quotation marks where the name has a space |
| `--repository <repository>=<integration-branch>` beside that repository's `--clone` | The clone's default branch differs from the integration branch, or its default branch is unrecorded, as with a repository first pushed rather than cloned. The value gives that repository's integration branch. Check each line `integration_branch:` and `repository:` the command shows |
| `--collection <collection> --project <project> --repository <repository>=<integration-branch>` | The repositories are yet to be cloned on this computer. Give `--repository` once for each repository, each with its integration branch after `=`, the default first, in place of `--clone` |
| `--repository <repository>=<integration-branch>` beside `--clone` | A repository is yet to be cloned on this computer. The clones' repositories come first, so the first clone stays the default |
| `--token-variable <token-variable>` | The token is to be in a variable other than `CM_TOKEN` |
| `--dry-run` | You want to see what the command would write. Each line then starts with `Would`, and the last line is `Dry run: nothing written` |

### Added Repository

A repository the team adds after the start gets its lines in the settings files. With the split layout, list it under `repositories` in the app's `settings.toml` by a pull request into the settings repository, add its clone under `clones` in `cm-local.toml`, and give it its own `cm-repository.toml`. With one settings file, add its table under `code.repositories` at the end of `settings.toml`. Settings File Tables on [Repositories](../Configuration/Repositories.md) shows the lines. Then fill the manual again. See [Filled Manuals](Filled-Manuals.md). Then set up its pipeline. See [Pipelines](../Configuration/Pipelines.md).

The name and the network go into filenames, so neither can have a slash, a colon, or another character a filename cannot have. The kit checks each value before it writes, and on a refused value it stops and leaves the folder as it was.

Some folders leave the server's values out.

| Folder | Values it takes |
| --- | --- |
| A folder that reads the server | `--clone` for each repository, or the four server values |
| A folder for the warehouse alone | `--collection` and `--project` |
| A folder on a network that only receives transfers and receipts, away from your team's server | Leave the server values out. On a network whose configuration management lead works elsewhere, the person who receives the media makes it |
| A folder for a trial | The server's values where the trial reads the server |

These lines are enough to load the work items and the code, and to check a branch. A later page that needs another section of the settings file says so under its prerequisites, or where it first uses the section, such as the `intake` section for converting an export and the `atc` section for ATC. [Settings File](../Reference/Settings-File.md) lists the sections with their lines.

PowerShell:

```powershell
cm --workspace <workspace-folder> record status
```

Git Bash:

```bash
cm --workspace <workspace-folder> record status
```

The kit shows a table with the columns `Record type` and `Rows`, one row for each record type.

At the end of Installation each row reads `0`. Later the rows count what the loads and the records brought in.

## CMDB-kit Workspace

Make CMDB-kit's workspace folder for the network's CM database, check its settings file, and name the folder in a variable so one terminal serves both kits.

### Alpha

Do this on Alpha.

Make CMDB-kit's workspace folder for Alpha's CM database. The defaults are a SQL Server on this computer and the database `CM`, which Alpha has neither of, so give the server and the database. Alpha's kits sign in to the database with the Windows service account they run as, so leave `--user` out. The wheel contains the kit's model, so leave `--model` out.

PowerShell:

```powershell
cm cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network>
```

Git Bash:

```bash
cm cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network>
```

The command shows `Started` and the folder, then a line for each value it wrote with where it came from, such as `server: localhost, the default` for a value you left out. Where it wrote lines into the `manual` section, they follow. Then comes each list it kept with its count of values, then a line that starts `Kept`, and last the command that fills the manual. The folder has `settings.toml`, `model`, the workspace's copy of the model with the lists alone, and `AGENTS.md`, the rules Codex reads.

Then turn on Windows sign-in. Open `<cmdb-workspace-folder>\settings.toml` and add `authentication = "windows"` under `[database]`, with the `user` line left out. The section then reads like this.

```toml
[database]
server = "<sql-server>"
name = "<cm-database>"
authentication = "windows"
```

### Bravo

Do this on Bravo.

Make CMDB-kit's workspace folder for Bravo's CM database, on the lab's SQL Server. Give `--user` for a server that takes a SQL login. The start takes the login name alone. Each command that signs in reads it from `CMDB_PASSWORD` in the terminal. See [Tokens](Tokens.md). Leave `--user` out and add the `authentication` line as on Alpha for a server that takes Windows sign-in.

PowerShell:

```powershell
cm cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network> --user <sql-user>
```

Git Bash:

```bash
cm cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network> --user <sql-user>
```

The command shows the same lines as on Alpha. A settings file with a SQL login signs in with it, and leaves the `authentication` line out.

### Port

Do this on both networks.

Where the SQL Server listens on another port than 1433, add `--port <sql-port>` to the `cm cmdb start` command, or a `port` line under `[database]` in the settings file. A server on 1433 needs neither.

### Settings File Check

Read the settings file and the model, which are files in the folder.

PowerShell:

```powershell
cm cmdb --workspace <cmdb-workspace-folder> tables plan
```

Git Bash:

```bash
cm cmdb --workspace <cmdb-workspace-folder> tables plan
```

The command shows the database's name with the count of its tables and link tables in `cm`, and exits 0.

### One Terminal For Both Workspaces

cm-kit and CMDB-kit each read the workspace of the folder the terminal is in, unless a variable names another. Name CMDB-kit's workspace in its variable, and work from cm-kit's folder, so each kit finds its own workspace from one terminal.

PowerShell:

```powershell
$env:CMDB_WORKSPACE = "<cmdb-workspace-folder>"
cd <workspace-folder>
```

Git Bash:

```bash
export CMDB_WORKSPACE=<cmdb-workspace-folder>
cd <workspace-folder>
```

The next prompt appears, and the terminal is in cm-kit's workspace.

### Tables Check

With the password set where CMDB-kit takes one, read whether the CM database's tables are ready. The first command reads the settings file and the model again, which shows the variable names the workspace.

PowerShell:

```powershell
cm cmdb tables plan
cm cmdb tables check
```

Git Bash:

```bash
cm cmdb tables plan
cm cmdb tables check
```

`tables plan` shows the database's name with the count of its tables and link tables in `cm`. `tables check` shows the database's name and `ready` once [CM Tables](../Configuration/CM-Tables.md) has built the tables, and otherwise what the database lacks.

## New Terminal

Put the two environments' `Scripts` folders at the front of the path. See [Kits](Kits.md). Put the line in your PowerShell profile or in `~/.bashrc`, and each terminal window you open has it already.

PowerShell:

```powershell
$env:Path = "<kit-env>\Scripts;<atc-env>\Scripts;" + $env:Path
```

Git Bash:

```bash
export PATH="<kit-env>/Scripts:<atc-env>/Scripts:$PATH"
```

The command ends at the next prompt.

Bring the settings repository's clone up to date in the app's workspace. See Current Clone.

Set the token for the work at hand. See Token on [Tokens](Tokens.md). On Bravo, where CMDB-kit signs in with a SQL login, set its password. See CMDB-kit Password on Tokens. A token set for your account is in each terminal already.

## Next Step

Each kit reads its workspace folder, lists the steps the folder shows done, and names the next one. Do this at the end of Installation to see that both workspaces are ready, and again whenever you come back to the work after a break.

PowerShell:

```powershell
cm record resume
cm cmdb resume
```

Git Bash:

```bash
cm record resume
cm cmdb resume
```

cm-kit shows a table with a row for each step the folder shows done. Under it, `Next:` names the first step not done. `Page:` gives the page and the section to open, with the page's path in the filled copy of the manual. `Run:` gives the step's command where the kit has one. The command exits 0 when each step is done or left out, and 1 while a step is not done or has findings. Next Step on [Records](../User-Guide/cm-kit/Records.md) says what each column and line means.

CMDB-kit shows a `Done:` line for each step done, in the order of its manual, such as `Done: cm-kit's manual, CM Database, CM Tables:` and what shows it. Then `Next:` names the page, its section after `under`, and what is missing, such as `Next: Records, Load, under Records Load:`. A step whose page is in this manual starts with `cm-kit's manual`, and a step of CMDB-kit's own manual starts with its chapter. A last line gives the command to run. Where the step is work in Excel or with Codex, that line reads `Walk that section of the manual`. The command exits 1 while a step is left, and 0 once each is done.

Open the page each `Next:` line names and do it. The kit can run the next command for you when that command takes the values the settings file has.

PowerShell:

```powershell
cm record resume --run
cm cmdb resume --run
```

Git Bash:

```bash
cm record resume --run
cm cmdb resume --run
```

cm-kit shows `Running:` and the command, then what that command shows. When its next page needs a value from you, or is done on the server's web pages or in a repository, it shows the page and stops there. CMDB-kit does the same for a step that is one `cm cmdb` command with each value filled. For a step done in Excel or with Codex, or with a placeholder, it shows `This step is not one cmdb command` with the page and section to do, and exits 2.

The CM tables build and the records load each have a dry run. To see what they would change first, run them from [CM Tables](../Configuration/CM-Tables.md), not with `--run`.

Run both listings again after each page, until the next page is one you are not ready for.

## Settings Repository

Keep the app's settings in the settings repository, a repository of the project that the configuration management group owns. The workspace folder is then a clone of it, and each repository keeps its own lines in its own `cm-repository.toml`. The lead does this once, after the settings file is written. See Settings Files on [Settings File](../Reference/Settings-File.md).

### Settings Split

Split the settings file into the app's file, the local file, and a file for each repository. Keep a copy of the single file first.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <workspace-folder>\backups | Out-Null
Copy-Item <workspace-folder>\settings.toml <workspace-folder>\backups\settings-before-split.toml
```

Git Bash:

```bash
mkdir -p <workspace-folder>/backups
cp <workspace-folder>/settings.toml <workspace-folder>/backups/settings-before-split.toml
```

Then move each line to the file of the person who owns it. Settings Files on [Settings File](../Reference/Settings-File.md) says which lines each file has.

- Write `<workspace-folder>\cm-local.toml` with the lines true on your computer alone. Local File on Settings File lists them, with an example of the file.
- Write each repository's `cm-repository.toml`, in a clone of that repository, with the repository's own lines and a policy for each kind of branch. See Repository File and Branch Policies on Settings File. The repository's team brings it to its integration branch by a pull request. See Repository File on [Repositories](../Configuration/Repositories.md).
- In `settings.toml`, give the line `format = 2`, and a `repositories` section that lists each repository with its project and its integration branch. Take out each line you moved.

Run `cm settings check`. It names each line that is in the wrong file, with the file the line belongs in. See Line Placement on Settings File. Move each line it names, and run it again until each line is in its own file.

### Workspace Clone

Make the settings repository on the server. Go to Repos, open the list of repositories, and choose New repository. Give it the name `<settings-repository>`. Then make the workspace folder a clone of it, with the app's file and an ignore file that leaves each other file of the workspace out.

PowerShell:

```powershell
cd <workspace-folder>
Set-Content -Path .gitignore -Encoding ascii -Value "/*`n!/settings.toml`n!/workspace.toml`n!/.gitignore"
git init -b main
git remote add origin <collection>/<project>/_git/<settings-repository>
git add settings.toml workspace.toml .gitignore
git commit -m "The app settings of the project's repositories"
git push -u origin main
git tag -a settings-1 -m "The first settings of the joined layout"
git push origin settings-1
```

Git Bash:

```bash
cd <workspace-folder>
printf '/*\n!/settings.toml\n!/workspace.toml\n!/.gitignore\n' > .gitignore
git init -b main
git remote add origin <collection>/<project>/_git/<settings-repository>
git add settings.toml workspace.toml .gitignore
git commit -m "The app settings of the project's repositories"
git push -u origin main
git tag -a settings-1 -m "The first settings of the joined layout"
git push origin settings-1
```

Git shows `* [new branch] main -> main`, then `* [new tag] settings-1 -> settings-1`. The repository has `workspace.toml`, so a build installs the cm-kit version the tag pins. The store, the output folder, the environments, and `cm-local.toml` stay in the folder and out of the repository.

### Settings Reviewer

Make the configuration management group the required reviewer of the settings repository's `main` branch. Set the token first. See New Terminal.

PowerShell:

```powershell
cm --workspace <workspace-folder> pipeline policies --write
```

Git Bash:

```bash
cm --workspace <workspace-folder> pipeline policies --write
```

The last row reads `<settings-repository>  Required reviewers Configuration Management  added`. Run the command again with `--write` left out, and the row reads `present`. A pull request into the settings repository then waits for a member of the group to approve it.

### Compliance Stage Template

Keep the compliance stage and the ATC step template in the settings repository, so each repository's pipeline extends them at a tag. Write the stage with the kit, and copy the step template from your additions to ATC. Then let Git keep the two folders.

PowerShell:

```powershell
cd <workspace-folder>
git checkout -b <id>
New-Item -ItemType Directory -Force compliance, steps
cm pipeline template --compliance | Out-File -Encoding ascii compliance\pipeline.yml
Copy-Item <atc-package-folder>\pipeline\steps\atc-windows.yml steps\
Add-Content .gitignore "!/compliance/`n!/steps/"
git add .gitignore compliance steps
git commit -m "The compliance stage and the ATC step template"
git push -u origin <id>
```

Git Bash:

```bash
cd <workspace-folder>
git checkout -b <id>
mkdir -p compliance steps
cm pipeline template --compliance > compliance/pipeline.yml
cp <atc-package-folder>/pipeline/steps/atc-windows.yml steps/
printf '!/compliance/\n!/steps/\n' >> .gitignore
git add .gitignore compliance steps
git commit -m "The compliance stage and the ATC step template"
git push -u origin <id>
```

Git shows `* [new branch]` and the branch's name. Bring it in by a pull request a member of the configuration management group approves. Then make the version line the builds read, and require the stage on it. See First Line under Version Line on [Upgrades](../Maintenance/Upgrades.md).

PowerShell:

```powershell
cm --workspace <workspace-folder> pipeline policies --write
```

Git Bash:

```bash
cm --workspace <workspace-folder> pipeline policies --write
```

The row `<settings-repository>  Required template` reads `added`, with the stage and the tag. From then on, a pipeline that reads the settings repository and does not extend the stage stops before its job starts, at the check `Required template`.

### Joined Settings Check

Show the settings a repository's commands read, with the file each line came from. The kit reads each repository's file from the server, so set the token first. See New Terminal.

PowerShell:

```powershell
cm --workspace <workspace-folder> settings show --repository <repository>
```

Git Bash:

```bash
cm --workspace <workspace-folder> settings show --repository <repository>
```

The kit shows `Repository:`, then `Layout: joined`, then a row for each line with its value and its file. Last come the branch policies, or `Branch policies: none; the repository has no cm-repository.toml` for a repository that has not moved. Bring each repository's file in next. See Repository File on [Repositories](../Configuration/Repositories.md).

### Current Clone

Bring the settings repository's clone up to date after a pull request into it completes. The kit reads the app's settings file from the workspace folder, not from the server. Do this before the next command in the folder. `<settings-line>` is the branch the `branch` line of the app's `settings` section names, such as `release/1`.

PowerShell:

```powershell
cd <workspace-folder>
git checkout <settings-line>
git pull --ff-only
```

Git Bash:

```bash
cd <workspace-folder>
git checkout <settings-line>
git pull --ff-only
```

Git shows `Fast-forward` and the files the pull request changed, or `Already up to date.` A file you changed and did not commit stays as you left it. Git stops on a file the pull request changed too. See Troubleshooting.

## Workspace Folder Choice

Each kit looks for its workspace folder in this order, and uses the first it finds.

| Order | cm-kit | CMDB-kit |
| --- | --- | --- |
| First | The folder after `--workspace`, between `cm` and the module | The folder after `--workspace`, between `cm cmdb` and the module |
| Second | The folder in the variable `CM_WORKSPACE` | The folder in the variable `CMDB_WORKSPACE` |
| Third | The folder the terminal is in | The folder the terminal is in |

A misspelled variable stays in each terminal you open, so check it when a kit reads another folder than you meant.

### Workspace Line

Where `CM_WORKSPACE` chose cm-kit's workspace, each command shows the folder on standard error before its result, in this form.

```text
workspace: <workspace-folder>, from CM_WORKSPACE
```

The line goes to standard error with `--json` too, so the result stays one document. A command given `--workspace`, or run in its workspace folder with the variable unset, leaves the line out.

### Refusals

cm-kit refuses two choices, outside a build. Each refusal exits 2 and leaves each file as it was.

| Message | Cause | Fix |
| --- | --- | --- |
| `CM_WORKSPACE names <workspace-folder>, and this folder is in the workspace <other-folder>.` | The terminal is in one workspace folder, or a folder under it, and the variable names another | Give `--workspace` with the folder you mean, or clear the variable with `Remove-Item Env:CM_WORKSPACE` in PowerShell or `unset CM_WORKSPACE` in Git Bash |
| `<folder> is a clone of <repository>, which its settings list as a product repository` | The workspace folder is a product repository's clone, and the store belongs to the settings repository's clone | Run the command in the settings repository's clone, with `--workspace <workspace-folder>` |

`<other-folder>` is the workspace folder the terminal is in. In a build, where the server sets `TF_BUILD` to `True`, neither refusal applies, since the build's checkout is its workspace.

## Several Projects

One workspace serves each repository the app's settings list, in any project on the server, with one record store. The lead adds another project's repositories to the app's file in the settings repository, by a pull request the configuration management group approves. Do this after Settings Repository.

### Project's Repositories

Add a table under `repositories` for each of the other project's repositories, with that project's name on its `project` line. `<other-project>` is the other project's name on the server.

```toml
[repositories."<repository>"]
project = "<other-project>"
integration_branch = "<integration-branch>"
```

Two repositories may have integration branches of the same name, since the store keeps a branch's decisions under its repository. Give each tag a name of its own across every repository of every project. The tag load refuses a name two repositories have, and names each repository and its project.

### Project Lines

Where the other project's process or rules differ from the app's, add a table for the project. Its reviewer groups are its own project's groups, so name them there.

```toml
[[projects."<other-project>".policies.required_reviewers]]
group = "[<other-project>]\\<group>"

[projects."<other-project>".intake]
export_type = "<export-type>"

[projects."<other-project>".atc]
requirement_field = "<requirement-field>"
```

A command that reads a repository of that project takes the project's lines over the app's. Projects Section on [Settings File](../Reference/Settings-File.md) lists the lines a project table takes. The kit refuses a table for a project outside the listed repositories, and a line of the app's server, store, or warehouse. Check the joined settings of one of the project's repositories.

PowerShell:

```powershell
cm --workspace <workspace-folder> settings show --repository <repository>
```

Git Bash:

```bash
cm --workspace <workspace-folder> settings show --repository <repository>
```

The kit shows each line with the file it came from. The project's lines read `settings.toml`, with the project's value.

### Repository In Another Project

Bring the lines into the settings repository by a Feature and a pull request. The repository's ATC pipeline reads the settings repository's file, so its build gates on these lines. Make a Feature in the settings repository's project, with the Title `<settings-repository>: list <repository>`. See Feature Branch on [Pipelines](../Configuration/Pipelines.md). Then make a branch named by the Feature's id from `<settings-line>`, in `<workspace-folder>`.

PowerShell:

```powershell
cd <workspace-folder>
git fetch origin
git checkout -b <id> origin/<settings-line>
```

Git Bash:

```bash
cd <workspace-folder>
git fetch origin
git checkout -b <id> origin/<settings-line>
```

Git shows `Switched to a new branch` and the Feature's id. Add the tables of Project's Repositories and Project Lines to `settings.toml`, and check the joined settings. See Project Lines. Then commit `settings.toml` and push the branch.

PowerShell:

```powershell
git add settings.toml
git commit -m "<settings-repository>: list <repository> (<id>)"
git push -u origin <id>
```

Git Bash:

```bash
git add settings.toml
git commit -m "<settings-repository>: list <repository> (<id>)"
git push -u origin <id>
```

Git shows `* [new branch]` and the Feature's id. Open a pull request into `<settings-line>`. See Pull Request on [Pipelines](../Configuration/Pipelines.md). A member of the configuration management group other than you approves it.

After the pull request completes, `cm pipeline definitions` shows `yes` in the `Listed` column of the repository's pipelines. The first build of a pipeline in the other project waits for the right to read the settings repository. Select View, then Permit, then Permit again on the build's page.

A project that limits each pipeline's build token to the project also needs its build service to read the settings repository. Until it has the right, the build stops at the checkout of the settings repository. A project administrator of the settings repository's project gives the right. Open the settings repository's project, select Project settings at the bottom left, then Repositories under Repos. Select `<settings-repository>`, then the Security tab. In the search box, type `<project> Build Service`, and select `<project> Build Service (<collection>)`. Here `<project>` is the other project. Set Read to Allow. The change saves itself. Select Permissions under General, then the Users tab, and search for the same account. Select it, and set View project-level information to Allow. A build service that cannot see the project cannot see its repositories, even with Read on one of them.

Queue the build again.

### Other Project's Store

Bring the other project's records into the app's store from its own workspace folder. `<project-workspace>` is that folder, with its `record.db` and its `settings.toml`. Run the dry run first.

PowerShell:

```powershell
cm --workspace <workspace-folder> record join <project-workspace> --dry-run
```

Git Bash:

```bash
cm --workspace <workspace-folder> record join <project-workspace> --dry-run
```

The kit shows a line for each record type, such as `control_change: 1 copied, 0 already present`, then `Left out:` for each record whose key the store has with other values, and `Dry run: nothing written`. Read the records left out. A record left out keeps the app's store's values. Run the command again with `--dry-run` left out.

PowerShell:

```powershell
cm --workspace <workspace-folder> record join <project-workspace>
```

Git Bash:

```bash
cm --workspace <workspace-folder> record join <project-workspace>
```

The kit shows the same lines and `Evidence:` with the evidence file. A record of a branch's decisions takes the repository whose integration branch it names in the settings file of `<project-workspace>`. The kit leaves `<project-workspace>` as it was. Keep it until the loads and the reports of the next section show the same counts they did before the move. The component map's lines follow the app's, so add the lines of the map sheet of `<project-workspace>` to the end of the app's sheet before its next load.

### Project Loads

Run the loads again. The work item load and the people load read each project the app's list names. The code load and the tag load read each repository in its own project.

PowerShell:

```powershell
cm --workspace <workspace-folder> record load work-items
cm --workspace <workspace-folder> record load code
cm --workspace <workspace-folder> record load tags
cm --workspace <workspace-folder> record load people
```

Git Bash:

```bash
cm --workspace <workspace-folder> record load work-items
cm --workspace <workspace-folder> record load code
cm --workspace <workspace-folder> record load tags
cm --workspace <workspace-folder> record load people
```

The work item load shows `Project` and the project's name above each project's load report. The others show one report, with the counts of each repository.

### Project Reports

A report covers each repository the app's settings list. To read one project alone, give `--project` before the module.

PowerShell:

```powershell
cm --workspace <workspace-folder> --project <other-project> change list
```

Git Bash:

```bash
cm --workspace <workspace-folder> --project <other-project> change list
```

The kit lists the integration branches of that project's repositories alone. A command that writes the store refuses `--project`. See Options For Any Command on [Commands](../Reference/Commands.md).

## Examples

On the development computer, the system's two workspaces were started already, cm-kit's in `C:\cm\projects\cm-workspace` with the four repositories of the project `CM-System`, and CMDB-kit's in `C:\cm\projects\cmdb-workspace` with the database `CM` on the computer's SQL Server. The start command of cm-kit Workspace, run again with `--dry-run`, the four clones, and each repository's integration branch, left the folder as it was.

```text
PS C:\cm\projects> cm --workspace C:\cm\projects\cm-workspace record start --dry-run --network north --clone C:\cm\projects\CM-System --clone C:\cm\projects\Route-Planner --clone C:\cm\projects\Data-Viewer --clone C:\cm\projects\Workflow-Control --repository CM-System=DevMaster --repository Route-Planner=Route-Planner-Dev --repository Data-Viewer=Data-Viewer-Dev --repository Workflow-Control=Workflow-Control-Dev --name "CM System"
C:\cm\projects\cm-workspace is already started; nothing changed
```

The checks of CMDB-kit's workspace, from cm-kit's folder with `CMDB_WORKSPACE` set, each exited 0.

```text
PS C:\cm\projects\cm-workspace> cm cmdb tables plan
CM: 250 tables and 40 link tables in cm
PS C:\cm\projects\cm-workspace> cm cmdb tables check
CM: ready
```

`cm record resume` listed the steps done, three with findings, and exited 1.

```text
Step                                        State     Shown by
Kits                                        done      cm 0.4.0
cm-kit Workspace                            done      CM System, north, 70 record types
Filled Manuals                              done      output/manual/Manual.md
Tokens                                      done      CM_TOKEN is set
...
Branch List (Workflow-Control)              findings  code load finished 2026-11-14T16:05:03Z, 37 commits; 3 commits: unauthorized 3; see Branch List (Workflow-Control)
...
Next: Status Reports
Page: Reports, under Status Reports, C:\cm\projects\cm-workspace\output\manual\User-Guide\Reports.md
Run: cm status changes
Not seen from this folder: Deployment Gate; Developer Computers; ATC Files For A Change; Scheduled Checks
Other work in the store: Transfers 3, Warehouse, Map rows 18, Component lists 4
```

`cm record resume --run` showed `Running: cm status changes`, then the report and the file it wrote, and exited 0. The next listing named `cm status approved`. `cm cmdb resume` showed two `Done:` lines and `Next: Record Collection, Schema Fit, under Site Paperwork: trial/files has no file`, then `Walk that section of the manual`. With `--run` it added `This step is not one cmdb command; walk Record Collection, Schema Fit, under Site Paperwork`, and exited 2. Git Bash showed the same lines.

### Fresh Folders

The same day, the system's second cm-kit workspace, `C:\cm\projects\proto-workspace`, and CMDB-kit's workspace were each moved out of the way and started again in a folder made for the run. Each was put back from its copy afterward.

The start in PowerShell with the one clone alone took the clone's default branch, `main`, as the integration branch.

```text
PS C:\cm\projects> cm --workspace C:\cm\projects\proto-workspace record start --network local --clone C:\cm\projects\Proto
Made C:\cm\projects\proto-workspace
Wrote settings.toml
  name: proto-workspace, the folder's name
  network: local, given
  collection: http://<server>/DefaultCollection, the clone's remote
  project: Proto, the clone's remote
  repository: Proto, the clone's remote
  integration_branch: main, the clone's default branch
  manual.kit-env: C:\cm\env\kit-env
  manual.clone-folder: C:\cm\projects\Proto
```

Then came `Created record.db with` and the count of record types, `Run cm record resume to see the next step`, and the command that fills the manual. The same command again showed `is already started; nothing changed` and exited 0. With `--repository Proto=DevMaster --name Proto` added, the kit refused, named each value that differed, and exited 2.

```text
settings.toml differs from the values given; nothing changed
workspace.name: the file has proto-workspace, start was given Proto
code.integration_branch: the file has main, start was given DevMaster
```

In Git Bash, in a second folder made for the run, the command with those two options wrote `integration_branch: DevMaster, given` and `name: Proto, given`. Run again, it showed `is already started; nothing changed`. The folder had `record.db` and `settings.toml`, and `record status` read `0` in each row.

CMDB-kit's start in PowerShell, with `--user` left out, showed `Started`, the values, each kept list with its count, and `Kept 121 list types; left empty 129 types to fill`. The folder had `model`, `AGENTS.md`, and `settings.toml`. With `authentication = "windows"` added under `[database]`, `tables plan` showed `CM: 250 tables and 40 link tables in cm`. `tables check` signed in with the Windows account, and exited 1. The CM database was built before the model had its table descriptions, so the check listed the descriptions it lacks.

```text
CM:
  lacks: EXEC sp_updateextendedproperty @name = N'MS_Description', @value = N'The level a person reached in a discipline, from entry to subject matter expert.', @level0type = N'SCHEMA', @level0name = N'cm', @level1type = N'TABLE', @level1name = N'skill_level';
  ...
```

In Git Bash, in a folder made for the run, the start with `--user cmdbkit` wrote `user: cmdbkit, given`, and took the login name alone. Run again, it showed `is already started; the folder is left as it was` and exited 0. With `--network south` it showed `differs from the values given`, then `workspace.network: "north" in the folder, "south" given`, and exited 2.

## Check

Run each start command again. cm-kit shows the folder and `is already started; nothing changed`. CMDB-kit shows `<cmdb-workspace-folder> is already started; the folder is left as it was`, and exits 0. Each leaves its files as they were. cm-kit's folder has `settings.toml` and `record.db`, and CMDB-kit's has `settings.toml`, `model`, and `AGENTS.md`.

`cm record status` shows its table, `cm cmdb tables plan` shows the database's name, and both `resume` commands name a next page or show that each step is done. Where cm-kit's next page reads the server and the token variable is unset in the terminal, the kit adds the line `Set <token-variable> first`.

Each listing's `Next:` line names the page after the one you did. Once each page is done, cm-kit's last line reads `Each step of the walk is done`, or `Each step of the walk is done, with findings open` where a row reads `findings`, and CMDB-kit's reads `Every step is done`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `settings.toml differs from the values given; nothing changed`, then a line for each value | cm-kit's folder has a settings file with another value | Give the value the file has, or start a folder of its own for the other values |
| `<cmdb-workspace-folder>\settings.toml differs from the values given; the folder is left as it was` | CMDB-kit's folder was started with other values, each named on a line below the message | Give the values the folder has, or change the line in `settings.toml` by hand |
| `No folder <path>; make it first` | The folder the workspace folder goes in is absent | Make that folder. See Folders on [Computer](Computer.md). |
| `<clone-folder> is no clone with an origin` | The folder after `--clone` is another folder than a clone, or `origin` is missing from its clone's remotes | Give the folder of the repository's clone |
| `<clone-folder> is a clone of a repository in <project>; each clone has to be in <project>, the first clone's project` | A clone is of a repository in another project | Start the workspace with the first project's clones. Then add the other project's repositories to the app's file. See Several Projects |
| `<clone-folder> is a second clone of <repository>; give each repository one clone` | Two folders after `--clone` are clones of one repository | Give each repository's clone once |
| `--repository <value>: give the repository as <name>=<integration-branch>` | A `--repository` value lacks its name or its branch, beside another repository | Give each as `<name>=<integration-branch>` |
| `<repository> is given twice; give each repository once` | One repository is given twice, by two values or by a value and a clone | Give each repository once |
| `Your local changes to the following files would be overwritten by merge`, then the file's name | You changed a file in the workspace folder and did not commit it, and the pull request changed it too. Git left the clone as it was | Commit the change on a branch, and bring it by its own pull request. Or put it aside with `git stash`. Then pull again |
| `--integration-branch goes with one --repository <name>` | `--integration-branch` is given beside a `<name>=<integration-branch>` value | Leave `--integration-branch` out, and give each repository's branch after its `=` |
| `is no Azure DevOps Server repository address` | The clone's `origin` is on another kind of server | Give `--collection`, `--project`, `--repository`, and `--integration-branch` in place of `--clone` |
| `<clone-folder> records no default branch; give --repository <repository>=<integration-branch>` | The clone does not record which branch `origin` starts on | Add `--repository <repository>=<integration-branch>` for that clone's repository |
| `Settings file workspace.name has a character a filename cannot have`, or the same for `workspace.network` | The value has a slash, a colon, or a like character | Take the character out of the value |
| `still has its angle brackets; type your own value` | A value is still a placeholder | Type your own value in its place |
| `Could not create record.db`, then the fault | The disk is full, or another program has the folder open. The kit removed the settings file it wrote | Free the disk or close the program, then run the command again |
| `record.db is in use by another run` | Another command has the store open | Wait for it to finish, then start again |
| `cm cmdb start needs`, then the names of the lines | A line the settings file needs was left out | Give each option the message names |
| `Settings file`, a section and a line, then `not a line the kit knows` | A line added to CMDB-kit's settings file is misspelled | Correct it as CMDB-kit's settings file reference spells it, such as `authentication` |
| `Settings file`, a section and a line, then `is required`, from `cm cmdb` | CMDB-kit's settings file lacks a line it needs | Add the line. CMDB-kit's settings file reference gives each one |
| `No model folder: <path>`, from `cm cmdb` | The `folder` line of the `model` section names a folder that is absent | Give the model folder's path, from the workspace or in full |
| `No data folder: <path>`, from `cm cmdb` | The `data` line names a folder that is absent | Give the data folder's path |
| `No model in <path>`, from `cm cmdb start` | `--model` names a folder that lacks a model | Leave `--model` out, so the kit uses its own model, or name a folder that has one |
| `Settings file`, a section and a line, then `must be` and a kind of value | A value is of the wrong kind, such as a port in quotation marks | Write a port as a bare number, such as `1433` |
| `No settings file: <path>` | A command runs in another folder than the workspace | Go to the workspace folder, or name it with `--workspace` |
| `cm` or `cmdb` is not recognized, or `command not found` | The environments are not on this terminal's path | Run the line under New Terminal |
| `No settings file: <path>` | The kit looked in another folder than its workspace. A misspelled `CM_WORKSPACE` or `CMDB_WORKSPACE` stays in each terminal you open | In PowerShell, `$env:CMDB_WORKSPACE` shows the variable, and in Bash `echo $CMDB_WORKSPACE` does. Set it to the workspace, or remove it from your profile |
| `Environment variable CM_TOKEN is not set` | The token variable is unset in this terminal | Set the token. See Tokens. |
| `CMDB_PASSWORD is not set`, from `cm cmdb tables check` | CMDB-kit's password is not set in this terminal | Set it. See CMDB-kit Password on Tokens. |
| `is not a record store`, or `is a folder` | The file named `record.db` is not a store the kit made | Move it away, then run `cm record create` |
| `Settings file <workspace-folder>/settings.toml is not valid TOML` | A line added by hand has a fault | Correct the line the message names |
| `Run: cm record create` on cm-kit Workspace | The store is yet to be made in the folder, or the store lacks a table the installed kit adds | Run `cm record create`. See Workspace Upgrade on [Upgrades](../Maintenance/Upgrades.md). |
| `Next: cm-kit's manual, Workspaces, under CMDB-kit Workspace: no settings.toml` | CMDB-kit looked in another folder than its workspace | Set `CMDB_WORKSPACE`. |
| `output/manual/Manual.md is older than settings.toml; fill it again` | The filled copy was written before the workspace was started, or before a change to the settings file. Either kit shows the line | Fill that kit's manual again. See [Filled Manuals](Filled-Manuals.md). |
| `not checked:` and the reason | CMDB-kit's password is not set in this terminal, or the server does not answer | Set it, and check the `database` section of CMDB-kit's settings file. See [Tokens](Tokens.md). |
| `projects.<project> names a project no repository of the repositories section is in` | The app's file has a project table, and each listed repository is in another project | Correct the project's name, or add its repositories. See Project Lines |
| A line's name, then `is the app's alone; a project table takes the lines of the project's process and rules` | A project table has a line of the app's server, store, or warehouse | Take the line out of the project table |
| `No repository the settings list is in the project <project>` | `--project` names a project outside the listed repositories | Give a project the app's list names |
| `--project is for reports; this command writes the store, so run it without --project` | A command that writes the store was given `--project` | Run it with `--project` left out |
| `No record store in <project-workspace>; give the project workspace's folder` | The folder given to `cm record join` lacks `record.db` | Give `<project-workspace>`, the folder with the other project's `record.db` |
| `Remove <folder>; the join could not, and it has a copy of the project workspace's store` | Windows kept the join's copy of the store of `<project-workspace>` in use | Delete the folder the message names. The join itself finished |
| `The tag <tag> is in <repository> of <project> and in <repository> of <project>; give the tag a name no other repository has` | Repositories of two projects have a tag of one name | Give one of the tags another name on the server, then load the tags again |
| `TF401019: The Git repository with name or identifier <settings-repository> does not exist`, at the checkout of the settings repository | The pipeline's project limits its build token to the project, and its build service cannot read the settings repository | Give `<project> Build Service (<collection>)` Read on the settings repository and View project-level information on its project. See Repository In Another Project |
| `This step is not one cmdb command` | `--run` was given for a step done in Excel or with Codex, or whose command has a placeholder | Walk that section of the page |
