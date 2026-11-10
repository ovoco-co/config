# Workspace Start

Make each kit's workspace folder and write its settings file. A workspace folder is the folder a kit reads its settings file from and writes its records in. cm-kit's workspace has its settings file and its store, `record.db`. CMDB-kit's workspace has its settings file, its copy of the model, and the data files. The configuration management lead does this once on each computer that runs the kits, after [Kit Installs](Kit-Installs.md), in a terminal with the commands on the path.

## Values

| Placeholder | Value |
| --- | --- |
| `<network>` | A short name for the domain, `alpha` or `bravo`. The kits write it in their evidence files and reports, and cm-kit starts each transfer's reference with it, so each domain's folders take their own |
| `<sql-server>` | The SQL Server that has the CM database. On Alpha it is the shared SQL Server service, and on Bravo the lab's SQL Server |
| `<cm-database>` | The CM database on that server |
| `<sql-user>` | On Bravo, the SQL login CMDB-kit signs in with, where Bravo's SQL Server takes a SQL login |
| `<default-repository>` | The repository a cm-kit command reads when you leave out `--repository`, such as the one most of the work is in |
| `<repository>` | Each other repository of the team, one `--clone` for each |

## Steps

### Start cm-kit's Workspace (A/B)

Write cm-kit's settings file and create its store with one command. Give `--clone` once for each of the team's repositories, with the folder of its clone. The kit reads the collection and the project from the clones, and each repository's name and integration branch from its clone's remote and default branch. The kit makes the workspace folder where it is absent.

Name the default repository's clone first. The default repository is the one a command reads when you leave out `--repository`, such as the one most of the work is in. `<default-repository>` is its name. Each clone is in the same project.

PowerShell:

```powershell
cm --workspace <workspace-folder> record start --network <network> --clone <projects-folder>\<default-repository> --clone <projects-folder>\<repository>
```

Bash:

```bash
cm --workspace <workspace-folder> record start --network <network> --clone <projects-folder>/<default-repository> --clone <projects-folder>/<repository>
```

Add `--clone` and a folder for each other repository. Where a clone's default branch is not its repository's integration branch, add `--repository <repository>=<integration-branch>` for it. A team with four repositories, `App`, `Tools`, `Docs`, and `Data`, with `App` the default and `App`'s clone on `main` while its integration branch is `develop`, gives this.

```text
cm --workspace C:\cm\projects\cm-workspace record start --network bravo --clone C:\cm\projects\App --clone C:\cm\projects\Tools --clone C:\cm\projects\Docs --clone C:\cm\projects\Data --repository App=develop
```

The kit shows `Made` and the folder, then `Wrote settings.toml`, with a line under it for each value it wrote and where the value came from. A line `repository:` follows for each repository after the default, with its integration branch. Lines that start `manual.` follow, which are the folders the kit knows for the manual. Then come `Created record.db with` and the count of record types, `Run cm record resume to see the next step`, and last the command that fills the manual. See [Filled Manuals](Filled-Manuals.md).

#### Repositories In The Settings File

The settings file has a table for each repository under `code.repositories`, with the same lines for each. The `default` line names the default repository where there are two or more.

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

A repository's table can also have a `release_branch` line, for a repository whose releases are tagged on another branch, and a `build` line, which [Server Project](Server-Project.md) adds. [Settings File](../Reference/Settings-File.md) gives each line under Code Repositories Section.

#### Values You Give

Give a value yourself where the one the kit reads is not the one you want. A value you give wins.

| Option | Give it where |
| --- | --- |
| `--name "<workspace-name>"` | The workspace's name differs from the folder's. The kit writes the name in each evidence file and in the decisions file. Keep the quotation marks where the name has a space |
| `--repository <repository>=<integration-branch>` beside that repository's `--clone` | The clone records another default branch than the integration branch, or none, as a clone of a repository first pushed rather than cloned does. The value gives that repository's integration branch. Check each line `integration_branch:` and `repository:` the command shows |
| `--collection <collection> --project <project> --repository <repository>=<integration-branch>` | You have no clones. Give `--repository` once for each repository, each with its integration branch after `=`, the default first, in place of `--clone` |
| `--repository <repository>=<integration-branch>` beside `--clone` | A repository has no clone on this computer. The clones' repositories come first, so the first clone stays the default |
| `--token-variable <token-variable>` | The token is to be in a variable other than `CM_TOKEN` |
| `--dry-run` | You want to see what the command would write. Each line then starts with `Would`, and the last line is `Dry run: nothing written` |

#### Repository Added Later

A repository the team adds after the start gets its table in the settings file. Open `settings.toml` in a text editor, add the repository's table at the end, and save the file. Then fill the manual again, which writes that repository's copy. See [Filled Manuals](Filled-Manuals.md). Then set up its pipeline. See [Pipelines](Pipelines.md).

The name and the network go into filenames, so neither can have a slash, a colon, or another character a filename cannot have. The kit checks each value before it writes, and on a refused value it writes no file.

Some folders leave the server's values out.

| Folder | Values it takes |
| --- | --- |
| A folder that reads the server | `--clone` for each repository, or the four server values |
| A folder for the warehouse alone | `--collection` and `--project` |
| A folder on a network that only receives transfers and receipts, where your team has no server | No server value. Where that network has no configuration management lead, the person who receives the media makes it |
| A folder for a trial | The server's values where the trial reads the server |

These lines are enough to load the work items and the code, and to check a branch. A later page that needs another section of the settings file says so under its prerequisites, or where it first uses the section, such as the `intake` section for converting an export and the `atc` section for ATC. [Settings File](../Reference/Settings-File.md) lists the sections with their lines.

### Start CMDB-kit's Workspace On Alpha (A)

Make CMDB-kit's workspace folder for Alpha's CM database. The defaults are a SQL Server on this computer and the database `CM`, which Alpha has neither of, so give the server and the database. Alpha's kits sign in to the database with the Windows service account they run as, so give no `--user`. The wheel contains the kit's model, so give no `--model`.

PowerShell:

```powershell
cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network>
```

Bash:

```bash
cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network>
```

The command prints `Started` and the folder, then a line for each value it wrote with where it came from, such as `server: localhost, the default` for a value you left out. The lines it wrote into the `manual` section follow, then each list it kept with its count of values, and last the command that fills the manual. The folder has `settings.toml`, `model`, the workspace's copy of the model with the lists and no other record, and `AGENTS.md`, the rules Codex reads.

Then turn on Windows sign-in. Open `<cmdb-workspace-folder>\settings.toml` and add `authentication = "windows"` under `[database]`, with no `user` line. The section then reads like this.

```toml
[database]
server = "<sql-server>"
name = "<cm-database>"
authentication = "windows"
```

### Start CMDB-kit's Workspace On Bravo (B)

Make CMDB-kit's workspace folder for Bravo's CM database, on the lab's SQL Server. Where that server takes a SQL login, give `--user`, and the kit reads the login's password from the terminal. See [Tokens](Tokens.md). Where it takes Windows sign-in, leave `--user` out and add the `authentication` line as on Alpha.

PowerShell:

```powershell
cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network> --user <sql-user>
```

Bash:

```bash
cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network> --user <sql-user>
```

The command prints what it prints on Alpha. A settings file with a SQL login needs no `authentication` line.

### Add A Port Where It Is Not 1433 (A/B)

Where the SQL Server listens on another port than 1433, add `--port <sql-port>` to the `cmdb start` command, or a `port` line under `[database]` in the settings file. A server on 1433 needs neither.

### Check CMDB-kit's Settings File (A/B)

Read the settings file and the model, with no sign-in to the server.

PowerShell:

```powershell
cmdb --workspace <cmdb-workspace-folder> tables plan
```

Bash:

```bash
cmdb --workspace <cmdb-workspace-folder> tables plan
```

The command prints the database's name with the count of its tables and link tables in `cm`, and exits 0.

### Read cm-kit's Status (A/B)

PowerShell:

```powershell
cm --workspace <workspace-folder> record status
```

Bash:

```bash
cm --workspace <workspace-folder> record status
```

The kit prints a table with the columns `Record type` and `Rows`, one row for each record type, and `0` in each row's `Rows` column.

## Workspace Folder Choice

Each kit looks for its workspace folder in this order, and uses the first it finds.

| Order | cm-kit | CMDB-kit |
| --- | --- | --- |
| First | The folder after `--workspace`, between `cm` and the module | The folder after `--workspace`, between `cmdb` and the module |
| Second | The folder in the variable `CM_WORKSPACE` | The folder in the variable `CMDB_WORKSPACE` |
| Third | The folder the terminal is in | The folder the terminal is in |

A misspelled variable stays in each new terminal, so check it where a kit reads another folder than you meant.

## Second Project

A settings file names one project, and the kit looks each repository up in that project. A team with two projects makes a workspace folder for each, with its own settings file and store, and gives each its own `--name`. An evidence file names the workspace, the network, and the project, and the warehouse keeps each workspace's facts apart by its name.

## Check

Run each start command again. cm-kit prints the folder and `is already started; nothing changed`. CMDB-kit prints `<cmdb-workspace-folder> is already started; the folder is left as it was`, and exits 0. Each leaves its files as they were. cm-kit's folder has `settings.toml` and `record.db`, and CMDB-kit's has `settings.toml`, `model`, and `AGENTS.md`.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `settings.toml differs from the values given; nothing changed`, then a line for each value | cm-kit's folder has a settings file with another value | Give the value the file has, or start a folder of its own for the other values |
| `<cmdb-workspace-folder>\settings.toml differs from the values given; the folder is left as it was` | CMDB-kit's folder was started with other values, each named on a line below the message | Give the values the folder has, or change the line in `settings.toml` by hand |
| `No folder <path>; make it first` | The folder the workspace folder goes in is absent | Make that folder. See Make The Folders on [Computer](Computer.md). |
| `<clone-folder> is no clone with an origin` | The folder after `--clone` is no clone, or its clone has no remote named `origin` | Give the folder of the repository's clone |
| `<clone-folder> is a clone of a repository in <project>; each clone has to be in <project>, the first clone's project` | A clone is of a repository in another project | Start a workspace folder of its own for that project. See Second Project |
| `<clone-folder> is a second clone of <repository>; give each repository one clone` | Two folders after `--clone` are clones of one repository | Give each repository's clone once |
| `--repository <value>: give the repository as <name>=<integration-branch>` | A `--repository` value lacks its name or its branch, beside another repository | Give each as `<name>=<integration-branch>` |
| `<repository> is given twice; give each repository once` | One repository is given twice, by two values or by a value and a clone | Give each repository once |
| `--integration-branch goes with one --repository <name>` | `--integration-branch` is given beside a `<name>=<integration-branch>` value | Leave `--integration-branch` out, and give each repository's branch after its `=` |
| `is no Azure DevOps Server repository address` | The clone's `origin` is on another kind of server | Give `--collection`, `--project`, `--repository`, and `--integration-branch` in place of `--clone` |
| `<clone-folder> records no default branch; give --repository <repository>=<integration-branch>` | The clone does not record which branch `origin` starts on | Add `--repository <repository>=<integration-branch>` for that clone's repository |
| `Settings file workspace.name has a character a filename cannot have`, or the same for `workspace.network` | The value has a slash, a colon, or a like character | Take the character out of the value |
| `still has its angle brackets; type your own value` | A value is still a placeholder | Type your own value in its place |
| `Could not create record.db`, then the fault | The disk is full, or another program has the folder open. The kit removed the settings file it wrote | Free the disk or close the program, then run the command again |
| `record.db is in use by another run` | Another command has the store open | Wait for it to finish, then start again |
| `cmdb start needs`, then the names of the lines | A line the settings file needs was left out | Give each option the message names |
| `Settings file`, a section and a line, then `not a line the kit knows` | A line added to CMDB-kit's settings file is misspelled | Correct it as CMDB-kit's settings file reference spells it, such as `authentication` |
| `Settings file`, a section and a line, then `must be` and a kind of value | A value is of the wrong kind, such as a port in quotation marks | Write a port as a number with no quotation marks |
| `No settings file: <path>` | A later command runs in another folder | Go to the workspace folder, or name it with `--workspace` |
