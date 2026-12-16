# Workspaces

Open a terminal with the kits' commands, make cm-kit's workspace folder and write its settings file, then add the CMDB module's section to it. A workspace folder is the folder cm-kit and its modules read their settings from and write their records in. One workspace serves the whole system on this network, each repository in any project on the server, so make one. See One Workspace For The System on [Concepts](../User-Guide/cm-kit/Concepts.md), and Other Project's Clone below for a repository in another project. It has cm-kit's settings file, its store, `record.db`, and the CMDB module's folder, `cmdb`, with the module's copy of the model and the data files. The configuration management lead does this once on each computer that runs the kits, after [Kits](Kits.md). After this page, cm-kit and the CMDB module find the workspace folder and its settings. The token and the passwords stay in Credential Manager.

Settings Repository, Configuration Change, and Several Projects need the work of later pages, so skip them on the first pass. Do them after [Tokens](Tokens.md), [ATC](../Configuration/ATC.md), and [Pipelines](../Configuration/Pipelines.md). On a computer added once the settings repository exists, clone it in place of cm-kit Workspace. See Second Computer.

## New Terminal

A window you open has the kits' commands from your profile. See Kit Commands on [Kits](Kits.md). In a window that was open before you added them, load the profile.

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

`cm --version` shows the version installed.

The kits read the token and the passwords from Credential Manager, in each terminal you open. See Stored Token and CMDB Password on [Tokens](Tokens.md). For work that needs a wider token, such as Server Project, set the token in that terminal alone. See Stored Token on [Tokens](Tokens.md).

Once the workspace folder is a clone of the settings repository, bring the clone up to date before the first command. See Current Clone. Skip this step until you have done Settings Repository.

## Values

| Placeholder | Value |
| --- | --- |
| `<network>` | A short name you choose for the domain, such as `alpha` or `bravo`. The examples on this page use `north`, and `local`, the name the kit gives where you leave `--network` out. The kits write it in their evidence files and reports, and cm-kit starts each transfer's reference with it, so each domain's folders take their own |
| `<sql-server>` | The SQL Server that has the CM database. On Alpha it is the shared SQL Server service, and on Bravo the lab's SQL Server |
| `<cm-database>` | The CM database on that server |
| `<sql-user>` | On Bravo, the SQL login the CMDB module signs in with, where Bravo's SQL Server takes a SQL login |
| `<default-repository>` | The repository a cm-kit command reads when you leave out `--repository`, such as the one most of the work is in |
| `<repository>` | Each other repository of the team, one `--clone` for each |

## cm-kit Workspace

Start the workspace with one command. It writes a single settings file and makes the store. Settings Layouts on [Concepts](../User-Guide/cm-kit/Concepts.md) says what a single settings file is.

1. Take the workspace folder's repositories from your repository list. See Repository List on [Values](Values.md). The default repository is the one you marked there, and `<default-repository>` is its name.

2. Take each repository's integration branch from the list. `<integration-branch>` is its name.

3. Run the start command. Give `--clone` and `--repository` once for each repository, with the default repository's first. `<repository>` is the name of another repository.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> record start --network <network> --clone <projects-folder>\<default-repository> --clone <projects-folder>\<repository> --repository <default-repository>=<integration-branch> --repository <repository>=<integration-branch>
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> record start --network <network> --clone <projects-folder>/<default-repository> --clone <projects-folder>/<repository> --repository <default-repository>=<integration-branch> --repository <repository>=<integration-branch>
   ```

   The kit makes the workspace folder where it is absent, and shows what it wrote.

   ```text
   Made <workspace-folder>
   Wrote settings.toml
     name: <workspace-name>, the folder's name
     network: <network>, given
     collection: <collection>, the clone's remote
     project: <project>, the clone's remote
     repository: <default-repository>, the clone's remote
     integration_branch: <integration-branch>, given
     repository: <repository>, integration_branch <integration-branch>, from its clone
     manual.kit-env: <kit-env>
     manual.clone-folder: <clone-folder>
   Created record.db with <count> record types
   Fill the manual: cm record manual <docs-folder>
   ```

   The line `Made` is left out where the folder was there, as it is after First Filled Manual on [Kits](Kits.md). A line that starts `manual.` gives a folder the kit knows for the manual.

4. Check each `integration_branch` the kit shows against step 2. Where you leave `--repository` out, the kit takes the branch the clone started on. That branch is seldom the integration branch.

5. Name the wheel folder in `cm-local.toml`. See Workspace Pin.

6. Count the rows of the store. See Store Check.

The kit reads the collection, the project, and each repository's name from the clones' remotes. A repository with no clone on this computer takes options of its own. See Values You Give. The settings file takes its other sections on the pages that need them. See Folder Kinds.

### Other Project's Clone (only when a clone is in another project)

Give the clone and its branch in step 3 as you give the others. A production repository you read and a copy of it in a project of your own is such a case.

The first clone's project goes on the `project` line of the `work_tracking` section. The kit writes a `project` line in the table of each repository in another project. `<other-project>` is that project's name on the server.

```toml
[work_tracking]
collection = "<collection>"
project = "<project>"

[code]
default = "<default-repository>"

[code.repositories."<default-repository>"]
integration_branch = "<integration-branch>"
clone = "<clone-folder>"

[code.repositories."<repository>"]
project = "<other-project>"
integration_branch = "<integration-branch>"
clone = "<clone-folder>"
```

In the kit's report, that repository's line names its project.

```text
  repository: <repository>, in the project <other-project>, integration_branch <integration-branch>, from its clone
```

The loads read each repository in its own project, and a report covers both projects. Run the loads before the first report. See Work Item Load on [Records](../User-Guide/cm-kit/Records.md) and Loads under Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md). Then give `--project` before the module to read one project alone.

PowerShell:

```powershell
cm --workspace <workspace-folder> --project <other-project> change list
```

Git Bash:

```bash
cm --workspace <workspace-folder> --project <other-project> change list
```

The kit lists the integration branches of that project's repositories alone.

`cm project setup` reads each project of the file, and with `--write` it adds to each. Give `--project` the same way to set up one project alone, such as the copy's project, so the production project stays as it is. See Project Setup on [Server Project](../Configuration/Server-Project.md).

PowerShell:

```powershell
cm --workspace <workspace-folder> --project <other-project> project setup
```

Git Bash:

```bash
cm --workspace <workspace-folder> --project <other-project> project setup
```

The first line names that project's process, and the rows are that project's alone.

The other lines of the `work_tracking` section hold for both projects, such as the line that names the approved state. Where the other project's process names one of them otherwise, that project needs a table of its own. The split layout has such tables. See Several Projects.

### Several Collections (only when your repositories are in more than one collection)

A workspace folder reads one collection. Its settings file has one `collection` line, in the `work_tracking` section. Make a workspace folder for each collection.

A token works on the collection it was made on. So a folder of another collection needs a token of that collection, stored under a name of its own.

1. List your repositories by collection. See Repository List on [Values](Values.md).

2. Make the first collection's workspace folder, by the steps of cm-kit Workspace above. Give it the clones of that collection alone.

3. Make a workspace folder for the next collection the same way, in a folder of its own, with that collection's clones.

4. Open that folder's `settings.toml`. Check that its `collection` line has the address of its own collection. Add a `token_variable` line under it, with a name for this collection's token, such as `SECOND_TOKEN`.

   ```toml
   [work_tracking]
   collection = "<collection>"
   token_variable = "<token-variable>"
   ```

5. Make a token on that collection's own tokens page, `<collection>/_usersSettings/tokens`. The form's Organization reads that collection's name. See New Token on [Tokens](Tokens.md).

6. Store the token under the name of step 4. `cmdkey` asks for the token.

   PowerShell:

   ```powershell
   cmdkey /generic:cm-kit/<token-variable> /user:<token-variable> /pass
   ```

   Git Bash:

   ```bash
   cmdkey /generic:cm-kit/<token-variable> /user:<token-variable> /pass
   ```

   `cmdkey` shows `CMDKEY: Credential added successfully.`

7. Load the work items in the folder.

   PowerShell:

   ```powershell
   cm --workspace <other-workspace-folder> record load work-items
   ```

   Git Bash:

   ```bash
   cm --workspace <other-workspace-folder> record load work-items
   ```

   The kit shows the load's report. With a token of another collection, it shows `refused the credential (401)`, with the collection's address.

8. Name the folder in the first folder's `cm-local.toml`, under `workspaces`, so an upgrade reaches it. See Workspace Pin.

A folder's loads, lists, and reports cover its own collection. A report for both collections is a report from each folder.

A build is in one collection too. Give a collection's pipelines a `cm-token` made on that collection. See Two Tokens on [Pipelines](../Configuration/Pipelines.md).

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

Build the workspace's environment where the pin names another version than the `cm` you type. On a first setup the two match, so skip the build. A command shows `<workspace-folder> runs cm-kit <version>, whose environment is not built. Run cm workspace environment` when you need it. The build reads the wheel folder alone, where pip finds each package the environment needs.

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

`cm record start` writes a single settings file, with a table for each repository under `code.repositories`, with the same lines for each. Settings Split, below, moves those lines into the split layout's files, and Settings File Tables on [Repositories](../Configuration/Repositories.md) shows where each goes. The `default` line names the default repository where there are two or more.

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
| `--repository <repository>=<integration-branch>`, where a `--clone` is a clone of `<repository>` | The clone's default branch differs from the integration branch, or its default branch is unrecorded, as with a repository first pushed rather than cloned. The value gives that clone's integration branch. Check each line `integration_branch:` and `repository:` the command shows |
| `--repository <repository>=<integration-branch>`, where no `--clone` is a clone of `<repository>` | A repository is yet to be cloned on this computer, and the others have clones. The kit adds it after the clones' repositories, so the first clone stays the default |
| `--collection <collection> --project <project> --repository <repository>=<integration-branch>` | The repositories are yet to be cloned on this computer. Give `--repository` once for each repository, each with its integration branch after `=`, the default first, in place of `--clone` |
| `--collection <collection> --project <project> --repository <repository> --integration-branch <integration-branch>` | One repository, with no clone, or a clone whose `origin` is on another kind of server. These are the four server values. Give them in place of `--clone` |
| `--token-variable <token-variable>` | The token is to be in a variable other than `CM_TOKEN` |
| `--dry-run` | You want to see what the command would write. Each line then starts with `Would`, and the last line is `Dry run: nothing written` |

The name and the network go into filenames, so neither can have a slash, a colon, or another character a filename cannot have. The kit checks each value before it writes, and on a refused value it stops and leaves the folder as it was.

### Folder Kinds

Some folders leave the server's values out. The four server values are `--collection`, `--project`, `--repository`, and `--integration-branch`, under Values You Give.

| Folder | Values it takes |
| --- | --- |
| A folder that reads the server | `--clone` for each repository, or the four server values |
| A folder for the warehouse alone | `--collection` and `--project` |
| A folder on a network that only receives transfers and receipts, away from your team's server | Leave the server values out. On a network whose configuration management lead works elsewhere, the person who receives the media makes it |
| A folder for a trial | The server's values where the trial reads the server |

These lines are enough to load the work items and the code, and to check a branch. A later page that needs another section of the settings file says so under its prerequisites, or where it first uses the section, such as the `intake` section for converting an export and the `atc` section for ATC. [Settings File](../Reference/Settings-File.md) lists the sections with their lines.

### Store Check

Count the rows of the store.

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

### Added Repository (only when a repository joins after the start)

These steps are for a single settings file. `<repository>` is the repository you add.

1. Add the repository to your repository list, with its project and its integration branch. See Repository List on [Values](Values.md).

2. Clone the repository. See Repositories under Clones on [Computer](Computer.md).

3. Add a table for it at the end of `settings.toml`, in a text editor. Add a `project` line to the table where the repository is in another project than the `work_tracking` section's.

   ```toml
   [code.repositories."<repository>"]
   integration_branch = "<integration-branch>"
   clone = "<clone-folder>"
   ```

4. Show the settings the kit reads for it.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> settings show --repository <repository>
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> settings show --repository <repository>
   ```

   The first line reads `Repository:` and the repository's name, and the second `Layout: single file`. A misspelled line stops the command, with the line's name.

5. Run the loads.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> record load work-items
   cm --workspace <workspace-folder> record load code
   cm --workspace <workspace-folder> record load tags
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> record load work-items
   cm --workspace <workspace-folder> record load code
   cm --workspace <workspace-folder> record load tags
   ```

   The code load's `Read:` line names the repository, with the count of its commits and of its pull requests. Its `New:` line counts what the load added.

6. List the repository's branch.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> change list --repository <repository>
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> change list --repository <repository>
   ```

   The kit shows each commit of the integration branch, back to its first, each with its status.

7. Fill the manual again. See [Filled Manuals](Filled-Manuals.md).

8. Do Setup Run on [Server Project](../Configuration/Server-Project.md) again. It gives the tag groups their rights on the repository. Then name the repository's pipeline and make it. See Pipeline Names on Server Project, and [Pipelines](../Configuration/Pipelines.md).

With the split layout, do this in place of step 3. List the repository under `repositories` in the app's `settings.toml`, by a pull request into the settings repository. Add its clone under `clones` in `cm-local.toml`, and give the repository its own `cm-repository.toml`. See Settings Repository, and Settings File Tables on [Repositories](../Configuration/Repositories.md).

### Repository History (only when the added repository has commits from before its first pull request)

The loads read the whole history of the integration branch. A commit that came with no pull request has no approved change, so it reads `unauthorized`. The control day settles the commits from before the team worked by pull requests. Each commit dated before that day reads `before control`, and the checks pass it.

1. Find the first pull request's commits in the list of step 6. They are the oldest rows with a number in the `Pull request` column. Read their `Date`.

2. Take the day to the chief engineer, who decides it. See Control Change on [Governance](../User-Guide/cm-kit/Governance.md).

3. Record the day. `<day>` is the day, as year, month, and day with hyphens. `<name>` is the person who decided it, and `<reason>` is the reason in a few words. Add `--dry-run` at the end first. The kit then shows the line and leaves the store as it was.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> governance control <day> --by <name> --reason "<reason>" --repository <repository>
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> governance control <day> --by <name> --reason "<reason>" --repository <repository>
   ```

   The kit shows the branch, `is controlled from`, the day, and the name.

4. List the branch again, with the command of step 6. Each commit dated before the day reads `before control`.

The control day does not clear a commit that a person pushed straight to the branch on that day or after it. That commit stays `unauthorized`. Do not move the control day to a later day to clear it. A later day also clears the pull requests' commits before it, and they are the commits the rule is there to check.

5. Count the rows that still read `unauthorized`. You need the count before you go to the chief engineer.

6. Take those commits to the chief engineer as one acceptance, or as a few. One acceptance can cover a run of commits. You give the oldest and the newest, and the kit takes the flagged commits between them. It leaves the commits that pass as they are. Add `--dry-run` to see which commits an acceptance would cover. See Proposal under Acceptance on [Governance](../User-Guide/cm-kit/Governance.md).

An acceptance needs a reason, a cause, and a corrective action with an owner and a due day. So put commits with the same cause in one acceptance.

The kit reads the day from the date written in the commit. See [Limits](../Introduction/Limits.md). A build learns the control day from the decisions file. See Decisions File on Governance.

## CMDB Section

Add the CMDB module to cm-kit's workspace, for the network's CM database. `cm cmdb start` writes the module's `cmdb` section into `cm-local.toml` where the workspace folder has one, so into the file Workspace Pin had you write. In a folder with `settings.toml` alone, it writes the section there. It also copies the kit's model into the workspace's `cmdb` folder. The module then works in cm-kit's workspace, from the same terminal. The wheel contains the kit's model, so leave `--model` out.

Choose the sign-in the network's SQL Server takes, and do that subsection: Windows Sign-In, where the kits sign in with the Windows account they run as, or SQL Login, where the server takes a login and its password. The defaults are a SQL Server on this computer and the database `CM`. Give the server and the database where the network's differ.

### Windows Sign-In

Do this where the SQL Server takes Windows sign-in.

PowerShell:

```powershell
cd <workspace-folder>
cm cmdb start --server <sql-server> --database <cm-database> --authentication windows
```

Git Bash:

```bash
cd <workspace-folder>
cm cmdb start --server <sql-server> --database <cm-database> --authentication windows
```

The command shows `Started` and the module's folder, `<workspace-folder>\cmdb`, then `Added the cmdb section to` and the file it wrote, and a line for each value with where it came from, such as `server: localhost, the default` for a value you left out. Then comes each list it kept with its count of values, a line that starts `Kept`, and `Wrote` with `AGENTS.md`, the rules Codex reads. The `cmdb` folder has `model`, the workspace's copy of the model with the lists alone, and `AGENTS.md`. The section reads like this.

```toml
[cmdb]
server = "<sql-server>"
database = "<cm-database>"
authentication = "windows"
```

### SQL Login

Do this where the SQL Server takes a SQL login. Give `--user`, the login's name. Each command that signs in reads the login's password from Credential Manager. See CMDB Password on [Tokens](Tokens.md).

PowerShell:

```powershell
cd <workspace-folder>
cm cmdb start --server <sql-server> --database <cm-database> --user <sql-user>
```

Git Bash:

```bash
cd <workspace-folder>
cm cmdb start --server <sql-server> --database <cm-database> --user <sql-user>
```

The command shows the same lines as under Windows Sign-In. The section names the login, and leaves the `authentication` line out, since a SQL login is the default.

```toml
[cmdb]
server = "<sql-server>"
database = "<cm-database>"
user = "<sql-user>"
```

### Port

Where the SQL Server listens on another port than 1433, add `--port <sql-port>` to the `cm cmdb start` command, or a `port` line in the `cmdb` section. A server on 1433 needs neither.

### Section Check

Read the section and the model, which are files in the workspace.

PowerShell:

```powershell
cm cmdb tables plan
```

Git Bash:

```bash
cm cmdb tables plan
```

The command shows the database's name with the count of its tables and link tables in the schema `cm`, and exits 0.

### Tables Check

Read whether the CM database's tables are ready. Do this after [Accounts](Accounts.md) gives you a login in the CM database, and, with a SQL login, after CMDB Password on [Tokens](Tokens.md).

PowerShell:

```powershell
cm cmdb tables check
```

Git Bash:

```bash
cm cmdb tables check
```

The command shows `<cm-database>: ready` and exits 0 once [CM Tables](../Configuration/CM-Tables.md) has built the tables. During Installation the tables are yet to be built. The command then shows `<cm-database>:` with a line `lacks:` for each table, and exits 1, as expected.

## Settings Repository

Do this section after [Tokens](Tokens.md), [ATC](../Configuration/ATC.md), and [Pipelines](../Configuration/Pipelines.md). Its steps need a stored token for the branch policies, your additions to ATC, and the product pipelines. The configuration management group also needs a second member, since your own approval does not count on the settings repository's integration branch. Each change also needs a Feature. See Feature Branch on [Pipelines](../Configuration/Pipelines.md).

Keep the app's settings in the settings repository, a repository of the project that the configuration management group owns. `<settings-project>` is that project's name on the server, most often the project of your clones. The workspace folder is then a clone of it, and each repository keeps its own lines in its own `cm-repository.toml`. The lead does this once. See Settings Files on [Settings File](../Reference/Settings-File.md).

`cm record start` writes a single settings file. Settings Split makes the split layout from it. Settings Layouts on [Concepts](../User-Guide/cm-kit/Concepts.md) says what each layout is.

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
- In `settings.toml`, give the line `format = 2`, and a `repositories` section that lists each repository with its project and its integration branch. Add a `settings` section with the line `repository = "<settings-repository>"`, the settings repository's name. See Settings Section on Settings File. Take out each line you moved. Take the `project` line out of the `work_tracking` section too, since each repository's table now gives its project. Move the `manual` section, which the kit wrote, to `cm-local.toml`.

A repository's table in the single file shows how the lines move.

```toml
[code.repositories."<repository>"]
integration_branch = "<integration-branch>"
clone = "<clone-folder>"
release_branch = "<release-branch>"
```

After the split, the app's `settings.toml` lists the repository.

```toml
[repositories."<repository>"]
project = "<project>"
integration_branch = "<integration-branch>"
```

The clone goes in `cm-local.toml`, since the folder is true on your computer alone.

```toml
[clones]
"<repository>" = "<clone-folder>"
```

The release branch goes in the repository's `cm-repository.toml`, under its `repository` section.

```toml
format = 1

[repository]
release_branch = "<release-branch>"
```

Run `cm settings check`. It names each line that is in the wrong file, one to a line, with the file the line belongs in. A format line that disagrees with the file comes first. See Line Placement on Settings File. Move each line it names, and run it again. It then goes on to read each repository's file.

### Workspace Clone

Make the settings repository on the server. In `<settings-project>`, go to Repos, open the list of repositories, and choose New repository. Give it the name `<settings-repository>`, and clear Add a README, so the repository starts empty and the first push goes in. Then make the workspace folder a clone of it, with the app's file and an ignore file that leaves each other file of the workspace out.

PowerShell:

```powershell
cd <workspace-folder>
Set-Content -Path .gitignore -Encoding ascii -Value "/*`n!/settings.toml`n!/workspace.toml`n!/.gitignore"
git init -b main
git remote add origin <collection>/<settings-project>/_git/<settings-repository>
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
git remote add origin <collection>/<settings-project>/_git/<settings-repository>
git add settings.toml workspace.toml .gitignore
git commit -m "The app settings of the project's repositories"
git push -u origin main
git tag -a settings-1 -m "The first settings of the joined layout"
git push origin settings-1
```

Git shows `* [new branch] main -> main`, then `* [new tag] settings-1 -> settings-1`. The repository has `workspace.toml`, so a build installs the cm-kit version the tag pins. The store, the output folder, the environments, and `cm-local.toml` stay in the folder and out of the repository.

### Settings Reviewer

Make the configuration management group the required reviewer of the settings repository's `main` branch. Run the command now, on `main`. The `settings` section has no `branch` line yet, so the kit sets the policy on `main`. Branch Protection, under Settings Branch Setup, runs it again for the settings branch. The command reads your token from Credential Manager. See Stored Token on [Tokens](Tokens.md).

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

Keep the compliance stage and the ATC step template in the settings repository, so each repository's pipeline extends them from it. Write the stage with the kit, and copy the step template from your additions to ATC. Then let Git keep the two folders. Make the change by a Configuration Change in `<workspace-folder>`, with `main` as `<target-branch>`, since the repository has no integration branch until Settings Branch Setup. On its branch:

PowerShell:

```powershell
New-Item -ItemType Directory -Force compliance, steps
cm pipeline template --compliance | Out-File -Encoding ascii compliance\pipeline.yml
Copy-Item <atc-package-folder>\pipeline\steps\atc-windows.yml steps\
Add-Content .gitignore "!/compliance/`n!/steps/"
```

Git Bash:

```bash
mkdir -p compliance steps
cm pipeline template --compliance > compliance/pipeline.yml
cp <atc-package-folder>/pipeline/steps/atc-windows.yml steps/
printf '!/compliance/\n!/steps/\n' >> .gitignore
```

`<files>` are `.gitignore compliance steps`, and `<message>` is `The compliance stage and the ATC step template`. A member of the configuration management group approves the pull request. Then make the settings repository's integration branch, which the builds read, and require the stage on it. See Settings Branch Setup.

PowerShell:

```powershell
cm --workspace <workspace-folder> pipeline policies --write
```

Git Bash:

```bash
cm --workspace <workspace-folder> pipeline policies --write
```

The row `<settings-repository>  Required template` reads `added`, with the stage and the tag. From then on, a pipeline that reads the settings repository and does not extend the stage stops before its job starts, at the check `Required template`.

### Settings Branch Setup

Make the settings branch the builds read the settings from. You need this in two cases alone:

- The settings repository has no settings branch yet. Start from `origin/main`.
- You rename the settings branch to the team's pattern, such as `CM-Settings-Dev` in place of `release/1`, which reads as a release branch. Start from the branch the builds read, `origin/<settings-branch>`.

`<branch-to-make>` is the name you give it. It is the one branch of the settings repository made without a pull request. Each change after it goes into it.

#### Branch

Make the branch in your workspace folder, the settings repository's clone, and push it. For a repository with no settings branch yet, type `origin/main` in place of `origin/<settings-branch>`.

PowerShell:

```powershell
cd <workspace-folder>
git fetch origin
git checkout --no-track -b <branch-to-make> origin/<settings-branch>
git push -u origin <branch-to-make>
```

Git Bash:

```bash
cd <workspace-folder>
git fetch origin
git checkout --no-track -b <branch-to-make> origin/<settings-branch>
git push -u origin <branch-to-make>
```

Git shows `* [new branch]` and `<branch-to-make>`.

#### Settings Line

Name the branch in the app's settings, by a Configuration Change, with `<branch-to-make>` as `<target-branch>`.

1. Open the app's `settings.toml` in a text editor.
2. Under `[settings]`, set the `branch` line to `branch = "<branch-to-make>"`. Add the line where it is missing. Where the file lacks the `[settings]` section, add it at the end, with the `repository` line too. See Settings Split.
3. Where the file has a table for the settings repository under `repositories`, such as `[repositories."CM-Settings"]`, set its `integration_branch` line to `"<branch-to-make>"` too. The settings load refuses a `branch` line and an `integration_branch` line that differ.

`<files>` is `settings.toml`, and `<message>` is `The builds read <branch-to-make>`. A member of the configuration management group approves the pull request. From the merge on, the fill gives the new name as `<settings-branch>`. See Settings Section on [Settings File](../Reference/Settings-File.md).

#### Branch Protection

Protect the branch, and require the compliance stage on it.

PowerShell:

```powershell
cm --workspace <workspace-folder> pipeline policies --write
```

Git Bash:

```bash
cm --workspace <workspace-folder> pipeline policies --write
```

The settings repository's rows name `<branch-to-make>`. Its required reviewer row reads `added`, with the configuration management group. Its row `Required template` reads `added`, with the stage at `refs/heads/<branch-to-make>`.

#### Pipeline Files

Change each product repository's pipeline file once, so its builds read `<branch-to-make>`. Until then they read `<branch-to-retire>`, the branch they read before, such as `release/1`. Where the settings repository had no settings branch yet, `<branch-to-retire>` is `main`. Merge no other change into the settings repository until the last of these pull requests is completed.

For each product repository, make a Configuration Change in `<repository-clone>`, with its `<integration-branch>` as `<target-branch>` and the Feature's id as `<work-item-id>`.

1. Open the repository's pipeline file, `<pipeline-file>`, such as `cm-pipeline.yml`, in a text editor.
2. In its `resources` section, type `refs/heads/<branch-to-make>` in place of the ref after `ref:`.

`<files>` is `<pipeline-file>`, and `<message>` is `The pipeline reads the settings branch <branch-to-make>`. Complete the pull request after its build passes and a reviewer approves. `cm settings check` shows `Other settings ref` for each pipeline file not yet changed, and none once all are.

#### Retired Branch

Skip this where `<branch-to-retire>` is `main`. Keep `main` on the server, since it is the repository's default branch.

Leave `<branch-to-retire>` on the server until `cm settings check` shows no `Other settings ref` row. Before you delete it, check that it has no commit `<branch-to-make>` lacks. In `<workspace-folder>`:

PowerShell:

```powershell
git fetch origin
git log --oneline origin/<branch-to-make>..origin/<branch-to-retire>
```

Git Bash:

```bash
git fetch origin
git log --oneline origin/<branch-to-make>..origin/<branch-to-retire>
```

The next prompt follows the command at once when every commit of `<branch-to-retire>` is in `<branch-to-make>`. A line between them is a commit that reached `<branch-to-retire>` after you made `<branch-to-make>`. Bring it to `<branch-to-make>` by a Configuration Change before you delete `<branch-to-retire>`.

### Settings Releases Setup

List the settings repository in the app's settings, and give its tags a release type of their own. The loads then read its commits, pull requests, and tags, and the audits check its commits against approved Features. You do this once. See Settings Releases on [Concepts](../User-Guide/cm-kit/Concepts.md).

1. Open the app's `settings.toml` in a text editor.
2. Under `[release.types]`, add this line as the first line, above the `Engineering` line. The kit takes the first line a tag fits, and a settings tag fits the `Engineering` pattern too. Where the file lacks the section, add `[release.types]` at the end of the file, with this line under it.

   ```toml
   "Settings" = "Release-<settings-repository>-.*|settings-[0-9]+"
   ```

   The part after `|` fits the tags `settings-1` and on, the settings releases made before the settings branch. Leave it out where the repository has no such tags.

3. Where the file has no table for the settings repository under `repositories`, add one at the end of the file.

   ```toml
   [repositories."<settings-repository>"]
   project = "<settings-project>"
   integration_branch = "<settings-branch>"
   ```

4. Save the file.
5. Commit the change by a Configuration Change. `<files>` is `settings.toml`, and `<message>` is `The settings repository's releases are traced`. A member of the configuration management group approves the pull request.
6. After the merge, bring your clone up to date. See Current Clone.
7. Run the settings audit and the policies check.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> settings check
   cm --workspace <workspace-folder> pipeline policies
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> settings check
   cm --workspace <workspace-folder> pipeline policies
   ```

   The audit shows no `No file` row for `<settings-repository>`. The policies check shows no build row for it.

### Joined Settings Check

Show the settings a repository's commands read, with the file each line came from. The kit reads each repository's file from the server, with the token from Credential Manager. See Stored Token on [Tokens](Tokens.md).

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

Bring the settings repository's clone up to date after a pull request into it completes. The kit reads the app's settings file from the workspace folder, not from the server. Do this before the next command in the folder. `<settings-branch>` is the branch the `branch` line of the app's `settings` section names, such as `release/1`.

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

Git shows `Fast-forward` and the files the pull request changed, or `Already up to date.` A file you changed and did not commit stays as you left it. Git stops on a file the pull request changed too. See Troubleshooting.

### Second Computer

Clone the settings repository into the workspace folder on a second computer that runs the kits, in place of `cm record start`. A second start would write a single settings file that differs from the settings repository. Do [Kits](Kits.md), and Stored Token on [Tokens](Tokens.md), on that computer first.

PowerShell:

```powershell
git clone -b <settings-branch> <collection>/<settings-project>/_git/<settings-repository> <workspace-folder>
cm --workspace <workspace-folder> record create
```

Git Bash:

```bash
git clone -b <settings-branch> <collection>/<settings-project>/_git/<settings-repository> <workspace-folder>
cm --workspace <workspace-folder> record create
```

Git shows `Cloning into` and the folder. The kit shows `Created record.db with` and the count of record types. That store is the computer's own, and its loads fill it. Then write that computer's `cm-local.toml`, with its own folders. See Workspace Pin and Local File on [Settings File](../Reference/Settings-File.md). Then add its CMDB section. See CMDB Section.

## Configuration Change

Do this section after Settings Repository. Each change needs a Feature, or a User Story under it. See Feature Branch on [Pipelines](../Configuration/Pipelines.md).

Commit a change to the settings repository, or to a product repository's pipeline file or `cm-repository.toml`, by a pull request. The configuration management team works the way the developers do: a branch for each change, named by its work item, made from the branch the change goes into, and brought in by a pull request. Each section of the manual that changes a configuration file gives what to change, and sends you here to commit it.

| Placeholder | Value |
| --- | --- |
| `<repository-clone>` | The clone the change is made in: your workspace folder, `<workspace-folder>`, for the settings repository |
| `<target-branch>` | The branch the change goes into: `<settings-branch>` for the settings repository, and the repository's `<integration-branch>` for a product repository |
| `<work-item-id>` | The id of the work item the change is for: the Feature, or the User Story under it where the Feature has a Story for each repository's part |
| `<files>` | The files the change adds or changes, as the section gives them |
| `<message>` | What the change does, as the section gives it |

### Branch

Make the branch from the target branch as the server has it, named by the work item's id alone. `--no-track` leaves the branch with no upstream, so a plain `git push` cannot reach the target branch. Where Git cannot sign in with your Windows account, first make `$pair`, then write `git -c http.extraHeader="Authorization: Basic $pair" fetch origin` in place of `git fetch origin`. See Token For Git on [Server Connection](../Troubleshooting/Server-Connection.md).

PowerShell:

```powershell
cd <repository-clone>
git fetch origin
git checkout --no-track -b <work-item-id> origin/<target-branch>
```

Git Bash:

```bash
cd <repository-clone>
git fetch origin
git checkout --no-track -b <work-item-id> origin/<target-branch>
```

For the settings repository, the clone is your workspace folder and the target is `<settings-branch>`, so the commands are these.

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

Git shows `Switched to a new branch` and the work item's id. Then make the change the section gives, on this branch.

### Commit

Commit the change, take what the target branch gained since you made the branch, and push the branch. The merge brings the target branch down into yours. Merge rather than rebase, since a rebase rewrites commits others may have. For the settings repository, run `cm settings check` in `<workspace-folder>` before the last line, the push. It lists each fault of the settings, those from before your change too, so correct each fault your change brought and leave the others. See Settings Audit on [Monitoring](../Maintenance/Monitoring.md).

PowerShell:

```powershell
git add <files>
git commit -m "<message> (<work-item-id>)"
git fetch origin
git merge origin/<target-branch>
git push -u origin <work-item-id>
```

Git Bash:

```bash
git add <files>
git commit -m "<message> (<work-item-id>)"
git fetch origin
git merge origin/<target-branch>
git push -u origin <work-item-id>
```

For the settings repository, run the check, then the same commit and push, with `<settings-branch>` in the merge.

PowerShell:

```powershell
git add <files>
git commit -m "<message> (<work-item-id>)"
git fetch origin
git merge origin/<settings-branch>
cm --workspace <workspace-folder> settings check
git push -u origin <work-item-id>
```

Git Bash:

```bash
git add <files>
git commit -m "<message> (<work-item-id>)"
git fetch origin
git merge origin/<settings-branch>
cm --workspace <workspace-folder> settings check
git push -u origin <work-item-id>
```

The merge shows `Already up to date.` where the target branch did not move, and otherwise the files it brought. Git shows `* [new branch]` and the work item's id.

### Pull Request

Open the pull request on the server. Open the repository's project, then select Repos, then Pull requests, then New pull request. In the first box, choose `<work-item-id>`. In the box after `into`, choose `<target-branch>`. In Title, type the commit's message. In Work items to link, type `<work-item-id>`, and select the work item. Select Create.

A product repository's pull request runs its build, and its reviewer groups approve it. The settings repository's pull request has no build, so `cm settings check` under Commit is its check, and the configuration management group approves it. On the settings repository's integration branch, your own approval does not count, so a member other than you approves. Then you, its author, complete it. In the box that Complete opens, choose Squash commit as the merge type, check Delete `<work-item-id>` after merging, and clear Complete associated work items after merging where the work item goes on to more changes. Then select Complete merge. See Pull Request on [Pipelines](../Configuration/Pipelines.md).

### After The Merge

Take the target branch again in the clone after the pull request completes.

PowerShell:

```powershell
git checkout <target-branch>
git pull --ff-only
```

Git Bash:

```bash
git checkout <target-branch>
git pull --ff-only
```

For the settings repository:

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

Git shows `Switched to branch` and the target branch, then `Fast-forward` and the files the change brought.

### Agent Rules

Give the settings repository an `AGENTS.md` at its top, once, so an agent working in a clone of it, such as your workspace folder, follows Configuration Change. Make it by a Configuration Change with `<settings-branch>` as `<target-branch>`. The repository keeps only the files its `.gitignore` lists, so add the line `!/AGENTS.md` there. Write the file in a text editor, with these lines.

```markdown
# Agent Rules For The Settings Repository

This repository holds the app's settings.toml, the pin workspace.toml, and the compliance
stage each product's build extends. The configuration management group approves each change.
cm-kit's manual gives each step: Configuration Change, on Workspaces, is the one way to commit.

- Make each change on a branch named by its work item's id alone, made after git fetch with
  git checkout --no-track -b <work-item-id> origin/<settings-branch>. Never commit or push to
  <settings-branch>. See Configuration Change, on Workspaces.
- Take the moves of <settings-branch> with git merge origin/<settings-branch>. Never rebase.
  See Commit under Configuration Change, on Workspaces.
- Run cm settings check in this folder before the push. Correct each fault your change brought,
  and leave the faults that were there before it. See Settings Audit, on Monitoring.
- Leave workspace.toml to cm workspace upgrade. Never edit it by hand. See Workspace Upgrade, on Upgrades.
- Keep cm-local.toml on this computer. Git leaves it out of the repository. See Workspace Pin,
  on Workspaces.
- Keep each secret in Credential Manager. Never write a token or a password in a file. See Tokens.
```

`<files>` are `.gitignore AGENTS.md`, and `<message>` is `Agent rules for the settings repository`. Codex reads `AGENTS.md` from the top of the folder it works in, so Codex working in your workspace folder then has the rules. Claude Code reads `CLAUDE.md` in place of it.

## Workspace Folder Choice

cm-kit and its modules, the CMDB module among them, look for the workspace folder in this order, and use the first they find.

- The folder after `--workspace`, between `cm` and the module.
- The folder in the variable `CM_WORKSPACE`.
- The folder the terminal is in.

A misspelled variable stays in each terminal you open, so check it when the kit reads another folder than you meant.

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

A single settings file takes a repository of another project too, by a `project` line in its table, and `cm record start` writes the line for a clone of one. See Other Project's Clone. Project Loads and Project Reports, below, hold for both layouts. The rest of this section is for the split layout.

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

Bring the lines into the settings repository by a Feature and a pull request. The repository's ATC pipeline reads the settings repository's file, so its build gates on these lines. Make a Feature in the settings repository's project, with the Title `<settings-repository>: list <repository>`. See Feature Branch on [Pipelines](../Configuration/Pipelines.md). Then make the change by a Configuration Change in `<workspace-folder>`, with `<settings-branch>` as `<target-branch>`: add the tables of Project's Repositories and Project Lines to `settings.toml`, and check the joined settings. See Project Lines. `<files>` is `settings.toml`, and `<message>` is `<settings-repository>: list <repository>`. A member of the configuration management group other than you approves the pull request.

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

On the development computer, cm-kit's workspace was started already.

```text
PS C:\cm\projects> cm --workspace C:\cm\projects\cm-workspace record start --dry-run --network north --clone C:\cm\projects\CM-System --clone C:\cm\projects\Route-Planner --clone C:\cm\projects\Data-Viewer --clone C:\cm\projects\Workflow-Control --repository CM-System=DevMaster --repository Route-Planner=Route-Planner-Dev --repository Data-Viewer=Data-Viewer-Dev --repository Workflow-Control=Workflow-Control-Dev --name "CM System"
C:\cm\projects\cm-workspace is already started; nothing changed
```

### Fresh Folders

The same day, the system's second cm-kit workspace, `C:\cm\projects\proto-workspace`, was moved out of the way and started again in a folder made for the run. Each was put back from its copy afterward.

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

Then came `Created record.db with` and the count of record types, and the command that fills the manual. The same command again showed `is already started; nothing changed` and exited 0. With `--repository Proto=DevMaster --name Proto` added, the kit refused, named each value that differed, and exited 2.

```text
settings.toml differs from the values given; nothing changed
workspace.name: the file has proto-workspace, start was given Proto
code.integration_branch: the file has main, start was given DevMaster
```

In Git Bash, in a second folder made for the run, the command with those two options wrote `integration_branch: DevMaster, given` and `name: Proto, given`. Run again, it showed `is already started; nothing changed`. The folder had `record.db` and `settings.toml`, and `record status` read `0` in each row.

### Production Repository With A Copy

On the development computer, two stand-in repositories took the two parts. `Data-Viewer`, in the project `CM-System`, was the repository that is read. `Proto`, in the project `Proto`, was the copy that is changed. The start ran in a folder made for the run, in PowerShell.

```text
PS C:\dev\trial> cm --workspace C:\dev\trial\read-and-copy record start --network trial --clone C:\cm\projects\Data-Viewer --clone C:\cm\projects\Proto --repository Data-Viewer=Data-Viewer-Dev --repository Proto=DevMaster
Made C:\dev\trial\read-and-copy
Wrote settings.toml
  name: read-and-copy, the folder's name
  network: trial, given
  collection: http://<server>/DefaultCollection, the clone's remote
  project: CM-System, the clone's remote
  repository: Data-Viewer, the clone's remote
  integration_branch: Data-Viewer-Dev, given
  repository: Proto, in the project Proto, integration_branch DevMaster, from its clone
```

The settings file had one `project` line under `work_tracking`, with `CM-System`, and one in the table of `Proto`.

```toml
[work_tracking]
collection = "http://<server>/DefaultCollection"
project = "CM-System"

[code]
default = "Data-Viewer"

[code.repositories."Data-Viewer"]
integration_branch = "Data-Viewer-Dev"
clone = "C:\\cm\\projects\\Data-Viewer"

[code.repositories."Proto"]
project = "Proto"
integration_branch = "DevMaster"
clone = "C:\\cm\\projects\\Proto"
```

`cm record status` read `0` in each row. `cm --project Proto change list` then stopped with `No commits of Proto on DevMaster in the store; run cm record load code`, since no load had run.

The work item load read each project under a line `Project` with its name. The code load read both repositories in one report.

```text
Read: commit in Data-Viewer 69, pull_request in Data-Viewer 43, commit in Proto 70, pull_request in Proto 72
```

After the loads, `cm change list` listed both branches, and `cm --project Proto change list` listed the commits of `Proto` alone. `cm project setup` read both projects, each under its `Project` line. `cm --project Proto project setup` opened with `Process Agile Enhanced, on the projects Proto` and read that project alone.

The same start in Git Bash, in a second folder made for the run, wrote the same lines.

## Check

Run each start command again. cm-kit shows the folder and `is already started; nothing changed`. The CMDB module shows `<workspace-folder>\cmdb is already started; nothing changed`, and exits 0. Each leaves its files as they were. The workspace folder has `settings.toml`, `record.db`, and the `cmdb` folder, with `model` and `AGENTS.md`, and the `cmdb` section is in `cm-local.toml`, or in `settings.toml` in a folder without `cm-local.toml`.

`cm record status` shows its table, and `cm cmdb tables plan` shows the database's name.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `settings.toml differs from the values given; nothing changed`, then a line for each value | cm-kit's folder has a settings file with another value | Give the value the file has, or start a folder of its own for the other values |
| `The cmdb section differs from the values; nothing changed`, then a line for each value | The workspace's `cmdb` section states other values, each named on a line below the message | Give the values the section has, or change the line in the section by hand |
| `No folder <path>; make it first` | The folder the workspace folder goes in is absent | Make that folder. See Folders on [Computer](Computer.md). |
| `<clone-folder> is no clone with an origin` | The folder after `--clone` is another folder than a clone, or `origin` is missing from its clone's remotes | Give the folder of the repository's clone |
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
| `Settings file`, a section and a line, then `not a line the kit knows` | A line added to the CMDB module's settings file is misspelled | Correct it as the CMDB module's settings file reference spells it, such as `authentication` |
| `Settings file`, a section and a line, then `is required`, from `cm cmdb` | The CMDB module's settings file lacks a line it needs | Add the line. The CMDB module's settings file reference gives each one |
| `No model folder: <path>`, from `cm cmdb` | The `folder` line of the `model` section names a folder that is absent | Give the model folder's path, from the workspace or in full |
| `No data folder: <path>`, from `cm cmdb` | The `data` line names a folder that is absent | Give the data folder's path |
| `No model in <path>`, from `cm cmdb start` | `--model` names a folder that lacks a model | Leave `--model` out, so the kit uses its own model, or name a folder that has one |
| `Settings file`, a section and a line, then `must be` and a kind of value | A value is of the wrong kind, such as a port in quotation marks | Write a port as a bare number, such as `1433` |
| `No settings file: <path>` | A command runs in another folder than the workspace | Go to the workspace folder, or name it with `--workspace` |
| `cm` is not recognized, or `command not found` | The window has no profile functions, or was open before you added them | Load the profile. See New Terminal. |
| `No settings file: <path>` | The kit looked in another folder than its workspace. A misspelled `CM_WORKSPACE` stays in each terminal you open | In PowerShell, `$env:CM_WORKSPACE` shows the variable, and in Bash `echo $CM_WORKSPACE` does. Set it to the workspace, or remove it from your profile |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN` | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token on [Tokens](../Installation/Tokens.md). |
| `CMDB_PASSWORD is not set, and Credential Manager has no cm-kit/CMDB_PASSWORD`, from `cm cmdb tables check` | Credential Manager has no CMDB password for your account | Store it. See CMDB Password on [Tokens](../Installation/Tokens.md). |
| `is not a record store`, or `is a folder` | The file named `record.db` is not a store the kit made | Move it away, then run `cm record create` |
| `Settings file <workspace-folder>/settings.toml is not valid TOML` | A line added by hand has a fault | Correct the line the message names |
| `Run: cm record create` on cm-kit Workspace | The store is yet to be made in the folder, or the store lacks a table the installed kit adds | Run `cm record create`. See Workspace Upgrade on [Upgrades](../Maintenance/Upgrades.md). |
| `<workspace-folder> has no cmdb section in cm-local.toml or settings.toml`, then how to start it | The CMDB module looked in a workspace without its section | Run the command in the workspace with the section, or add the section. See CMDB Section. |
| `output/manual/Manual.md is older than settings.toml; fill it again` | The filled copy was written before the workspace was started, or before a change to the settings file. Either kit shows the line | Fill that kit's manual again. See [Filled Manuals](Filled-Manuals.md). |
| `not checked:` and the reason | The CMDB module's password is not set in this terminal, or the server does not answer | Set it, and check the `database` section of the CMDB module's settings file. See [Tokens](Tokens.md). |
| `projects.<project> names a project no repository of the repositories section is in` | The app's file has a project table, and each listed repository is in another project | Correct the project's name, or add its repositories. See Project Lines |
| A line's name, then `is the app's alone; a project table takes the lines of the project's process and rules` | A project table has a line of the app's server, store, or warehouse | Take the line out of the project table |
| `No repository the settings list is in the project <project>` | `--project` names a project outside the listed repositories | Give a project the app's list names |
| `--project is for reports; this command writes the store, so run it without --project` | A command that writes the store was given `--project` | Run it with `--project` left out |
| `No record store in <project-workspace>; give the project workspace's folder` | The folder given to `cm record join` lacks `record.db` | Give `<project-workspace>`, the folder with the other project's `record.db` |
| `Remove <folder>; the join could not, and it has a copy of the project workspace's store` | Windows kept the join's copy of the store of `<project-workspace>` in use | Delete the folder the message names. The join itself finished |
| `The tag <tag> is in <repository> of <project> and in <repository> of <project>; give the tag a name no other repository has` | Repositories of two projects have a tag of one name | Give one of the tags another name on the server, then load the tags again |
| `TF401019: The Git repository with name or identifier <settings-repository> does not exist`, at the checkout of the settings repository | The pipeline's project limits its build token to the project, and its build service cannot read the settings repository | Give `<project> Build Service (<collection>)` Read on the settings repository and View project-level information on its project. See Repository In Another Project |
